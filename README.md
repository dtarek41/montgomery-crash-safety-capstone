# Montgomery crash safety: evidence for the next review

**Question:** Where should transportation leads focus the next review, and what must they verify before selecting interventions?

This independent portfolio analysis is written for Montgomery County Vision Zero and transportation program leads, with MDOT SHA coordination for state assets. It connects nine analytical objectives to six scoped review actions using Python, Power BI and an offline interactive explorer.

## Findings

- **59,195 crash reports** in complete **2020–2025** include **1,351 recorded KSI reports** and **1,435 linked KSI people**. KSI means a recorded fatal or suspected serious injury. A report counts once when any linked driver or non-motorist has that outcome; passenger outcomes are unavailable.
- Pedestrians appear in **4.08% of reports** and **28.28% of recorded KSI reports**. These describe reported crashes; travel exposure is unavailable.
- Adjusting within eligible year and road-user groups gives darkness-versus-daylight differences of **0.91 percentage points with lighting** and **0.81 without lighting**. Each comparison uses its own population and does not measure the effect of street lighting.
- The 50% road screen selects **672 of 1,344 assigned KSI reports**, on **538 reference pieces and 66.03 geometric miles**. Assignment uses the nearest piece within 150 m; seven KSI reports remain unassigned. Equivalent cutoff ties span **33.31–101.76 miles**, so exact membership requires review.

The result is a review agenda: check measurement quality, vulnerable-road-user patterns, lighting comparisons, selection sensitivity and the applicability of dated project evidence before proposing treatments.

## Walk through the project

| Step | Open | What to expect |
|---|---|---|
| 1. Explore | [Interactive dashboard HTML](https://raw.githubusercontent.com/dtarek41/montgomery-crash-safety-capstone/main/dashboard/montgomery-crash-explorer.html) | Download/save the file and open it in a desktop browser. Eight views, scope controls, road search, CSV export and offline maps. No account required. |
| 2. Read the story | [Presentation PDF](outputs/montgomery-crash-safety-2026-09-11.pdf) | A 43-slide fieldbook linking the questions, findings and review actions. [Editable PowerPoint](outputs/montgomery-crash-safety-2026-09-11.pptx) and an [offline slide preview](https://raw.githubusercontent.com/dtarek41/montgomery-crash-safety-capstone/main/outputs/montgomery-crash-safety-2026-09-11.html) are also available. Download the preview and open it locally; place the PPTX/PDF beside it to use its file links. |
| 3. Inspect the analysis | [Technical report HTML](outputs/montgomery-technical-report-2026-09-11.html) / [executed notebook](notebooks_or_analysis/Notebook.ipynb) | Download the HTML for a portable report with 14 embedded figures and collapsible code. The notebook exposes the implementation and saved results. |
| 4. Inspect BI work | [Native Power BI project and opening guide](powerbi-redesign/README.md) | Eight pages; download the whole repository so the PBIP, report and model stay together. Desktop Refresh reloads the embedded snapshot. |
| 5. Reproduce | [Source and build guide](docs/data_sources_and_reproduction.md) | Exact source contracts, aggregate checks and separate analytical/artifact runtime requirements. |

## Source and interpretation

The fixed notebook, report and slides use the official source acquired **11 September 2026**. Main comparisons cover complete 2020–2025. **Provisional 2026 through 9 September** is separate: 6,766 reports and 167 KSI reports. The official historical High Injury Network uses its own **2015–2019** population.

Dashboard filters recalculate documented aggregate views. Fixed lighting standardization, spatial sensitivity and documentary synthesis do not recalculate under those filters; see the [objective coverage map](docs/objective_coverage.md). The browser dashboard has a validated weekly update workflow, while downloaded copies and native snapshots retain their stated release. [Refresh behavior](docs/dashboard_refresh.md) explains the boundaries.

Coding changes, missing passenger outcomes, small counts, unequal road pieces and proximity assignment limit interpretation. This work does not establish exposure-adjusted risk, treatment effects or validated future predictions.

## Reproduce the public checks

From the repository root, using Python 3.12:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m analysis.validate_dashboard_publication
```

These checks use the published aggregate evidence. Full notebook execution additionally requires the exact saved raw snapshot described in the source guide; a fresh live download is a new version. Published results can be inspected without raw data or the presentation authoring toolkit.

## Research and contribution

The [historical 2020–2024 notebook](notebooks_or_analysis/Historical_research_2020_2024.ipynb) remains because it documents the original weighted screen and a later prediction that failed its frozen comparability gate. It is separate from current findings. Superseded presentations and build checkpoints remain in ordinary Git history.

Abdulla Tarek developed the original 2020–2024 crash-safety capstone. His original work included problem framing and research, data inspection and cleaning, pandas aggregation and joins, exploratory charts, and early geospatial analysis. The [earliest preserved notebook](https://github.com/dtarek41/montgomery-crash-safety-capstone/blob/e0ac395/notebooks_or_analysis/Notebook.ipynb) records that earlier analytical work; it contains exploratory work and superseded results and is not the source for current findings.

The project was subsequently corrected, expanded to complete 2020–2025, and developed into the current deliverables with substantial AI assistance. That assistance included statistical and geospatial implementation, validation, and the development of reporting and dashboard outputs. The current deliverables combine the original analysis with these AI-assisted corrections and extensions. [Methods and evidence](docs/README.md) provide the review trail.
