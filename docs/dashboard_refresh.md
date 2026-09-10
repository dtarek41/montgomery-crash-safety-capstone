# Public explorer refresh

The GitHub Actions workflow `Refresh public crash explorer` runs in `dtarek41/montgomery-crash-safety-capstone` on **Sundays at 06:17 UTC / 09:17 Bahrain**, with a manual **Run workflow** option. It uses a standard public-repository runner and the repository's temporary GitHub token; no paid hosting, external scheduler, source credentials or Power BI Service is required. GitHub schedules are best-effort and may run late or be skipped; inactive public-repository schedules can be disabled after 60 days. See [GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## What updates

Each run re-extracts the official incident, driver and non-motorist tables from 2020 through the current calendar year. It does not append blindly: full re-extraction permits corrected or removed historical records to flow into a new latest-source release. The historical 2020–2024 analysis, notebook outputs, slides, fixed associations, site cases and native Power BI snapshot stay frozen.

The HTML companion contains a frozen historical release and the most recent validated official release. Current years are explicitly partial; source completion time and latest incident/driver/non-motorist dates remain visible. Source completion time is acquisition time, not proof that every crash before that date has been reported. Comparing latest data with the frozen historical release can reflect source revisions as well as later incidents.

The published payload is exactly seven release files—patterns, segment counts, coverage, release receipt and public reference geometry—plus `data/dashboard/latest.json` and `dashboard/montgomery-crash-explorer.html`. No raw reports, person rows, crash-point coordinates, source cache, notebook or native report is uploaded by this workflow. The static public road geometry retains its own historical reference vintage.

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
