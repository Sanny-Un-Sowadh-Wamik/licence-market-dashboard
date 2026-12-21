from pathlib import Path

import pytest

DATA_JSON = Path("dist/data.json")
EXPORT = Path("data/export")


def have_gold() -> bool:
    try:
        from licence_dash.inputs import gold_dir

        gold_dir()
        return True
    except FileNotFoundError:
        return False


needs_gold = pytest.mark.skipif(not have_gold(), reason="P01 gold Parquet not available")
needs_build = pytest.mark.skipif(not DATA_JSON.exists(), reason="run `make data` first")
needs_export = pytest.mark.skipif(
    not (EXPORT / "dim_date.parquet").exists(), reason="run `make export`"
)
