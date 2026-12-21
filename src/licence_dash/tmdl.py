"""Generate a TMDL semantic model (Power BI Project format) from the exported Parquet schema and measures.py.

NOT validated in Power BI Desktop (Windows-only; this repo was built on macOS). It is authored from the TMDL
specification and covered by structural tests. Open it with Power BI Desktop's TMDL/PBIP preview or Tabular Editor.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import duckdb

from .inputs import DATA
from .measures import MEASURES

NS = uuid.UUID("6a1f1c1e-5b0e-4c55-9f3a-1d2c3b4a5f60")
TYPES = {
    "BIGINT": "int64",
    "INTEGER": "int64",
    "SMALLINT": "int64",
    "VARCHAR": "string",
    "BOOLEAN": "boolean",
    "DATE": "dateTime",
    "TIMESTAMP": "dateTime",
    "DOUBLE": "double",
    "FLOAT": "double",
    "HUGEINT": "int64",
}
HIDDEN_SUFFIX = ("_key",)
FORMAT = {"snapshot_month": "mmm yyyy", "event_month": "mmm yyyy", "valid_from": "mmm yyyy"}
TABLES = [
    "fact_licence_snapshot",
    "fact_licence_event",
    "dim_date",
    "dim_suburb",
    "dim_council",
    "dim_category",
    "dim_licensee",
]
RELATIONSHIPS = [
    ("fact_licence_snapshot", "snapshot_month", "dim_date", "snapshot_month"),
    ("fact_licence_snapshot", "suburb_key", "dim_suburb", "suburb_key"),
    ("fact_licence_snapshot", "council_key", "dim_council", "council_key"),
    ("fact_licence_snapshot", "category_key", "dim_category", "category_key"),
    ("fact_licence_snapshot", "licensee_key", "dim_licensee", "licensee_key"),
    ("fact_licence_event", "event_month", "dim_date", "snapshot_month"),
    ("fact_licence_event", "suburb_key", "dim_suburb", "suburb_key"),
    ("fact_licence_event", "council_key", "dim_council", "council_key"),
    ("fact_licence_event", "category_key", "dim_category", "category_key"),
    ("fact_licence_event", "licensee_key", "dim_licensee", "licensee_key"),
]


def tag(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name: str) -> str:
    return f"'{name}'" if " " in name else name


def table_tmdl(table: str, cols: list[tuple[str, str]]) -> str:
    out = [f"table {table}", f"\tlineageTag: {tag(table)}"]
    if table == "dim_date":
        out.append("\tdataCategory: Time")
    out.append("")
    if table == "fact_licence_snapshot":
        for m in MEASURES:
            out += [
                f"\tmeasure {q(m.name)} = {m.dax}",
                f"\t\tformatString: {m.fmt}",
                f"\t\tdisplayFolder: {m.folder}",
                f"\t\tlineageTag: {tag(table, m.name)}",
                "",
            ]
    for name, typ in cols:
        dt = TYPES.get(typ.split("(")[0], "string")
        out += [f"\tcolumn {name}", f"\t\tdataType: {dt}"]
        if name.endswith(HIDDEN_SUFFIX) or name in ("licence_key", "event_key"):
            out.append("\t\tisHidden")
        if table == "dim_date" and name == "snapshot_month":
            out.append("\t\tisKey")
        if name in FORMAT:
            out.append(f"\t\tformatString: {FORMAT[name]}")
        out += [
            f"\t\tlineageTag: {tag(table, name)}",
            "\t\tsummarizeBy: none",
            f"\t\tsourceColumn: {name}",
            "",
        ]
    out += [
        f"\tpartition {table} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Source = Parquet.Document(File.Contents(DataFolder & "{table}.parquet"))',
        "\t\t\t\tin",
        "\t\t\t\t    Source",
        "",
    ]
    return "\n".join(out)


def build(export_dir: Path, out: Path) -> list[str]:
    root = out / "licence_market.SemanticModel"
    (root / "definition/tables").mkdir(parents=True, exist_ok=True)
    (root / "definition.pbism").write_text(
        '{\n  "version": "4.0",\n  "settings": {}\n}\n', encoding="utf8"
    )
    written = []
    for t in TABLES:
        info = duckdb.sql(f"describe select * from '{export_dir}/{t}.parquet'").fetchall()
        cols = [(r[0], r[1]) for r in info]
        (root / f"definition/tables/{t}.tmdl").write_text(table_tmdl(t, cols), encoding="utf8")
        written.append(t)
    sec = [
        "table security_map",
        f"\tlineageTag: {tag('security_map')}",
        "",
        "\tcolumn user_email",
        "\t\tdataType: string",
        f"\t\tlineageTag: {tag('security_map', 'user_email')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: user_email",
        "",
        "\tcolumn region",
        "\t\tdataType: string",
        f"\t\tlineageTag: {tag('security_map', 'region')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: region",
        "",
        "\tpartition security_map = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        '\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "security_map.csv"), [Delimiter=",", Encoding=65001]),',
        "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])",
        "\t\t\t\tin",
        "\t\t\t\t    Promoted",
        "",
    ]
    (root / "definition/tables/security_map.tmdl").write_text("\n".join(sec), encoding="utf8")
    rel = []
    for a, ac, b, bc in RELATIONSHIPS:
        rel += [
            f"relationship {tag('rel', a, ac, b, bc)}",
            f"\tfromColumn: {a}.{ac}",
            f"\ttoColumn: {b}.{bc}",
            "",
        ]
    (root / "definition/relationships.tmdl").write_text("\n".join(rel), encoding="utf8")
    (root / "definition/expressions.tmdl").write_text(
        'expression DataFolder = "C:\\\\path\\\\to\\\\export\\\\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {tag('expr', 'DataFolder')}\n",
        encoding="utf8",
    )
    (root / "definition/roles").mkdir(exist_ok=True)
    (root / "definition/roles/Region_manager.tmdl").write_text(
        "role 'Region manager'\n\tmodelPermission: read\n\n"
        "\ttablePermission dim_council = dim_council[region] = LOOKUPVALUE(security_map[region], "
        "security_map[user_email], USERPRINCIPALNAME())\n",
        encoding="utf8",
    )
    refs = [f"ref table {t}" for t in TABLES + ["security_map"]]
    (root / "definition/model.tmdl").write_text(
        "model Model\n\tculture: en-AU\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\n"
        + "\n".join(refs)
        + "\nref role 'Region manager'\nref expression DataFolder\n",
        encoding="utf8",
    )
    return written


if __name__ == "__main__":
    print(build(DATA / "export", Path("powerbi")))
    Path("powerbi/security_map.example.csv").write_text(
        "user_email,region\nregion.manager@example.invalid,Metro North\n", encoding="utf8"
    )
