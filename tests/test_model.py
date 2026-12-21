"""Structural tests for the generated Power BI artefacts (the TMDL is not opened in Power BI Desktop here)."""

import re
from pathlib import Path

import duckdb

from licence_dash import measures, tmdl
from tests.conftest import needs_export

MD = Path("docs/measures.md")
ROOT = Path("powerbi/licence_market.SemanticModel/definition")


def test_measures_md_lists_every_registry_measure_once():
    text = measures.markdown()
    assert len(measures.MEASURES) >= 20
    names = [m.name for m in measures.MEASURES]
    assert len(set(names)) == len(names)
    for n in names:
        assert text.count(f"### {n}\n") == 1
    assert MD.read_text() == text, "docs/measures.md is stale: run make measures"


def test_dax_is_balanced_and_references_only_known_tables():
    known = {
        measures.S,
        measures.E,
        "dim_date",
        "dim_suburb",
        "dim_council",
        "dim_category",
        "dim_licensee",
    }
    for m in measures.MEASURES:
        assert m.dax.count("(") == m.dax.count(")"), m.name
        assert m.dax.count("[") == m.dax.count("]"), m.name
        for t in re.findall(r"\b(dim_\w+|fact_\w+)\[", m.dax):
            assert t in known, (m.name, t)
        for ref in re.findall(r"(?<![\w\]])\[([^\]]+)\]", m.dax):
            assert ref in {x.name for x in measures.MEASURES}, (m.name, ref)


@needs_export
def test_tmdl_tables_columns_relationships_and_rls_exist():
    export = Path("data/export")
    for t in tmdl.TABLES:
        cols = [
            r[0] for r in duckdb.sql(f"describe select * from '{export}/{t}.parquet'").fetchall()
        ]
        text = (ROOT / f"tables/{t}.tmdl").read_text()
        for c in cols:
            assert f"\tcolumn {c}\n" in text, (t, c)
    fact = (ROOT / "tables/fact_licence_snapshot.tmdl").read_text()
    for m in measures.MEASURES:
        name = f"'{m.name}'" if " " in m.name else m.name
        assert f"\tmeasure {name} = {m.dax}\n" in fact, m.name
    rels = (ROOT / "relationships.tmdl").read_text()
    assert rels.count("relationship ") == len(tmdl.RELATIONSHIPS)
    for a, ac, b, bc in tmdl.RELATIONSHIPS:
        assert f"fromColumn: {a}.{ac}" in rels and f"toColumn: {b}.{bc}" in rels
        assert any(
            r[0] == ac
            for r in duckdb.sql(f"describe select * from '{export}/{a}.parquet'").fetchall()
        )
        assert any(
            r[0] == bc
            for r in duckdb.sql(f"describe select * from '{export}/{b}.parquet'").fetchall()
        )
    assert "USERPRINCIPALNAME()" in (ROOT / "roles/Region_manager.tmdl").read_text()
    model = (ROOT / "model.tmdl").read_text()
    for t in tmdl.TABLES + ["security_map"]:
        assert f"ref table {t}" in model


@needs_export
def test_export_has_no_licensee_names_and_matches_gold_rows():
    cols = [
        r[0]
        for r in duckdb.sql("describe select * from 'data/export/dim_licensee.parquet'").fetchall()
    ]
    assert "licensee_name" not in cols and "licensee_type" in cols
    n = duckdb.sql("select count(*) from 'data/export/fact_licence_snapshot.parquet'").fetchone()[0]
    from licence_dash.inputs import gold_dir

    assert (
        n
        == duckdb.sql(
            f"select count(*) from '{gold_dir()}/fact_licence_snapshot.parquet'"
        ).fetchone()[0]
    )
