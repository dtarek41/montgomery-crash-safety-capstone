# Montgomery crash explorer design contract

Audience: a portfolio reviewer or analyst exploring recorded crash burden and candidate locations for further investigation. This is a county crash-report analysis, not an agency dashboard or forecast. Native Power BI and a downloadable offline HTML explorer share the aggregate contract. The browser view provides a full road network without a login, map-service account or external tiles.

The frozen 2020–24 release is the default and stays reproducible. A separately labelled latest source snapshot will be updated weekly once its pipeline passes. Release, year and road-user controls filter overview and network. Month is a patterns-only control: no public table links month/day/hour to a road piece. Charts show report counts or recorded KSI, never exposure-based risk.

```yaml
Design Brief:
  generated_by: powerbi-report-design
  contract_version: 1
  mode: brownfield
  design_identity:
    current_tone: large condensed narrative headlines
    current_signature: author-led claim with two charts
    tone: clear analytical workspace with Segoe UI regular body and semibold headings
    signature: compact persistent filter and metric bands above linked geography and comparisons
  theme: Montgomery Explorer
  typography: {family: Segoe UI, body_weight: 400, heading_weight: 600, sizes_px: [16, 20, 28, 40]}
  colors: {text: '#18323F', muted: '#536773', background: '#F2F5F7', surface: '#FFFFFF', reports: '#27667D', ksi: '#AD442C', official_hin: '#6655AA', selected: '#122D3B'}
  accessibility: visible keyboard focus, native labelled controls, text tables beside charts, map keyboard zoom and pan, labels plus solid versus dashed lines
  native_canvas: {width: 1920, height: 1080, margin: 32, gutter: 24, snap: 8}
  pages:
    - name: Overview
      role: landing
      archetype: Analytical
      layout_variant: B
      variant_rationale: Three global selectors leave the full width for geography and comparisons.
      layout_contract:
        canvas: {width: 1920, height: 1080, margin: 32, gutter: 24, snap: 8}
        grid: {columns: 12, rows: 12, regions: {header: [1,1,7,2], filters: [7,1,13,2], kpis: [1,2,13,4], map: [1,4,8,13], comparisons: [8,4,13,13]}}
        placements:
          - {id: page_title, region: header, kind: textbox, text: Recorded crash burden in Montgomery County}
          - {id: scope_filters, region: filters, kind: slicer, field_bindings: Release Year RoadUser}
          - {id: totals, region: kpis, kind: cardVisual, field_bindings: Reports RecordedKSI KSIShare UnknownInjuryShare}
          - {id: network, region: map, kind: azureMap, field_bindings: PublicRoadGeometry ProjectScreen OfficialHIN}
          - {id: annual_trend, region: comparisons, kind: columnChart, field_bindings: Year RecordedKSI}
          - {id: user_comparison, region: comparisons, kind: barChart, field_bindings: RoadUser RecordedKSIShare}
        space_audit: {empty_cell_pct: 0, unplaced_regions: [], largest_region: {name: map, pct_of_content: 58}, balance_rationale: Geometry is the main exploration surface; two comparisons explain population context.}
    - name: Network
      role: detail
      archetype: Analytical
      layout_variant: B
      variant_rationale: Full line geometry and a sortable searchable piece table require a wide map.
      layout_contract: {inherit: Overview, replacements: {comparisons: ranked searchable road-piece table, kpis: assigned KSI selected pieces selected miles tie range}}
    - name: Patterns
      role: detail
      archetype: Comparative
      layout_variant: C
      variant_rationale: Local month weekday and hour patterns need side-by-side distributions and a heatmap.
      layout_contract: {inherit: Overview, replacements: {map: weekday by hour recorded KSI heatmap, comparisons: month and annual counts, filters: global selectors plus pattern-only month}}
    - name: Site review
      role: detail
      archetype: Narrative
      layout_variant: B
      variant_rationale: Three dated qualitative site examples require evidence text and explicit scope.
      layout_contract: {inherit: Overview, replacements: {map: case evidence, comparisons: review and monitoring actions, filters: historical case scope label}}
    - name: Associations
      role: diagnostic
      archetype: Comparative
      layout_variant: B
      variant_rationale: Fixed historical model populations require an odds-ratio chart beside reference groups and uncertainty intervals.
      layout_contract: {inherit: Overview, replacements: {map: conditional association chart, comparisons: reference and interval table, filters: historical analysis population and comparison family}}
    - name: Methods and coverage
      role: detail
      archetype: Analytical
      layout_variant: C
      variant_rationale: Definitions source version and per-year missingness need an auditable table.
      layout_contract: {inherit: Overview, replacements: {map: source definitions and limitations, comparisons: coverage table, kpis: source dates and validation state}}
```

Prototype gate: render the full-size real-data overview, inspect readable text, geometry, control positions and values, then extend the same family to the remaining pages. User authorized internal acceptance without another confirmation. Final checks cover each page, year/user changes, reset, map zoom/pan, layer toggles, road selection, empty patterns, keyboard controls, small screens and offline downloaded use. Every map has a count table alternative. Changes to filters must not leave stale titles or metrics. Selected road details do not silently change the global population denominator.

Native controls use release, contiguous year window and road-user group. Exact observed screens are precomputed for every supported combination and reconciled with the companion's runtime calculation. Years, months, weekdays and hours are axes or local timing controls, never global scope selectors. The native Associations page preserves fixed historical diagnostic models; the companion links to the same documented analysis. No featured predictive ML page is included.
