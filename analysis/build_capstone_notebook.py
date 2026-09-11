"""Author the current-release notebook; its execution reproduces the evidence."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]


def build():
    cells = []
    def md(text): cells.append(nbf.v4.new_markdown_cell(text))
    def code(text): cells.append(nbf.v4.new_code_cell(text))
    md('''# Montgomery crash safety: evidence for a scoped safety review

**Abdulla Tarek | Data & BI Analyst / Analytics Educator | 11 September 2026**

This independent portfolio analysis supports **Montgomery County Vision Zero and transportation program leads** in deciding what to monitor, which reported patterns deserve a site review, and which agency should own the follow-up. State-road design requires MDOT SHA coordination. The original and revised work used substantial AI assistance; reviewable artifacts do not establish independent mastery of every technique.

The main decision population is **complete calendar years 2020–2025** in the accepted 11 September 2026 source snapshot. **2026 is provisional**, through 9 September, and is analyzed separately. Complete calendar coverage does not establish comparable injury classification or complete reporting.

**Problem statement.** The accepted complete-year population contains **59,195 reports, including 1,351 reports with recorded fatal or suspected serious injury in linked drivers/non-motorists**. The program needs to turn this observed harm into a defensible monitoring and review scope while resolving changing injury coverage, road-location ambiguity, and dated project status. The analysis does not identify a treatment or estimate preventable crashes.

KSI here is a **report-level partial observed outcome**: at least one linked driver/non-motorist has K/A injury. A report counts once. The separate 1,435 KSI people count can exceed the report count. Passenger-person records and trip/distance exposure are unavailable. This is not an official casualty total.''')
    md('''## Reproduction and boundaries

The saved output is an executed analysis. To reproduce it, set `MONTGOMERY_CURRENT_SNAPSHOT` to the exact privately retained raw snapshot folder and `MONTGOMERY_CAPSTONE_OUTPUT` to a new private output folder. The source manifest must match the named accepted release. The notebook rebuilds report facts and all seven public aggregate tables from raw inputs before performing analysis; it neither substitutes samples nor silently downloads a newer population.

The dated interpretation is pinned to a 2020-start, 2026-as-of release. A future rollover requires an explicit narrative revision. Historical 2020–2024 research remains in [Historical research](Historical_research_2020_2024.ipynb), with its original source, predictive protocol and failed 2025 comparability gate. Those estimates are not current-release results.''')
    code('''from pathlib import Path
import os, sys, json, hashlib
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, Markdown

REPO = Path.cwd()
if not (REPO / 'analysis/core.py').is_file():
    REPO = REPO.parent
assert (REPO / 'analysis/core.py').is_file(), 'Run from the repository or notebook directory.'
sys.path.insert(0, str(REPO))
from analysis.capstone_analysis import run

required = ['MONTGOMERY_CURRENT_SNAPSHOT', 'MONTGOMERY_CAPSTONE_OUTPUT']
assert all(os.environ.get(k) for k in required), 'Set the two documented source/output variables.'
RAW = Path(os.environ[required[0]])
OUT = Path(os.environ[required[1]])
RELEASE = REPO / 'data/dashboard/official-2020-2026-20260911T080834'
SUMMARY = run(RAW, RELEASE, OUT)
PUBLIC = REPO / 'data/capstone-2026-09-11'
for filename, receipt in SUMMARY['files'].items():
    assert hashlib.sha256((PUBLIC / filename).read_bytes()).hexdigest() == receipt['sha256'], filename
T = {p.stem: pd.read_csv(p) for p in OUT.glob('*.csv')}
DOC = json.loads((REPO / 'docs/capstone_documentary_evidence.json').read_text(encoding='utf-8'))
SCOPE = 'Complete 2020-2025'
def complete(name):
    return T[name].loc[T[name].population.eq(SCOPE)].copy()
plt.rcParams.update({'figure.figsize': (10, 4.8), 'axes.spines.top': False,
                     'axes.spines.right': False, 'font.size': 11, 'figure.facecolor': '#FAF7EF',
                     'axes.facecolor': '#FAF7EF', 'text.color': '#142C3C', 'axes.labelcolor': '#142C3C'})
def bars(frame, category, value, title, percent=False, horizontal=False):
    values = frame[value] * (100 if percent else 1)
    ax = values.set_axis(frame[category]).plot.barh(color='#A77722') if horizontal else values.set_axis(frame[category]).plot.bar(color='#A77722', rot=0)
    ax.set_title(title, loc='left', weight='bold', pad=18)
    ax.set_xlabel(''); ax.set_ylabel('Recorded KSI share (%)' if percent else value.replace('_', ' '))
    ax.bar_label(ax.containers[0], fmt='%.1f' if percent else '%.0f', padding=3)
    ax.margins(y=.15 if not horizontal else .05, x=.2 if horizontal else .05)
    plt.tight_layout(); plt.show()
display(pd.DataFrame([{k: SUMMARY[k] for k in ['release_id', 'data_through', 'complete_reports', 'complete_ksi_reports', 'complete_ksi_people', 'all_reports', 'all_ksi_reports']}]))
display(T['aggregate_reconciliation'][['table', 'rows', 'status']])''')
    md('''## Nine objectives

These are distinct decision questions. Methods and quality checks support them; they are not counted as extra objectives.''')
    code("display(T['objectives'])")
    md('''## O1 · How did annual recorded harm change?

**2025 has 13 fewer recorded KSI reports than 2024, alongside 318 fewer reports.** Recorded KSI share falls from 2.35% to 2.30%. The symmetric accounting decomposition separates report-volume and recorded-share contributions; it does not explain causes or exposure changes. The 2020-to-2025 comparison spans the pandemic and different reporting conditions.

Two separate facts matter: the County's FY24 report (p39) documents the January 2024 ACRS system/field change; this project independently observes unknown driver-injury coverage rising to 6.14% in 2024 and 7.51% in 2025. The document does not establish how much of this specific coverage pattern the system change caused.

**Decision:** monitor counts and injury-code coverage together, with a pre/post-2024 split; do not present a single causal improvement trend.''')
    code('''annual = T['annual'].loc[~T['annual'].partial]
display(annual)
bars(annual, 'year', 'recorded_ksi', 'Recorded KSI reports, complete 2020–2025')
display(T['annual_decomposition'])
display(T['injury_coverage'])''')
    md('''## O2 · When is reported harm concentrated, and what does provisional 2026 show?

**January–August 2026 has 162 recorded KSI reports versus 150 in the same months of 2025.** Reports increase from 6,567 to 6,612. This provisional 12-report difference is not a full-year trend or an effect estimate. September is incomplete and excluded from both matched windows; future months remain unavailable, not zero.

Use complete 2020–2025 for pooled month/day/hour patterns. October contains 141 KSI reports and Friday 209; these are observed counts, not seasonality or per-hour travel risk. The busiest report hour and highest small-cell share need not coincide.

**Decision:** arrange selected site observations around recorded time patterns and include a contrasting period, with actual traffic/pedestrian counts. Time indicates when to look; road users and circumstances clarify what to look for.''')
    code('''display(T['matched_months'])
for name, key, title in [('month', 'month', 'Recorded KSI reports by month, 2020–2025'),
                         ('weekday', 'day_of_week', 'Recorded KSI reports by weekday (0=Monday), 2020–2025'),
                         ('hour', 'hour', 'Recorded KSI reports by local clock hour, 2020–2025')]:
    data = complete(name)
    display(data)
    bars(data, key, 'recorded_ksi', title)''')
    md('''## O3 · Which road users carry the recorded burden?

**Pedestrian involvement accounts for 4.08% of reports and 28.28% of KSI reports.** Within the pedestrian-involved group, 382 of 2,415 reports (15.82%) contain recorded KSI.

The report groups are mutually exclusive: pedestrian first, then cyclist without pedestrian, other non-motorist only, and no non-motorist record. Underlying involvement can overlap; the hierarchy assigns each report once. “No non-motorist record” does not prove absence. Person types use a different unit and denominator. The 387 KSI pedestrian people are not interchangeable with 382 pedestrian-involved KSI reports.

**Decision:** explicitly include pedestrian crossing movements and accessibility in review scopes. The data do not imply pedestrian fault or per-trip risk.''')
    code('''users = complete('road_users').sort_values('ksi_share')
display(users)
bars(users, 'road_user', 'ksi_share', 'Recorded KSI share within involvement group, 2020–2025', percent=True, horizontal=True)
people = complete('people_severity')
person_summary = people.groupby('person_type').people.sum().rename('linked_people').to_frame()
person_summary['ksi_people'] = people.loc[people.severity.isin(['K','A'])].groupby('person_type').people.sum()
person_summary['recorded_ksi_share'] = person_summary.ksi_people / person_summary.linked_people
assert person_summary.ksi_people.sum() == SUMMARY['complete_ksi_people']
display(person_summary)''')
    md('''## O4 · Which reported circumstances are usable for review?

**Unknown distraction classification contains 39.65% of reports and 49.15% of KSI reports.** `None recorded` means no positive involvement was recorded; it and `Unknown` must not be merged. Substance-involved reports have 172 KSI among 3,519 reports (4.89%); this is an association in reports and can reflect selection, coding and confounding. It is not a causal attributable fraction.

Intersection type is unknown in 57.69% of complete-year reports, so it cannot independently locate the intervention type. Compare category shares before/after 2024 and in known-linked-injury reports, retaining category labels and each population denominator.

**Decision:** prioritize a record-coding reconciliation for distraction/intersection fields before using them to allocate countermeasure-specific work. Use substance coding as a narrative-review question, not proof of causation.''')
    code('''context = T['contexts']
for dimension in ['drivers_substance_status','drivers_distraction_status','intersection_type']:
    available = context.loc[context.dimension.eq(dimension)]
    assert not available.empty, dimension
    display(available[['population','category','reports','recorded_ksi','ksi_share','report_share']])
# All dimensions are retained so any renamed field fails visibly at review.
display(complete('contexts')[['dimension','category','reports','recorded_ksi','ksi_share']])''')
    md('''## O5 · What do first impact and damage show at vehicle grain?

**Front is the most frequently recorded first-impact region: 37,374 of 103,093 driver-vehicles (36.25%).** A different question counts 34,213 reports containing a front-impact vehicle, including 945 reports with any linked KSI. The injury need not belong to the front-impact vehicle's driver.

Impact regions partition driver-vehicles; reports with vehicles in multiple regions overlap across region selections. Never sum region-report bars to obtain unique reports. The all-locations row is a total, not another category. Vehicle damage describes recorded damage and does not identify collision mechanics or injury causation.

**Decision:** use first impact plus damage to structure a small report/narrative review for movement conflicts; preserve both the vehicle denominator and any overlapping report filter in the dashboard.''')
    code('''impact = complete('vehicle_impact_counts')
total_vehicles = int(impact.loc[impact.impact_region.eq('all'), 'vehicles'].iloc[0])
regions = impact.loc[impact.impact_region.ne('all')].sort_values('vehicles')
assert regions.vehicles.sum() == total_vehicles
display(impact)
bars(regions, 'impact_region', 'vehicles', 'First impact by driver-vehicle, 2020–2025', horizontal=True)
damage = complete('vehicle_damage')
display(damage.loc[damage.impact_region.eq('all')])''')
    md('''## O6 · Do darkness contrasts persist after a fairer descriptive comparison?

**Both supported darkness comparisons remain above daylight after using the same year/road-user mix.** Direct standardization keeps year × mutually exclusive road-user cells with at least 20 reports in both compared lighting conditions. Weights use the combined daylight-plus-comparison reports in those supported cells. Each comparison therefore has its own target population.

For dark-lighted conditions, the standardized recorded KSI share is 2.69% versus 1.79% daylight (+0.91 percentage points), supported by 52,277 reports; 1,028 pair reports are excluded. For dark-unlighted conditions, it is 2.26% versus 1.45% (+0.81 points), supported by 38,371 reports; 2,194 are excluded. Do not compare the two daylight baselines as if they were one population. Missing cells are excluded, never imputed.

The direction persists before 2024, after 2023 and in known-linked-injury reports. These selected-subset checks do not recover missing passengers or unknown labels, adjust travel exposure, prove causality or measure treatment benefit. Weather and surface differences are descriptive and may reflect exposure and reporting.

**Decision:** include nighttime visibility, lighting operation and crossing observations in an appropriately scoped site review; check existing lighting packages and responsible asset owner. Patterns identify review questions; geometry and ownership determine where those questions can be acted on.''')
    code('''display(T['lighting_standardization'])
for dimension in ['light','weather','surface_condition']:
    display(complete('contexts').loc[lambda x: x.dimension.eq(dimension)])''')
    md('''## O7 · How concentrated—and how robust—is the observed road screen?

**The complete-year 50% screen captures 672 of 1,344 assigned KSI reports on 538 pieces and 66.03 geometric miles.** Seven of 1,351 KSI reports remain unassigned at 150 m. Geometric length is not exposure; reference pieces have unequal lengths and proximity assignment can select the wrong road.

The screen sorts assigned KSI counts, using stable piece identifiers only to break ties. At the cutoff, 417 of 1,089 one-KSI tied pieces are selected. Changing only equal-count tie ordering produces 33.31–101.76 miles for the same captured KSI burden. A selected piece is not necessarily riskier than an excluded tied piece.

The full robustness grid crosses 50/100/150 m assignment with 40/50/60% target fractions and shows the shortest/longest tie-length bounds. Membership across these nine settings uses deterministic tie ordering; it does not prove stability under every tie permutation. Outcome-defined screening and regression to the mean preclude interpreting later decreases as treatment effects.

**Decision:** agree a review workload and document selection sensitivity. Prioritize corroborated multi-report cases and verify coordinates/narratives; do not present the exact cutoff list as an official HIN or validated future-risk rank.''')
    code('''display(complete('screen_robustness_grid'))
stability = complete('screen_stability')
display(stability.groupby(['selected_in_scenarios','tested_scenarios']).size().rename('pieces').reset_index())
display(complete('screen_ranking').sort_values(['recorded_ksi','segment_id'], ascending=[False,True]).head(15))''')
    md('''## O8 · Which historical HIN and case comparisons are actually valid?

**Geometric proximity changes with the buffer; it is not official HIN membership.** With at least 90% of a piece's length within 20 m of the legacy HIN, 148 of the 672 screen-assigned KSI reports sit on qualifying pieces. At 50 m, that becomes 189. This does not establish the official network's current outcome capture: the 2015–2019 reference has a different population and road segmentation.

The retrieved plan-era reference service contains 88 features. January 2023 data/item dates and March 2023 layer-edit metadata are distinct. A separate successor FeatureServer was not verified in the public organizational catalogue; this does not prove that no network update exists.

The three cases were selected from earlier 2020–2024 work for weighting stability or a delivery contrast; their selection is not rebranded as a new current-population optimization. Current complete-year counts are recomputed and shown alongside that legacy basis. **The selected Randolph piece lies outside the cited Connecticut–Georgia corridor**, so that corridor's completed/planned work cannot be attached to it.

**Decision:** use exact piece geometry and project sublimits, not a shared road name, before assigning a review task or delivery status.''')
    code('''display(complete('legacy_hin_proximity'))
display(complete('review_cases'))
display(pd.DataFrame([DOC['sources']['HIN']['live_metadata']]))''')
    md('''## O9 · What do authoritative documents imply for feasible follow-up?

This is a **purposive documentary analysis**, with one action/project statement as the coding unit. The source/date/page, theme, responsible role, exact extent, explicit delivery stage, interpretation and remaining limit are preserved below. Design, construction, completion, dependency and explicit delay are different states. No interviews or field observations were undertaken, and theme frequency does not measure agency performance.

The cases imply different tasks: reconcile Bel Pre with an active design and a separate signal package; correct Randolph's project-location link; and track Cherry Hill's documented scope/funding decision. State-road design requires SHA coordination. These documentary findings set ownership and feasibility boundaries around the quantitative screen; they do not establish a treatment effect or current completion.''')
    code('''documentary = pd.DataFrame(DOC['records'])
documentary['source_url'] = documentary.source.map(lambda key: DOC['sources'][key]['url'])
documentary['source_period'] = documentary.source.map(lambda key: DOC['sources'][key]['period'])
display(documentary[['id','source_period','page','theme','owner','corridor','status','evidence','interpretation','action','source_url']])
display(Markdown(DOC['synthesis']))
display(pd.DataFrame({'unresolved_boundary': DOC['disagreements_and_unknowns']}))''')
    md('''## Interpretation bridge

Observed counts and supported contrasts identify **where attention and verification may be useful**. The evidence does not choose the right treatment. Site-specific movements, speed, visibility, accessibility, exposure, narratives, actual project limits and responsible asset roles must be reconciled before an engineering decision.

## Recommendations and evaluation

1. **Measurement owner: Vision Zero analytics with MCPD and state data partners.** Track yearly reports, recorded KSI and unknown driver injuries together; reconcile changed injury/distraction/intersection fields. Deliver a reviewed definition/mapping note and dated coverage thresholds before a new comparable trend or predictive evaluation. Success is a documented comparable denominator; do not hide adverse missingness.
2. **Review scope owner: MCDOT, with SHA for state assets.** For verified candidates, include pedestrian crossing/accessibility and contrasting daylight/dark observations, with movement and traffic counts. Start with the supported cohort/location evidence, then check maintenance and active design packages. Success is an owner-approved observation scope with measured conditions, not an asserted crash reduction.
3. **Bel Pre project lead.** Overlay the selected reference piece (60 complete-year reports; 3 KSI) with Plaza Del Mercado–Argyle Middle design and the separate Rippling Brook signal package. Resolve covered/uncovered sublimits and current stage before adding tasks. Record a signed-off scope map and next milestone; no duplicate intervention or assumed coverage.
4. **MCDOT location/data lead.** Correct the Randolph candidate's outside-corridor link (27 reports; 3 KSI). Reconcile coordinates/road identity and actual project/agency scope before routing it. Success is a verified project or an explicitly unassigned case; do not borrow Connecticut–Georgia status.
5. **Cherry Hill project management.** For the selected piece (8 reports; 2 KSI), first reconcile full project extent and County/State roles, then track the documented scope/funding review, stormwater approval and next design milestone. Success is a dated decision and dependency record; the small count and historical delay do not establish crash causation.
6. **Program monitoring lead.** Maintain the distance/threshold/tie grid with the review register, reconcile it against the latest adopted HIN, and record why each chosen site enters or leaves the workload. If treatment is later implemented, pre-specify a multi-year evaluation with comparable definitions, exposure where feasible, and suitable comparison sites; account for regression to the mean.

**Broader official guidance:** FHWA's RSA process calls for an independent multidisciplinary field review and a formal road-owner response. It is an optional implementation framework for an agency-commissioned review, not a result of this dataset or a claim that an RSA has been completed.

## Limitations

Linked drivers/non-motorists omit passengers. Injury coding and source corrections affect comparability. 2026 is provisional. Counts/shares lack travel exposure; standardized lighting contrasts remain descriptive and use supported subsets. Spatial assignment, unequal reference pieces, small counts, ties and outcome-based selection limit ranking. Legacy HIN proximity is not membership, delivery status is dated, and exact asset/approval roles still need confirmation. No treatment benefit, casualties prevented, investment return or validated future-road-risk claim is made.

## Appendix: source and artifact reconciliation

The release, analysis tables, notebook, slides and dashboards retain the same snapshot identifier and explicit population labels. The live Power BI model can refresh beyond this dated presentation; its Methods page separates source modification, acquisition and model refresh time. A downloaded explorer, deck or notebook is a dated artifact. The preserved historical notebook and prediction model card retain their own periods and failed later-period comparability gate.''')
    code('''display(pd.DataFrame([{'source': key, **{k:v for k,v in value.items() if k in ['title','url','period','role']}} for key,value in DOC['sources'].items()]))
assert SUMMARY['complete_reports'] == 59195 and SUMMARY['complete_ksi_reports'] == 1351
assert SUMMARY['complete_ksi_people'] == 1435
assert SUMMARY['all_reports'] == 65961 and SUMMARY['all_ksi_reports'] == 1518
assert T['aggregate_reconciliation'].status.eq('Exact semantic match').all()
print('All nine objectives reproduced; all seven accepted aggregate tables reconcile; no source records displayed.')''')
    notebook = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'display_name':'Python 3','language':'python','name':'python3'}, 'language_info': {'name':'python','version':'3.12'}})
    nbf.validate(notebook)
    nbf.write(notebook, ROOT / 'notebooks_or_analysis/Notebook.ipynb')
    print(f'Authored {len(cells)} cells; execution required.')


if __name__ == '__main__':
    build()
