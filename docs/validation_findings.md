# Validation and correction record

Baseline: `b349e1ebc621f660423952ef5f26480b667f4804`. Review date: 2026-09-08. This portfolio is an independent educational analysis, not an official county product.

## Independently checked source population

The original 2025-08-02-named extracts contain 113,639 unique incident reports spanning 2015-01-01 through 2025-07-28. Filtering the incident table to complete calendar years 2020–2024 gives 48,878 reports. Related driver/non-motorist records identify 1,114 reports with at least one fatal or suspected serious injury and 1,185 such recorded people. These are different units. The extracts omit passenger person records, so neither number establishes the county's full casualty total. Thirteen incident reports are classified as fatal but have no fatal driver/non-motorist record.

Two repeated non-motorist person/report rows in the analysis period have matching injury classifications; the revised person-level preparation counts each person/report key once. Driver and non-motorist tables have no orphan report keys against the original incident extract.

## Material baseline problems and correction rules

| Area | Reproduced problem | Correction |
|---|---|---|
| Source selection | Multiple candidate paths can mix full extracts with independently sampled child files | Require one complete, explicitly selected input set; record hashes |
| Missing categories | Missing information can become a negative behavior flag or be excluded without a denominator | Preserve explicit Unknown; report available and missing counts |
| Substance flag | Old exact labels miss contributed/drug cases and the new 2024 schema | Map exact tokens from both schemas; use officer-recorded involvement, not a legal DUI label |
| Monetary proxy | CPI target 305 is a placeholder; missing injury is treated as known injury of unknown severity | Use verified 313.689 CPI-U; leave unclassified-person value missing; describe only recorded-person valuation scenarios |
| Segmentation | 3,205 baseline pieces exceed the intended 500 m; longest is 46.6 km | Split by along-line substrings and assert length conservation and maximum length |
| Network miles | Exact and partially coincident route aliases count the same geometry repeatedly | Normalize and dissolve exact coincident lines before cutting; retain aliases and source line IDs |
| Assignment | Separate tie rules yield VRU/equity counts exceeding total KSI on some segments | Use one deterministic assignment table for all component counts; cap assignment distance and reconcile exclusions |
| Equity | Substring match includes the Neither Advantaged nor Disadvantaged category | Match only the three exact disadvantaged labels and report unmatched tract coverage |
| AADT | Nearest point-station volume is applied across the network without road identity or valid annual alignment | Withdraw the existing exposure rate from the primary score pending an audited roadway-section match |
| Narrative | Pooled monthly chart is described as a summer peak | October has the highest pooled total and recorded KSI counts; distinguish counts from exposure-based risk |

`analysis/core.py` implements tested preparation/spatial rules. Integration into the reader-facing notebook and regenerated aggregate deliverables is tracked separately; historical cached notebook/deck/export values must not be interpreted as corrected merely because this module exists.

## Method sources

- [Montgomery incident dataset and join description](https://catalog.data.gov/dataset/crash-reporting-incidents-data)
- [County FY24 report, ACRS change in January 2024](https://assets.montgomerycountymd.gov/files/FY24_Vision_Zero_Annual_Report.pdf)
- [USDOT 2022 BCA guidance, Table A-1 in 2020 dollars](https://www.transportation.gov/sites/dot.gov/files/2022-03/Benefit%20Cost%20Analysis%20Guidance%202022%20Update%20%28Final%29.pdf)
- [BLS annual CPI-U, 2020 and 2024](https://www.bls.gov/regions/northeast/data/consumerpriceindex_us_table.htm)
- [Community Equity Index methods and category interpretation](https://montgomeryplanning.org/planning/equity-agenda-for-planning/community-equity-index-analysis/)
- [MDOT GIS traffic-count data](https://www.roads.maryland.gov/mdotsha/pages/index.aspx?PageId=838)

The local source extracts remain fixed. Current source web pages are documentation, not replacements for the historical data used to reproduce this project.
