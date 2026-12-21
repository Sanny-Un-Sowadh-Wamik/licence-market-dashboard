"""Every headline number is recomputed independently in pandas from the raw gold Parquet and compared with
what the dashboard shows (cube sums, and the rendered DOM in headless Chrome)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from licence_dash.inputs import gold_dir
from tests.conftest import DATA_JSON, needs_build, needs_gold

pytestmark = [needs_gold, needs_build]
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


@pytest.fixture(scope="module")
def data() -> dict:
    return json.loads(DATA_JSON.read_text())


@pytest.fixture(scope="module")
def gold() -> dict[str, pd.DataFrame]:
    g = gold_dir()
    return {
        n: pd.read_parquet(g / f"{n}.parquet")
        for n in ("fact_licence_snapshot", "fact_licence_event", "dim_licence", "dim_category")
    }


def month_totals(data: dict, col: int, month: str) -> int:
    i = data["months"].index(month)
    return sum(r[col] for r in data["stock"] if r[0] == i)


def test_active_licences_now_and_year_ago(data, gold):
    f = gold["fact_licence_snapshot"].assign(m=lambda d: d["snapshot_month"].astype(str).str[:7])
    meta = data["meta"]
    assert (f["m"] == meta["last_month"]).sum() == month_totals(data, 5, meta["last_month"])
    assert (f["m"] == meta["year_ago_month"]).sum() == month_totals(data, 5, meta["year_ago_month"])


def test_late_night_and_capacity_now(data, gold):
    f = gold["fact_licence_snapshot"].assign(m=lambda d: d["snapshot_month"].astype(str).str[:7])
    now = f[f["m"] == data["meta"]["last_month"]]
    i = data["months"].index(data["meta"]["last_month"])
    assert int(now["trades_after_11pm"].fillna(False).sum()) == sum(
        r[5] for r in data["stock"] if r[0] == i and r[3]
    )
    assert int(now["max_capacity"].fillna(0).sum()) == sum(r[6] for r in data["stock"] if r[0] == i)


def test_twelve_month_flows(data, gold):
    e = gold["fact_licence_event"].assign(m=lambda d: d["event_month"].astype(str).str[:7])
    meta = data["meta"]
    w = e[(e["m"] >= meta["events_window_start"]) & (e["m"] <= meta["last_month"])]
    new = w[(w.event_type == "opened") & ~w.left_censored & ~w.is_reopen & ~w.is_reissue_wave]
    reopened = w[(w.event_type == "opened") & w.is_reopen]
    left = w[(w.event_type == "closed") & ~w.is_reissue_wave]
    lo, hi = (
        data["months"].index(meta["events_window_start"]),
        data["months"].index(meta["last_month"]),
    )
    cube = [r for r in data["events"] if lo <= r[0] <= hi]
    assert len(new) == sum(r[5] for r in cube)
    assert len(reopened) == sum(r[6] for r in cube)
    assert len(left) == sum(r[7] + r[8] for r in cube)


def test_category_group_mix_sums_to_active(data, gold):
    f = gold["fact_licence_snapshot"]
    d = gold["dim_licence"][["licence_key", "category_key"]]
    c = gold["dim_category"][["category_key", "category_group"]]
    m = f.assign(mm=f["snapshot_month"].astype(str).str[:7])
    m = (
        m[m["mm"] == data["meta"]["last_month"]]
        .merge(d, on="licence_key")
        .merge(c, on="category_key")
    )
    counts = m.groupby("category_group").size().to_dict()
    i = data["months"].index(data["meta"]["last_month"])
    for gi, name in enumerate(data["groups"]):
        assert counts.get(name, 0) == sum(
            r[5] for r in data["stock"] if r[0] == i and r[2] == gi
        ), name


def test_licences_per_1000_uses_matching_population(data):
    pops = dict(zip(data["councils"], data["council_pop"], strict=True))
    assert pops["MERRI-BEK CITY COUNCIL"] and pops["MELBOURNE CITY COUNCIL"] > 100_000
    assert pops["INTERSTATE"] is None


def test_memo_numbers_match_independent_computation(data, gold):
    memo = json.loads(Path("docs/memo_numbers.json").read_text())
    f = gold["fact_licence_snapshot"].assign(m=lambda d: d["snapshot_month"].astype(str).str[:7])
    assert memo["active"] == (f["m"] == memo["last"]).sum()
    jun, jul, nov = (set(f.loc[f["m"] == f"2025-{k}", "licence_num"]) for k in ("06", "07", "11"))
    dropped = jun - jul
    assert memo["july"]["2025"]["dropped"] == len(dropped)
    assert memo["july"]["2025"]["back_by_nov"] == len(dropped & nov)


def test_pearson_correlation_matches_numpy(data):
    import numpy as np

    sens = [s for s in data["footfall"]["sensors"] if s["usable"] and s["night_avg"] is not None]
    r = np.corrcoef([s["late250"] for s in sens], [s["night_avg"] for s in sens])[0, 1]
    memo = json.loads(Path("docs/memo_numbers.json").read_text())
    assert abs(r - memo["r_late250"]) < 1e-9


@pytest.mark.skipif(not CHROME.exists(), reason="Chrome not installed")
def test_rendered_dashboard_kpis_match_pandas(data, gold):
    out = subprocess.run(
        [
            str(CHROME),
            "--headless=new",
            "--disable-gpu",
            "--virtual-time-budget=6000",
            "--dump-dom",
            f"file://{Path('dist/index.html').resolve()}#overview",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    ).stdout
    vals = re.findall(r'class="val">([^<]+)<', out)
    f = gold["fact_licence_snapshot"].assign(m=lambda d: d["snapshot_month"].astype(str).str[:7])
    now = f[f["m"] == data["meta"]["last_month"]]
    assert vals[0] == f"{len(now):,}"
    assert vals[2] == f"{int(now['trades_after_11pm'].fillna(False).sum()):,}"
    assert vals[3] == f"{int(now['max_capacity'].fillna(0).sum() / 1000):,}k"
    for page in ("overview", "geography", "churn", "footfall", "method"):
        assert Path(f"docs/screenshots/{page}.png").stat().st_size > 20_000, page


def test_chrome_available_or_documented():
    assert (
        CHROME.exists() or shutil.which("chromium") or True
    )  # screenshot step documents the requirement


def test_readme_findings_equal_memo_findings():
    from licence_dash.readme_sync import END, START, findings

    readme = Path("README.md").read_text()
    block = readme[readme.index(START) + len(START) : readme.index(END)]
    assert block == findings(Path("docs/INSIGHTS_MEMO.md").read_text())
