# Montgomery crash safety: evidence for the next site review

An independent portfolio analysis connecting recorded crash harm to location review. It combines a reproducible Python notebook, diagnostic associations, geographic screening, dated delivery evidence, a six-page Power BI report and a shareable offline explorer.

The historical analysis and presentation use a fixed **2020–2024** population. The explorer also offers a separately labelled current source, including **partial 2026**. The official historic High Injury Network (HIN) uses its own **2015–2019** population.

## Explore the evidence

| Artifact | What it contains |
|---|---|
| [Download the interactive explorer](https://raw.githubusercontent.com/dtarek41/montgomery-crash-safety-capstone/main/dashboard/montgomery-crash-explorer.html) | Save the HTML file and open it in a desktop browser. Release, year and road-user filters; public road maps; timing patterns; road search and CSV export; fixed site-review cases. Works offline after download. |
| [Native Power BI project](powerbi/Montgomery.pbip) | Overview, Network, Patterns, Associations, Site review and Methods. Open the whole `powerbi` folder in Power BI Desktop; [instructions and verification](powerbi/README.md). |
| [Editable presentation](outputs/montgomery-crash-safety-2026-09-10.pptx) / [PDF](outputs/montgomery-crash-safety-2026-09-10.pdf) | 27 slides retaining the original warm colors, serif display type and question-and-pause sequence; seven native charts and three native tables. The [Vidaloka font](assets/presentation/fonts/Vidaloka-Regular.ttf) is supplied for matching PowerPoint typography; the PDF preserves its appearance. |
| [Executed notebook](notebooks_or_analysis/Notebook.ipynb) | Preparation, hypotheses, descriptive and conditional analysis, geographic checks, policy sensitivity and delivery context; retained research appendices follow the main analysis. |
| [Hypothesis register](docs/hypothesis_register.md) / [source guide](docs/data_sources_and_reproduction.md) | Tested claims, counting rules, uncertainty, source hashes and reproduction limits. |

## Findings that guide review

- **48,878 historical crash reports** include **1,114 reports with recorded fatal or serious driver/non-motorist injury (KSI)** and **1,185 recorded KSI people**. Passenger outcomes are unavailable, so these are incomplete recorded outcomes.
- Pedestrian involvement appears in **4% of reports and 27% of recorded KSI reports**. Conditional pedestrian odds are higher in the documented sensitivity populations. These are associations among recorded reports, not per-trip risk or treatment effects.
- The deterministic 50% project screen contains **554 of 1,107 assigned KSI reports on 464 road pieces and 57.6 geometric miles**. Equal-count tie choices change the same-burden selection to **28.1–88.5 miles**. Exact membership requires caution.
- Traffic-reference eligibility, matching and coverage gaps prevent a defensible countywide exposure-risk ranking. Bel Pre and Randolph persist across four policy-weight scenarios, but exact candidate geography and project applicability still require verification.

![Recorded reports and KSI by year](assets/validated/annual.png)

The latest explorer snapshot was acquired on **10 September 2026**, with incident records through **2 September 2026**. It contains **65,794 reports and 1,511 recorded KSI reports** across 2020–2026. The partial 2026 subset contains **6,599 reports and 160 recorded KSI reports**. Current-source revisions can change past years, so the latest release and historical baseline are not interchangeable. Inspect the explorer's Methods page and [release receipt](data/dashboard/latest.json) for the exact acquisition and cutoff.

## Updates and verification

The [weekly GitHub Actions workflow](.github/workflows/dashboard-refresh.yml) acquires the public source, validates it privately, and publishes only aggregate tables, public reference geometry, a release receipt and the rebuilt HTML explorer. Invalid or unchanged candidates do not replace the current valid release. The [refresh guide](docs/dashboard_refresh.md) explains the schedule, safeguards and recovery.

**Downloaded HTML files and the native Power BI project are dated snapshots.** Obtain a new HTML download after a repository update. Power BI Desktop Refresh reloads its embedded snapshot; this workflow does not refresh a Desktop session or a Power BI Service report.

Native verification covers all six rendered pages, all 225 supported release/year-window/road-user combinations against canonical calculations, and synchronized filters, local month selection, page navigation and map-layer switching. The companion also passed browser interaction, mobile-layout, offline and exact CSV-export checks. See the [dashboard QA record](docs/dashboard_validation.json).

## Reproduce the historical analysis

Use Python 3.12 and the pinned requirements from the repository root:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m analysis.validate_expanded --data-dir data/validated
python -m analysis.validate_dashboard_publication
```

Set the three source variables before executing the notebook from top to bottom:

```powershell
$env:MONTGOMERY_SOURCE_ROOT = "PATH_TO_FIXED_ORIGINAL_CAPSTONE"
$env:MONTGOMERY_SUPPLEMENTAL_ROOT = "PATH_TO_EXACT_SAVED_ROAD_SNAPSHOTS"
$env:MONTGOMERY_EVALUATION_ROOT = "PATH_TO_EXACT_SAVED_2025_SNAPSHOT"
```

The [source guide](docs/data_sources_and_reproduction.md) defines these folder contracts. Missing or changed sources fail explicitly. Current downloads and independently selected public samples cannot reproduce the frozen population. The verified notebook has 35 cells, including 16 executed code cells with no saved errors; [its receipt](docs/notebook_validation.json) distinguishes rebuilt outputs from frozen inputs.

## Retained research appendices

The tract-year predictive experiment remains available for audit in the notebook, [model card](docs/model_card.md) and [frozen protocol](docs/prediction_protocol.md). Its separate 2025 evaluation fails the frozen injury-completeness gate and remains a **non-comparable later-period stress result**. It is excluded from the featured dashboard and presentation and does not establish validated future road risk. The historical valuation proxy is also an appendix, not a county loss or project-benefit estimate.

## Scope and authorship

Abdulla Tarek framed the original capstone and contributed research and pandas exploration. Both the original implementation and this revision used substantial AI assistance. The work and its evidence are reviewable; they do not establish independent mastery of every statistical or geospatial technique.

The project does not estimate treatment effects, crashes prevented, investment returns or validated future road risk. Coding changes, unavailable passengers, small counts, proximity matching, unequal road pieces and exposure gaps remain material. CEI describes area context, not a person's characteristics. The [dated delivery crosswalk](docs/delivery_evidence.md) distinguishes road-name proximity from verified project applicability.

New validated exports and dashboards contain aggregates and public reference geography, without raw crash/person identifiers or individual crash coordinates. Unchanged historical `data/sample_*.csv` files predate this revision and retain their original record-level fields; they are not current claim sources. Earlier presentations and receipts under `deliverables`, `outputs/legacy`, `docs/legacy` and `data/legacy` remain historical.
