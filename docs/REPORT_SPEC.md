# Report specification

Two implementations of the same five pages: the interactive web dashboard (`dist/index.html`, built and tested here) and the
Power BI semantic model (`powerbi/`, generated, not opened in Power BI Desktop because the build machine is a Mac).
Page titles are questions; every chart has a one-sentence insight computed from the data.

## Global
- Slicers (pages 1-3): category group (multi-select, 7 groups), area (Metro / Regional), trading (any / after 11 pm / not).
  Page 4 uses its own sensor controls; page 5 has none.
- Palette: 7 colour-blind-safe category colours (all at least 3:1 on white; a test enforces it), wine accent for the stock measure.
- Date axis: every calendar month; the 3 months without a file are drawn as grey gaps, never interpolated.
- Annotations on stock and late-night charts: Nov-2022 re-issue, July clear-outs, Apr-2026 hours recode.
- Accessibility: keyboard-operable tabs and filters, ARIA labels, focus rings, a "View data table" under each chart.

## Pages
| # | Page title (question) | Visuals | Measures |
|---|---|---|---|
| 1 | Is the licence market growing or shrinking? | 4 KPI cards with YoY delta and sparkline; annotated trend line; category mix bars; top 10 growing and bottom 10 shrinking suburbs | Active Licences, Net Change YoY (%), New Licences, Left the Register, Late-night Licences, Total Capacity, Rank by Suburb |
| 2 | Where do licences cluster? | Dot map (state / Melbourne), gaming filter; council ranking (per 1,000 residents or total) | Active Licences, Licences per 1,000 Residents, Population |
| 3 | Are licences opening faster than they leave? | Diverging monthly bars (new, returned, left-not-returned, left-returned) with capped axis; Kaplan-Meier survival by category; licensee turnover bars; churn table | New Licences, Returned Licences, Left the Register, Licensee Changes per 100 Licences |
| 4 | Do busier night-time streets have more late-night licences? | Sensor scatter with trend line (4 radius/type options); top-12 busiest sensors; monthly night vs day footfall | Late-night Licences within radius (precomputed), footfall averages |
| 5 | What are the data's limits? | Sources, definitions, known limits, event-volume wave table | n/a |

### Interactions (Power BI)
- Bookmarks: "All licences", "Late-night only", "Metro only", "After 2026-04" (to view the post-recode regime separately).
- Tooltips: suburb tooltip page (sparkline of active licences, new vs left in 12 months); sensor tooltip (night/day average, licences within 250 m).
- Drill: council -> suburb on pages 1-3 (hierarchy `dim_council[council] > dim_suburb[suburb_label]`).
- Conditional formatting: net change green/red; Rank by Suburb top/bottom 10.

## Row-level security example
Role `Region manager` (defined in `powerbi/.../roles/Region_manager.tmdl`):

```dax
dim_council[region] = LOOKUPVALUE(security_map[region], security_map[user_email], USERPRINCIPALNAME())
```
`security_map` is a two-column table (`user_email`, `region`); an example row is in `powerbi/security_map.example.csv`. Because
relationships are single-direction from the dimensions to the facts, filtering `dim_council` filters both fact tables.
Test the role with "View as" in Power BI Desktop. The web dashboard has no authentication and publishes no personal data.

## Performance notes
Parquet import of 1.33 M snapshot rows; `fact_licence_snapshot` carries integer keys only; text lives in dimensions;
keys are hidden; auto date/time is off (`dim_date` is the date table, `snapshot_month` is the key). The web dashboard embeds
pre-aggregated cubes (about 1.9 MB) so filtering is instant offline.
