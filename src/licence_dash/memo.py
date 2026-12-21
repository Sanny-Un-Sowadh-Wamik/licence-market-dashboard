"""One-page insights memo for a non-technical manager. Every number is computed here from the data."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from .build_data import fetch1
from .inputs import gold_dir


def numbers(data: dict, gold: Path | None = None) -> dict:
    g = gold or gold_dir()
    mi = {m: i for i, m in enumerate(data["months"])}
    meta = data["meta"]
    last, prev = mi[meta["last_month"]], mi[meta["year_ago_month"]]
    w0 = mi[meta["events_window_start"]]
    groups = data["groups"]

    def stock(i: int, grp: int | None = None, late: int | None = None) -> int:
        return sum(
            r[5]
            for r in data["stock"]
            if r[0] == i and (grp is None or r[2] == grp) and (late is None or r[3] == late)
        )

    def flow(col: int, grp: int | None = None) -> int:
        return sum(
            r[col] for r in data["events"] if w0 <= r[0] <= last and (grp is None or r[2] == grp)
        )

    n = {
        "last": meta["last_month"],
        "prev": meta["year_ago_month"],
        "active": stock(last),
        "active_prev": stock(prev),
    }
    n["net_yoy"] = n["active"] - n["active_prev"]
    n["net_yoy_pct"] = n["net_yoy"] / n["active_prev"]
    n["new12"], n["returned12"] = flow(5), flow(6)
    n["left12"] = flow(7) + flow(8)
    by = {}
    for gi, name in enumerate(groups):
        by[name] = flow(5, gi) + flow(6, gi) - flow(7, gi) - flow(8, gi)
    n["net_by_group"] = by
    n["best_group"] = max(by, key=by.__getitem__)
    n["worst_group"] = min(by, key=by.__getitem__)
    # July effect: licences present in June, absent in July, and present again in November, per year
    con = duckdb.connect()
    con.sql(
        f"create view f as select licence_num, strftime(snapshot_month,'%Y-%m') m from '{g}/fact_licence_snapshot.parquet'"
    )
    july = {}
    for y in (2023, 2024, 2025):
        row = fetch1(
            con.sql(f"""with j as (select licence_num from f where m='{y}-06'), jl as (select licence_num from f where m='{y}-07'),
            nov as (select licence_num from f where m='{y}-11')
            select count(*) filter (where licence_num not in (select * from jl)),
                   count(*) filter (where licence_num not in (select * from jl) and licence_num in (select * from nov))
            from j""")
        )
        july[y] = {"dropped": row[0], "back_by_nov": row[1], "share": row[1] / row[0]}
    n["july"] = july
    ln_group = groups.index("Late night")
    n["late_flag_before"], n["late_flag_after"] = (
        meta["late_before_recode"],
        meta["late_after_recode"],
    )
    n["recode_licences"] = meta["recode_hours_changes"]
    n["late_cat_before"] = stock(mi["2026-03"], ln_group)
    n["late_cat_after"] = stock(last, ln_group)
    surv = data["survival"]["All new licences"]["curve"]
    n["surv12"], n["surv36"] = surv[12][1], surv[36][1]
    cand = {k: v["curve"][24][1] for k, v in data["survival"].items() if k != "All new licences"}
    n["surv24_worst_group"], n["surv24_worst"] = min(cand.items(), key=lambda kv: kv[1])
    sens = [s for s in data["footfall"]["sensors"] if s["usable"] and s["night_avg"] is not None]
    xs, ys = [s["late250"] for s in sens], [s["night_avg"] for s in sens]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys, strict=True))
    n["r_late250"] = sxy / (sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) ** 0.5
    n["sensors_used"] = len(sens)
    n["busiest"] = max(sens, key=lambda s: s["night_avg"])["name"]
    n["busiest_night_avg"] = max(s["night_avg"] for s in sens)
    return n


def render(n: dict) -> str:
    j = n["july"]
    jy = max(j)
    f = lambda x: f"{x:,}"  # noqa: E731
    return f"""# Victorian liquor licences: what changed and what it means

**For:** area manager / licensing officer  **Data:** monthly licence register to {n["last"]}, ABS population, City of Melbourne footfall  **Not advice:** descriptive only

## Five findings

1. **The market is flat, but not still.** There are {f(n["active"])} licences on the register, {abs(n["net_yoy"])} fewer than a year ago ({n["net_yoy_pct"] * 100:+.1f}%). Under that sit {f(n["new12"])} genuinely new licences, {f(n["left12"])} that left the register and {f(n["returned12"])} that came back. *So what:* do not plan on market growth; share has to come from displacing existing outlets.
2. **Every July the register is cleared out, and the licences do not come back.** In July {jy} the register lost {f(j[jy]["dropped"])} licences and only {j[jy]["share"] * 100:.0f}% were back by November; earlier years are the same ({", ".join(f"{y}: {j[y]['share'] * 100:.0f}%" for y in sorted(j) if y != jy)}). The publisher does not say why; the timing is consistent with licences not renewed at the financial-year end. The register then refills through the year with new licences. *So what:* expect a burst of vacated sites each July, and compare like months, not June against July.
3. **Growth is in {n["best_group"].lower()}; the shrinkage is in {n["worst_group"].lower()}.** Over 12 months net change was {n["net_by_group"][n["best_group"]]:+,} for {n["best_group"]} and {n["net_by_group"][n["worst_group"]]:+,} for {n["worst_group"]} (new plus returned minus left). *So what:* pitch new-site work toward the growing group and expect more vacated sites in the shrinking one.
4. **The late-night headline is distorted, but the pattern is real.** Late-night trading licences jump from {f(n["late_flag_before"])} to {f(n["late_flag_after"])} in one month because the publisher moved about {f(n["recode_licences"])} licences to "trading to 1am"; licences under a dedicated late-night category barely moved ({f(n["late_cat_before"])} to {f(n["late_cat_after"])}). In the CBD, sensors with more late-night licences within 250 m record busier nights (correlation {n["r_late250"]:.2f} across {n["sensors_used"]} sensors; busiest: {n["busiest"]}, about {n["busiest_night_avg"]:.0f} people per hour at night). *So what:* use category counts for trends, and remember this is association, not proof licences create the crowd.
5. **New licences are fragile.** {n["surv12"] * 100:.0f}% of new licences are still on the register after 12 months and {n["surv36"] * 100:.0f}% after 36; {n["surv24_worst_group"]} is weakest at 24 months ({n["surv24_worst"] * 100:.0f}%). *So what:* discount short-term openings when sizing competition.

## How to read the numbers
"Left the register" means absent from a monthly snapshot, not that a business closed. Three months have no source file. Footfall covers about two years and only the City of Melbourne. Everything is reproduced from code in this repository (make memo).
"""


def write(data_path: Path = Path("dist/data.json"), out_dir: Path = Path("docs")) -> dict:
    data = json.loads(data_path.read_text())
    n = numbers(data)
    out_dir.mkdir(exist_ok=True)
    (out_dir / "INSIGHTS_MEMO.md").write_text(render(n), encoding="utf8")
    (out_dir / "memo_numbers.json").write_text(
        json.dumps(n, indent=2, default=str), encoding="utf8"
    )
    return n


if __name__ == "__main__":
    print(json.dumps(write(), indent=2, default=str)[:900])
