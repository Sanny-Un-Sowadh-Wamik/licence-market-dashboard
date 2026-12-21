"""Build the dashboard dataset (dist/data.json) from P01 gold + ABS population + Melbourne footfall.

All aggregation is DuckDB SQL over the gold Parquet. tests/ recompute every headline number independently
in pandas and compare with this file.
"""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from .inputs import DATA, gold_dir
from .population import council_population, load_erp

NIGHT = (22, 23, 0, 1, 2, 3)  # 22:00-03:59 (hours 22..3), the late-night window
OPEN_STATES = (
    "event_type = 'opened' and not left_censored and not is_reopen and not is_reissue_wave"
)
RECODE_MONTH = "2026-04"


def km(durations: list[int], observed: list[bool], horizon: int = 48) -> list[list[float]]:
    """Kaplan-Meier survival: [[t, S(t), at_risk]] for t = 0..horizon (months since first seen)."""
    out = []
    s = 1.0
    for t in range(horizon + 1):
        at_risk = sum(1 for d in durations if d >= t)
        deaths = sum(1 for d, o in zip(durations, observed, strict=True) if d == t and o)
        if at_risk and t > 0:
            s *= 1 - deaths / at_risk
        out.append([t, round(s, 4), at_risk])
    return out


def build(gold: Path | None = None) -> dict:
    g = gold or gold_dir()
    con = duckdb.connect()
    for t in (
        "dim_licence",
        "dim_suburb",
        "dim_category",
        "dim_date",
        "fact_licence_snapshot",
        "fact_licence_event",
    ):
        con.sql(f"create view {t} as select * from '{g}/{t}.parquet'")

    dim_date = con.sql(
        "select strftime(snapshot_month,'%Y-%m') m, is_snapshot_available a "
        "from dim_date order by 1"
    ).fetchall()
    months_all = [m for m, _ in dim_date]
    observed = [m for m, a in dim_date if a]
    gaps = [m for m, a in dim_date if not a]
    idx = {m: i for i, m in enumerate(months_all)}
    last = observed[-1]
    last_year = months_all[months_all.index(last) - 12]  # same month a year earlier (calendar)

    groups = [
        r[0]
        for r in con.sql("select distinct category_group from dim_category order by 1").fetchall()
    ]
    gidx = {x: i for i, x in enumerate(groups)}
    cats = con.sql(
        "select category, category_group, is_late_night_licence from dim_category order by 1"
    ).fetchall()

    # ---- licence version enriched with group, late flag, metro, council ----------------------
    con.sql("""create table v as select d.licence_key, d.licence_num, d.suburb_key, d.council,
        coalesce(d.metro_regional,'Unknown') as metro, c.category_group as grp,
        coalesce(d.trades_after_11pm,false) as late, d.gaming, d.latitude, d.longitude
        from dim_licence d join dim_category c using (category_key)""")
    councils = [
        r[0]
        for r in con.sql(
            "select distinct coalesce(council,'NOT APPLICABLE') from v order by 1"
        ).fetchall()
    ]
    cidx = {c: i for i, c in enumerate(councils)}
    metro_of = dict(
        con.sql(
            "select coalesce(council,'NOT APPLICABLE'), mode(metro) from v group by 1"
        ).fetchall()
    )

    erp = load_erp(DATA / "erp_lga.csv")
    erp_year = 2025
    pop = {c: council_population(c, erp, erp_year) for c in councils}

    # ---- stock cube: month x council x group x late x metro -------------------------------------
    stock = con.sql("""select strftime(f.snapshot_month,'%Y-%m') m, coalesce(v.council,'NOT APPLICABLE') c,
        v.grp, v.late, v.metro, count(*) n, coalesce(sum(f.max_capacity),0) cap, count(f.max_capacity) capn
        from fact_licence_snapshot f join v using (licence_key) group by all order by 1,2,3,4,5""").fetchall()
    metros = ["Metro", "Regional", "Unknown"]
    stock_rows = [
        [idx[m], cidx[c], gidx[gp], int(late), metros.index(me), n, int(cap), capn]
        for m, c, gp, late, me, n, cap, capn in stock
    ]

    # ---- event cube (opened_new / reopened / closed split by whether the licence returned) -----------
    con.sql(
        "create table ev as select e.*, strftime(e.event_month,'%Y-%m') m from fact_licence_event e"
    )
    con.sql("""create table evv as select e.event_key, e.m, e.event_type, e.left_censored, e.is_reopen,
        e.is_reissue_wave, e.in_event_wave, e.is_transient, e.licence_num, d.suburb_key, d.council,
        d.licence_key, coalesce(d.metro_regional,'Unknown') metro, c.category_group grp,
        coalesce(d.trades_after_11pm,false) late
        from ev e
        asof join dim_licence d on e.licence_num = d.licence_num and e.event_month >= d.valid_from
        join dim_category c on c.category_key = d.category_key""")
    con.sql("""create table returned as select distinct c.event_key from fact_licence_event c
        join fact_licence_event o on o.licence_num = c.licence_num and o.is_reopen
          and o.event_type = 'opened' and o.event_month > c.event_month
        where c.event_type = 'closed'""")
    ev_rows_sql = """select m, coalesce(council,'NOT APPLICABLE') c, grp, late, metro,
        count(*) filter (where event_type='opened' and not left_censored and not is_reopen and not is_reissue_wave) opened_new,
        count(*) filter (where event_type='opened' and is_reopen) reopened,
        count(*) filter (where event_type='closed' and not is_reissue_wave and event_key in (select event_key from returned)) closed_returned,
        count(*) filter (where event_type='closed' and not is_reissue_wave and event_key not in (select event_key from returned)) closed_gone,
        count(*) filter (where event_type='changed_licensee' and not is_transient and not in_event_wave) licensee_changes
        from evv group by all order by 1,2,3,4,5"""
    event_rows = [
        [idx[m], cidx[c], gidx[gp], int(late), metros.index(me), a, b, c2, d2, e2]
        for m, c, gp, late, me, a, b, c2, d2, e2 in con.sql(ev_rows_sql).fetchall()
        if a or b or c2 or d2 or e2
    ]

    # ---- suburb table with two stock snapshots and 12-month events ----------------------------------
    first12 = months_all[months_all.index(last) - 11]
    sub = con.sql(f"""select s.suburb_key, coalesce(s.suburb,'(no suburb)') suburb, s.postcode,
        coalesce(any_value(v.council),'NOT APPLICABLE') council, v.grp, v.late, v.metro,
        count(*) filter (where strftime(f.snapshot_month,'%Y-%m') = '{last}') now,
        count(*) filter (where strftime(f.snapshot_month,'%Y-%m') = '{last_year}') prev
        from fact_licence_snapshot f join v using (licence_key) join dim_suburb s using (suburb_key)
        where strftime(f.snapshot_month,'%Y-%m') in ('{last}','{last_year}') group by all""").fetchall()
    sub_ev = {
        (k, gp, int(lt), me): (o, cl)
        for k, gp, lt, me, o, cl in con.sql(f"""
        select suburb_key, grp, late, metro,
          count(*) filter (where event_type='opened' and not left_censored and not is_reopen and not is_reissue_wave),
          count(*) filter (where event_type='closed' and not is_reissue_wave)
        from evv where m >= '{first12}' and m <= '{last}' group by all""").fetchall()
    }
    suburbs: dict[int, list] = {}
    sub_rows = []
    for k, name, pc, council, gp, late, me, now, prev in sub:
        if k not in suburbs:
            suburbs[k] = [name, pc, cidx[council]]
        o, cl = sub_ev.get((k, gp, int(late), me), (0, 0))
        sub_rows.append([k, gidx[gp], int(late), metros.index(me), now, prev, o, cl])
    for (k, gp, late, me), (
        o,
        cl,
    ) in sub_ev.items():  # events in suburbs absent from both snapshots
        if not any(
            r[0] == k and r[1] == gidx[gp] and r[2] == late and r[3] == metros.index(me)
            for r in sub_rows
            if r[0] == k
        ):
            if k in suburbs:
                sub_rows.append([k, gidx[gp], late, metros.index(me), 0, 0, o, cl])

    # ---- map points (current licences) ---------------------------------------------------------------
    pts = con.sql("""select round(v.latitude,3), round(v.longitude,3), v.grp, v.late,
        coalesce(v.council,'NOT APPLICABLE'),
        case when v.gaming is null then 2 when v.gaming then 1 else 0 end gm
        from v join dim_licence d on d.licence_key = v.licence_key
        where d.is_current and v.latitude is not null""").fetchall()
    points = [[lat, lon, gidx[gp], int(late), cidx[c], gm] for lat, lon, gp, late, c, gm in pts]

    # ---- survival (new licences only) ----------------------------------------------------------------------
    life = con.sql(f"""with first_open as (select licence_num, event_month fo from fact_licence_event
          where {OPEN_STATES} and not is_reissue_wave),
        first_close as (select licence_num, min(event_month) fc from fact_licence_event
          where event_type='closed' and not is_reissue_wave group by 1),
        cat as (select d.licence_num, c.category_group grp from dim_licence d join dim_category c using (category_key)
          where d.version_no = 1)
        select cat.grp, date_diff('month', fo, coalesce(fc, date '{last}-01')) dur, fc is not null died
        from first_open join cat using (licence_num) left join first_close using (licence_num)
        where fc is null or fc > fo""").fetchall()
    surv: dict[str, dict] = {}
    for gp in groups:
        d = [r[1] for r in life if r[0] == gp]
        o = [bool(r[2]) for r in life if r[0] == gp]
        if len(d) >= 30:
            surv[gp] = {"n": len(d), "closed": sum(o), "curve": km(d, o)}
    d_all = [r[1] for r in life]
    o_all = [bool(r[2]) for r in life]
    surv["All new licences"] = {"n": len(d_all), "closed": sum(o_all), "curve": km(d_all, o_all)}

    # ---- footfall near licences (page 4) ---------------------------------------------------------------------
    foot = footfall(con, last)

    # ---- annotations ---------------------------------------------------------------------------------------------
    waves = con.sql("""select strftime(event_month,'%Y-%m') m, event_type, count(*) n from fact_licence_event
        where in_event_wave and not left_censored group by 1,2 order by 1,2""").fetchall()
    late_by_m = dict(
        con.sql("""select strftime(snapshot_month,'%Y-%m'), count(*) filter (where trades_after_11pm)
        from fact_licence_snapshot group by 1""").fetchall()
    )
    hours_wave = next((n for m, t, n in waves if m == RECODE_MONTH and t == "changed_hours"), 0)
    july = {}
    for y in (2023, 2024, 2025, 2026):
        row = fetch1(
            con.sql(f"""with f as (select licence_num, strftime(snapshot_month,'%Y-%m') m from fact_licence_snapshot),
            j as (select licence_num from f where m='{y}-06'), jl as (select licence_num from f where m='{y}-07'),
            back as (select licence_num from f where m>'{y}-07')
            select count(*) filter (where licence_num not in (select * from jl)),
                   count(*) filter (where licence_num not in (select * from jl) and licence_num in (select * from back))
            from j""")
        )
        july[str(y)] = {"dropped": row[0], "back_later": row[1]}
    overall = fetch1(
        con.sql("""select count(*) filter (where event_key in (select event_key from returned)), count(*)
        from evv where event_type='closed' and not is_reissue_wave""")
    )
    dq = (
        json.loads(Path(gold_dir().parent.parent / "docs/results.json").read_text())
        if (gold_dir().parent.parent / "docs/results.json").exists()
        else {}
    )

    return {
        "meta": {
            "generated": datetime.now(UTC).isoformat(timespec="seconds"),
            "last_month": last,
            "year_ago_month": last_year,
            "events_window_start": first12,
            "gaps": gaps,
            "erp_year": erp_year,
            "first_month": observed[0],
            "observed_months": len(observed),
            "licences_total": fetch1(
                con.sql("select count(distinct licence_num) from dim_licence")
            )[0],
            "recode_month": RECODE_MONTH,
            "recode_hours_changes": hours_wave,
            "late_before_recode": late_by_m.get("2026-03"),
            "late_after_recode": late_by_m.get("2026-04"),
            "waves": [{"month": m, "type": t, "n": n} for m, t, n in waves],
            "dq": dq,
            "july": july,
            "closed_total": overall[1],
            "closed_returned": overall[0],
        },
        "months": months_all,
        "observed": observed,
        "groups": groups,
        "councils": councils,
        "metro": metros,
        "council_pop": [pop[c] for c in councils],
        "council_metro": [metro_of[c] for c in councils],
        "categories": [[c, gp, bool(late)] for c, gp, late in cats],
        "stock": stock_rows,
        "events": event_rows,
        "suburbs": {str(k): v for k, v in suburbs.items()},
        "suburb_rows": sub_rows,
        "points": points,
        "survival": surv,
        "footfall": foot,
    }


