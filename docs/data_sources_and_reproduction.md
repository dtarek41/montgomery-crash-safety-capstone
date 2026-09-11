# Sources and reproduction

## Current September 11, 2026 analysis

The main executed notebook is `notebooks_or_analysis/Notebook.ipynb`. It binds `data/dashboard/official-2020-2026-20260911T080834` and produces `data/capstone-2026-09-11`. Its main population is complete 2020–2025: 59,195 reports, 1,351 recorded KSI reports and 1,435 recorded KSI people. Provisional 2026 contains 6,766 reports and 167 KSI reports through September 9; matched-year comparisons use January–August in both years.

Set `MONTGOMERY_CURRENT_SNAPSHOT` to the exact saved raw acquisition folder and `MONTGOMERY_CAPSTONE_OUTPUT` to a new private output folder. The raw manifest, table data, metadata and acquisition receipt must match the accepted release. `analysis.capstone_analysis.run` checks provenance and reconstructed population before comparing all seven rebuilt aggregate tables semantically. It then computes the nine-objective analytical outputs and exact table hashes. The notebook runs the module and displays the evidence; saved outputs contain no raw-source paths. Current downloads cannot silently substitute for the pinned source.

The main transformations are report/person reconciliation; annual and matched-month comparisons; mutually exclusive report involvement; independent context summaries; vehicle-grain first impact and damage; supported year × road-user lighting standardization with minimum 20 reports per condition; 50/100/150 m nearest-road screens crossed with 40/50/60% targets and equal-count tie bounds; plan-era HIN proximity; and fixed case counts linked to dated documentary evidence. None establishes exposure-adjusted risk or treatment effects.

`docs/capstone_documentary_evidence.json` records 12 purposively selected action/project statements from official County, SHA and FHWA sources, including document dates, pages, delivery stages, owners, applicability and limits. Single coding was followed by independent source review. No interviews, representative theme-frequency claims or inter-rater statistic are invented. January 2023 HIN item/data dates differ from the March 2023 layer-edit date; current retrieval does not prove a newly adopted network.

`docs/notebook_validation.json` binds the 68-cell notebook, its 25 executed code cells, zero saved errors and seven aggregate reconciliations. [Objective coverage](objective_coverage.md) distinguishes fixed analytical outputs from interactive dashboard features.


### Report and presentation builds

`analysis/build_capstone_notebook.py` authors the current fieldbook. After executing all cells against the exact accepted source, run `python -m analysis.export_capstone_report` to generate `outputs/montgomery-technical-report-2026-09-11.html`. It embeds all 14 figures and uses no external JavaScript or font/CDN dependencies. Its public repository links remain usable when downloaded separately. Notebook Markdown remains readable on GitHub, which may strip custom HTML styling.

`analysis/build_capstone_presentation.mjs` consumes the same hash-verified analytical tables, documentary codebook and `analysis/presentation_story.json` evidence contract. It writes a fresh private candidate, slide manifest, chart-encoding receipts and source-link map, then validates the 43-slide PPTX and renders every page. The current design and native PDF/preview reproduction steps are documented under Presentation authoring below. Dashboard refresh does not rebuild the presentation.

The current prioritization remains a 50% cumulative count screen with distance, target and tie sensitivity. The fieldbook separately documents the historical normalized weighted score, its 4/9/8 top-ten overlaps, the SCAG training examples and unavailable current factors. Neither the video nor the historical queue supplies verified current equity linkage or approved County weighting.

## Retained historical reproduction contract

The sections below describe `notebooks_or_analysis/Historical_research_2020_2024.ipynb` and its original sources. They are preserved for audit and are not the current notebook input contract.

Descriptive period: January 1, 2020 through December 31, 2024. The fixed historical extracts have `20250802` in their names; their original retrieval timestamp is not independently recorded. A separately acquired official snapshot supports the 2025 predictive stress evaluation. These populations remain separate; current documentation does not replace the historical extracts. The explorer also includes an independently acquired 2020–2026 latest-source release, with 2026 clearly partial; see the [refresh guide](dashboard_refresh.md).

## Input contract

Pass one root folder containing all of the following. Missing inputs fail explicitly.

