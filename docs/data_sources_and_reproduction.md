# Sources and reproduction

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

Then execute `notebooks_or_analysis/Notebook.ipynb` top to bottom with the source variables set. The complete pipeline also exposes `python -m analysis.expanded --source-root <original> --supplemental-root <supplemental> --evaluation-root <evaluation> --output-dir <seeded-output>`; the notebook performs the safe frozen-input seeding for a fresh folder.

Expected controls: 113,639 raw incidents; 48,878 period reports; 1,114 recorded-KSI reports; 1,185 recorded KSI people; zero orphan child keys; 2 duplicate non-motorist person rows removed; 43,019 segments; max length under 500 m; 1,107 assigned KSI; 400 KSI in disadvantaged CEI tracts, including 398 assigned to the road network.

Expanded controls: 1,131 AADT study intervals / 740 eligible; 28,060 road/name candidates; 232 fixed predictive areas; 928 pooled development area-years; Poisson selected before 2025; 2025 unknown driver injury 7.5146% versus a frozen 7.1370% limit, yielding a **Non-comparable later-period stress result**.

## Native Power BI reproduction

`powerbi/data/model_contract.json` binds 16 aggregate/reference tables by hash. `analysis.build_explorer_powerbi` builds all 225 supported release/contiguous-period/road-user combinations, 14 relationships and 39 explicit measures from the canonical explorer data. Typed TMDL import partitions embed deterministic compressed CSV bytes. `analysis.build_explorer_report` generates the six native pages. The [native instructions](../powerbi/README.md) describe first-open Refresh, navigation, map requirements and the exact rebuild commands.

All supported scope combinations matched the canonical aggregates, and all six native pages, synced slicers, local month behavior, navigation and separate map layers were inspected in Power BI Desktop. Fixed association/site populations do not inherit latest-source filters. The [dashboard receipt](dashboard_validation.json) records the bounded native checks and the two known path-layer Category false positives in the authoring validator. Native Refresh reloads a dated embedded snapshot, not the live county source.

## Limits

Project segment GeoJSONs are exploratory screens, not official HIN, validated road-risk or engineering plans. Official historic HIN reference lines retain their separate source label and period. Small counts, segmentation, proximity, aliases, absent passengers, coding changes, exposure gaps and in-sample selection matter. Conditional regression is descriptive and does not feed the score. The predictive benchmark has retrospective development evidence and a non-comparable later stress result, not validated future performance. The constant-dollar appendix values only classified recorded people, not full county crash losses.

Confirm original download/version and source terms before redistributing raw data. Reviewing aggregate results and the notebook requires no additional raw-data publication.

## Presentation authoring

The current 27-slide revision uses the original GitHub main presentation as its design authority: the same 10 × 5.625-inch canvas, original theme/masters, warm paper/brown/red palette, Vidaloka display type and question-and-pause rhythm. It contains seven native charts on slides 6, 9, 11, 12, 16, 17 and 23, plus native tables on slides 7, 19 and 26. The featured story is diagnostic; the predictive benchmark remains in the notebook's research appendix.

The evidence source is `assets/presentation/evidence.json`, bound to validated files by SHA-256. Rebuild it with `python -m analysis.slide_data --data-dir data/validated --output assets/presentation/evidence.json`. The separate historic HIN/project map is generated by `analysis.publication_maps`. Chart workbooks are embedded data snapshots, with cache/worksheet reconciliation; they are not live analysis links.

Optional deck regeneration uses `analysis/build_original_presentation.mjs` with the installed Codex presentation skill and Artifact Tool runtime. Set `SKILL_DIR`, `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON`, `MONTGOMERY_TEMPLATE` and `MONTGOMERY_SLIDE_BUILD`, then run `node analysis/build_original_presentation.mjs NEW_REVISION`. The template is hash-checked against the original 27-slide GitHub artifact; use a separate private build directory. The builder preserves the source design structure, rebuilds analytical content and runs package, layout, font and chart/table gates. `analysis/restore_presentation_fonts.py` preserves original embedded font parts and valid package content types; it does not install or guarantee activation of those fonts.

The [supplied licensed Vidaloka font](../assets/presentation/fonts/README.md) is needed for matching editable PowerPoint typography on systems where the embedded subset does not activate. Native PDF export with the font available preserves the reviewed appearance. See the [presentation receipt](presentation_validation.json) and [native compatibility notes](native-office-compatibility.md) for exact checks and limits.
