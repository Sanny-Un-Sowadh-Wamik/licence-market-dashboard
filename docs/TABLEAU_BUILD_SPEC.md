# Tableau Public build spec

Tableau Public (free) runs on macOS, unlike Power BI Desktop, so this is the BI-tool version of the report that can
actually be opened and checked on a Mac.

**Status.** A first workbook, [`tableau/licence-market.twbx`](../tableau/licence-market.twbx) (packaged, data included),
was built from these CSVs in Tableau Public 2026.3.3 and saved locally. It is **not published** to Tableau Public. It
implements part of this spec (see "Built so far" below). Everything Tableau shows must tie to the check table in section 5.

## Built so far

| Dashboard | What is in it | Not built yet |
|---|---|---|
| Overview | Intro text; four tiles (active now 23,408, late-night 11,558, new in 12 months 1,502, left the register in 12 months 1,804); active licences by month; licences by category group. Clicking a bar filters the tiles and the line | Capacity tile, Metro/Regional and late-night filters |
| Geography | Intro text; map of current licences by category group (OpenStreetMap basemap, needs internet). Clicking a category bar filters the map | none |
| Councils and suburbs | Intro text; top 15 councils by active licences per 1,000 residents (ABS 2025 population, `councils.csv` related to the stock table); top 20 suburbs by active licences with year-ago, opened and closed counts | Click-to-filter between the two |
| Churn | Intro text; opened vs closed-not-returned per month; Kaplan-Meier survival by category group (click a legend item to highlight a line) | Closed-and-returned split, dashboard filters |
| CBD foot traffic | Intro text; scatter of night footfall vs late-night licences within 250 m (92 usable sensors, trend line, hover for sensor name); night vs day pedestrians per hour by month | Correlation figure shown as a number on the chart |
| Method and quality | Sources, the three missing months, the April 2026 recode, the July clear-out, footfall caveats | none |

Layout is functional rather than polished (fixed 1000 x 680; default fonts and colours). Interactivity is click-to-filter and legend highlight; there are no quick-filter widgets.

## 1. Data

```bash
make dashboard      # builds dist/data.json (needs P01 gold Parquet)
make tableau        # writes 8 flat CSVs to dist/tableau/  (about 5 MB in total)
```

Every CSV is decoded from the same `dist/data.json` the web dashboard reads, and `tests/test_export_tableau.py`
re-computes the monthly totals, late-night count and 12-month new licences from the gold Parquet with pandas.

| File | One row per | Use |
|---|---|---|
| `licence_stock_monthly.csv` | month x council x category group x late-night x metro/regional | Active licences, capacity, trend |
| `licence_events_monthly.csv` | same grain | Opened, reopened, closed (and returned or not), licensee changes |
| `suburb_summary.csv` | suburb x category group x late-night x metro/regional | Suburb table and ranking, now vs year ago, 12-month opens and closes |
| `licence_points.csv` | current licence (rounded to 3 dp, about 100 m) | Map of where licences cluster |
| `survival_curves.csv` | category group x months since opening | Kaplan-Meier survival of new licences |
| `footfall_sensors.csv` | pedestrian sensor | Night-time footfall vs licences within 250 m and 500 m |
| `footfall_monthly.csv` | month | Night vs daytime pedestrians per hour |
| `councils.csv` | council | Population (ABS ERP 2025) for per-capita measures |

Connect each CSV as its own data source (Text file). They are deliberately flat, so no joins are needed except
`councils.csv`, which relates to the stock table on `council`.

## 2. Calculated fields

```
// licence_stock_monthly
Latest Month        = { MAX([Month]) }
Active Licences     = SUM([Active Licences])
Active Now          = SUM(IF [Month] = { MAX([Month]) } THEN [Active Licences] END)
Active Year Ago     = SUM(IF [Month] = DATEADD('month', -12, { MAX([Month]) }) THEN [Active Licences] END)
Change vs Year Ago  = [Active Now] - [Active Year Ago]
Late Night Now      = SUM(IF [Month] = { MAX([Month]) } AND [Late Night After 11pm] = "Yes"
                          THEN [Active Licences] END)
Capacity Now        = SUM(IF [Month] = { MAX([Month]) } THEN [Capacity Sum] END)

// licence_events_monthly  (12-month window = last 12 observed months)
In Window           = [Month] > DATEADD('month', -12, { MAX([Month]) })
New 12m             = SUM(IF [In Window] THEN [Opened New] END)
Reopened 12m        = SUM(IF [In Window] THEN [Reopened] END)
Left 12m            = SUM(IF [In Window] THEN [Closed And Returned] + [Closed Not Returned] END)
```

Months with no published register (three gaps, listed in the dashboard's Method page) simply have no rows, so
leave Tableau's "Show missing values" off and the line breaks there, as in the web dashboard.

## 3. Pages (one Tableau dashboard each, 1200 x 800 fixed, light theme)

1. **Overview.** Four KPI tiles (Active Now, New 12m, Late Night Now, Capacity Now), a line of active licences by
   month, and a stacked bar of the 12-month net change by category group.
2. **Geography.** Symbol map from `licence_points.csv` (Latitude, Longitude, colour = Category Group, size small,
   opacity 60%); a ranked bar of licences per 1,000 residents by council (`councils.csv`); a suburb table.
3. **Churn.** Monthly opened vs closed (closed shown negative), and the survival curve by category group.
4. **CBD foot traffic.** Scatter of `night_avg_per_hour` against `late_night_within_250m`, one dot per sensor,
   filtered to `usable = Yes`, with a linear trend line; a line of night vs daytime pedestrians per hour.
5. **Method and quality.** Source list, the three missing months, and the notes about the April 2026 hours recode and
   the July clear-out (copy the wording from the web dashboard's Method page).

Filters (apply to all sheets on pages 1 to 3): Category Group, Metro/Regional, Late Night After 11pm.

## 4. Design

Match the web dashboard: Tableau's default sans (or the system font), white cards on a light grey background,
hairline borders, one accent colour for the series being discussed and greys for the rest. Colour must never be the
only cue: label the lines and bars directly.

## 5. Numbers to check against (from the CSVs; must match the web dashboard)

| Check | Expected |
|---|---|
| Active licences, Nov 2026 | 23,408 (Nov 2025: 23,471, so -63) |
| Late-night trading licences, Nov 2026 | 11,558 |
| New licences, last 12 months | 1,502 |
| Reopened / left the register, last 12 months | 239 / 1,804 |
| Total patron capacity (13,364 licences report one) | 3,720,062 |
| Sensors usable in the footfall analysis | 92, correlation (late-night within 250 m vs night footfall) 0.48 |
| New licences still open after 12 / 36 months | 83% / 65% |

## 6. Publishing

To publish, open the workbook and use **File > Save to Tableau Public** while signed in to your own Tableau Public account. Everything saved
there is visible to anyone, which is fine here because all inputs are public (Liquor Control Victoria, ABS,
City of Melbourne; licences and licences only, no personal data). Put the link in the README and on the portfolio card.

Not yet verified: how Tableau geocodes the `postcode` column (the map uses latitude and longitude instead).