def fetch1(rel: duckdb.DuckDBPyRelation) -> tuple:
    """First row of a query that must return one (typed replacement for fetchone())."""
    row = rel.fetchone()
    if row is None:
        raise RuntimeError("query returned no rows")
    return row


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def footfall(con: duckdb.DuckDBPyConnection, last_month: str) -> dict:
    """Per-sensor night-time footfall (22:00-04:00) vs licences within 250 m / 500 m.

    Coverage: only sensors with >= 80% of expected hours in the window count; the portal keeps a rolling
    window so the window is the last 12 full calendar months available.
    """
    sensors = con.sql(f"""select location_id, sensor_description, latitude, longitude
        from read_csv('{DATA}/sensors.csv', header=true, auto_detect=true) where status = 'A'""").fetchall()
    con.sql(f"""create or replace table ped as select cast(location_id as int) location_id,
        cast(sensing_date as date) d, cast(hourday as int) h, cast(pedestriancount as int) n
        from read_csv('{DATA}/ped_hourly.csv', header=true, delim=';', auto_detect=true)""")
    window = fetch1(con.sql("select max(d) from ped"))[0]
    end_month = window.replace(day=1)
    # last 12 *complete* months: exclude the (partial) final month
    con.sql(
        f"create or replace table pw as select * from ped where d < date '{end_month}' "
        f"and d >= date '{end_month}' - interval 12 month"
    )
    start = fetch1(con.sql("select min(d), max(d), count(distinct d) from pw"))
    days = start[2]
    per = con.sql(f"""select location_id, count(*) hrs,
        avg(n) filter (where h in {NIGHT}) night_avg, avg(n) filter (where h not in {NIGHT}) day_avg,
        count(*) filter (where h in {NIGHT}) night_hrs
        from pw group by 1""").fetchall()
    stats = {r[0]: r for r in per}
    expected = days * 24
    cur = con.sql(
        "select v.latitude, v.longitude, v.grp, v.late, v.council from v "
        "join dim_licence d on d.licence_key = v.licence_key "
        "where d.is_current and v.latitude is not null"
    ).fetchall()
    new_open = con.sql("""select d.latitude, d.longitude, e.m from evv e
        join dim_licence d on d.licence_key = e.licence_key
        where e.event_type='opened' and not e.left_censored and not e.is_reopen and not e.is_reissue_wave
        and e.m >= '2024-12' and d.latitude is not null""").fetchall()
    rows = []
    for lid, name, lat, lon in sensors:
        s = stats.get(lid)
        cov = (s[1] / expected) if s else 0.0
        near250 = [c for c in cur if haversine_m(lat, lon, c[0], c[1]) <= 250]
        near500 = [c for c in cur if haversine_m(lat, lon, c[0], c[1]) <= 500]
        n500 = sum(1 for o in new_open if haversine_m(lat, lon, o[0], o[1]) <= 500)
        rows.append(
            {
                "id": int(lid),
                "name": name,
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "coverage": round(cov, 3),
                "night_avg": round(s[2], 1) if s and s[2] is not None else None,
                "day_avg": round(s[3], 1) if s and s[3] is not None else None,
                "lic250": len(near250),
                "late250": sum(1 for c in near250 if c[3]),
                "lic500": len(near500),
                "late500": sum(1 for c in near500 if c[3]),
                "opened500_window": n500,
                "usable": bool(s and cov >= 0.8),
            }
        )
    monthly = con.sql(f"""select strftime(d,'%Y-%m') m, avg(n) filter (where h in {NIGHT}) night, avg(n) filter (where h not in {NIGHT}) daytime,
        count(distinct location_id) sensors from ped where d < date '{end_month}' group by 1 order by 1""").fetchall()
    return {
        "window": {"start": str(start[0]), "end": str(start[1]), "days": days},
        "portal_range": [str(r) for r in fetch1(con.sql("select min(d), max(d) from ped"))],
        "sensors": rows,
        "monthly": [
            {"m": m, "night": round(n, 1), "day": round(dd, 1), "sensors": s}
            for m, n, dd, s in monthly
        ],
    }


def write(out: Path) -> dict:
    data = build()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf8")
    return data


if __name__ == "__main__":
    d = write(Path("dist/data.json"))
    print({k: (len(v) if hasattr(v, "__len__") else v) for k, v in d.items() if k != "meta"})
    print(d["meta"]["last_month"], d["footfall"]["window"], len(d["footfall"]["sensors"]))
