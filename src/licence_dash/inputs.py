"""Locations of inputs. The P01 gold Parquet is the data contract (see P01 docs/SCHEMA.md)."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_GOLD = Path.home() / "dev/portfolio/p01-liquor-lakehouse/data/gold"
DATA = Path("data")


def gold_dir() -> Path:
    p = Path(os.environ.get("P01_GOLD_DIR", DEFAULT_GOLD))
    if not (p / "dim_licence.parquet").exists():
        raise FileNotFoundError(
            f"P01 gold Parquet not found in {p}. "
            "Set P01_GOLD_DIR, or unzip the P01 release bundle there."
        )
    return p
