# Montgomery County | Where should a road safety review start?

**Python · pandas · Geospatial analysis · Power BI**  
[Five-page executive brief](outputs/montgomery-executive-brief.pdf) · [Dashboard preview](assets/explorer-overview.png) · [Power BI project](powerbi-redesign/README.md) · [Executed notebook](notebooks_or_analysis/Notebook.ipynb)

**Start with pedestrian safety.** Pedestrians were involved in 4.08% of all reported crashes and 28.28% of crashes with a recorded death or suspected serious injury. Before choosing a treatment, check crossing conditions and the boundaries of existing projects at the candidate sites.

![Pedestrians were involved in 2,415 of 59,195 crash reports and 382 of 1,351 fatal or serious injury reports.](assets/pedestrian-share.png)

## Findings

This independent portfolio study uses Montgomery County, Maryland, police reports from **2020–2025**. It separates complete years from partial 2026 data. A report counts once if any linked driver or non-motorist was killed or sustained a suspected serious injury (KSI). Passenger outcomes were unavailable.

| Decision | Evidence | What to do next |
| --- | --- | --- |
| Where should field reviews begin? | [382 of 1,351 KSI reports](data/capstone-2026-09-11/road_users.csv) involved a pedestrian. | Review pedestrian conditions. Obtain traffic and pedestrian volumes before estimating risk per trip. |
| Can annual figures be compared directly? | [Unknown injury status](data/capstone-2026-09-11/injury_coverage.csv) rose from under 0.01% of driver records in 2023 (1 of 18,929) to 7.51% in 2025 (1,350 of 17,965). | Check coding changes and repeat comparisons using known injury records. |
| How much road should the team inspect? | [538 segments covering 66.03 miles](data/capstone-2026-09-11/screen_thresholds.csv) account for half of the 1,344 KSI reports assigned to roads. Equally ranked alternatives span 33.31–101.76 miles. | Agree on how to handle ties before budgeting fieldwork. |
| Is work already underway? | The [Randolph Road location](data/capstone-2026-09-11/review_cases.csv) falls outside the cited project corridor. | Verify the coordinates, limits and responsible agency before assigning a project status. |

The 1,351 severe crash reports cover **1,435 people** with recorded fatal or serious injuries. Seven severe reports had no matching road segment within 150 metres. [Lighting comparisons](data/capstone-2026-09-11/lighting_standardization.csv) account for year and road-user mix but cannot establish the effect of street lighting.

## Explore the dashboard

[Download the offline explorer](https://github.com/dtarek41/montgomery-crash-safety-capstone/raw/refs/heads/main/dashboard/montgomery-crash-explorer.html) and open the saved HTML file in a desktop browser. Its eight views include filters, road search, maps and CSV export. The [Power BI project](powerbi-redesign/README.md) has its own embedded snapshot. Its [September validation record](docs/native_redesign_validation.json) compares the model with source aggregates across 225 filter combinations. All 2,250 numerical checks matched.

![Offline dashboard overview with report counts, road map, annual injury totals, weekday patterns and road-user comparisons.](assets/explorer-overview.png)

**Why the totals differ.** The preview shows **69,064 crash reports** and **1,608 KSI reports** from the [20 December 2026 release](data/dashboard/official-2020-2026-20261220T182655/release.json), including provisional records through 16 December. For **2020–2025**, the explorer has 59,197 reports. The brief, notebook and Power BI model use the 11 September extract with 59,195. The December extract has two more 2025 reports. Both extracts have 1,351 KSI reports for the six complete years. Check the [latest accepted snapshot](data/dashboard/latest.json) and [refresh history](docs/dashboard_refresh.md) before using a downloaded copy.

## Inspect the work

- [Full 43-slide analysis](outputs/montgomery-crash-safety-2026-09-11.pdf) · [Editable PowerPoint](outputs/montgomery-crash-safety-2026-09-11.pptx) · [Offline slide preview](outputs/montgomery-crash-safety-2026-09-11.html)
- [Technical report with 14 figures](outputs/montgomery-technical-report-2026-09-11.html) · [Python notebook](notebooks_or_analysis/Notebook.ipynb) · [Tests](tests)
- [Source and build guide](docs/data_sources_and_reproduction.md) · [Which findings respond to filters](docs/objective_coverage.md) · [Methods and evidence](docs/README.md)

Download the HTML reports to view them locally. Keep the full repository together when opening the Power BI project. The desktop refresh reloads its embedded data.

## Reproduce the public checks

Run from the repository root with Python 3.12.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m analysis.validate_dashboard_publication
python analysis/verify_powerbi_snapshot.py
python analysis/verify_powerbi_report.py
```

The public checks use published aggregates. Reproducing the entire notebook requires the original raw snapshot. A new source download can include revisions to earlier years. The historical High Injury Network covers 2015–2019 and has its own definitions.

## Research and contribution

Abdulla Tarek developed the original 2020–2024 capstone. In the [original notebook](https://github.com/dtarek41/montgomery-crash-safety-capstone/blob/e0ac395/notebooks_or_analysis/Notebook.ipynb), he framed the question, researched sources, cleaned the data, aggregated driver and non-motorist records before joining them to incidents, checked key uniqueness and explored geographic patterns.

The [historical research notebook](notebooks_or_analysis/Historical_research_2020_2024.ipynb) documents the earlier weighted screen and a prediction that failed its pre-set comparability check. The current findings exclude that prediction.

The extension through 2025 used substantial AI assistance for corrections, statistical and geospatial implementation, validation, dashboards and reporting, including the executive brief. These results describe recorded crashes. They cannot establish treatment effects or predict future crashes.
