# Predictive research decision — 10 September 2026

**Decision: remove prediction from the featured portfolio and dashboard; preserve the frozen benchmark as appendix research.** Its retrospective error improvement is real, but evidence of a useful, transferable prioritization advantage is insufficient for a featured safety-planning prediction claim. This decision does not invalidate the descriptive or geographic analysis.

## Source comparability investigation

The [Incidents](https://data.montgomerycountymd.gov/d/bhju-22kf), [Drivers](https://data.montgomerycountymd.gov/d/mmzv-x632), and [Non-motorists](https://data.montgomerycountymd.gov/d/n7fk-dce5) metadata were acquired directly from the official county API on 10 September 2026. All three declare weekly updates and preliminary, correctable records. Their row-update timestamps remained 4 September 2026. A separate 2025-only acquisition completed at 12:32:50 UTC. All three selected-field data files are byte-identical to the 9 September evaluation snapshot; metadata bytes changed, but the selected fields' names, types and descriptions did not.

| Check | Frozen 9 September evaluation | New 10 September evaluation |
|---|---:|---:|
| Incident reports | 10,311 | 10,311 |
| Unique driver-person records | 17,965 | 17,965 |
| Unknown driver injury records | 1,350 | 1,350 |
| Unknown driver injury proportion | 7.514611745% | 7.514611745% |
| Frozen upper limit | 7.137048193% | 7.137048193% |
| Comparability result | Failed | Failed |
| Raw / deduplicated non-motorist records | 683 / 679 | 683 / 679 |
| Orphan child rows / child-parent date mismatches | 0 / 0 | 0 / 0 |
| Recorded KSI reports / people | 237 / 250 | 237 / 250 |

The gate uses unique linked driver-person records, not crash reports or only people with known severity. Independent severity counts reconcile with the frozen report aggregates. Driver records contain no repeated person keys; four repeated non-motorist person rows are removed without changing their injury labels. There are no new nonempty injury codes, contradictory duplicate severities, orphan child records or mismatched child-parent crash dates. All 1,350 unknown driver injuries are genuinely absent fields in the public snapshot, not missed spellings of known injury codes.

The threshold was frozen as the highest 2015–2024 annual missingness share plus one percentage point: 1,141 / 18,592 in 2024, or 6.137048193%, plus 1 pp. It is a project comparability guardrail, not a DOT or Vision Zero standard. The 2023 historical source had only one missing injury among 18,929 drivers. The sharp coding-coverage break coincides with the documented 2024 reporting-system transition; this is evidence of a source coverage break, not proof of the mechanism causing every missing field.

A separately receipted official diagnostic extension added driverless, parked and vehicle-movement fields. Its original selected fields exactly match the fresh evaluation records. Among the 1,350 missing injuries, zero records say the vehicle was driverless, 1,301 say neither driverless nor parked, 46 say parked and three have unknown driverless status. Historical 2024 missing records similarly include 1,137 marked not driverless and 999 marked not parked. These fields do not justify excluding missing records from the denominator. A parked vehicle also does not establish an unoccupied vehicle or no injury.

No imputation, threshold change, population exclusion, source overwrite, 2025 training target or model reselection was used. The new dated frozen-model rerun reproduces all nine outcome, coverage, gate, prediction, metric, calibration, sensitivity and result files byte-for-byte. Its source receipt is intentionally new. The historical failure remains intact.

## Decision usefulness

The selected regularized Poisson specification improves pooled 2021–2024 deviance over the fixed shrinkage baseline by 13.52%, with lower deviance in all four annual backtests. That supports a retrospective research finding. It does not, by itself, establish a useful forward safety-planning product.

| Development year | KSI reports in Poisson top 20 tracts | KSI reports in baseline top 20 | Difference |
|---|---:|---:|---:|
| 2021 | 50 | 53 | −3 |
| 2022 | 47 | 44 | +3 |
| 2023 | 42 | 39 | +3 |
| 2024 | 52 | 43 | +9 |
| Pooled | 191 | 179 | +12 |

At the same annual review budget, the gain is 1.3058 percentage points of 919 recorded KSI reports. Between 13 and 16 of the 20 selected tracts are shared each year. Annual capture differences range from −1.4151 to +3.6145 pp. Merely omitting one already-scored year changes pooled gain to 0.4478–2.1216 pp; this is descriptive sensitivity, not a new validation or a confidence interval. Baseline cutoff ties involve 5–10 tracts and use the frozen geographic-ID tiebreaker. No outcome-informed tiebreaker was substituted.

Poisson predicts 817.34 against 919 observed reports in development, an 11.1% aggregate underprediction. In the existing 2024 geographic-transfer check it has lower deviance than shrinkage in all four quadrants, but the northwest quadrant predicts only 75.95% of observed counts. Quadrants contain 24–105 KSI reports and 31–85 tracts; their top-20 budgets are not comparable to the countywide top-20 budget. There are only four development years with overlapping training histories, many zero-event tract-years, revised historical inputs, unavailable passengers and incomplete later injury labels. Conditional Poisson intervals omit parameter uncertainty, overdispersion and source error.

2025 has already been examined and still fails comparability. 2026 is an incomplete calendar year. Model complexity cannot repair missing outcomes. A fatal-only or all-crash target would answer a different question and require its own protocol, coverage assessment, event-count justification and honest validation; it would not turn the failed KSI benchmark into a pass. No speculative challenger or post-hoc calibration change is warranted at this decision point.

## Next defensible validation option

Continue publishing descriptive recorded outcomes and dynamic observed-burden screening with coverage warnings. Retain prediction only as documented research, with its negative validation result. A future prediction study should first obtain a genuinely comparable, completed outcome population and explain the injury-label break using authoritative source evidence. Freeze its target and decision benefit before evaluating later, as-yet-unexamined complete periods. Exposure, verified road/site attributes and independent prospective checking would be needed for a road-risk claim. No 2026 forecast, official risk designation or treatment-effect claim is supported now.

## Evidence and reproduction

- [Machine-readable review and before/after reconciliation](../data/reviews/2026-09-10-comparability/review.json)
- [Review file fingerprints](../data/reviews/2026-09-10-comparability/receipt.json)
- [Separate frozen-model rerun](../data/reviews/2026-09-10-comparability/frozen_model_rerun/prediction_2025_result.json)
- [Preserved frozen protocol](prediction_protocol.md)
- Reusable review entry point: `python -m analysis.comparability_review --help`. It requires the separately saved private snapshots, diagnostic-context receipt, frozen aggregate inputs and fixed geography. It refuses writes inside any input directory and refuses an existing output directory.

Validation at this checkpoint: 64 tests passed, including seven new tests covering duplicate-sensitive record comparison, missing-label preservation, child-date mismatches, source-bound driver-context diagnostics, annual review budgets, exact gate boundaries and protected output paths. The frozen model/code/runtime fingerprints passed. Raw report/person identifiers and individual coordinates remain outside the public review files. This review does not claim that later dashboard or presentation integration has been verified.
