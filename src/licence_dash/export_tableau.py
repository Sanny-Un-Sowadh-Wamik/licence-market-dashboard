"""Export flat, labelled CSVs for Tableau Public from the dashboard's own data file.

The web dashboard reads ``dist/data.json`` (compact integer-coded cubes). Tableau wants one flat,
human-labelled table per sheet, so this module decodes that same file. Every figure therefore comes
from the identical source as the dashboard, and ``tests/test_export_tableau.py`` checks the totals
tie out against the gold Parquet.

Run:  python -m licence_dash.export_tableau   (writes dist/tableau/*.csv)
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

DEFAULT_IN = Path("dist/data.json")
DEFAULT_OUT = Path("dist/tableau")


def _write(path: Path, header: list[str], rows: list[list]) -> int:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def decode(d: dict) -> dict[str, tuple[list[str], list[list]]]:
    """Return {table name: (header, rows)} decoded from the dashboard data."""
    months, groups, councils, metros = d["months"], d["groups"], d["councils"], d["metro"]
    out: dict[str, tuple[list[str], list[list]]] = {}

    out["councils"] = (
        ["council", "metro_regional", "population_erp"],
        [
            [c, m, p if p is not None else ""]
            for c, m, p in zip(councils, d["council_metro"], d["council_pop"], strict=True)
        ],
    )

    out["licence_stock_monthly"] = (
        [
            "month",
            "council",
            "category_group",
            "late_night_after_11pm",
            "metro_regional",
            "active_licences",
            "capacity_sum",
            "licences_with_capacity",
        ],
        [
            [
                months[mi] + "-01",
                councils[ci],
                groups[gi],
                "Yes" if late else "No",
                metros[me],
                n,
                cap,
                capn,
            ]
            for mi, ci, gi, late, me, n, cap, capn in d["stock"]
        ],
    )

    out["licence_events_monthly"] = (
        [
            "month",
            "council",
            "category_group",
            "late_night_after_11pm",
            "metro_regional",
            "opened_new",
            "reopened",
            "closed_and_returned",
            "closed_not_returned",
            "licensee_changes",
        ],
        [
            [
                months[mi] + "-01",
                councils[ci],
                groups[gi],
                "Yes" if late else "No",
                metros[me],
                *rest,
            ]
            for mi, ci, gi, late, me, *rest in d["events"]
        ],
    )

    sub = d["suburbs"]
    out["suburb_summary"] = (
        [
            "suburb",
            "postcode",
            "council",
            "category_group",
            "late_night_after_11pm",
            "metro_regional",
            "active_now",
            "active_year_ago",
            "opened_last_12m",
            "closed_last_12m",
        ],
        [
            [
                sub[str(k)][0],
                sub[str(k)][1] or "",
                councils[sub[str(k)][2]],
                groups[gi],
                "Yes" if late else "No",
                metros[me],
                now,
                prev,
                o,
                cl,
            ]
            for k, gi, late, me, now, prev, o, cl in d["suburb_rows"]
            if str(k) in sub
        ],
    )

    gaming = {0: "No", 1: "Yes", 2: "Unknown"}
    out["licence_points"] = (
        ["latitude", "longitude", "category_group", "late_night_after_11pm", "council", "gaming"],
        [
            [lat, lon, groups[gi], "Yes" if late else "No", councils[ci], gaming[gm]]
            for lat, lon, gi, late, ci, gm in d["points"]
        ],
    )

    out["survival_curves"] = (
        [
            "category_group",
            "months_since_opening",
            "survival_probability",
            "licences_at_risk",
            "licences_n",
            "closed_n",
        ],
        [
            [g, t, s, risk, v["n"], v["closed"]]
            for g, v in d["survival"].items()
            for t, s, risk in v["curve"]
        ],
    )

    ff = d["footfall"]
    out["footfall_sensors"] = (
        [
            "sensor_id",
            "sensor_name",
            "latitude",
            "longitude",
            "hour_coverage",
            "night_avg_per_hour",
            "day_avg_per_hour",
            "licences_within_250m",
            "late_night_within_250m",
            "licences_within_500m",
            "late_night_within_500m",
            "new_licences_within_500m",
            "usable",
        ],
        [
            [
                s["id"],
                s["name"],
                s["lat"],
                s["lon"],
                s["coverage"],
                "" if s["night_avg"] is None else s["night_avg"],
                "" if s["day_avg"] is None else s["day_avg"],
                s["lic250"],
                s["late250"],
                s["lic500"],
                s["late500"],
                s["opened500_window"],
                "Yes" if s["usable"] else "No",
            ]
            for s in ff["sensors"]
        ],
    )
    out["footfall_monthly"] = (
        ["month", "night_avg_per_hour", "day_avg_per_hour", "sensors"],
        [[r["m"] + "-01", r["night"], r["day"], r["sensors"]] for r in ff["monthly"]],
    )
    return out


def export(src: Path = DEFAULT_IN, out: Path = DEFAULT_OUT) -> dict[str, int]:
    d = json.loads(src.read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, (header, rows) in decode(d).items():
        counts[name] = _write(out / f"{name}.csv", header, rows)
    return counts


if __name__ == "__main__":
    for name, n in export().items():
        print(f"{name}.csv  {n:,} rows")
