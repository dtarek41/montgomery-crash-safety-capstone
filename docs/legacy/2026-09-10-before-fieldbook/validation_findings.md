# Historical validation and correction record

This archived record describes the 8 September correction stage. Its historical findings remain below. For the present release, use the [current source guide](../../data_sources_and_reproduction.md), [notebook receipt](../../notebook_validation.json) and [presentation receipt](../../presentation_validation.json). Navigation and the historical label were updated for this archive; the [original record](https://github.com/dtarek41/montgomery-crash-safety-capstone/blob/2a633968a2d8e0f689e9e366fd5e953ee4554dab/docs/validation_findings.md) remains in Git history.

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
| Monetary proxy | CPI target 305 is a placeholder; missing injury is treated as known injury of unknown severity | Retain USDOT Table A-1 person values in constant 2020 USD with no inflation conversion; leave unclassified-person value missing; withdraw the countywide-loss headline |
| Segmentation | 3,205 baseline pieces exceed the intended 500 m; longest is 46.6 km | Split by along-line substrings and assert length conservation and maximum length |
| Network miles | Exact and partially coincident route aliases count the same geometry repeatedly | Normalize and dissolve exact coincident lines before cutting; retain aliases and source line IDs |
| Assignment | Separate tie rules yield VRU/equity counts exceeding total KSI on some segments | Use one deterministic assignment table for all component counts; cap assignment distance and reconcile exclusions |
| Equity | Substring match includes the Neither Advantaged nor Disadvantaged category | Match only the three exact disadvantaged labels and report unmatched tract coverage |
| AADT | Nearest point-station volume is applied across the network without road identity or valid annual alignment | Withdraw the existing exposure rate from the primary score pending an audited roadway-section match |
| Narrative | Pooled monthly chart is described as a summer peak | October has the highest pooled total and recorded KSI counts; distinguish counts from exposure-based risk |

At the 8 September correction stage, the revised notebook had been executed from start to finish: 25 cells, 11 executed code cells and no saved errors. The modules regenerate aggregate tables and eight figures. Seventeen targeted tests and the fixed-source output validator passed. Independent review reconciled final outputs and inspected every figure. That correction-stage presentation had 16 slides; originals are preserved as historical context.

## Additional corrections and sensitivity

- User groups are mutually exclusive and reconcile to 48,878 reports and 1,114 recorded KSI reports. One both pedestrian/cyclist report is assigned to the pedestrian group.
- The primary unique network has 43,019 pieces, maximum 499.969 m and 3,939.786 miles. It assigns 1,107 KSI reports once; seven are unmatched. Subgroup counts share this assignment.
- The 50% concentration prefix contains 554 assigned KSI reports in 464 pieces. Segment-ID tie order gives 57.597 miles (1.462%); shortest/longest equal-count tie choices give 28.064 to 88.542 miles (0.712% to 2.247%). This is outcome-defined concentration, not future-risk validation.
- Adding service/private road classes changes total miles from 3,939.8 to 3,963.6 while retaining 1,107 assigned and 554 core KSI reports. This is a scope sensitivity, not the primary network.
- Priority weights are policy choices. Top-10 overlap with the base is 4 for burden-only, 9 for greater pedestrian/cyclist emphasis and 8 for greater equity emphasis. No score estimates a treatment effect.
- The former 60-parameter model included a zero-event category and misleadingly precise odds. The appendix-only 11-parameter replacement uses year, harmonized light and pedestrian/cyclist context. Full rank, convergence, finite estimates and marginal category support guards pass. They do not prove absence of every joint separation, confounding, spatial dependence or other modeling threat. Model-based intervals depend on the specification; the model does not feed the score.
- USDOT Table A-1's O value of $3,900 is a person-severity value, not the property-damage-only vehicle value in Table A-2. The scenario retains constant 2020 dollars and omits 1,142 people with unclassified injury. It is not total county crash cost. No CPI-U adjustment or mixing of crash averages and person values is used.

## Presentation and review boundary

All 27 original slides have explicit claim dispositions. The full 19:34.07 recording was transcribed locally in 362 timestamped segments, including Q&A. The questioned connection from findings to road selection is now addressed through allocation, sensitivity and a record/site/ownership/exposure review workflow.

The corrected PPTX keeps text, tables and quantitative charts editable, including a projected-coordinate network chart. Package, layout, font, chart-to-workbook values and re-import checks support the final artifact. Native PowerPoint opening, text editing, saving, reopening and all-slide export passed on temporary copies; see [the compatibility record](native-office-compatibility.md). No causal effect, confirmed treatment, predicted casualty reduction, exposure-adjusted risk or return is established.

## Method sources

- [Montgomery incident dataset and join description](https://catalog.data.gov/dataset/crash-reporting-incidents-data)
- [County FY24 report, ACRS change in January 2024](https://assets.montgomerycountymd.gov/files/FY24_Vision_Zero_Annual_Report.pdf)
- [USDOT 2022 BCA guidance, Table A-1 in 2020 dollars](https://www.transportation.gov/sites/dot.gov/files/2022-03/Benefit%20Cost%20Analysis%20Guidance%202022%20Update%20%28Final%29.pdf)
- [BLS annual CPI-U, 2020 and 2024](https://www.bls.gov/regions/northeast/data/consumerpriceindex_us_table.htm)
- [Community Equity Index methods and category interpretation](https://montgomeryplanning.org/planning/equity-agenda-for-planning/community-equity-index-analysis/)
- [MDOT GIS traffic-count data](https://www.roads.maryland.gov/mdotsha/pages/index.aspx?PageId=838)

The local source extracts remain fixed. Current source web pages are documentation, not replacements for the historical data used to reproduce this project.

Historical 8 September visual review: all 16 correction-stage slides were inspected at readable size and reconciled to the corrected analytical outputs. No blocking content or layout issue remained.
