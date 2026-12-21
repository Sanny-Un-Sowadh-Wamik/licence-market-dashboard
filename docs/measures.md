# DAX measures

Generated from `src/licence_dash/measures.py` (single source of truth; the TMDL model uses the same list).
Tables: `fact_licence_snapshot`, `fact_licence_event`, `dim_date` (all 59 calendar months), `dim_suburb`,
`dim_council`, `dim_category`, `dim_licensee`. Relationships are single-direction, many-to-one, keys hidden.

## Stock

### Active Licences

_Licences on the register in the selected month(s). One snapshot row per licence per observed month._

```dax
Active Licences =
    COUNTROWS(fact_licence_snapshot)
```

Format: `#,0`

### Active Licences LY

_Same measure 12 calendar months earlier. BLANK when that month has no source file._

```dax
Active Licences LY =
    CALCULATE([Active Licences], DATEADD(dim_date[snapshot_month], -12, MONTH))
```

Format: `#,0`

### Net Change YoY

_Year-over-year change in active licences (includes returns after a lapse)._

```dax
Net Change YoY =
    [Active Licences] - [Active Licences LY]
```

Format: `+#,0;-#,0;0`

### Net Change YoY %

_Year-over-year change as a share of the earlier month._

```dax
Net Change YoY % =
    DIVIDE([Net Change YoY], [Active Licences LY])
```

Format: `+0.0%;-0.0%;0.0%`

### Active Licences PM

_Previous calendar month. BLANK for the month after a missing file._

```dax
Active Licences PM =
    CALCULATE([Active Licences], PREVIOUSMONTH(dim_date[snapshot_month]))
```

Format: `#,0`

### Net Change MoM

_Month-over-month change. July always drops by about 900-1,200 licences (annual clear-out)._

```dax
Net Change MoM =
    [Active Licences] - [Active Licences PM]
```

Format: `+#,0;-#,0;0`

## Flow

### New Licences

_First appearance after the first snapshot. Excludes the Jan-2022 cohort, returns and the 2022-11 re-issue wave._

```dax
New Licences =
    CALCULATE(COUNTROWS(fact_licence_event), fact_licence_event[event_type] = "opened", fact_licence_event[left_censored] = FALSE(), fact_licence_event[is_reopen] = FALSE(), fact_licence_event[is_reissue_wave] = FALSE())
```

Format: `#,0`

### Returned Licences

_Licences that reappear after an absence from the register._

```dax
Returned Licences =
    CALCULATE(COUNTROWS(fact_licence_event), fact_licence_event[event_type] = "opened", fact_licence_event[is_reopen] = TRUE())
```

Format: `#,0`

### Left the Register

_Licences absent from a snapshot. A minority return later, and absence is not proof the business closed._

```dax
Left the Register =
    CALCULATE(COUNTROWS(fact_licence_event), fact_licence_event[event_type] = "closed", fact_licence_event[is_reissue_wave] = FALSE())
```

Format: `#,0`

### Net New Minus Left

_New licences less licences that left, excluding returns._

```dax
Net New Minus Left =
    [New Licences] - [Left the Register]
```

Format: `+#,0;-#,0;0`

### Rolling 12m New Licences

_New licences in the 12 months to the selected month._

```dax
Rolling 12m New Licences =
    CALCULATE([New Licences], DATESINPERIOD(dim_date[snapshot_month], MAX(dim_date[snapshot_month]), -12, MONTH))
```

Format: `#,0`

### Rolling 12m Net Openings

_New plus returned minus left over 12 months._

```dax
Rolling 12m Net Openings =
    CALCULATE([New Licences] + [Returned Licences] - [Left the Register], DATESINPERIOD(dim_date[snapshot_month], MAX(dim_date[snapshot_month]), -12, MONTH))
```

Format: `+#,0;-#,0;0`

## Late night

### Late-night Licences

_Licences trading past 11 pm. Not comparable across 2026-04: the publisher recoded about 4,100 licences._

```dax
Late-night Licences =
    CALCULATE([Active Licences], fact_licence_snapshot[trades_after_11pm] = TRUE())
```

Format: `#,0`

### Late-night Category Licences

_Licences held under a 'Late night (...)' licence category. Stable across the 2026-04 recode._

```dax
Late-night Category Licences =
    CALCULATE([Active Licences], dim_category[is_late_night_licence] = TRUE())
```

Format: `#,0`

### Late-night Share

_Late-night licences as a share of active licences._

```dax
Late-night Share =
    DIVIDE([Late-night Licences], [Active Licences])
```

Format: `0.0%`

## Capacity

### Total Capacity

_Sum of maximum patron capacity. Blank capacity is unknown, not zero._

```dax
Total Capacity =
    SUM(fact_licence_snapshot[max_capacity])
```

Format: `#,0`

### Licences with Capacity

_Active licences reporting a capacity._

```dax
Licences with Capacity =
    COUNT(fact_licence_snapshot[max_capacity])
```

Format: `#,0`

## Population

### Population

_ABS estimated resident population (2025) for the councils in context._

```dax
Population =
    SUM(dim_council[erp_2025])
```

Format: `#,0`

### Licences per 1,000 Residents

_Council-level only: population is not available by suburb._

```dax
Licences per 1,000 Residents =
    IF(ISINSCOPE(dim_suburb[suburb_label]), BLANK(), DIVIDE([Active Licences], [Population]) * 1000)
```

Format: `0.0`

## Mix

### Share by Category

_Share of active licences by category in the current selection of other filters._

```dax
Share by Category =
    DIVIDE([Active Licences], CALCULATE([Active Licences], ALL(dim_category)))
```

Format: `0.0%`

### Rank by Suburb

_Rank of the suburb by year-over-year net change._

```dax
Rank by Suburb =
    IF(ISINSCOPE(dim_suburb[suburb_label]), RANKX(ALLSELECTED(dim_suburb[suburb_label]), [Net Change YoY], , DESC, DENSE))
```

Format: `0`

## Churn

### Licensee Changes per 100 Licences

_Licensee changes per 100 active licences (ignores reversals and data waves). Use over a 12-month window._

```dax
Licensee Changes per 100 Licences =
    DIVIDE(CALCULATE(COUNTROWS(fact_licence_event), fact_licence_event[event_type] = "changed_licensee", fact_licence_event[is_transient] = FALSE(), fact_licence_event[in_event_wave] = FALSE()), [Active Licences]) * 100
```

Format: `0.0`
