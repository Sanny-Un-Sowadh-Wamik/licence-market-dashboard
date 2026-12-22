# Victorian liquor licence market: dashboard and Power BI model

**[Open the live dashboard](https://sanny-un-sowadh-wamik.github.io/licence-market-dashboard/)** (five pages, runs in the browser)

![Overview page](docs/screenshots/overview.png)

<sub>Follows the system light/dark setting (dark: [overview](docs/screenshots/dark-overview.png), [geography](docs/screenshots/dark-geography.png)).</sub>

A stakeholder-grade report for a liquor-retail area manager or a council licensing officer: where licences are growing or
shrinking, where late-night and packaged-liquor licences cluster, how long new licences last, and how night-time footfall in the
CBD relates to late-night licences. Built on the [P01 licence lakehouse](https://github.com/Sanny-Un-Sowadh-Wamik/liquor-licence-lakehouse) (SCD2 history, inferred
events), ABS population and the City of Melbourne pedestrian counters.

**Power BI note.** Power BI Desktop is Windows-only and this was built on a Mac, so there is no `.pbix`. Instead the repository
contains (1) a complete interactive dashboard, `dist/index.html`, built and tested here, and (2) a generated Power BI semantic
model (TMDL: star schema, 22 DAX measures, relationships, a row-level-security role) that is covered by structural tests but
**has not been opened in Power BI Desktop**.

**Tableau Public.** Tableau Public is free and runs on macOS, so there is also `make tableau` (flat CSVs decoded from the same data
file, checked against the gold Parquet) and a page-by-page build guide, [`docs/TABLEAU_BUILD_SPEC.md`](docs/TABLEAU_BUILD_SPEC.md).
A first workbook, `tableau/licence-market.twbx` (six dashboards), is built and saved locally; it is not published to Tableau Public
and is less complete than the web dashboard (what is missing is listed in the spec).

## The five pages

| | |
|---|---|
| ![Geography](docs/screenshots/geography.png) | ![Churn](docs/screenshots/churn.png) |
| ![Footfall](docs/screenshots/footfall.png) | ![Method](docs/screenshots/method.png) |

## Findings (from [`docs/INSIGHTS_MEMO.pdf`](docs/INSIGHTS_MEMO.pdf), generated from the data)

The findings below are copied from the memo by `make memo` and checked against independent pandas calculations.

<!-- findings:start -->
1. **The market is flat, but not still.** There are 23,408 licences on the register, 63 fewer than a year ago (-0.3%). Under that sit 1,502 genuinely new licences, 1,804 that left the register and 239 that came back. *So what:* do not plan on market growth; share has to come from displacing existing outlets.
2. **Every July the register is cleared out, and the licences do not come back.** In July 2025 the register lost 907 licences and only 4% were back by November; earlier years are the same (2023: 1%, 2024: 4%). The publisher does not say why; the timing is consistent with licences not renewed at the financial-year end. The register then refills through the year with new licences. *So what:* expect a burst of vacated sites each July, and compare like months, not June against July.
3. **Growth is in hospitality; the shrinkage is in limited / permit.** Over 12 months net change was +152 for Hospitality and -231 for Limited / permit (new plus returned minus left). *So what:* pitch new-site work toward the growing group and expect more vacated sites in the shrinking one.
4. **The late-night headline is distorted, but the pattern is real.** Late-night trading licences jump from 5,792 to 9,933 in one month because the publisher moved about 4,129 licences to "trading to 1am"; licences under a dedicated late-night category barely moved (759 to 757). In the CBD, sensors with more late-night licences within 250 m record busier nights (correlation 0.48 across 92 sensors; busiest: Flinders La-Swanston St (West), about 501 people per hour at night). *So what:* use category counts for trends, and remember this is association, not proof licences create the crowd.
5. **New licences are fragile.** 83% of new licences are still on the register after 12 months and 65% after 36; Limited / permit is weakest at 24 months (65%). *So what:* discount short-term openings when sizing competition.
<!-- findings:end -->

## Run it

```bash
make setup                       # uv sync
make fetch                       # ABS population + Melbourne footfall (public, CC BY; ~35 MB)
make all                         # dataset, dashboard, TMDL model, memo PDF, screenshots
open dist/index.html             # or: make serve
make test lint typecheck
```
`P01_GOLD_DIR` points at the P01 gold Parquet (built by the [lakehouse project](https://github.com/Sanny-Un-Sowadh-Wamik/liquor-licence-lakehouse)).

## What is in the box

| Path | What |
|---|---|
| `dist/index.html` | self-contained dashboard (no network, no libraries), ~1.9 MB |
| `powerbi/licence_market.SemanticModel/` | TMDL model generated from `src/licence_dash/measures.py` |
| `docs/measures.md` | every DAX measure with notes (generated from the same registry) |
| `docs/REPORT_SPEC.md` | pages, visuals, slicers, bookmarks, tooltips, RLS example |
| `docs/DATA_DICTIONARY.md` | tables and columns |
| `docs/INSIGHTS_MEMO.pdf` | one-page memo for a non-technical manager, five findings |
| `docs/PLAN.md`, `DECISIONS.md` | plan written before building, and the decisions made |

## How it was checked

- Every headline number is recomputed independently in pandas from the raw gold Parquet and compared with the dashboard
  cubes; the rendered KPI cards are read back from headless Chrome and compared too (`tests/test_kpis.py`).
- `docs/measures.md`, the DAX registry and the TMDL model are tested for agreement; every relationship column exists in the export.
- The colour palette is tested against WCAG contrast ratios.
- A first draft claimed July's drop "mostly comes back". The computed memo showed 1-4% return, so the text and an upstream
  ADR were corrected (DECISIONS ADR-006).

## Limitations

- No `.pbix`; the TMDL model is unvalidated in Power BI Desktop. The Tableau workbook is a partial first version and is not published.
- Footfall covers only the portal's two-year window (2024-12 to 2026-12) and City of Melbourne sensors; page 4 shows association only.
- Late-night level counts break in 2026-04 (publisher recode). Category-based counts are the stable series.
- "Left the register" is absence from a snapshot, not proof of closure. Population is available at council level only.
- The map has no basemap or boundaries (dots only), by design: nothing is fetched at view time.

## Next

Council boundary choropleth (needs ABS ASGS boundary files), a Windows validation pass of the semantic model, and a scheduled refresh
hooked to the P01 monthly DAG.

Code: MIT. Data: Liquor Control Victoria, ABS and City of Melbourne (all CC BY). See `DATA_SOURCES.md`.
