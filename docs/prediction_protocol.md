# Fixed-area next-year recorded-KSI count benchmark

Protocol frozen 9 September 2026, before model fitting or acquisition of 2025 report records. This is an independently implemented portfolio benchmark for allocating **analytical review capacity to areas**, followed by corridor and site investigation. It cannot select engineering treatments, predict an individual's injury, or measure risk per trip. The official Montgomery Planning predictive safety analysis already uses roadway/intersection safety-performance functions, exposure and extensive context data. This smaller benchmark neither replaces nor reproduces that work.

## Data, timing and outcome

- Use the unchanged 2 August 2025-named full incident, driver and non-motorist extracts. The primary descriptive period remains 2020–24; 2015–19 is used only to supply model-development history. Reconstruct every year through the same person-to-report aggregation and frozen K/A severity map. Never replace these years with the mutable live portal.
- Use all 232 frozen CEI source polygons, identified by `GEOID20`, as fixed 2020 Census tract geometry. Validate unique county identifiers, geometry, CRS and polygon overlap. Assign a report only when its coordinate intersects exactly one polygon. Retain ambiguous/unmatched reports in coverage audits; include all legitimate zero-count tract-years. Geometry is a retrospective common reference, not proof of contemporaneous tract definitions or accurate original crash locations.
- Target: annual number of unique incident reports with at least one recorded fatal/serious injury in linked driver/non-motorist records. Passengers are unavailable. Unknown injury remains unknown; zero recorded KSI does not establish that no severe injury occurred.
- Prediction for year t uses only years t−3, t−2 and t−1. Features: the three separate lagged recorded-KSI counts and three separate lagged total-report counts, all transformed with `log1p`, plus log polygon area in square kilometres and compactness `4*pi*area/perimeter^2`. No contemporaneous counts, geographic identifier, raw coordinate, CEI/demographic category, governance outcome or treatment feature is used. Lagged reports are not exposure offsets.
- Existing 2020–24 data have already been explored. The fixed extracts also postdate several historical forecast origins. These are retrospective expanding-origin checks, not prospective trials. The separate 2025 source is later-period evaluation, still based on a revised weekly reporting system. Before freezing, metadata/count-only queries revealed 10,311 incidents and 1,350 missing driver-severity values among 17,965 rows; no 2025 tract-level KSI outcomes or associations were inspected.

## Frozen model comparison

The first target year is 2018. Expanding folds train target years 2018–2020 and evaluate 2021, then add one year for evaluations in 2022, 2023 and 2024. All transformations fit only on each training portion. Fit the selected specification on targets 2018–2024 for a single 2025 evaluation. No tuning or model reselection from 2025 results.

1. Zero-count diagnostic baseline (positive epsilon used only for deviance).
2. Global mean of all area counts over the three preceding years.
3. Each area's trailing-three-year recorded-KSI mean.
4. Fixed shrinkage baseline: `(area three-year sum + global preceding-three-year annual mean) / 4`, equivalent to one year of global pseudo-history. This is simple shrinkage, not a calibrated HSM Empirical Bayes estimator.
5. Standardized-feature Poisson regression: `alpha=1.0`, `max_iter=1000`, `tol=1e-8`.
6. One low-capacity ML challenger: histogram gradient boosting, Poisson loss, `max_depth=2`, `max_leaf_nodes=4`, `min_samples_leaf=30`, `max_iter=100`, `learning_rate=0.05`, `l2_regularization=1.0`, `early_stopping=False`, `random_state=42`.

Primary metric: pooled out-of-time mean Poisson deviance. Also show MAE, annual aggregate predicted/observed calibration, count calibration by predicted quintile, and recorded-KSI capture in the top 20 of 232 areas (8.6% review capacity). Break prediction ties by ascending fixed GEOID only for reproducibility; show selection tie counts. This review-capacity choice is a portfolio scenario, not an agency policy.

