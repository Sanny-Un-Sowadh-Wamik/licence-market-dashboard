# Decisions

## ADR-001: Ship a web dashboard plus a Power BI model, not a `.pbix` (2026-12-22)
Power BI Desktop is Windows-only and this project is built on macOS. A `.pbix` cannot be produced or verified here. Deliverables are
(a) a complete interactive web dashboard (built, screenshotted and tested), and (b) a generated Power BI semantic model in TMDL with
DAX measures and an RLS role, covered by structural tests but **not opened in Power BI Desktop**. The README says so.

## ADR-002: Hand-written SVG and canvas charts, one self-contained HTML file (2026-12-22)
No chart library or CDN: the file works offline, has no supply-chain surface, and every chart can carry its own annotations,
data table and accessibility labels. Cost: more code. Pre-aggregated cubes (not row-level data) keep the file at about 1.9 MB.

## ADR-003: Population is council-level only (2026-12-22)
ABS ERP is published by LGA, and the register maps licences to councils, so "licences per 1,000 residents" is defined for councils
(ERP 2025). The DAX measure returns BLANK at suburb level. High rates in alpine and coastal councils mostly reflect visitors.

## ADR-004: Footfall page limited to 12 usable months and 92 sensors (2026-12-22)
The portal's hourly dataset covers 2024-12-21 to 2026-12-20. The page uses the last 12 complete months (2025-12 to 2026-11) and only sensors
with at least 80% of expected hours (92 of 134). Licences within 250 m / 500 m use the current register. Association, not causation.

## ADR-005: Late-night level counts carry a break; category counts are the stable series (2026-12-22)
See P01 ADR-013. Charts annotate 2026-04; the memo reports the licences under the three "Late night" categories as the stable comparison.

## ADR-006: July departures are a clear-out, not a temporary lapse (2026-12-22)
First draft text said July drops "mostly come back". The memo computation showed 1-4% return by November (2023-2025), so the dashboard,
memo and measure documentation were corrected, and P01 ADR-014 records the correction. Lesson: write insight text from computed values.

## ADR-007: No licensee names in any published artefact (2026-12-22)
Licensee names include sole traders. The export keeps a licensee type (company / club / individual) only; the dashboard shows aggregates.

## ADR-015: Apple-style interface
**Decision.** The dashboard (and the P03 and P05 web UIs) use an Apple-style system: SF system font stack, grouped grey background with white cards and hairlines, a segmented control for pages, a translucent sticky toolbar for filters (solid when the user asks for reduced transparency), tabular numerals, 28 px controls on desktop and 44 px on touch, 2 px focus rings, reduced-motion support, and light/dark from the system setting with no in-app switch. The brand colour is kept to the title mark and the main data series rather than a header band.
**Verification.** Chart colours are CSS variables (no hard-coded hex in `app.js`, tested); every series and text colour is tested for WCAG contrast against the card colour in both appearances (3:1 for graphics, 4.5:1 for text). Not verified: VoiceOver, increased-contrast mode, and real touch devices. The Apple HIG reference pages were not available in this session, so this follows the design skill's summary rules, not the pages themselves.

