"""Single source of truth for the DAX measures: feeds measures.md and the TMDL semantic model.

Model: star schema, `fact_licence_snapshot` (licence x observed month) and `fact_licence_event` around
`dim_date`, `dim_suburb`, `dim_council`, `dim_category`, `dim_licensee`. dim_date holds every calendar month
(59), including the 3 with no source file, so time intelligence works but returns BLANK for those months.
"""

from __future__ import annotations

from dataclasses import dataclass

S, E = "fact_licence_snapshot", "fact_licence_event"
NEW_FILTER = (
    f'{E}[event_type] = "opened", {E}[left_censored] = FALSE(), {E}[is_reopen] = FALSE(), '
    f"{E}[is_reissue_wave] = FALSE()"
)


@dataclass(frozen=True)
class Measure:
    name: str
    dax: str
    fmt: str
    folder: str
    doc: str


MEASURES: tuple[Measure, ...] = (
    Measure(
        "Active Licences",
        f"COUNTROWS({S})",
        "#,0",
        "Stock",
        "Licences on the register in the selected month(s). One snapshot row per licence per observed month.",
    ),
    Measure(
        "Active Licences LY",
        "CALCULATE([Active Licences], DATEADD(dim_date[snapshot_month], -12, MONTH))",
        "#,0",
        "Stock",
        "Same measure 12 calendar months earlier. BLANK when that month has no source file.",
    ),
    Measure(
        "Net Change YoY",
        "[Active Licences] - [Active Licences LY]",
        "+#,0;-#,0;0",
        "Stock",
        "Year-over-year change in active licences (includes returns after a lapse).",
    ),
    Measure(
        "Net Change YoY %",
        "DIVIDE([Net Change YoY], [Active Licences LY])",
        "+0.0%;-0.0%;0.0%",
        "Stock",
        "Year-over-year change as a share of the earlier month.",
    ),
    Measure(
        "Active Licences PM",
        "CALCULATE([Active Licences], PREVIOUSMONTH(dim_date[snapshot_month]))",
        "#,0",
        "Stock",
        "Previous calendar month. BLANK for the month after a missing file.",
    ),
    Measure(
        "Net Change MoM",
        "[Active Licences] - [Active Licences PM]",
        "+#,0;-#,0;0",
        "Stock",
        "Month-over-month change. July always drops by about 900-1,200 licences (annual clear-out).",
    ),
    Measure(
        "New Licences",
        f"CALCULATE(COUNTROWS({E}), {NEW_FILTER})",
        "#,0",
        "Flow",
        "First appearance after the first snapshot. Excludes the Jan-2022 cohort, returns and the 2022-11 re-issue wave.",
    ),
    Measure(
        "Returned Licences",
        f'CALCULATE(COUNTROWS({E}), {E}[event_type] = "opened", {E}[is_reopen] = TRUE())',
        "#,0",
        "Flow",
        "Licences that reappear after an absence from the register.",
    ),
    Measure(
        "Left the Register",
        f'CALCULATE(COUNTROWS({E}), {E}[event_type] = "closed", {E}[is_reissue_wave] = FALSE())',
        "#,0",
        "Flow",
        "Licences absent from a snapshot. A minority return later, and absence is not proof the business closed.",
    ),
    Measure(
        "Net New Minus Left",
        "[New Licences] - [Left the Register]",
        "+#,0;-#,0;0",
        "Flow",
        "New licences less licences that left, excluding returns.",
    ),
    Measure(
        "Rolling 12m New Licences",
        "CALCULATE([New Licences], DATESINPERIOD(dim_date[snapshot_month], MAX(dim_date[snapshot_month]), -12, MONTH))",
        "#,0",
        "Flow",
        "New licences in the 12 months to the selected month.",
    ),
    Measure(
        "Rolling 12m Net Openings",
        "CALCULATE([New Licences] + [Returned Licences] - [Left the Register], "
        "DATESINPERIOD(dim_date[snapshot_month], MAX(dim_date[snapshot_month]), -12, MONTH))",
        "+#,0;-#,0;0",
        "Flow",
        "New plus returned minus left over 12 months.",
    ),
    Measure(
        "Late-night Licences",
        f"CALCULATE([Active Licences], {S}[trades_after_11pm] = TRUE())",
        "#,0",
        "Late night",
        "Licences trading past 11 pm. Not comparable across 2026-04: the publisher recoded about 4,100 licences.",
    ),
    Measure(
        "Late-night Category Licences",
        "CALCULATE([Active Licences], dim_category[is_late_night_licence] = TRUE())",
        "#,0",
        "Late night",
        "Licences held under a 'Late night (...)' licence category. Stable across the 2026-04 recode.",
    ),
    Measure(
        "Late-night Share",
        "DIVIDE([Late-night Licences], [Active Licences])",
        "0.0%",
        "Late night",
        "Late-night licences as a share of active licences.",
    ),
    Measure(
        "Total Capacity",
        f"SUM({S}[max_capacity])",
        "#,0",
        "Capacity",
        "Sum of maximum patron capacity. Blank capacity is unknown, not zero.",
    ),
    Measure(
        "Licences with Capacity",
        f"COUNT({S}[max_capacity])",
        "#,0",
        "Capacity",
        "Active licences reporting a capacity.",
    ),
    Measure(
        "Population",
        "SUM(dim_council[erp_2025])",
        "#,0",
        "Population",
        "ABS estimated resident population (2025) for the councils in context.",
    ),
    Measure(
        "Licences per 1,000 Residents",
        "IF(ISINSCOPE(dim_suburb[suburb_label]), BLANK(), DIVIDE([Active Licences], [Population]) * 1000)",
        "0.0",
        "Population",
        "Council-level only: population is not available by suburb.",
    ),
    Measure(
        "Share by Category",
        "DIVIDE([Active Licences], CALCULATE([Active Licences], ALL(dim_category)))",
        "0.0%",
        "Mix",
        "Share of active licences by category in the current selection of other filters.",
    ),
    Measure(
        "Rank by Suburb",
        "IF(ISINSCOPE(dim_suburb[suburb_label]), RANKX(ALLSELECTED(dim_suburb[suburb_label]), [Net Change YoY], , DESC, DENSE))",
        "0",
        "Mix",
        "Rank of the suburb by year-over-year net change.",
    ),
    Measure(
        "Licensee Changes per 100 Licences",
        f'DIVIDE(CALCULATE(COUNTROWS({E}), {E}[event_type] = "changed_licensee", {E}[is_transient] = FALSE(), '
        f"{E}[in_event_wave] = FALSE()), [Active Licences]) * 100",
        "0.0",
        "Churn",
        "Licensee changes per 100 active licences (ignores reversals and data waves). Use over a 12-month window.",
    ),
)


def markdown() -> str:
    lines = [
        "# DAX measures",
        "",
        "Generated from `src/licence_dash/measures.py` (single source of truth; the TMDL model uses the same list).",
        "Tables: `fact_licence_snapshot`, `fact_licence_event`, `dim_date` (all 59 calendar months), `dim_suburb`,",
        "`dim_council`, `dim_category`, `dim_licensee`. Relationships are single-direction, many-to-one, keys hidden.",
        "",
    ]
    folder = ""
    for m in MEASURES:
        if m.folder != folder:
            folder = m.folder
            lines += [f"## {folder}", ""]
        lines += [
            f"### {m.name}",
            "",
            f"_{m.doc}_",
            "",
            "```dax",
            f"{m.name} =",
            f"    {m.dax}",
            "```",
            "",
            f"Format: `{m.fmt}`",
            "",
        ]
    return "\n".join(lines)


if __name__ == "__main__":
    from pathlib import Path

    Path("docs").mkdir(exist_ok=True)
    Path("docs/measures.md").write_text(markdown(), encoding="utf8")
    print(len(MEASURES), "measures -> docs/measures.md")
