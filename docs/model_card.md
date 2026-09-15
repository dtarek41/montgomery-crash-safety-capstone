# Retrospective tract-count benchmark

**Purpose.** Compare transparent ways to estimate the following year's recorded KSI report count within the same 232 Montgomery census tracts. The intended use is analytical benchmarking and planning further validation. This model is not approved for operational targeting, individual risk scoring, engineering treatment selection or a claim of prevented injuries.

**Outcome and source.** A positive report has at least one linked driver or non-motorist recorded killed or suspected seriously injured. A report is counted once; passenger records are unavailable. The original fixed extracts support 2015–2024 history. The development folds evaluate 2021, 2022, 2023 and 2024 using earlier records only. The later 2025 evaluation is a separate acquisition with independently checked linkage and label coverage.

**Spatial unit.** A fixed 232-tract geography is used throughout. Counts are assigned to one unambiguous polygon; coverage is audited by year. Tract counts cannot be read as a site-level safety performance function or a per-trip risk rate. Area-year zeros are retained.

**Features and candidates.** The model uses the previous three years of recorded KSI counts and report counts, with `log1p` transforms, plus log tract area and compactness. There are no demographic/equity predictors. Baselines are zero-count diagnostic, common historical mean, trailing three-year mean and shrinkage. Candidates are regularized Poisson regression and a small boosted Poisson-loss model. Model settings, transformations and the scoring epsilon for the zero-count diagnostic are explicit in the versioned code and frozen contract.

**Selection.** Pooled mean Poisson deviance is the primary comparison. A candidate must improve it by at least 5% over the best historical baseline, have no worse MAE, win at least three of four annual folds, and have each year's total predicted/observed ratio between 0.8 and 1.2. Qualifying candidates are ranked by pooled deviance. These rules were fixed before inspecting the separate 2025 result; no later-period reselection occurred.

| Development metric, pooled 2021–24 | Selected Poisson | Shrinkage baseline |
|---|---:|---:|
| Mean Poisson deviance | 1.1823 | 1.3671 |
| Mean absolute error | 0.8069 | 0.8672 |
| Top-20-per-year KSI capture | 20.78% | 19.48% |

Poisson improves pooled deviance by 13.52%, with four annual wins against shrinkage. The pooled sample is 928 area-years, with 919 observed KSI reports and about 817.34 Poisson predictions. That total calibration ratio of 0.889 shows aggregate underprediction. “Top 20” means 20 tracts in each year (80 review slots across four years), not one pooled set of 20 tracts. Spatial-transfer diagnostics test an additional failure mode; they do not establish transportability to another county.

**Later-period result.** For 2025, Poisson has mean deviance 1.0728, MAE 0.7780, and about 226.84 predicted versus 237 observed reports. However, unknown driver injury is 1,350 / 17,965 = 7.5146%, above the frozen 7.1370% comparability gate. The result is explicitly **non-comparable later-period stress evidence**, not a validated forecast. Its apparently favorable score cannot override the failed data gate. Calibration bins, interval coverage, spatial slices and coverage sensitivity remain available alongside the headline metrics.

**Timing and integrity.** The protocol and design contract were frozen before separate 2025 evaluation. Input/code receipts were added or revised at their actual subsequent timestamps and are not represented as earlier preregistration. The archived execution receipt and active superseding receipt preserve this history. The revision that added status labels removed no predictions and changed no existing numeric prediction columns; its baseline comparison and fingerprints are retained in the QA evidence. Reproduction rejects changed locked code, inputs or runtime versions.

**Limits and next validation.** Reporting and label changes, missing passengers, incomplete exposure, tract aggregation, spatial dependence and small annual counts constrain interpretation. Poisson prediction intervals rely on distributional assumptions and do not incorporate all data uncertainty. Resolve the coverage break, freeze a new prospective protocol, verify subsequent source comparability, and compare against refreshed transport-planning baselines before using a forecast operationally. No 2026 forecast is produced by this project.

**Authorship.** Abdulla Tarek developed the original Montgomery crash-safety capstone, including data cleaning, pandas joins and aggregation, exploratory charts, and early geospatial analysis. This retrospective tract-count benchmark is a later extension developed with substantial AI assistance for statistical implementation, checking and writing. The benchmark's code and validation evidence are documented here; it is an educational portfolio extension, not an official agency model.
