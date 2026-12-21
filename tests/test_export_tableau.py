"""The Tableau CSVs must tie out to the gold Parquet (independent pandas recomputation), not just to data.json."""

import csv
import json
from pathlib import Path

import pandas as pd
import pytest

from licence_dash.export_tableau import decode, export
from licence_dash.inputs import gold_dir
from tests.conftest import DATA_JSON, needs_build, needs_gold

pytestmark = [needs_gold, needs_build]


@pytest.fixture(scope="module")
def out(tmp_path_factory) -> Path:
    p = tmp_path_factory.mktemp("tableau")
    export(DATA_JSON, p)
    return p


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_all_tables_written_and_nonempty(out):
    d = json.loads(DATA_JSON.read_text())
    for name in decode(d):
        assert rows(out / f"{name}.csv"), name


def test_active_licences_match_gold_for_every_month(out):
    snap = pd.read_parquet(gold_dir() / "fact_licence_snapshot.parquet")
    gold = snap.groupby(snap["snapshot_month"].astype(str).str[:7]).size()
    got: dict[str, int] = {}
    for r in rows(out / "licence_stock_monthly.csv"):
        got[r["month"][:7]] = got.get(r["month"][:7], 0) + int(r["active_licences"])
    assert got == {m: int(n) for m, n in gold.items()}


def test_late_night_licences_match_gold(out):
    snap = pd.read_parquet(gold_dir() / "fact_licence_snapshot.parquet")
    last = snap["snapshot_month"].astype(str).str[:7].max()
    late = int(
        snap[snap["snapshot_month"].astype(str).str[:7] == last]["trades_after_11pm"]
        .fillna(False)
        .sum()
    )
    got = sum(
        int(r["active_licences"])
        for r in rows(out / "licence_stock_monthly.csv")
        if r["month"][:7] == last and r["late_night_after_11pm"] == "Yes"
    )
    assert got == late


def test_new_licences_last_12_months_match_gold(out):
    ev = pd.read_parquet(gold_dir() / "fact_licence_event.parquet")
    d = json.loads(DATA_JSON.read_text())
    start, last = d["meta"]["events_window_start"], d["meta"]["last_month"]
    m = ev["event_month"].astype(str).str[:7]
    gold = int(
        (
            (ev["event_type"] == "opened")
            & ~ev["left_censored"]
            & ~ev["is_reopen"]
            & ~ev["is_reissue_wave"]
            & (m >= start)
            & (m <= last)
        ).sum()
    )
    got = sum(
        int(r["opened_new"])
        for r in rows(out / "licence_events_monthly.csv")
        if start <= r["month"][:7] <= last
    )
    assert got == gold


def test_csvs_are_flat_and_labelled(out):
    for r in rows(out / "licence_stock_monthly.csv")[:50]:
        assert (
            r["category_group"]
            and r["council"]
            and r["metro_regional"] in {"Metro", "Regional", "Unknown"}
        )
        assert r["month"].endswith("-01")
    assert {r["gaming"] for r in rows(out / "licence_points.csv")} <= {"Yes", "No", "Unknown"}
