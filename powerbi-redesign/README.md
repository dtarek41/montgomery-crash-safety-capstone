# Montgomery County road safety in Power BI

**Where should a field team investigate first?** In 2020–2025, pedestrians appeared in **4.08%** of crash reports and **28.28%** of reports involving a death or suspected serious injury (KSI). Start with pedestrian crossings, then check the site and traffic volumes before selecting an intervention. The figures describe reported crashes. They cannot establish risk per trip or the effect of a treatment.

[Five-page brief](../outputs/montgomery-executive-brief.pdf) · [Source aggregates](data) · [Verification scripts](#verify-the-project-files) · [Desktop validation record](../docs/native_redesign_validation.json)

## Try the report

Download the repository and open [Montgomery.pbip](Montgomery.pbip) in Power BI Desktop with PBIP and PBIR support. Keep the report and semantic model folders together. Choose **Refresh now** if prompted. The model imports the embedded September 11, 2026 snapshot. It needs no source credentials. The Azure Maps basemap requires internet access.

Use **Ctrl+click** on the left navigation in edit mode or use the page tabs. Start with the latest source and compare these settings on **Overview**.

| Period | Road user | Crash reports | KSI reports |
| --- | --- | ---: | ---: |
| All release years, including partial 2026 | All groups | 65,961 | 1,518 |
| 2020–2025 | All groups | 59,195 | 1,351 |
| 2020–2025 | Pedestrian involved | 2,415 | 382 |

The last row gives the two numerators for the opening finding. The middle row gives the denominators. The most recent incident in this snapshot is dated September 9, 2026. The [offline browser explorer](../README.md#explore-the-dashboard) has its own refresh cycle. For the same 2020–2025 filter, the [December 20 release](../data/dashboard/official-2020-2026-20261220T182655/coverage.csv) contains 59,197 reports. The difference is two additional 2025 reports. Both extracts contain 1,351 KSI reports for these six years.

## How to read the other pages

- **Trends & seasonality** uses matching January–August windows for the 2025–2026 comparison. Later months in the partial 2026 release stay blank. The comparison ignores the local month selector.
- **People & road users** counts linked drivers and non-motorists separately from crash reports. Passenger records are unavailable. A single crash may involve several people.
- **Circumstances** and **Road & environment** keep unknown values visible. Release, period and road-user filters carry between pages. Detailed selectors apply only where the underlying data support them.
- **Vehicles & first impact** counts a report when any linked driver vehicle matches the selected region. Two vehicles in one crash can put it in two regions. Avoid summing report counts across regions. Damage counts use vehicles.
- **Network & site review** shows a screen of roads accounting for half of the assigned KSI reports alongside the official 2015–2019 network. The three fixed case cards show 2020–2025 reports and KSI reports for Bel Pre (60/3), Randolph (27/3) and Cherry Hill (8/2). They stay fixed as filters change. Randolph falls outside the cited Connecticut–Georgia corridor.
- **Methods & freshness** separates acquisition dates from the last observed incident. The frozen 2020–2024 baseline lacks some detail available in the later release.

## Verify the project files

Run both commands from the repository root using Python 3.12. They read the public files locally and need only the standard library.

```sh
python analysis/verify_powerbi_snapshot.py
python analysis/verify_powerbi_report.py
```

The [model check](../analysis/verify_powerbi_snapshot.py) compares 25 embedded tables with their CSVs, tests the keys for all 22 relationships, checks 65 measure definitions for presence and uniqueness, inspects ten scope formulas and reconciles totals across 225 filter combinations. The [report check](../analysis/verify_powerbi_report.py) inspects eight pages, 480 visual containers, field references, filter defaults, interaction targets, map bindings, eight bookmarks and the three fixed site cards.

These checks inspect saved files. To check runtime behavior, refresh in Desktop, compare the three rows above, follow a filter across pages, try a vehicle hotspot and inspect the two maps. The September Desktop review below is a separate, dated result.

## Rebuild from the repository

Run from the project root with Python 3.12 and the project's pinned analysis requirements, choosing a new output directory:

```powershell
python -m analysis.build_explorer_powerbi --release data/dashboard/historical-2020-2024 --release data/dashboard/official-2020-2026-20260911T080834 --output PATH_TO_NEW_CANDIDATE
python -m analysis.build_redesign_report --output PATH_TO_NEW_CANDIDATE
python -m analysis.build_native_live_report --project PATH_TO_NEW_CANDIDATE
```

The generators are authoritative. Verify a new candidate in Desktop before replacing a reviewed copy. Local cache/editor files are not public source inputs.

The authoring CLI flags the Category role on both Azure Maps path layers. The report binds latitude, longitude, path ID and point order. Check both layers in Desktop after a rebuild.

## September 11 verification

All 225 supported scope combinations were evaluated in the loaded Desktop model: 2,250 numerical comparisons against the generated aggregate inputs, with zero mismatches. All eight pages were rendered and reviewed, including both road-geometry maps, current case cards, the first-impact view and source dates. The Overview basemap rendered with labels; the Network capture retained road geometry on a gray basemap. Online Azure basemap availability remains environment-dependent. Source acquisition and latest-recorded date are visible on every page. See [native verification](../docs/native_redesign_validation.json).
