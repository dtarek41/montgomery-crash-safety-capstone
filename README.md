# Montgomery crash safety: evidence for the next review

An independent portfolio analysis for **Montgomery County Vision Zero and transportation program leads**, with **MDOT SHA** coordination for state assets. Nine objectives connect recorded crash harm, measurement quality, observed patterns, road screening and dated delivery evidence to a bounded review scope.

The main analysis uses **complete 2020–2025** from the source acquired **11 September 2026**. **Provisional 2026, through 9 September**, is separate. The official historic High Injury Network (HIN) retains its own **2015–2019** reference population.

## Explore the evidence

| Artifact | Contents |
|---|---|
| [Executed notebook](notebooks_or_analysis/Notebook.ipynb) | Nine objectives; raw-source reproduction, seven aggregate reconciliations, lighting standardization, spatial sensitivity and documentary analysis. 68 cells, including 25 executed code cells with no saved errors. |
| [Themed technical report](outputs/montgomery-technical-report-2026-09-11.html) | Download the HTML and open it in a browser. Portable report with 14 embedded figures, interpretation immediately after each figure, research, references and collapsible code. |
| [Editable presentation](outputs/montgomery-crash-safety-2026-09-11.pptx) / [PDF](outputs/montgomery-crash-safety-2026-09-11.pdf) | 43 slides, 7 native charts, 8 native tables and 2 editable evidence diagrams. Varied compositions connect nine objectives to six scoped actions. The PDF preserves the reviewed slide appearance and includes source links. |
| [Download the interactive explorer](https://raw.githubusercontent.com/dtarek41/montgomery-crash-safety-capstone/main/dashboard/montgomery-crash-explorer.html) | Save the HTML file and open it in a desktop browser. Eight views with release/year/road-user controls, first-impact car interaction, all-road search, CSV export and offline reference maps. |
| [Native Power BI project](powerbi-redesign/Montgomery.pbip) | Eight pages with synchronized global controls and documented local filters. Keep the whole folder together; see [opening and rebuild instructions](powerbi-redesign/README.md). |
| [Coverage map](docs/objective_coverage.md) | O1–O9 links across notebook, slides and dashboards, including explicit feature limitations. |
| [Analytical tables](data/capstone-2026-09-11) / [documentary codebook](docs/capstone_documentary_evidence.json) | Dated aggregate evidence and 12 purposively selected official action/project statements. |

## Findings that guide review

- **59,195 reports** in complete 2020–2025 include **1,351 recorded KSI reports and 1,435 recorded KSI people**. These count linked drivers/non-motorists; passenger outcomes are unavailable.
- Pedestrians appear in **4.08% of reports and 28.28% of recorded KSI reports**. These are report-based patterns, not per-trip risk.
- Supported year × road-user standardization retains positive darkness contrasts: **0.91 percentage points for dark-lighted** and **0.81 for dark-unlighted** versus daylight. Each comparison has its own supported population; neither establishes causation.
- The 150 m, 50% observed screen contains **672 of 1,344 assigned KSI reports on 538 pieces and 66.03 geometric miles**. Equal-count tie choices change the same-burden selection to **33.31–101.76 miles**. Seven KSI reports are unassigned.
- Bel Pre needs a current design-overlap check. The selected Randolph piece lies outside the cited Connecticut–Georgia corridor. Cherry Hill has a dated scope/funding decision to reconcile. These findings support review tasks, not preselected treatments or claimed benefits.

The full dated release contains **65,961 reports and 1,518 recorded KSI reports**. Provisional 2026 contains **6,766 reports and 167 KSI reports**. The [latest pointer](data/dashboard/latest.json), dashboard Methods view and [artifact receipt](docs/current_artifact_manifest.json) identify source acquisition, cutoff and verification. Source corrections can change earlier years.

## Interactive scope and updates

The notebook, themed report and presentation are fixed analytical artifacts. Dashboard controls recalculate only their documented aggregate views. **Lighting standardization, the spatial robustness grid, legacy-HIN proximity and documentary synthesis do not recalculate under dashboard filters.** Public native and browser case cards use fixed complete 2020–2025 counts and documentary status through March 2026. The separate private connected report retains explicitly labelled 2020–2024 case counts with bounded project-applicability warnings. See the coverage map for precise parity limits.

The [weekly repository workflow](.github/workflows/dashboard-refresh.yml) acquires and validates public sources before publishing aggregate tables, public reference geometry and rebuilt HTML. Invalid or unchanged candidates preserve the prior valid release. Download a new HTML copy after an update. The public native PBIP embeds its dated snapshot; Desktop Refresh reloads it. It is rebuilt separately.

The owner's separate private connected Power BI report uses a validated local worker and gateway. Its source-acquisition and model-refresh clocks are distinct. This public repository contains no private report link, account details or gateway credentials. See the [refresh guide](docs/dashboard_refresh.md) for architecture and limits.

## Reproduce the current analysis

Use Python 3.12 and the pinned requirements from the repository root:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m analysis.validate_dashboard_publication
$env:MONTGOMERY_CURRENT_SNAPSHOT = "PATH_TO_EXACT_SAVED_SEPTEMBER_11_RAW_SNAPSHOT"
$env:MONTGOMERY_CAPSTONE_OUTPUT = "PATH_TO_NEW_PRIVATE_OUTPUT"
```

Execute `notebooks_or_analysis/Notebook.ipynb` top to bottom. It checks exact accepted-source provenance, rebuilds report facts and all seven published aggregate tables, and reconciles the resulting analytical tables by hash. A later live download is a new source version, not exact reproduction. The [source guide](docs/data_sources_and_reproduction.md) documents current and historical contracts separately.

## Repository guide

- `notebooks_or_analysis/`: current executable technical fieldbook and separately labelled historical research.
- `outputs/`: current dated report and presentation, with earlier dated decks retained for provenance.
- `dashboard/` and `powerbi-redesign/`: current interactive browser and native Power BI artifacts.
- `analysis/`, `tests/` and `data/capstone-2026-09-11/`: reproducible builders, checks and accepted aggregate evidence.
- [Documentation index](docs/README.md): current methods, coverage and validation, with historical receipts separated under `docs/legacy/`.

## Prioritization method

The current 50% assigned-KSI count screen remains the active method. The report compares cumulative concentration, the SCAG corridor examples and the original 2020–2024 weighted queue. The original factors overlap and use period maxima, not road length. Current equity linkage and compatible corridor units are unavailable, so no unsupported new composite index is introduced. Historical weighting sensitivity is retained explicitly as historical evidence.

## Historical research and authorship

The preserved [historical research notebook](notebooks_or_analysis/Historical_research_2020_2024.ipynb), [hypothesis register](docs/hypothesis_register.md), [model card](docs/model_card.md) and [frozen protocol](docs/prediction_protocol.md) retain the original 2020–2024 analysis. The separate 2025 prediction fails its frozen injury-completeness gate and remains a **non-comparable later-period stress result**. It does not establish validated future road risk. The valuation proxy remains a historical appendix, not a county loss or benefit estimate. Earlier six-page Power BI, presentations and receipts remain labelled historical.

Abdulla Tarek framed the original capstone and contributed research and pandas exploration. Both the original work and this revision used substantial AI assistance. The evidence is reviewable; it does not establish independent mastery of every statistical or geospatial technique.

The project does not estimate treatment effects, crashes prevented, returns or validated future risk. Coding changes, missing passengers, small counts, proximity matching, unequal road pieces and exposure gaps remain material. New exports contain aggregates and public reference geometry, without raw crash/person identifiers or individual crash coordinates. Unchanged historical `data/sample_*.csv` files predate this revision and are not current claim sources.
