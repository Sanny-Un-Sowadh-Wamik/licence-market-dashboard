"""Download the two external context datasets (public, CC BY): ABS population and Melbourne footfall.

Politeness: identifiable User-Agent, 2 s between requests, each file fetched once (skipped when present).
robots.txt checked 2026-12-22: data.melbourne.vic.gov.au allows /api/ (it disallows /explore/download);
data.api.abs.gov.au publishes no robots.txt and is an open SDMX API.
"""

from __future__ import annotations

import csv
import io
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "portfolio-licence-dashboard/0.1 (open-data portfolio project)"
MEL = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets"
ABS_ERP = (
    "https://data.api.abs.gov.au/rest/data/ABS,ABS_ANNUAL_ERP_LGA2025/"
    "ERP.3.TOT..LGA2025.A?startPeriod=2022&endPeriod=2025&format=csvfilewithlabels"
)


def _get(url: str, timeout: int = 300) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_erp(out: Path) -> int:
    """Estimated resident population by LGA, persons, total age, 2022-2025. Victorian LGA codes start with 2."""
    if out.exists():
        return sum(1 for _ in out.open()) - 1
    raw = _get(ABS_ERP).decode("utf8")
    rows = [r for r in csv.DictReader(io.StringIO(raw)) if r["LGA_2025"].startswith("2")]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["lga_code", "lga_name", "year", "erp"])
        for r in rows:
            w.writerow([r["LGA_2025"], r["Region"], r["TIME_PERIOD"], r["OBS_VALUE"]])
    return len(rows)


def fetch_sensors(out: Path) -> int:
    if out.exists():
        return sum(1 for _ in out.open()) - 1
    url = (
        f"{MEL}/pedestrian-counting-system-sensor-locations/exports/csv?"
        + urllib.parse.urlencode(
            {
                "select": "location_id,sensor_description,sensor_name,installation_date,status,latitude,longitude"
            }
        )
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_get(url))
    time.sleep(2)
    return sum(1 for _ in out.open()) - 1


def fetch_hourly(out: Path) -> int:
    """One bulk export of the hourly counts (the portal keeps a rolling window of about two years)."""
    if out.exists():
        return sum(1 for _ in out.open()) - 1
    url = (
        f"{MEL}/pedestrian-counting-system-monthly-counts-per-hour/exports/csv?"
        + urllib.parse.urlencode({"select": "location_id,sensing_date,hourday,pedestriancount"})
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_get(url, timeout=900))
    return sum(1 for _ in out.open()) - 1


if __name__ == "__main__":
    d = Path("data")
    print("erp rows", fetch_erp(d / "erp_lga.csv"))
    time.sleep(2)
    print("sensors", fetch_sensors(d / "sensors.csv"))
    print("hourly rows", fetch_hourly(d / "ped_hourly.csv"))
