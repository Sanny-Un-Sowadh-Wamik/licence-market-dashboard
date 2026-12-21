# Data dictionary

Source tables come from the P01 gold layer (see its `docs/SCHEMA.md`); the Power BI export (`make export`) denormalises keys so
the model is a clean star.

| Table | Grain | Key columns | Notes |
|---|---|---|---|
| fact_licence_snapshot | licence x observed month (1,332,379 rows) | licence_num + snapshot_month; suburb_key, council_key, category_key, licensee_key | `trades_after_11pm` derived from trading hours from 2026-06; `max_capacity` NULL when blank |
| fact_licence_event | licence event (67,105 rows) | event_key; same dimension keys as above | event_type opened/closed/changed_*; flags left_censored, is_reopen, is_reissue_wave, in_event_wave, is_transient |
| dim_date | calendar month (59 rows) | snapshot_month | `is_snapshot_available` false for 2022-05, 2024-05, 2025-03 |
| dim_suburb | suburb + postcode (2,031) | suburb_key | `suburb_label` = suburb and postcode |
| dim_council | council (81) | council_key | `erp_2022` to `erp_2025` from ABS (NULL for INTERSTATE / NOT APPLICABLE); region and metro/regional are modes |
| dim_category | licence category (14) | category_key | `category_group` is a project grouping (7 groups) |
| dim_licensee | licensee (31,782) | licensee_key | type only (Company / Club-association / Individual-other); names are deliberately not exported |
| security_map | user -> region | user_email | row-level security example |

Dashboard data (`dist/data.json`): cubes `stock` [month, council, group, late, metro, licences, capacity, with-capacity],
`events` [month, council, group, late, metro, new, returned, left-returned, left-not-returned, licensee-changes],
`suburb_rows`, `points` (current licences, coordinates rounded to 3 decimals), `survival`, `footfall`.