```text
Datasets/
  Crash_Reporting_-_Incidents_Data_20250802.csv
  Crash_Reporting_-_Drivers_Data_20250802.csv
  Crash_Reporting_-_Non-Motorists_Data_20250802.csv
final/raw_data/
  shapefile of county/tl_2024_24031_roads.shp
  shapefile of county/tl_2024_24031_roads.shx
  shapefile of county/tl_2024_24031_roads.dbf
  shapefile of county/tl_2024_24031_roads.prj
  shapefile of county/tl_2024_24031_roads.cpg
  CEI/Community_Equity_Index_(CEI).geojson
```

SHA-256 fingerprints and source row counts are in `data/validated/input_manifest.json`. Newly downloaded live extracts generally differ; do not describe their results as reproduction of this fixed snapshot. The historical public `sample_*.csv` files were independently selected and are illustrative only. They retain record identifiers and coordinates from the existing repository. Privacy statements about the new validated exports do not describe these unchanged historical samples.

| Source | Grain and use | Documentation |
|---|---|---|
| County incidents | Unique report; denominator, date, reported context | [Dataset catalog and joins](https://catalog.data.gov/dataset/crash-reporting-incidents-data) |
| County drivers/non-motorists | Person record; aggregate to report before joining | Same county crash-reporting dataset family |
| Census TIGER 2024 roads, county 24031 | Road geometry and aliases; MTFCC S1100/S1200/S1400/S1630 | [TIGER/Line](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html) |
| Montgomery CEI | Tracts; exact categorical disadvantage labels | [Planning department CEI](https://montgomeryplanning.org/planning/equity-agenda-for-planning/community-equity-index-analysis/) |
| MDOT historical AADT points | Original station-year input; excluded from score | [MDOT GIS data](https://www.roads.maryland.gov/mdotsha/pages/index.aspx?PageId=838) |
| Official MDOT AADT and maintenance intervals | Measured route intervals; selected-road coverage and authority checks, no countywide exposure ranking | Exact service URLs, retrieval receipts and hashes in `supplemental_source_manifest.json` |
| Official County HIN | 88 historic reference features, based on 2015–19; a separate source population from the project screen | County acquisition receipt in `supplemental_source_manifest.json` |
| Official delivery documents | Dated, claim-level project and governance evidence | [Delivery evidence and page citations](delivery_evidence.md) |
| Official 2025 crash-reporting snapshot | Later report/person tables acquired after the frozen design; 2025 gate fails | `prediction_2025_source_manifest.json` and [model card](model_card.md) |
| USDOT 2022 BCA | Table A-1 KABCO person proxy, constant 2020 USD; appendix only | [Guidance, page 35](https://www.transportation.gov/sites/dot.gov/files/2022-03/Benefit%20Cost%20Analysis%20Guidance%202022%20Update%20%28Final%29.pdf) |

The [county FY24 report](https://assets.montgomerycountymd.gov/files/FY24_Vision_Zero_Annual_Report.pdf) documents the January 2024 ACRS change. This project does not reproduce all official Vision Zero filters or casualty definitions.

## Transformation sequence

1. Validate incident uniqueness/dates and select complete years.
2. Check child report coverage, deduplicate report/person keys and reject contradictory severities. Aggregate each person table before one-to-one report joins.
3. Define recorded KSI from linked fatal/serious driver/non-motorist injuries. Preserve Unknown and distinguish known-negative from positive officer-recorded behavior states.
4. Harmonize explicit equivalent lighting/route labels. Do not infer missing intersections or municipalities; report coding coverage by year.
5. Select stated motor-road classes, normalize reversed geometry, dissolve coincident aliases, and cut resulting parts to ≤500 m in EPSG:6487 metres. Parts have unequal lengths. Union nodes do not prove at-grade intersections; distinct parallel carriageways remain.
6. Assign each crash to one nearest segment within 150 m; ties use segment ID. Reuse assignments and report 50/100/150 m sensitivity.
7. Rank recorded count burden with segment-ID ties for exploratory 50%/65% labels. Show shortest/longest equal-count tie alternatives. Compare explicit policy-weighted shortlist scenarios.
8. Decompose annual changes and compare descriptive conditional odds using tract-clustered uncertainty and three documented sensitivity populations.
9. Audit official measured-road AADT/maintenance coverage before candidate matching; crosswalk reviewed candidates against exact historic HIN geometry and dated delivery evidence.
10. Reproduce the frozen tract-year prediction backtests, development-only selection and separate 2025 evaluation. Preserve the failed comparability gate in all later-period metrics.
11. Export the 73-file aggregate allowlist, reference geometry, fingerprints, parameters and versions. Produce figures from those exports. No raw crash/person identifiers or individual crash coordinates are exported.

## Running and validation

Use Python 3.12 and the pinned `requirements.txt`. The notebook runs the same modules, not a second independent implementation. Unit tests exercise failure modes, while the aggregate validator independently recalculates high-impact formulas and checks provenance, population, metric and privacy controls.

The notebook requires three explicit local source variables: `MONTGOMERY_SOURCE_ROOT` for the tree above, `MONTGOMERY_SUPPLEMENTAL_ROOT` for the exact saved official road snapshots, and `MONTGOMERY_EVALUATION_ROOT` for the exact saved 2025 crash snapshot. Optional `MONTGOMERY_OUTPUT_DIR` and `MONTGOMERY_FIGURE_DIR` permit reproduction outside the repository. Paths are not printed into the public notebook. Missing or changed sources fail; no sample or live-download fallback is used.

The supplemental root contains `mdot-v2/aadt_segments`, `mdot-v2/maintenance_responsibility`, `mdot-v2/roadway_routes` and `county/official_hin_2015_19`. Each includes its acquisition receipt and `county_features.esri.json`; filenames and hashes are checked against the receipt. The later-evaluation root contains the incident/driver/non-motorist JSON snapshots, their metadata and `evaluation_acquisition_manifest.json`. Exact retrieval details are retained in the public source manifests. A fresh download can change records and is a new evaluation, not byte-for-byte reproduction.

For a fresh output folder, the notebook copies only the versioned frozen contract, integrity receipts, fixed tract geometry and development inputs from the public aggregate package before rebuilding. The development panel was independently reproduced from the original source set when its integrity receipt was bound. Frozen input, protocol, code and runtime checks precede prediction execution. Receipt timestamps are explained in the [model card](model_card.md); they are not all preregistration timestamps.

From the repository root:

```powershell
python -m pytest -q
python -m analysis.validate_expanded --data-dir data/validated
```

Then execute `notebooks_or_analysis/Historical_research_2020_2024.ipynb` top to bottom with the source variables set. The complete pipeline also exposes `python -m analysis.expanded --source-root <original> --supplemental-root <supplemental> --evaluation-root <evaluation> --output-dir <seeded-output>`; the notebook performs the safe frozen-input seeding for a fresh folder.

Expected controls: 113,639 raw incidents; 48,878 period reports; 1,114 recorded-KSI reports; 1,185 recorded KSI people; zero orphan child keys; 2 duplicate non-motorist person rows removed; 43,019 segments; max length under 500 m; 1,107 assigned KSI; 400 KSI in disadvantaged CEI tracts, including 398 assigned to the road network.

Expanded controls: 1,131 AADT study intervals / 740 eligible; 28,060 road/name candidates; 232 fixed predictive areas; 928 pooled development area-years; Poisson selected before 2025; 2025 unknown driver injury 7.5146% versus a frozen 7.1370% limit, yielding a **Non-comparable later-period stress result**.

## Native Power BI reproduction

The current eight-page project is `powerbi-redesign`. Its hash-bound `data/model_contract.json` contains 25 aggregate/reference tables and 22 relationships. The generated model includes 65 measures after the native car-image upgrade, covering 225 supported release/contiguous-period/road-user combinations. Typed TMDL partitions embed deterministic compressed aggregate CSV bytes. Rebuild using `analysis.build_explorer_powerbi`, `analysis.build_redesign_report` and `analysis.build_native_live_report`, in that order; see the [native instructions](../powerbi-redesign/README.md).

The current public native snapshot is September 11. Desktop Refresh reloads its embedded data; the owner's private connected report has a separate validated-worker/gateway route. The obsolete six-page project remains in Git history. Its eight required build seeds are retained under `analysis/templates/native-pbir-scaffold`; current builders use these small templates directly. Actual model totals and rendered pages must be verified after a rebuild, including the two documented Azure Maps Category-role CLI diagnostics.

## Limits

Project segment GeoJSONs are exploratory screens, not official HIN, validated road-risk or engineering plans. Official historic HIN reference lines retain their separate source label and period. Small counts, segmentation, proximity, aliases, absent passengers, coding changes, exposure gaps and in-sample selection matter. Conditional regression is descriptive and does not feed the score. The predictive benchmark has retrospective development evidence and a non-comparable later stress result, not validated future performance. The constant-dollar appendix values only classified recorded people, not full county crash losses.

Confirm original download/version and source terms before redistributing raw data. Reviewing aggregate results and the notebook requires no additional raw-data publication.

## Presentation authoring

The current 43-slide deck uses `analysis/build_capstone_presentation.mjs`, the evidence contract in `analysis/presentation_story.json`, the existing aggregate release and two existing map images. The approved Slides Enhancer design uses Segoe UI, white and dark ink with red/blue emphasis, eight native charts with embedded workbooks, ten native tables and two editable evidence diagrams. The generated slide manifest is published as [the claim matrix](capstone_claim_matrix.json). Source counts, periods, grains and limitations remain unchanged.

The published PPTX/PDF are the exact user-approved files. A separate rebuild of the portable source reproduced all 43 approved PowerPoint renders. The native PDF retains text and vectors; its thirteen authored source links and 43 named bookmarks were added alongside 43 generic native bookmarks (86 total) without changing page content or text. The portable exporter below emits one set of 43 named bookmarks. See [the validation receipt](presentation_validation.json) and [native compatibility scope](native-office-compatibility.md).

Use the separate presentation artifact runtime, tested with `@oai/artifact-tool` 2.8.59, its matching presentation toolkit, Node.js, Python with lxml/pypdf/Pillow, installed Segoe UI and Microsoft PowerPoint 16.0 on Windows. These authoring dependencies are separate from the analytical `requirements.txt` environment. Set `SKILL_DIR` to the toolkit directory and `RUNTIME_PYTHON`, `RUNTIME_NODE_MODULES`, `RUNTIME_NODE` to that runtime. Set `CAPSTONE_BUILD` to a **new directory outside the repository**; the builder refuses an existing directory or a repository destination.

```powershell
& $env:RUNTIME_NODE analysis/build_capstone_presentation.mjs
& ./analysis/export_capstone_native.ps1 -DeckPath "$env:CAPSTONE_BUILD/final/montgomery-crash-safety-2026-09-11.pptx" -QaDirectory "$env:CAPSTONE_BUILD/native" -PdfPath "$env:CAPSTONE_BUILD/native.pdf"
& $env:RUNTIME_PYTHON -m analysis.export_capstone_pdf --build-dir $env:CAPSTONE_BUILD --native-pdf "$env:CAPSTONE_BUILD/native.pdf" --output "$env:CAPSTONE_BUILD/final/montgomery-crash-safety-2026-09-11.pdf"
```

The native script opens the candidate read-only, exports all slides and tests chart resizing/series-name editing and a table-cell edit on a disposable copy. It closes only its own presentations and verifies the candidate hash remains unchanged. The PDF finalizer requires a native PDF, rebuilds the title bookmarks and verifies every content stream, extracted text page and source-link destination. There is no raster-PDF fallback.

For the offline preview, render the final PDF at 1920 × 1080 using Poppler, naming the pages `slide-01.png` through `slide-43.png` in a private render directory. For example, with `PDFTOPPM` set to that executable:

```powershell
New-Item -ItemType Directory -Path "$env:CAPSTONE_BUILD/pdf-renders"
& $env:PDFTOPPM -png -scale-to-x 1920 -scale-to-y 1080 "$env:CAPSTONE_BUILD/final/montgomery-crash-safety-2026-09-11.pdf" "$env:CAPSTONE_BUILD/pdf-renders/slide"
& $env:RUNTIME_PYTHON -m analysis.export_capstone_preview --build-dir $env:CAPSTONE_BUILD --render-dir "$env:CAPSTONE_BUILD/pdf-renders" --output "$env:CAPSTONE_BUILD/final/montgomery-crash-safety-2026-09-11.html"
```

Review all pages and source links before promoting a new candidate. Native export timestamps can change binary hashes even when rendered pages are identical. Canonical outputs are not overwritten by the build; promotion requires a separately reviewed replacement. Keep the preview beside the canonical PPTX/PDF for its file links to work. The HTML embeds all page images and requires no external scripts or fonts.

Superseded decks and original-theme builders remain in ordinary Git history. The current tree contains one presentation release and its build dependencies.
