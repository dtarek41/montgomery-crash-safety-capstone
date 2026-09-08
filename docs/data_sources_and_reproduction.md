# Sources and reproduction

Period: January 1, 2020 through December 31, 2024. Files are fixed historical extracts with `20250802` in their names; their original retrieval timestamp is not independently recorded. Current documentation does not replace those extracts.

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

SHA-256 fingerprints and source row counts are in `data/validated/input_manifest.json`. Newly downloaded live extracts generally differ; do not describe their results as reproduction of this fixed snapshot. The public `sample_*.csv` files were independently selected and are illustrative only.

| Source | Grain and use | Documentation |
|---|---|---|
| County incidents | Unique report; denominator, date, reported context | [Dataset catalog and joins](https://catalog.data.gov/dataset/crash-reporting-incidents-data) |
| County drivers/non-motorists | Person record; aggregate to report before joining | Same county crash-reporting dataset family |
| Census TIGER 2024 roads, county 24031 | Road geometry and aliases; MTFCC S1100/S1200/S1400/S1630 | [TIGER/Line](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html) |
| Montgomery CEI | Tracts; exact categorical disadvantage labels | [Planning department CEI](https://montgomeryplanning.org/planning/equity-agenda-for-planning/community-equity-index-analysis/) |
| MDOT historical AADT points | Station-year volume; inspected but excluded from score | [MDOT GIS data](https://www.roads.maryland.gov/mdotsha/pages/index.aspx?PageId=838) |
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
8. Export aggregates, segment geometry, fingerprints, parameters and versions. Produce figures from those exports. No raw crash/person identifiers are exported.

## Running and validation

Use Python 3.12 and `requirements.txt`; commands are in the README. The executed notebook runs the same modules, not a second independent implementation. The output validator compares high-impact results with separately recalculated raw-source controls. Unit tests exercise the original failure modes.

Expected controls: 113,639 raw incidents; 48,878 period reports; 1,114 recorded-KSI reports; 1,185 recorded KSI people; zero orphan child keys; 2 duplicate non-motorist person rows removed; 43,019 segments; max length under 500 m; 1,107 assigned KSI; 400 KSI in disadvantaged CEI tracts, including 398 assigned to the road network.

## Limits

GeoJSONs are exploratory screens, not official HIN, validated road-risk or engineering plans. Small counts, segmentation, proximity, aliases, absent passengers, coding changes, exposure gaps and in-sample selection matter. The regression is descriptive and does not feed the score. The constant-dollar appendix values only classified recorded people, not full county crash losses.

Confirm original download/version and source terms before redistributing raw data. Reviewing aggregate results and the notebook requires no additional raw-data publication.

## Presentation authoring

The editable PPTX is self-contained, including embedded chart data snapshots. Optional visual regeneration uses `analysis/build_presentation.mjs` with the installed Codex presentation skill and artifact runtime. Set `PRESENTATIONS_SKILL_DIR`, `RUNTIME_NODE_MODULES` and `PYTHON_EXECUTABLE`, and make `@oai/artifact-tool` resolvable to Node. Run `node analysis/build_presentation.mjs montgomery review1` from the repo after analytical preparation. A new version name is required to avoid overwriting validation receipts. This is a design reproduction dependency, separate from the Python analysis. Native Office compatibility was tested on temporary copies in Office 16.0.20326.20132; see [the compatibility record](native-office-compatibility.md) for scope and limits.