Select the best nonzero baseline by the same pooled out-of-time fold deviance. A fitted model earns an added-value claim only if it lowers pooled deviance by at least 5%, has no higher pooled MAE, improves deviance in at least three of four years, and its predicted/observed annual totals remain within 0.8–1.2 in all four holdouts. Otherwise retain the baseline and report the negative result. If multiple models qualify, use lower deviance, then the simpler model for an exact tie. The 2025 outcome cannot change this choice. Calibration quintiles use fewer bins when tied predictions prevent five distinct bins.

## Stress checks and uncertainty

- Fix four spatial quadrants using medians of all polygon centroid X/Y values before fitting. Report each temporal holdout by quadrant. For the 2024 fold, additionally train without each held-out quadrant and test only that quadrant. This is a geographic transfer stress test within the county, not proof of independent out-of-county validity; test-area historical lags remain available.
- Show 80% conditional Poisson prediction intervals for the selected model and observed interval coverage. These intervals omit parameter uncertainty, overdispersion, spatial dependence and reporting bias; they do not certify local ranking or site risk. Report empirical coverage and fold-to-fold metric ranges rather than hiding these limits.
- Sensitivity: evaluate the selected predictions against counts restricted to reports with complete linked injury coding and at least one driver record. Do not refit or rename that restricted population as complete casualty coverage. Compare known-coverage and primary outcome patterns; passenger absence remains.
- Describe time shift, sparse area counts and geometry limitations. No causal interpretation of model coefficients or feature importance. No future 2026/27 forecast will be presented as validated from this short benchmark.

## Later-source comparability gates

Freeze the original source/geometry hashes, code mapping, design and parameters before acquiring only calendar 2025. Save query, metadata, retrieval time, source-update time and hashes. Confirm metadata/count stability before and after the read; do not overwrite an acquired snapshot.

Hard integrity gates: unique incident keys, nonmissing person/report keys, no child orphans, no conflicting duplicate-person severity, supported date/schema types, all dates within 2025, no new nonempty severity labels outside the frozen known/unknown codebook. Failures stop evaluation rather than silently mapping new codes.

Comparability gates are deliberately separate from integrity: for each person table, 2025 unknown severity proportion must be no greater than the maximum 2015–24 annual proportion plus **one percentage point**; missing-driver-report proportion must meet the analogous maximum-plus-one-point bound; valid-coordinate and unambiguous-area assignment proportions must each be at least the minimum 2015–24 annual proportion minus **0.5 percentage points**. The 2024 reporting-system change is an explicit existing limitation, even if these numerical gates pass. A failed comparability gate means 2025 scores are a **non-comparable stress result**, not evidence of validated performance; do not loosen gates after inspecting outcomes.

## Decision and monitoring boundary

Retain a simple transparent baseline if complexity fails to add value. Use any benchmark only to organize analyst review, then crosswalk an area to verified road/site limits and the active agency project record. Before operational use, require a fresh data-quality review, accurate crash locations, passenger/label-coverage reconciliation, exposure and road context, a maintained deployment owner, and independent prospective evaluation. There is no automated intervention, enforcement, resident-level decision, or contact with an agency in this project.

Sources: [official predictive safety analysis, October 2022](https://montgomeryplanning.org/wp-content/uploads/2022/10/Predictive-Safety-Analysis-Final-Report-October-2022.pdf), pp. 3–10, 13, 42; [official FY24 Vision Zero report](https://assets.montgomerycountymd.gov/files/FY24_Vision_Zero_Annual_Report.pdf), data-system change p. 39; dataMontgomery [incidents](https://data.montgomerycountymd.gov/resource/bhju-22kf.json), [drivers](https://data.montgomerycountymd.gov/resource/mmzv-x632.json), [non-motorists](https://data.montgomerycountymd.gov/resource/n7fk-dce5.json). See the frozen machine-readable contract for fingerprints and exact runtime settings.
