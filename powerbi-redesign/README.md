# Montgomery Road Safety — approved eight-page native redesign

Open `Montgomery.pbip` in a Power BI Desktop version that supports PBIP/PBIR. Keep `Montgomery.Report` and `Montgomery.SemanticModel` beside it. On first open, choose **Refresh now** if prompted. The import reads the embedded, verified aggregate snapshot; no private data directory, source credentials, paid custom visual or plugin is required. Azure Maps requires internet access and a supported Power BI environment for the basemap. The browser companion provides an offline road map.

The eight pages cover Overview, Trends & seasonality, People & road users, Circumstances, Vehicles & first impact, Road & environment, Network & site review, and Methods & freshness. In Desktop edit mode use **Ctrl+click** on the left navigation, or use the bottom page tabs.

Default scope: Latest source / All release years / All groups. This snapshot contains **65,961 crash reports and 1,518 recorded KSI reports**, with the latest recorded date **9 September 2026**. The current year and September are partial; later months in a 2026-only view are unavailable rather than observed zero. A recorded cutoff does not guarantee completeness. The frozen 2020–24 release remains selectable, and missing detail there is explicitly unavailable.

Global release, year window and road-user controls synchronize across pages. Month/time measure, person lighting, circumstance/status/count measure, environmental condition/category and impact region remain local to compatible views. Reports and people have different denominators. Passengers are unavailable. Unknown categories stay separate from negative findings. The matched Jan–Aug 2025/2026 comparison ignores the local month selector.

The first-impact illustration uses native region buttons beside the car. Reports qualify if any linked driver vehicle matches a named region, and regional report counts overlap. All locations includes all reports, even without a linked driver. Damage counts driver vehicles. Mappable coverage retains all linked driver vehicles in the global scope.

The native network map and road selector show the selected project 50% screen, plus the separately selected fixed official 2015–19 HIN. The browser companion additionally contains all 43,019 reference pieces, all-road search, CSV export, line selection, pan/zoom, and direct car-region interaction. Three dated native site cards show fixed complete 2020–2025 counts: Bel Pre 60/3, Randolph 27/3 and Cherry Hill 8/2 reports/KSI. They ignore global filters and use documentary status through March 2026. Randolph is outside the cited Connecticut–Georgia corridor and cannot inherit that corridor's delivery status. Historical case tables remain audit inputs. No exposure-adjusted risk, causal effect or prediction is claimed.

The model contains 25 tables, 22 one-way relationships, 65 explicit measures, and all 225 supported scope combinations. It uses embedded compressed CSV bytes and a relative model reference. The adjacent `data` folder supplies auditable aggregate inputs. Desktop Refresh reloads this dated snapshot; weekly browser refresh does not update this native file or publish to Power BI Service.

## Rebuild from the repository

Run from the project root with Python 3.12 and the project's pinned analysis requirements, choosing a new output directory:

```powershell
python -m analysis.build_explorer_powerbi --release data/dashboard/historical-2020-2024 --release data/dashboard/official-2020-2026-20260911T080834 --output PATH_TO_NEW_CANDIDATE
python -m analysis.build_redesign_report --output PATH_TO_NEW_CANDIDATE
python -m analysis.build_native_live_report --project PATH_TO_NEW_CANDIDATE
```

The generators are authoritative. Verify a new candidate in Desktop before replacing a reviewed copy. Local cache/editor files are not public source inputs.

The authoring CLI reports two Category-role errors for the two Azure Maps path layers. These are the same documented tool limitation as the accepted baseline: path visuals use latitude, longitude, path ID and point order. Their actual native rendering and map behavior must be checked in Desktop. No other authoring diagnostic is accepted without review.

## September 11 verification

All 225 supported scope combinations were evaluated in the loaded Desktop model: 2,250 numerical comparisons against the generated aggregate inputs, with zero mismatches. All eight pages were rendered and reviewed, including both road-geometry maps, current case cards, the first-impact view and source dates. The Overview basemap rendered with labels; the Network capture retained road geometry on a gray basemap. Online Azure basemap availability remains environment-dependent. Source acquisition and latest-recorded date are visible on every page. See [native verification](../docs/native_redesign_validation.json).
