# Data sources

| Source | URL | Licence | Retrieved | Use |
|---|---|---|---|---|
| Victorian liquor licences (via P01 gold) | https://discover.data.vic.gov.au/dataset/victorian-liquor-licences-by-location | CC BY 4.0, Liquor Control Victoria | 2026-12-21 (P01) | all licence measures |
| ABS Estimated Resident Population by LGA (`ABS_ANNUAL_ERP_LGA2025`) | https://data.api.abs.gov.au/rest/data/ABS,ABS_ANNUAL_ERP_LGA2025/ERP.3.TOT..LGA2025.A | CC BY 4.0, ABS | 2026-12-22 | licences per 1,000 residents (2025, council level) |
| City of Melbourne Pedestrian Counting System (hourly counts) | https://data.melbourne.vic.gov.au/explore/dataset/pedestrian-counting-system-monthly-counts-per-hour/ | CC BY, City of Melbourne | 2026-12-22 | footfall page |
| City of Melbourne sensor locations | https://data.melbourne.vic.gov.au/explore/dataset/pedestrian-counting-system-sensor-locations/ | CC BY | 2026-12-22 | sensor coordinates |

Access checks (2026-12-22): data.melbourne.vic.gov.au robots.txt allows `/api/` (it disallows `/explore/download`; the bulk export used here is
an API endpoint); the ABS SDMX API publishes no robots.txt. Requests are sequential with an identifiable User-Agent. The portal's hourly
dataset is a rolling window: 2024-12-21 to 2026-12-20 (1,632,755 rows, 102 sensors reporting in 2026).
Raw downloads are stored outside the repository (`data/` is git-ignored); only derived, aggregated or pseudonymised outputs are published.
