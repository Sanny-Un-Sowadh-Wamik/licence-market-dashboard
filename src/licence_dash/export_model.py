"""Export the star schema (Parquet) that the Power BI model and the TMDL definition point at."""

from __future__ import annotations

import re
from pathlib import Path

import duckdb

from .build_data import fetch1
from .inputs import DATA, gold_dir
from .population import council_population, load_erp


def licensee_type(name: str | None) -> str:
    n = (name or "").upper()
    if re.search(r"\b(PTY|LTD|LIMITED|P/L|CORP|HOLDINGS|GROUP|TRUST)\b", n):
        return "Company"
    if re.search(
        r"\b(CLUB|INC|INCORPORATED|ASSOCIATION|SOCIETY|LEAGUE|RSL|COUNCIL|COMMITTEE|CO-?OP)\b", n
    ):
        return "Club / association"
    return "Individual / other"


def export(out: Path) -> dict[str, int]:
    g = gold_dir()
    out.mkdir(parents=True, exist_ok=True)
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
    erp = load_erp(DATA / "erp_lga.csv")
    councils = [
        r[0]
        for r in con.sql(
            "select distinct coalesce(council,'NOT APPLICABLE') from dim_licence order by 1"
        ).fetchall()
    ]
    rows = []
    for i, c in enumerate(councils, start=1):
        rows.append((i, c, *[council_population(c, erp, y) for y in (2022, 2023, 2024, 2025)]))
    con.sql(
        "create table dim_council (council_key int, council varchar, erp_2022 bigint, erp_2023 bigint, "
        "erp_2024 bigint, erp_2025 bigint)"
    )
    con.executemany("insert into dim_council values (?,?,?,?,?,?)", rows)
    con.sql("""create or replace table dim_council as select c.*, coalesce(m.metro_regional,'Unknown') metro_regional,
        coalesce(m.region,'Unknown') region from dim_council c left join (
        select coalesce(council,'NOT APPLICABLE') council, mode(metro_regional) metro_regional, mode(region) region
        from dim_licence group by 1) m using (council)""")
    names = [
        r[0]
        for r in con.sql(
            "select distinct licensee from dim_licence where licensee is not null"
        ).fetchall()
    ]
    con.sql(
        "create table dim_licensee (licensee_key int, licensee_type varchar, licensee_name varchar)"
    )
    con.executemany(
        "insert into dim_licensee values (?,?,?)",
        [(i, licensee_type(n), n) for i, n in enumerate(sorted(names), start=1)],
    )
    con.sql("""create table lic_keys as select d.licence_key, d.licence_num, d.suburb_key, d.category_key,
        cc.council_key, ll.licensee_key, d.valid_from from dim_licence d
        left join dim_council cc on cc.council = coalesce(d.council,'NOT APPLICABLE')
        left join dim_licensee ll on ll.licensee_name = d.licensee""")
    con.sql("""create table m_fact_licence_snapshot as select f.licence_num, f.snapshot_month, f.licence_key,
        k.suburb_key, k.category_key, k.council_key, k.licensee_key, f.trades_after_11pm, f.max_capacity, f.gaming
        from fact_licence_snapshot f join lic_keys k using (licence_key)""")
    con.sql("""create table m_fact_licence_event as select e.event_key, e.licence_num, e.event_type, e.event_month,
        e.is_reopen, e.left_censored, e.is_reissue_wave, e.in_event_wave, e.is_transient, e.month_uncertain,
        k.suburb_key, k.category_key, k.council_key, k.licensee_key
        from fact_licence_event e asof join lic_keys k on e.licence_num = k.licence_num and e.event_month >= k.valid_from""")
    con.sql("""create table m_dim_suburb as select s.suburb_key, coalesce(s.suburb,'(no suburb)') suburb, s.postcode,
        coalesce(s.suburb,'(no suburb)') || coalesce(' ' || s.postcode,'') as suburb_label, s.council, s.region,
        s.metro_regional from dim_suburb s""")
    tables = {
        "fact_licence_snapshot": "m_fact_licence_snapshot",
        "fact_licence_event": "m_fact_licence_event",
        "dim_date": "dim_date",
        "dim_suburb": "m_dim_suburb",
        "dim_council": "dim_council",
        "dim_category": "dim_category",
    }
    counts = {}
    for name, src in tables.items():
        con.sql(f"copy {src} to '{out}/{name}.parquet' (format parquet)")
        counts[name] = fetch1(con.sql(f"select count(*) from {src}"))[0]
    # licensee dimension without names: type only (names are personal data for sole traders)
    con.sql(
        f"copy (select licensee_key, licensee_type from dim_licensee) to '{out}/dim_licensee.parquet' (format parquet)"
    )
    counts["dim_licensee"] = len(names)
    return counts


if __name__ == "__main__":
    print(export(DATA / "export"))
