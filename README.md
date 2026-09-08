# Montgomery crash safety analysis

An educational analysis of recorded severe-crash burden in Montgomery County, Maryland, during **2020–2024**. The output is a shortlist for further investigation, with coverage and sensitivity checks.

## What the evidence shows

- **48,878 crash reports** contain **1,114 reports with recorded fatal or serious injury (KSI)** and **1,185 recorded KSI people** in linked driver/non-motorist records. Passenger records are unavailable; these are not complete county casualty totals.
- Recorded KSI crash counts rise from **193 to 250** between 2020 and 2024. All reports rise too; the KSI share is **2.39% versus 2.35%**. This does not establish increased risk per trip.
- The spatial screen assigns **1,107 of 1,114** recorded KSI crashes within 150 m of one unique road segment. Seven remain unmatched. All subgroup counts reuse the same assignment.
- Equal-count ties and policy weights change the selected network and shortlist. A fixed mileage percentage is not a stable risk finding. The earlier exposure-adjusted score is withdrawn because road identity and annual AADT coverage were not validated.

![Annual counts and recorded severity share](assets/validated/annual.png)

## Review the analysis

Start with the [executed notebook](notebooks_or_analysis/Notebook.ipynb). It connects four questions to source preparation, descriptive comparisons, geographic screening, sensitivity and justified follow-up. The [source/reproduction guide](docs/data_sources_and_reproduction.md) gives the input contract; the [correction record](docs/validation_findings.md) explains the changes. Aggregate tables and segment GeoJSONs are in `data/validated`; eight figures are in `assets/validated`.

The [complete revised presentation](deliverables/montgomery-crash-safety-revised.pptx) contains 16 slides with editable charts and tables. Every final slide was checked against the aggregates and visually inspected. Historical presentation and exports are preserved under `deliverables/legacy` and `data/legacy`; their earlier values are withdrawn as current evidence.

## Scope and authorship

The original capstone combined Abdulla Tarek's problem framing, research and pandas exploration with substantial AI-assisted implementation. Correction and validation also used AI assistance. The code is reviewable work, not a claim of independent mastery of every geospatial/statistical technique.

This project does not estimate causal treatment effects, crashes prevented, investment returns or validated future risk. Candidates require crash-narrative, road-identity, ownership, exposure and site review before an engineering decision. CEI is area context, not a person's characteristics.

## Reproduce

Use Python 3.12 and the complete original source folder:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m analysis.rebuild --source-root "PATH_TO_ORIGINAL_CAPSTONE" --output-dir data/validated
python -m analysis.figures --data-dir data/validated --output-dir assets/validated
python -m analysis.validate_outputs --data-dir data/validated
```

Set `MONTGOMERY_SOURCE_ROOT` to the same folder before starting the notebook. The independently selected public samples cannot reproduce county totals or a complete linked population. No full-data/sample fallback occurs.
