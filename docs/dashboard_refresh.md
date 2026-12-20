# Public explorer refresh

## Which data am I viewing?

Use the [release pointer](../data/dashboard/latest.json) for the accepted snapshot and the [workflow history](https://github.com/dtarek41/montgomery-crash-safety-capstone/actions/workflows/dashboard-refresh.yml) for subsequent attempts. The [20 December 2026 release](../data/dashboard/official-2020-2026-20261220T182655/release.json) has **69,064 reports** and **1,608 recorded KSI reports** through 16 December. Compared with the [20 September release](../data/dashboard/official-2020-2026-20260920T113407/release.json), the net changes were +2,889 and +87. These changes include revisions to earlier years. The current year is partial.

The December release was rebuilt directly from all three county tables and passed the repository's publication checks. The offline HTML stores column names once per table for the main report, road and coverage counts. It restores the original records on load. The CSV schemas and original geographic detail are unchanged.

### Why traffic controls needed a separate check

Nine scheduled attempts from 27 September through 22 November 2026 stopped at the traffic control check. The [November run](https://github.com/dtarek41/montgomery-crash-safety-capstone/actions/runs/45034145369) preserved the September release. The schedule was subsequently disabled for inactivity. The logs identify the field only, so they cannot establish which value failed.

The source can record several controls together. The original list treated every new combination as a new control. For example, two reviewed values, `Bicycle Crossing Sign` and `Stop Sign`, can appear as one label. The [validator](../analysis/dashboard_detail.py) now builds a finite set of exact pairs and triples from [29 reviewed components](../assets/dashboard/detail_categories.json). Every component occurs in the September labels. Each combination stays intact, so one report still contributes once. Names that contain commas are preserved.

Only distinct components in the source's alphabetical order, separated by a comma and space and totaling at most 120 characters, qualify. Unknown stays separate. Unrecognized components, malformed labels and unreviewed values in other fields still stop publication. The [regression tests](../tests/test_dashboard_detail.py) cover both acceptance and rejection. The weekly schedule was reactivated on December 20.

On December 20, 2026 a grouped [county incidents](https://data.montgomerycountymd.gov/d/bhju-22kf) query for 2020–2026 returned 87 normalized traffic control labels. Three were absent from September's list. Two were new combinations of known controls (`Intersection Ahead Warning Sign, Other` and `School Zone, School Zone Sign`). The third, `Flashing School Zone Signal`, had previously appeared only alongside another signal. All three now have regression tests. This field-level check is separate from validating a complete release.

### Review a rejected value privately

The public log identifies the field but omits unreviewed values. After the local acquisition step below, run this check in a private Python session from the repository root. Keep the result local. It contains category names and counts only.

```python
from analysis.core import clean_text
from analysis.dashboard_detail import CATEGORIES
from analysis.refresh_dashboard import load_private

tables, receipt = load_private("PATH_TO_PRIVATE_SOURCE")
controls = clean_text(tables["incidents"]["Traffic Control"]).str.title()
pending = controls[~controls.isin(CATEGORIES["traffic_control"])].value_counts()
pending
```

Check each new label against the county source before changing the [approved categories](../assets/dashboard/detail_categories.json). Keep the validation check active. Test a private candidate and verify its aggregate totals before resuming scheduled publication. A later download may differ from the failed snapshot.

## Schedule and publication rules

The GitHub Actions workflow `Refresh public crash explorer`, when enabled, is scheduled in `dtarek41/montgomery-crash-safety-capstone` on **Sundays at 06:17 UTC / 09:17 Bahrain**, with a manual **Run workflow** option. It uses a standard public-repository runner and the repository's temporary GitHub token; no paid hosting, external scheduler, source credentials or Power BI Service is required. GitHub schedules are best-effort and may run late or be skipped; inactive public-repository schedules can be disabled after 60 days. See [GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## What updates

Each run re-extracts the official incident, driver and non-motorist tables from 2020 through the current calendar year. It does not append blindly: full re-extraction permits corrected or removed historical records to flow into a new latest-source release. The dated September 11 notebook, presentation and analytical tables stay fixed until separately rebuilt and reviewed. Historical 2020–2024 research and associations remain frozen. Browser case cards retain explicitly dated complete 2020–2025 counts; native examples retain their historical labels. The native Power BI snapshot is rebuilt separately.

The HTML companion contains a frozen historical release and the most recent validated official release. Current years are explicitly partial; source completion time and latest incident/driver/non-motorist dates remain visible. Source completion time is acquisition time, not proof that every crash before that date has been reported. Comparing latest data with the frozen historical release can reflect source revisions as well as later incidents.

The v2 public payload is exactly eleven release files: the seven original pattern, segment-count, coverage, receipt and public reference-geometry files, plus four independently validated aggregate detail cubes for recorded context, vehicle first impact, vehicle damage and linked people. Together with `data/dashboard/latest.json` and `dashboard/montgomery-crash-explorer.html`, the publication allowlist contains thirteen paths. The frozen v1 baseline retains its original schema. Detail categories are restricted to a reviewed whitelist, and table grains, integer counts, hashes and reconciliations are checked before promotion. No raw reports, individual person rows, crash-point coordinates, source cache, notebook or native report is uploaded by this workflow. The static public road geometry retains its own historical reference vintage.

## Validation and failure behavior

1. Pinned dependencies and focused dashboard/refresh/native-data/publication tests run first.
2. Source downloads stay in the runner's temporary directory. Sorted pagination, before/after source metadata and counts, fingerprints and acquisition receipts detect changed or incomplete downloads.
3. Preparation verifies incident uniqueness, child joins, deduplication, known coding values, dates, report/person accounting and aggregate reconciliation. Unknown driver injury must not exceed the declared **15% operational publication ceiling**. This is an operational quality gate, not evidence of cross-year comparability and not the research appendix's frozen 7.137% predictive gate. All observed missingness is still disclosed.
4. Changed valid sources produce a dated candidate. Identical hashes for all three source tables retain the current release and skip the commit. The latest pointer and HTML are prepared together; a validation or build failure preserves the prior valid repository release.
5. Before publishing, an independent validator enforces the exact file allowlist, ordinary in-repository files, pointer/release hashes and acquisition time, canonical aggregate schemas and byte-identical HTML reconstruction. Unrelated changes or raw payloads fail the run.
6. Only a promoted candidate is committed and pushed to `main`. Push is not forced; concurrent changes cannot be overwritten. One workflow group serializes refresh runs.

Inspect the latest workflow result and `data/dashboard/latest.json` to determine freshness. A failed run leaves the previous valid published release available. After a failure, inspect the specific gate, fix the source or implementation, run tests, and manually rerun the workflow. Do not suppress a gate merely to publish a newer timestamp. To roll back an incorrect published release, restore the prior pointer and matching HTML together through a reviewed commit; preserve the dated release receipts for audit.

## Downloaded and native copies

The self-contained HTML works without hosting or a network connection after downloading. A downloaded file does not update itself: download it again after a successful repository refresh. The native Power BI project embeds its own dated aggregate snapshot. Desktop Refresh imports that same snapshot; it neither downloads the latest county data nor refreshes a Service report. To update the native project, explicitly rebuild it from a validated release and repeat model and visual checks.

## Local controlled run

Use private folders outside the repository for source acquisition and candidate preparation:

```powershell
python -m analysis.refresh_dashboard acquire --private-dir PATH_TO_NEW_PRIVATE_SOURCE
python -m analysis.refresh_dashboard prepare --snapshot PATH_TO_PRIVATE_SOURCE --candidate PATH_TO_NEW_PRIVATE_CANDIDATE --baseline data/dashboard/historical-2020-2024
python -m analysis.refresh_dashboard promote --candidate PATH_TO_PRIVATE_CANDIDATE --data-root data/dashboard --dashboard-output dashboard/montgomery-crash-explorer.html
python -m analysis.validate_dashboard_publication
```

Promotion is a local mutation. Use a clean, reviewed checkout before an external publication. The workflow adds `--check-git` to enforce its narrow publication scope; an unfinished wider portfolio revision will intentionally fail that narrow changed-file check.
