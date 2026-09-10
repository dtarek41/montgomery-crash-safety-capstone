# Montgomery crash explorer — Power BI Desktop

Download or clone the entire repository, then open `powerbi/Montgomery.pbip` in a current Power BI Desktop that supports PBIP/PBIR. Keep the sibling report and semantic-model folders together. On first open, click **Refresh now** to load the embedded aggregate snapshot. This requires no private source folder or source credentials. Azure Maps needs a supported signed-in Power BI environment and internet access for its basemap.

The six pages are Overview, Network, Patterns, Associations, Site review and Methods. The first three and Methods share the source release, contiguous year window and road-user filters. Associations and Site review retain fixed 2020–2024 evidence; their population is shown on-page. A month choice on Patterns affects timing charts only. In Desktop edit mode, use Ctrl+click on a header navigation button (or focus it and press Ctrl+Enter).

The saved default is Historical baseline 2020–24 / All release years / All groups / Project observed screen, on Overview. The latest embedded release is `official-2020-2026-20260910T140701`; 2026 is partial and provisional. Desktop Refresh reloads these embedded bytes. The weekly repository workflow updates the separate HTML companion; it does not update this native snapshot or a Power BI Service report.

The model has 16 tables, 14 single-direction relationships, 39 explicit measures and 225 supported filter combinations. All 225 combinations were compared with canonical aggregate calculations. Map geometry is public road reference geography, with 1,335 ever-KSI candidate pieces and 88 separate official historic HIN features; no crash-point coordinates are included. The offline HTML companion includes the full 43,019-piece reference network.

See [dashboard verification](../docs/dashboard_validation.json), [page renders](_qa) and [refresh boundaries](../docs/dashboard_refresh.md). The PBIR authoring validator reports two Category-binding errors for the two Azure Maps path layers. These are documented tool false positives: the native visual correctly uses latitude, longitude, path ID and point order without Category. Native path rendering, bounds, independent layer changes and filters passed.

## Rebuild a separate candidate

From the repository root, using Python 3.12 and the pinned requirements:

```powershell
python -m analysis.build_explorer_powerbi --release data/dashboard/historical-2020-2024 --release data/dashboard/official-2020-2026-20260910T140701 --output PATH_TO_NEW_CANDIDATE
python -m analysis.build_explorer_report --output PATH_TO_NEW_CANDIDATE
```

The dated release above reproduces this snapshot. Choose a later validated release explicitly for a new native revision. Generated model/report files are maintained through these generators. Open, refresh and visually verify a rebuilt candidate before replacing the reviewed project. Local `.pbi` caches and personal editor state are excluded from publication.
