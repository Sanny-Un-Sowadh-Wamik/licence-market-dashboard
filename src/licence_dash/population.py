"""Council (licence register) -> ABS LGA mapping and population lookup.

The register names councils like 'MERRI-BEK CITY COUNCIL'; ABS uses 'Merri-bek'.
Matching is by a normalised key with explicit overrides, and tested for coverage.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

SUFFIXES = (
    " rural city council",
    " city council",
    " shire council",
    " borough council",
    " council",
    " rural city",
    " city",
    " shire",
    " borough",
)
# Register spellings that differ from the ABS LGA name after suffix stripping.
OVERRIDES: dict[str, str] = {
    "colac-otway": "colac otway",
    "queenscliffe": "queenscliffe",
    "borough of queenscliffe": "queenscliffe",
    "mornington peninsula": "mornington peninsula",
    "greater geelong": "greater geelong",
}
# Entries that are not a Victorian council area.
NOT_AN_LGA = {"interstate"}


def key(name: str) -> str:
    k = name.casefold().strip()
    k = re.sub(r"\(.*?\)", "", k)
    k = k.replace("-", " ")
    for s in SUFFIXES:
        if k.endswith(s):
            k = k[: -len(s)]
            break
    return re.sub(r"\s+", " ", k).strip()


def load_erp(path: Path) -> dict[str, dict[int, int]]:
    """lga key -> {year: erp}"""
    out: dict[str, dict[int, int]] = {}
    with path.open(encoding="utf8") as f:
        for r in csv.DictReader(f):
            out.setdefault(key(r["lga_name"]), {})[int(r["year"])] = int(float(r["erp"]))
    return out


def council_population(council: str, erp: dict[str, dict[int, int]], year: int) -> int | None:
    k = key(council)
    if k in NOT_AN_LGA:
        return None
    k = OVERRIDES.get(k, k)
    k = OVERRIDES.get(k.replace(" ", "-"), k)
    return erp.get(k, {}).get(year)
