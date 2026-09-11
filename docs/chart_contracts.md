# Historical notebook figure contracts

These contracts describe the 2020–2024 research figures and September 10, 2026 presentation. They remain historical evidence. The current September 11 fieldbook uses 68 notebook cells, 14 figures and 43 slides; see [objective coverage](objective_coverage.md), [report validation](technical_report_validation.json) and [presentation validation](presentation_validation.json).

All figures use the explicitly selected full 2020–2024 source population, Matplotlib, Arial/DejaVu Sans, a white background, slate counts and rust recorded KSI. Static PNGs are generated in `assets/validated` and displayed in the executed notebook. Exact values are available in `data/validated` CSVs. Counts have zero baselines; shares retain their denominators. Text/position distinguish marks as well as color. Final QA inspects every PNG at readable size and the executed notebook's outputs.

| Figure | Question and supported takeaway | Family / variant | Expected data and limits |
|---|---|---|---|
| annual | Did counts and recorded KSI share move together? Counts increased; endpoint shares are similar. | Five-period count columns and share dot/interval | 5 complete years; two count scales, Wilson intervals exclude reporting uncertainty |
| monthly | How variable is monthly recorded KSI? Show all complete months without a smooth forecast. | Chronological line | 60 months; no pandemic or seasonal causal claim |
| road_burden | Which named road assignments contain more recorded KSI? A shortlist of count burden. | Top-10 horizontal bars | Names from the same nearest-segment assignment; aliases retained; no exposure-based risk |
| user_groups | How does recorded severity differ by recorded road-user involvement? Show groups and coverage. | Paired count bars and share dots | Four mutually exclusive groups with explicit pedestrian-first precedence; no passenger or trip denominator |
| coverage | Where did Unknown coding change by year? Some fields have weak or changing coverage. | Annotated heatmap | 9 fields × 5 years; count Unknown, not a negative state |
| concentration | How much does equal-count tie ordering change selected road miles? A fixed headline percentage is unstable. | Cumulative curves at three deterministic tie orders | All network segments; zoom to first 10% of mileage, retain full scale in data; in-sample burden screen |
| network | Where are segments with repeated KSI observations? Display the observed locations for follow-up. | Static geographic line map | Unique selected public motor-road geometry, EPSG:6487; counts ≥2 highlighted, countywide context; no precise route diagnosis |
| priorities | How does changing stated policy weights change the shortlist? Rankings depend on assumptions. | Horizontal overlap bars | Four scenarios, top 10 compared with base; weights transparent, no optimized-risk claim |

If a source is incomplete or an expected population fails validation, the pipeline raises an error rather than drawing a plausible replacement figure. The exploratory regression is reviewed separately and is not a headline chart.

## Historical September 10 slide evidence

The 27-slide revision follows the original capstone design. Native editable charts appear on slides 6, 9, 11, 12, 16, 17 and 23; native tables appear on 7, 19 and 26. Warm paper, brown, red, Vidaloka and Arial preserve the original identity. Bars use zero baselines and direct labels. Predictive ML is retained only in the notebook's research appendix.

All seven embedded chart workbooks are data snapshots. Cache values and worksheet references are reconciled; 12 significant digits preserve portable numeric storage with unchanged displayed precision. Source hashes are bound through `assets/presentation/evidence.json`. Slide 15 is a static geographic reference figure with separate official historic HIN and project-screen populations. It is not the interactive latest-source explorer.

The [historical presentation receipt](legacy/2026-09-10-before-fieldbook/presentation_validation.json) records native rendering and bounded editing checks; [historical font notes](../assets/presentation/fonts/README.md) explain that deck's dependency and portable PDF.
