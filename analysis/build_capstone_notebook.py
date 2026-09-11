"""Build the current technical fieldbook. Execute it against the accepted source contract."""
from pathlib import Path
import nbformat as nbf
ROOT=Path(__file__).resolve().parents[1]
NARRATIVES = {'O1': '**2025 has 13 fewer recorded KSI reports than 2024, alongside 318 fewer reports.** Recorded KSI '
       'share falls from 2.35% to 2.30%. The symmetric accounting decomposition separates report-volume and '
       'recorded-share contributions; it does not explain causes or exposure changes. The 2020-to-2025 '
       'comparison spans the pandemic and different reporting conditions.\n'
       '\n'
       "Two separate facts matter: the County's FY24 report (p39) documents the January 2024 ACRS "
       'system/field change; this project independently observes unknown driver-injury coverage rising to '
       '6.14% in 2024 and 7.51% in 2025. The document does not establish how much of this specific coverage '
       'pattern the system change caused.\n'
       '\n'
       '**Decision:** monitor counts and injury-code coverage together, with a pre/post-2024 split; do not '
       'present a single causal improvement trend.',
 'O2': '**January–August 2026 has 162 recorded KSI reports versus 150 in the same months of 2025.** Reports '
       'increase from 6,567 to 6,612. This provisional 12-report difference is not a full-year trend or an '
       'effect estimate. September is incomplete and excluded from both matched windows; future months '
       'remain unavailable, not zero.\n'
       '\n'
       'Use complete 2020–2025 for pooled month/day/hour patterns. October contains 141 KSI reports and '
       '{weekday_peak_names} {weekday_peak_count}; these are observed counts, not seasonality or per-hour travel risk. The busiest report '
       'hour and highest small-cell share need not coincide.\n'
       '\n'
       '**Decision:** arrange selected site observations around recorded time patterns and include a '
       'contrasting period, with actual traffic/pedestrian counts. Time indicates when to look; road users '
       'and circumstances clarify what to look for.',
 'O3': '**Pedestrian involvement accounts for 4.08% of reports and 28.28% of KSI reports.** Within the '
       'pedestrian-involved group, 382 of 2,415 reports (15.82%) contain recorded KSI.\n'
       '\n'
       'The report groups are mutually exclusive: pedestrian first, then cyclist without pedestrian, other '
       'non-motorist only, and no non-motorist record. Underlying involvement can overlap; the hierarchy '
       'assigns each report once. “No non-motorist record” does not prove absence. Person types use a '
       'different unit and denominator. The 387 KSI pedestrian people are not interchangeable with 382 '
       'pedestrian-involved KSI reports.\n'
       '\n'
       '**Decision:** explicitly include pedestrian crossing movements and accessibility in review scopes. '
       'The data do not imply pedestrian fault or per-trip risk.',
 'O4': '**Unknown distraction classification contains 39.65% of reports and 49.15% of KSI reports.** `None '
       'recorded` means no positive involvement was recorded; it and `Unknown` must not be merged. '
       'Substance-involved reports have 172 KSI among 3,519 reports (4.89%); this is an association in '
       'reports and can reflect selection, coding and confounding. It is not a causal attributable '
       'fraction.\n'
       '\n'
       'Intersection type is unknown in 57.69% of complete-year reports, so it cannot independently locate '
       'the intervention type. Compare category shares before/after 2024 and in known-linked-injury reports, '
       'retaining category labels and each population denominator.\n'
       '\n'
       '**Decision:** prioritize a record-coding reconciliation for distraction/intersection fields before '
       'using them to allocate countermeasure-specific work. Use substance coding as a narrative-review '
       'question, not proof of causation.',
 'O5': '**Front is the most frequently recorded first-impact region: 37,374 of 103,093 driver-vehicles '
       '(36.25%).** A different question counts 34,213 reports containing a front-impact vehicle, including '
       "945 reports with any linked KSI. The injury need not belong to the front-impact vehicle's driver.\n"
       '\n'
       'Impact regions partition driver-vehicles; reports with vehicles in multiple regions overlap across '
       'region selections. Never sum region-report bars to obtain unique reports. The all-locations row is a '
       'total, not another category. Vehicle damage describes recorded damage and does not identify '
       'collision mechanics or injury causation.\n'
       '\n'
       '**Decision:** use first impact plus damage to structure a small report/narrative review for movement '
       'conflicts; preserve both the vehicle denominator and any overlapping report filter in the dashboard.',
 'O6': '**Both supported darkness comparisons remain above daylight after using the same year/road-user '
       'mix.** The percentages describe the share of crash reports with a recorded fatal or serious injury, '
       'adjusted to a common year and road-user mix within each comparison. The first comparison pairs '
       'daylight with dark-lighted reports; the second pairs daylight with dark-unlighted reports. '
       'Compare within each pair. Direct standardization keeps year × mutually exclusive road-user cells with at least 20 '
       'reports in both compared lighting conditions. Weights use the combined daylight-plus-comparison '
       'reports in those supported cells. Each comparison therefore has its own target population.\n'
       '\n'
       'For dark-lighted conditions, the standardized recorded KSI share is 2.69% versus 1.79% daylight '
       '(+0.91 percentage points), supported by 52,277 reports; 1,028 pair reports are excluded. For '
       'dark-unlighted conditions, it is 2.26% versus 1.45% (+0.81 points), supported by 38,371 reports; '
       '2,194 are excluded. Do not compare the two daylight baselines as if they were one population. '
       'Missing cells are excluded, never imputed.\n'
       '\n'
       'The direction persists before 2024, after 2023 and in known-linked-injury reports. These '
       'selected-subset checks do not recover missing passengers or unknown labels, adjust travel exposure, '
       'prove causality or measure treatment benefit. Weather and surface differences are descriptive and '
       'may reflect exposure and reporting.\n'
       '\n'
       '**Decision:** include nighttime visibility, lighting operation and crossing observations in an '
       'appropriately scoped site review; check existing lighting packages and responsible asset owner. '
       'Patterns identify review questions; geometry and ownership determine where those questions can be '
       'acted on.',
 'O7': '**The complete-year 50% screen captures 672 of 1,344 assigned KSI reports on 538 pieces and 66.03 '
       'geometric miles.** Seven of 1,351 KSI reports remain unassigned at 150 m. Geometric length is not '
       'exposure; reference pieces have unequal lengths and proximity assignment can select the wrong road.\n'
       '\n'
       'The screen sorts assigned KSI counts, using stable piece identifiers only to break ties. At the '
       'cutoff, 417 of 1,089 one-KSI tied pieces are selected. Changing only equal-count tie ordering '
       'produces 33.31–101.76 miles for the same captured KSI burden. A selected piece is not necessarily '
       'riskier than an excluded tied piece.\n'
       '\n'
       'The full robustness grid crosses 50/100/150 m assignment with 40/50/60% target fractions and shows '
       'the shortest/longest tie-length bounds. Membership across these nine settings uses deterministic tie '
       'ordering; it does not prove stability under every tie permutation. Outcome-defined screening and '
       'regression to the mean preclude interpreting later decreases as treatment effects.\n'
       '\n'
       '**Decision:** agree a review workload and document selection sensitivity. Prioritize corroborated '
       'multi-report cases and verify coordinates/narratives; do not present the exact cutoff list as an '
       'official HIN or validated future-risk rank.',
 'O8': '**Geometric proximity changes with the buffer; it is not official HIN membership.** With at least '
       "90% of a piece's length within 20 m of the legacy HIN, 148 of the 672 screen-assigned KSI reports "
       "sit on qualifying pieces. At 50 m, that becomes 189. This does not establish the official network's "
       'current outcome capture: the 2015–2019 reference has a different population and road segmentation.\n'
       '\n'
       'The retrieved plan-era reference service contains 88 features. January 2023 data/item dates and '
       'March 2023 layer-edit metadata are distinct. A separate successor FeatureServer was not verified in '
       'the public organizational catalogue; this does not prove that no network update exists.\n'
       '\n'
       'The three cases were selected from earlier 2020–2024 work for weighting stability or a delivery '
       'contrast; their selection is not rebranded as a new current-population optimization. Current '
       'complete-year counts are recomputed and shown alongside that legacy basis. **The selected Randolph '
       "piece lies outside the cited Connecticut–Georgia corridor**, so that corridor's completed/planned "
       'work cannot be attached to it.\n'
       '\n'
       '**Decision:** use exact piece geometry and project sublimits, not a shared road name, before '
       'assigning a review task or delivery status.',
 'O9': 'This is a **purposive documentary analysis**, with one action/project statement as the coding unit. '
       'The source/date/page, theme, responsible role, exact extent, explicit delivery stage, interpretation '
       'and remaining limit are preserved below. Design, construction, completion, dependency and explicit '
       'delay are different states. No interviews or field observations were undertaken, and theme frequency '
       'does not measure agency performance.\n'
       '\n'
       'The cases imply different tasks: reconcile Bel Pre with an active design and a separate signal '
       "package; correct Randolph's project-location link; and track Cherry Hill's documented scope/funding "
       'decision. State-road design requires SHA coordination. These documentary findings set ownership and '
       'feasibility boundaries around the quantitative screen; they do not establish a treatment effect or '
       'current completion.'}

SETUP = ('from pathlib import Path\n'
 'import os, sys, json, hashlib\n'
 'import pandas as pd\n'
 'import matplotlib.pyplot as plt\n'
 'from IPython.display import display, Markdown\n'
 '\n'
 'REPO = Path.cwd()\n'
 "if not (REPO / 'analysis/core.py').is_file():\n"
 '    REPO = REPO.parent\n'
 "assert (REPO / 'analysis/core.py').is_file(), 'Run from the repository or notebook directory.'\n"
 'sys.path.insert(0, str(REPO))\n'
 'from analysis.capstone_analysis import run\n'
 '\n'
 "required = ['MONTGOMERY_CURRENT_SNAPSHOT', 'MONTGOMERY_CAPSTONE_OUTPUT']\n"
 "assert all(os.environ.get(k) for k in required), 'Set the two documented source/output variables.'\n"
 'RAW = Path(os.environ[required[0]])\n'
 'OUT = Path(os.environ[required[1]])\n'
 "RELEASE = REPO / 'data/dashboard/official-2020-2026-20260911T080834'\n"
 'SUMMARY = run(RAW, RELEASE, OUT)\n'
 "PUBLIC = REPO / 'data/capstone-2026-09-11'\n"
 "for filename, receipt in SUMMARY['files'].items():\n"
 "    assert hashlib.sha256((PUBLIC / filename).read_bytes()).hexdigest() == receipt['sha256'], filename\n"
 "T = {p.stem: pd.read_csv(p) for p in OUT.glob('*.csv')}\n"
 "DOC = json.loads((REPO / 'docs/capstone_documentary_evidence.json').read_text(encoding='utf-8'))\n"
 "SCOPE = 'Complete 2020-2025'\n"
 'def complete(name):\n'
 '    return T[name].loc[T[name].population.eq(SCOPE)].copy()\n'
 '\n'
 'from IPython.display import Image\n'
 "INK, PAPER, HARM, ROAD, ACTION, MUTED = '#142C3C', '#FAF7EF', '#A4432D', '#805016', '#12675D', '#68757B'\n"
 "plt.rcParams.update({'figure.figsize': (11, 4.8), 'axes.spines.top': False,\n"
 "    'axes.spines.right': False, 'axes.spines.left': False, 'font.size': 11,\n"
 "    'figure.facecolor': PAPER, 'axes.facecolor': PAPER, 'text.color': INK,\n"
 "    'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK,\n"
 "    'savefig.facecolor': PAPER, 'figure.dpi': 140})\n"
 'def bars(frame, category, value, title, percent=False, horizontal=False, color=HARM):\n'
 '    values = frame[value] * (100 if percent else 1)\n'
 '    fig, ax = plt.subplots(figsize=(11, max(4.4, len(frame)*.42) if horizontal else 4.8))\n'
 '    labels = frame[category].astype(str)\n'
 '    colors = [color if v == values.max() else MUTED for v in values]\n'
 '    marks = ax.barh(labels, values, color=colors) if horizontal else ax.bar(labels, values, color=colors)\n'
 "    ax.set_title(title, loc='left', weight='bold', pad=25, fontsize=17)\n"
 "    ax.bar_label(marks, labels=[f'{v:.2f}%' if percent else f'{v:,.0f}' for v in values], padding=6)\n"
 '    if horizontal:\n'
 '        ax.set_xlim(0, max(values)*1.26); ax.set_xticks([])\n'
 '    else:\n'
 '        ax.set_ylim(0, max(values)*1.25); ax.set_yticks([])\n'
 "    ax.tick_params(length=0); ax.spines['bottom'].set_visible(False)\n"
 '    plt.tight_layout(); plt.show()\n'
 'def compact(frame, columns):\n'
 '    shown=frame[columns].copy()\n'
 "    names={'recorded_ksi':'Recorded KSI','ksi_share':'Recorded KSI share','report_share':'Share of "
 "reports',\n"
 "        'maximum_assignment_metres':'Assignment (m)','threshold':'Capture target','assigned_ksi':'Assigned "
 "KSI',\n"
 "        'selected_pieces':'Selected pieces','selected_ksi':'Captured KSI','selected_miles':'Miles',\n"
 "        'shortest_tie_miles':'Shortest tie miles','longest_tie_miles':'Longest tie miles',\n"
 "        'candidate_2020_24_reports':'2020–24 reports','candidate_2020_24_recorded_ksi':'2020–24 KSI',\n"
 "        'reports':'2020–25 reports' if 'road_name' in columns else 'Reports',\n"
 "        'candidate_within_20m_hin_length_share':'Within 20 m HIN (length share)',\n"
 "        'difference_pp':'Dark minus day (pp)','excluded_pair_reports':'Excluded reports',\n"
 "        'top10_overlap_with_base':'Top-ten overlap with base'}\n"
 '    for col in columns:\n'
 "        if col in ['ksi_share','report_share','threshold','candidate_within_20m_hin_length_share']:\n"
 "            shown[col]=shown[col].map(lambda v:f'{v:.2%}')\n"
 '        elif pd.api.types.is_float_dtype(shown[col]):\n'
 "            shown[col]=shown[col].map(lambda v:f'{v:.2f}')\n"
 '        elif pd.api.types.is_integer_dtype(shown[col]):\n'
 "            shown[col]=shown[col].map(lambda v:f'{v:,}')\n"
 "    shown=shown.rename(columns={c:names.get(c,c.replace('_',' ').capitalize()) for c in columns})\n"
 '    from IPython.display import HTML\n'
 '    display(HTML(shown.to_html(index=False,escape=True)))\n'
 "display(pd.DataFrame({'Measure':['Complete-year reports','Recorded KSI reports','Linked KSI people','All "
 "years, including provisional 2026'],\n"
 '    '
 "'Count':[SUMMARY['complete_reports'],SUMMARY['complete_ksi_reports'],SUMMARY['complete_ksi_people'],SUMMARY['all_reports']]}))\n")

INTRO = ('# Montgomery crash safety: evidence for a scoped safety review\n'
 '\n'
 '**Abdulla Tarek | Data & BI Analyst / Analytics Educator | 11 September 2026**\n'
 '\n'
 'This independent portfolio analysis supports **Montgomery County Vision Zero and transportation program '
 'leads** in deciding what to monitor, which reported patterns deserve a site review, and which agency '
 'should own the follow-up. State-road design requires MDOT SHA coordination. The original and revised work '
 'used substantial AI assistance; reviewable artifacts do not establish independent mastery of every '
 'technique.\n'
 '\n'
 'The main decision population is **complete calendar years 2020–2025** in the accepted 11 September 2026 '
 'source snapshot. **2026 is provisional**, through 9 September, and is analyzed separately. Complete '
 'calendar coverage does not establish comparable injury classification or complete reporting.\n'
 '\n'
 '**Problem statement.** The accepted complete-year population contains **59,195 reports, including 1,351 '
 'reports with recorded fatal or suspected serious injury in linked drivers/non-motorists**. The program '
 'needs to turn this observed harm into a defensible monitoring and review scope while resolving changing '
 'injury coverage, road-location ambiguity, and dated project status. The analysis does not identify a '
 'treatment or estimate preventable crashes.\n'
 '\n'
 'KSI here is a **report-level partial observed outcome**: at least one linked driver/non-motorist has K/A '
 'injury. A report counts once. The separate 1,435 KSI people count can exceed the report count. '
 'Passenger-person records and trip/distance exposure are unavailable. This is not an official casualty '
 'total.')

REPRODUCTION = ('## Reproduction and boundaries\n'
 '\n'
 'The saved output is an executed analysis. To reproduce it, set `MONTGOMERY_CURRENT_SNAPSHOT` to the exact '
 'privately retained raw snapshot folder and `MONTGOMERY_CAPSTONE_OUTPUT` to a new private output folder. '
 'The source manifest must match the named accepted release. The notebook rebuilds report facts and all '
 'seven public aggregate tables from raw inputs before performing analysis; it neither substitutes samples '
 'nor silently downloads a newer population.\n'
 '\n'
 'The dated interpretation is pinned to a 2020-start, 2026-as-of release. A future rollover requires an '
 'explicit narrative revision. Historical 2020–2024 research remains in [Historical '
 'research](Historical_research_2020_2024.ipynb), with its original source, predictive protocol and failed '
 '2025 comparability gate. Those estimates are not current-release results.')

CLOSE = ('## Interpretation bridge\n'
 '\n'
 'Observed counts and supported contrasts identify **where attention and verification may be useful**. The '
 'evidence does not choose the right treatment. Site-specific movements, speed, visibility, accessibility, '
 'exposure, narratives, actual project limits and responsible asset roles must be reconciled before an '
 'engineering decision.\n'
 '\n'
 '## Recommendations and evaluation\n'
 '\n'
 '1. **Measurement owner: Vision Zero analytics with MCPD and state data partners.** Track yearly reports, '
 'recorded KSI and unknown driver injuries together; reconcile changed injury/distraction/intersection '
 'fields. Deliver a reviewed definition/mapping note and dated coverage thresholds before a new comparable '
 'trend or predictive evaluation. Success is a documented comparable denominator; do not hide adverse '
 'missingness.\n'
 '2. **Review scope owner: MCDOT, with SHA for state assets.** For verified candidates, include pedestrian '
 'crossing/accessibility and contrasting daylight/dark observations, with movement and traffic counts. Start '
 'with the supported cohort/location evidence, then check maintenance and active design packages. Success is '
 'an owner-approved observation scope with measured conditions, not an asserted crash reduction.\n'
 '3. **Bel Pre project lead.** Overlay the selected reference piece (60 complete-year reports; 3 KSI) with '
 'Plaza Del Mercado–Argyle Middle design and the separate Rippling Brook signal package. Resolve '
 'covered/uncovered sublimits and current stage before adding tasks. Record a signed-off scope map and next '
 'milestone; no duplicate intervention or assumed coverage.\n'
 "4. **MCDOT location/data lead.** Correct the Randolph candidate's outside-corridor link (27 reports; 3 "
 'KSI). Reconcile coordinates/road identity and actual project/agency scope before routing it. Success is a '
 'verified project or an explicitly unassigned case; do not borrow Connecticut–Georgia status.\n'
 '5. **Cherry Hill project management.** For the selected piece (8 reports; 2 KSI), first reconcile full '
 'project extent and County/State roles, then track the documented scope/funding review, stormwater approval '
 'and next design milestone. Success is a dated decision and dependency record; the small count and '
 'historical delay do not establish crash causation.\n'
 '6. **Program monitoring lead.** Maintain the distance/threshold/tie grid with the review register, '
 'reconcile it against the latest adopted HIN, and record why each chosen site enters or leaves the '
 'workload. If treatment is later implemented, pre-specify a multi-year evaluation with comparable '
 'definitions, exposure where feasible, and suitable comparison sites; account for regression to the mean.\n'
 '\n'
 "**Broader official guidance:** FHWA's RSA process calls for an independent multidisciplinary field review "
 'and a formal road-owner response. It is an optional implementation framework for an agency-commissioned '
 'review, not a result of this dataset or a claim that an RSA has been completed.\n'
 '\n'
 '## Limitations\n'
 '\n'
 'Linked drivers/non-motorists omit passengers. Injury coding and source corrections affect comparability. '
 '2026 is provisional. Counts/shares lack travel exposure; standardized lighting contrasts remain '
 'descriptive and use supported subsets. Spatial assignment, unequal reference pieces, small counts, ties '
 'and outcome-based selection limit ranking. Legacy HIN proximity is not membership, delivery status is '
 'dated, and exact asset/approval roles still need confirmation. No treatment benefit, casualties prevented, '
 'investment return or validated future-road-risk claim is made.\n'
 '\n'
 '## Appendix: source and artifact reconciliation\n'
 '\n'
 'The release, analysis tables, notebook, slides and dashboards retain the same snapshot identifier and '
 'explicit population labels. The live Power BI model can refresh beyond this dated presentation; its '
 'Methods page separates source modification, acquisition and model refresh time. A downloaded explorer, '
 'deck or notebook is a dated artifact. The preserved historical notebook and prediction model card retain '
 'their own periods and failed later-period comparability gate.')

FINALCHECK = "['complete_reports'] == 59195 and SUMMARY['complete_ksi_reports'] == 1351\nassert SUMMARY['complete_ksi_people'] == 1435\nassert SUMMARY['all_reports'] == 65961 and SUMMARY['all_ksi_reports'] == 1518\nassert len(T['aggregate_reconciliation']) == 7\nassert T['aggregate_reconciliation'].status.eq('Exact semantic match').all()\nprint('All nine objectives reproduced; all seven accepted aggregate tables reconcile; no source records displayed.')"

PRIORITY_RESEARCH = ('<a id="priority-research"></a>\n'
 '\n'
 '## Prioritization research\n'
 '\n'
 '**Method decision:** retain cumulative observed KSI concentration and the distance/target/tie checks as '
 'the current review screen. The original composite score is useful historical sensitivity research. Current '
 'data does not support transferring every factor to a new index.\n'
 '\n'
 '### What the referenced training actually demonstrates\n'
 '\n'
 'The 46-minute SCAG training describes two corridor-screening examples. The video does not name its method '
 '“Pareto.” A cumulative concentration curve is related to the distributional question, but an 80/20 split '
 'is not a law or a target to force onto these data.\n'
 '\n'
 '| Example | Stated method | Transferable idea and boundary |\n'
 '|---|---|---|\n'
 '| [Los Angeles County, 13:30–17:32](https://www.youtube.com/watch?v=TaJ9Vk6T-yM&t=810s) | Five years of '
 'fatal/severe crashes, manually mapped corridors meeting at least three fatal/severe crashes per half-mile, '
 'with adjacent qualifying segments merged. Severity, pedestrian/bicycle and disadvantaged-community factors '
 'are normalized by corridor length, producing a top-20 starting list. | Verify corridor continuity and '
 'distinguish an initial workload from a final treatment choice. The video does not state exact factor '
 'weights. |\n'
 '| [SCAG, 21:51–25:59](https://www.youtube.com/watch?v=TaJ9Vk6T-yM&t=1311s) | One-mile corridor segments, '
 'fatal/severe crashes per mile and 65% cumulative capture chosen for a manageable campaign. | Choose a '
 'transparent capture target for the review capacity. A 65% target from that application is not a Montgomery '
 'mandate. |\n'
 '| [Interpretation, 33:57–36:04](https://www.youtube.com/watch?v=TaJ9Vk6T-yM&t=2037s) | The HIN is an '
 'evidence-screening tool and does not declare a street inherently dangerous. | Preserve observed-outcome '
 'and decision boundaries. |\n'
 '\n'
 '### The original project calculation\n'
 '\n'
 'The historical 2020–2024 implementation in [analysis/rebuild.py](../analysis/rebuild.py) uses three '
 'factors on unequal road-reference pieces:\n'
 '\n'
 '`KSI_norm = piece KSI / maximum piece KSI`\n'
 '\n'
 '`ped_cycle_norm = piece pedestrian/cyclist KSI / maximum piece pedestrian/cyclist KSI`\n'
 '\n'
 '`equity_norm = piece equity-linked KSI / maximum piece equity-linked KSI`\n'
 '\n'
 '`base_score = (KSI_norm + 0.5 × ped_cycle_norm + 0.25 × equity_norm) / 1.75`\n'
 '\n'
 'Each factor is normalized by its period maximum, **not corridor length**. The factors overlap: '
 'pedestrian/cyclist and equity-linked KSI deliberately re-emphasize subsets of total KSI. This is a '
 'value-weighted queue, not an independent-factor risk model. Stable segment identifiers break residual '
 'ties.\n'
 '\n'
 'Named-road Pareto results, irregular piece rankings and a one-mile corridor HIN have different units. '
 'Joining them through road names or importing historical equity counts into the current period would create '
 'unsupported comparability. Length normalization on very short pieces would also introduce segmentation '
 'sensitivity.\n'
 '\n'
 '### Current factor availability\n'
 '\n'
 '| Factor | Current accepted public evidence | Decision |\n'
 '|---|---|---|\n'
 '| Total recorded KSI | Available by reference piece and year | Supports the current cumulative count '
 'screen. |\n'
 '| Pedestrian/cyclist recorded KSI | Available through mutually exclusive road-user groups at the same '
 'piece grain | Can support a future explicitly weighted review scenario. |\n'
 '| Separate fatal and serious-injury piece counts | Not available in the current public segment aggregate | '
 'Do not invent severity weights from an unavailable breakdown. |\n'
 '| Current equity/disadvantage-linked KSI | No current compatible linkage in the accepted aggregate release '
 '| Do not substitute the historical counts or a California eligibility definition. |\n'
 '| Equal one-mile, merged review corridors | Current geometry is unequal pieces at most 500 m | Requires an '
 'explicit new segmentation method and validation. |\n'
 '| Travel exposure, cost and engineering feasibility | Unavailable | No exposure risk, benefit-cost optimum '
 'or treatment selection. |\n'
 '\n'
 'A future agency queue would need agreement on its decision, units, local equity definition, supported '
 'factors, weight rationale, missing-data treatment and workload. It should report how membership changes '
 'across plausible weights and retain an engineering/location review. Until those conditions hold, a new '
 'index adds apparent precision without adequate support.\n')


def build():
    import pandas as pd
    from analysis.capstone_story import weekday_peak
    peak=weekday_peak(pd.read_csv(ROOT/'data/capstone-2026-09-11/weekday.csv'))
    substitutions={'weekday_peak_names':' and '.join(peak['days']),'weekday_peak_count':peak['recorded_ksi']}
    cells=[]
    def md(text, **meta):
        for key,value in substitutions.items():
            text=text.replace('{'+key+'}',str(value))
        cells.append(nbf.v4.new_markdown_cell(text, metadata=meta))
    def code(text, **meta):
        cells.append(nbf.v4.new_code_cell(text, metadata=meta))
    def section(key, title, question):
        md(f'## {key} {title}\n\n{question}', objective=key)
    def insight(key):
        md('### Reading the evidence\n\n'+NARRATIVES[key], objective=key, role='interpretation')
    md('''<div style="background:#142C3C;color:#FAF7EF;padding:40px 44px;border-left:8px solid #DDB772;">
<p><strong>MONTGOMERY COUNTY · TECHNICAL FIELDBOOK</strong></p>
<h1>Crash safety</h1>
<h2>Evidence for the next review</h2>
<p>Abdulla Tarek<br>Data &amp; BI Analyst / Analytics Educator<br>11 September 2026</p>
</div>

**A readable technical report and an executable analysis.** Use the contents to follow a decision question, or inspect the code to reproduce the evidence. The companion HTML report carries the full visual theme; GitHub presents a readable static version and may remove custom styling.

[Interactive dashboard](https://raw.githubusercontent.com/dtarek41/montgomery-crash-safety-capstone/main/dashboard/montgomery-crash-explorer.html) · [Editable slides](../outputs/montgomery-crash-safety-2026-09-11.pptx) · [Themed report](../outputs/montgomery-technical-report-2026-09-11.html)
''', role='cover')
    md('''## Contents

- [Decision brief](#decision-brief)
- [Source and measurement contract](#source-and-measurement-contract)
- [O1 · Annual harm and coverage](#o1-annual-harm-and-coverage)
- [O2 · Timing and provisional 2026](#o2-timing-and-provisional-2026)
- [O3 · Road users](#o3-road-users)
- [O4 · Recorded circumstances](#o4-recorded-circumstances)
- [O5 · First impact and damage](#o5-first-impact-and-damage)
- [O6 · Lighting comparisons](#o6-lighting-comparisons)
- [O7 · Road concentration and sensitivity](#o7-road-concentration-and-sensitivity)
- [Research · Pareto, HIN and weighted priority](#prioritization-research)
- [O8 · Historical geometry and current cases](#o8-historical-geometry-and-current-cases)
- [O9 · Documentary analysis](#o9-documentary-analysis)
- [Recommendations and limitations](#recommendations-and-limitations)
- [References and reproduction](#references-and-reproduction)
''', role='contents')
    md('<a id="decision-brief"></a>\n\n## Decision brief\n\n'+INTRO.split('\n\n',2)[2])
    md('''<a id="source-and-measurement-contract"></a>

## Source and measurement contract

| Contract | Definition and implication |
|---|---|
| Accepted release | `official-2020-2026-20260911T080834`, acquired 11 September 2026 at 08:08:34 UTC |
| Primary window | Complete calendar years 2020–2025. Calendar completeness does not prove coding comparability. |
| Provisional window | 2026 through 9 September. Only January–August enters the matched-year comparison. |
| Report grain | One unique crash report. KSI means at least one linked driver/non-motorist with K/A injury. |
| Person grain | Linked drivers and non-motorists counted once each. Passenger records are unavailable. |
| Vehicle grain | One driver-vehicle record. First-impact categories partition vehicles, but qualifying reports can overlap. |
| Road grain | Unequal reference pieces, at most 500 m, with nearest-road assignment within 150 m in the main screen. |
| Historical HIN | Separate 2015–2019 outcome reference with 88 geometry features. No current outcome equivalence is assumed. |
| Denominators | Counts and shares describe recorded data. No trips, vehicle miles, pedestrian exposure or intervention costs are available. |

The analysis constructs report facts before joining aggregates, retains unknown categories and separates positive involvement from no positive involvement recorded. Source hashes and seven semantic aggregate reconciliations prevent accidental sample or snapshot substitution. Public outputs contain aggregates, without source report identifiers or raw coordinates.
''')
    md(REPRODUCTION.replace('## Reproduction and boundaries','### Reproduction checkpoint'))
    code(SETUP, role='reproduction')
    md('''The source reconstruction matches the accepted complete-year headline: **59,195 reports, 1,351 recorded KSI reports and 1,435 linked KSI people**. The all-years report count includes provisional 2026 and must not replace the complete-year denominator in the findings below.

### Analytical objectives

The nine questions follow the decision from recorded harm to a feasible agency review. Each section places its interpretation directly after the evidence. Detailed tables remain linked for audit rather than repeated in every output.''')
    section('O1','Annual harm and coverage','How did complete-year counts and recorded KSI share change?')
    code("annual = T['annual'].loc[~T['annual'].partial]\nbars(annual, 'year', 'recorded_ksi', 'Recorded KSI reports by complete year')", objective='O1', figure='annual')
    insight('O1')
    code("coverage = T['injury_coverage'].copy()\ncoverage['year_label'] = coverage.year.astype(str) + coverage.year.eq(2026).map({True:'*',False:''})\nbars(coverage, 'year_label', 'unknown_driver_injury_share', 'Unknown driver injury classification', percent=True)", objective='O1', figure='injury-coverage')
    md('''**Coverage changes the interpretation of the count.** Unknown driver injury reaches 6.14% in 2024 and 7.51% in 2025. The January 2024 ACRS revision is documented separately from the measured missingness pattern. Its specific causal contribution remains unresolved. The starred 2026 value is provisional.

The appropriate monitoring output pairs counts with field coverage. The [annual accounting decomposition](../data/capstone-2026-09-11/annual_decomposition.csv) separates arithmetic volume/share contributions and provides no causal explanation.''', objective='O1', role='interpretation')
    section('O2','Timing and provisional 2026','Which observed time windows deserve a closer look?')
    code("matched=T['matched_months'].copy()\nbars(matched, 'year', 'recorded_ksi', 'January–August recorded KSI reports')", objective='O2', figure='matched-year')
    insight('O2')
    for name,key,title,reading in [
        ('month','month','Recorded KSI reports by month','October contains 141 recorded KSI reports. The pooled complete-year count can help choose an observation month, but does not establish seasonality or monthly travel risk.'),
        ('weekday','day_of_week','Recorded KSI reports by weekday','{weekday_peak_names} contains {weekday_peak_count} recorded KSI reports. Use a contrasting weekday when planning observation and collect traffic and pedestrian counts.'),
        ('hour','hour','Recorded KSI reports by local clock hour','Hourly counts help specify observation windows. A high count can reflect more travel, while a high small-cell share can be unstable. This is a scheduling input, not per-hour travel risk.')]:
        if name=='weekday':
            source="timing=complete('weekday').sort_values('day_of_week')\ntiming['label']=timing.day_of_week.map(dict(enumerate(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])))\nbars(timing,'label','recorded_ksi','Recorded KSI reports by weekday')"
        else:
            source=f"timing=complete('{name}').sort_values('{key}')\nbars(timing,'{key}','recorded_ksi','{title}')"
        code(source, objective='O2', figure=name)
        md(f'**Interpretation.** {reading}\n\nPopulation: complete 2020–2025. [Full {name} table](../data/capstone-2026-09-11/{name}.csv).', objective='O2', role='interpretation')
    section('O3','Road users','Which involvement groups carry the recorded burden?')
    code("users=complete('road_users').sort_values('ksi_share')\nbars(users,'road_user','ksi_share','Recorded KSI share within involvement group',percent=True,horizontal=True)", objective='O3', figure='road-users')
    insight('O3')
    code("people=complete('people_severity')\nperson_summary=people.groupby('person_type').people.sum().rename('linked_people').to_frame()\nperson_summary['ksi_people']=people.loc[people.severity.isin(['K','A'])].groupby('person_type').people.sum()\nassert person_summary.ksi_people.sum()==SUMMARY['complete_ksi_people']\ndisplay(person_summary)", objective='O3')
    md('''**Person counts answer a different question.** The 387 KSI pedestrian people and the 382 pedestrian-involved KSI reports have different units. A pedestrian-involved KSI report can contain a different injured person. Missing passenger records keep both outcomes partial.''', objective='O3', role='interpretation')
    section('O4','Recorded circumstances','Which coded circumstances are sufficiently interpretable for a review?')
    code("context=complete('contexts')\nunknown=context.loc[context.category.eq('Unknown') & context.dimension.isin(['drivers_distraction_status','intersection_type'])].copy()\nunknown['label']=unknown.dimension.map({'drivers_distraction_status':'Distraction','intersection_type':'Intersection type'})\nbars(unknown,'label','report_share','Unknown classification as a share of reports',percent=True)", objective='O4', figure='unknown-context')
    insight('O4')
    code("compact(context.loc[context.dimension.eq('drivers_substance_status')],['category','reports','recorded_ksi','ksi_share'])", objective='O4')
    md('''**The substance finding supports a narrative-review question.** The 4.89% recorded KSI share in 3,519 substance-involved reports is an association subject to selection, coding and confounding. Retain all categories and their denominators. [Full context table with pre/post-2024 and known-injury populations](../data/capstone-2026-09-11/contexts.csv).''', objective='O4', role='interpretation')
    section('O5','First impact and damage','What do vehicle records add to a movement review?')
    code("impact=complete('vehicle_impact_counts')\ntotal_vehicles=int(impact.loc[impact.impact_region.eq('all'),'vehicles'].iloc[0])\nregions=impact.loc[impact.impact_region.ne('all')].sort_values('vehicles')\nassert regions.vehicles.sum()==total_vehicles\nbars(regions,'impact_region','vehicles','First impact by driver-vehicle',horizontal=True)", objective='O5', figure='impact')
    insight('O5')
    code("damage=complete('vehicle_damage').loc[lambda x:x.impact_region.eq('all')].sort_values('vehicles')\nbars(damage,'damage_category','vehicles','Recorded vehicle damage, all impact locations',horizontal=True)", objective='O5', figure='damage')
    md('''**Disabling damage is the largest recorded category:** 40,283 of 103,093 driver-vehicles (39.07%). Damage describes the vehicle's recorded condition. Narratives, movements and person linkage are required before inferring collision mechanics or injury causation.''', objective='O5', role='interpretation')
    section('O6','Lighting comparisons','Does the darkness contrast persist with a common year and road-user mix?')
    code("std=T['lighting_standardization'].loc[lambda x:x.population.eq('2020-2025 all reports')]\nfig,ax=plt.subplots(figsize=(11,4.5))\nfor i,r in enumerate(std.itertuples()):\n    a,b=100*r.daylight_standardized_share,100*r.dark_standardized_share\n    ax.plot([a,b],[i,i],color=MUTED,linewidth=2)\n    ax.scatter([a,b],[i,i],c=[MUTED,HARM],s=130,zorder=3)\n    ax.text(a,i+.17,f'Daylight {a:.2f}%',ha='center',color=MUTED)\n    ax.text(b,i-.22,f'Darkness {b:.2f}%',ha='center',color=HARM,weight='bold')\nax.set_yticks([0,1],['Lighted comparison','Unlighted comparison']); ax.set_ylim(-.6,1.6); ax.set_xlim(0,3.4)\nax.set_xlabel('Standardized recorded KSI share (%)'); ax.set_title('Separate supported populations, both with a positive darkness contrast',loc='left',weight='bold',pad=24)\nax.tick_params(length=0); plt.tight_layout(); plt.show()", objective='O6', figure='lighting-standardization')
    insight('O6')
    code("compact(T['lighting_standardization'],['population','comparison','supported_reports','excluded_pair_reports','supported_strata','difference_pp'])", objective='O6')
    md('''**The direction persists in every supported sensitivity population.** Different support counts mean the comparisons do not share a single population. The known-injury subset is selected and does not recover unknown labels. Weather and road-surface patterns remain descriptive in the [context evidence](../data/capstone-2026-09-11/contexts.csv).''', objective='O6', role='interpretation')
    section('O7','Road concentration and sensitivity','What review workload follows from cumulative observed burden?')
    code("ranking=complete('screen_ranking').sort_values(['recorded_ksi','segment_id'],ascending=[False,True])\nscreen=complete('screen_thresholds').loc[lambda x:x.threshold.eq(.5)].iloc[0]\nfig,ax=plt.subplots(figsize=(11,4.8))\nx=pd.Series(range(1,len(ranking)+1)); y=ranking.recorded_ksi.cumsum().to_numpy()/ranking.recorded_ksi.sum()*100\nax.plot(x,y,color=ROAD,linewidth=2.5); ax.scatter([screen.selected_pieces],[50],color=ROAD,s=90)\nax.annotate('538 pieces capture 50% of assigned KSI',xy=(538,50),xytext=(5000,34),arrowprops={'arrowstyle':'-','color':MUTED},fontsize=12)\nax.set(xlabel='Reference pieces ordered by recorded KSI count',ylabel='Cumulative assigned KSI (%)',ylim=(0,104),xlim=(0,len(ranking)))\nax.set_title('Observed burden concentrates on a small portion of reference pieces',loc='left',weight='bold',pad=24)\nplt.tight_layout(); plt.show()", objective='O7', figure='cumulative-concentration')
    insight('O7')
    code("tie=pd.DataFrame({'ordering':['Shortest tied pieces first','Stable identifier order','Longest tied pieces first'],'miles':[screen.shortest_tie_miles,screen.selected_miles,screen.longest_tie_miles]})\nfig,ax=plt.subplots(figsize=(11,4.4))\nmarks=ax.barh(tie.ordering,tie.miles,color=[MUTED,ROAD,MUTED]); ax.bar_label(marks,labels=[f'{x:.2f} miles' for x in tie.miles],padding=7)\nax.set_xlim(0,125);ax.set_xticks([]);ax.set_title('Each ordering captures 672 KSI reports across different selected pieces',loc='left',weight='bold',pad=25)\nax.tick_params(length=0);ax.spines['bottom'].set_visible(False);plt.tight_layout();plt.show()", objective='O7', figure='ties')
    md('''**Tie sensitivity is material to workload.** The captured count stays constant, while selected pieces and individual reports can change. The 33.31–101.76-mile range changes only equal-count ordering at the cutoff. Stable identifiers give one reproducible list, but do not establish that its 417 selected one-KSI pieces deserve priority over the 672 excluded tied pieces. The 50% target is an analytical choice, not an agency mandate.''', objective='O7', role='interpretation')
    code("compact(complete('screen_robustness_grid'),['maximum_assignment_metres','threshold','assigned_ksi','selected_pieces','selected_ksi','selected_miles','shortest_tie_miles','longest_tie_miles'])", objective='O7')
    md('''**Distance and capture target change the candidate workload.** This nine-setting grid tests 50/100/150 m assignment and 40/50/60% capture. It does not test every tie permutation or validate future risk. [Piece stability](../data/capstone-2026-09-11/screen_stability.csv) and [ranked aggregate evidence](../data/capstone-2026-09-11/screen_ranking.csv) preserve the audit trail.''', objective='O7', role='interpretation')
    md(PRIORITY_RESEARCH, role='research', objective='O7')
    code("historical_sensitivity=pd.read_csv(REPO/'data/validated/priority_sensitivity.csv')\ncompact(historical_sensitivity,['scenario','top10_overlap_with_base','ksi_weight','ped_cycle_weight','equity_weight'])", objective='O7')
    md('''**Historical priorities depend on the chosen values.** Relative to the original base top ten, burden-only retains 4, pedestrian/cyclist emphasis retains 9 and equity emphasis retains 8. These are 2020–2024 sensitivity results. They do not validate a current ranking, and the overlapping factors express value judgements rather than independent risk predictors.''', objective='O7', role='interpretation')
    section('O8','Historical geometry and current cases','Which location comparisons survive exact population and project-limit checks?')
    md("**Left:** historical 2015–2019 HIN geometry. **Right:** current 2020–2025 analytical screen. Identical projected bounds, with 10 km scales.", objective="O8")
    code("display(Image(filename=str(REPO/'assets/presentation/capstone-network-2026-09-11.png')))", objective='O8', figure='paired-network')
    insight('O8')
    code("compact(complete('review_cases'),['road_name','candidate_2020_24_reports','candidate_2020_24_recorded_ksi','reports','recorded_ksi','candidate_within_20m_hin_length_share','applicability'])", objective='O8')
    md('''**The current counts update the evidence, not the original selection rationale.** Bel Pre is 60 reports/3 recorded KSI, Randolph 27/3 and Cherry Hill 8/2. The prior 2020–2024 counts are shown for provenance. Randolph's zero geometric overlap with the cited historical interval blocks transfer of its corridor status. Current asset responsibility still requires confirmation.''', objective='O8', role='interpretation')
    section('O9','Documentary analysis','How do official status, authority and dependencies constrain follow-up?')
    md('''The coding unit is one official action/project statement. The 12 purposively selected records retain the source period, page, exact corridor, responsible role, explicit status, analyst interpretation and action. They are not a representative sample of agency performance. No interviews, site inspection or inter-rater reliability statistic are claimed.''', objective='O9')
    code("documentary=pd.DataFrame(DOC['records'])\ncompact(documentary.loc[documentary.id.isin(['D02','D04','D07','D10'])],['id','corridor','status','owner'])", objective='O9')
    insight('O9')
    code("display(Markdown(DOC['synthesis']))", objective='O9')
    md('''**Delivery stages remain separate.** Design, construction, completion, a dependency and an explicit delay have different implications. Bel Pre's signal package is separate from its corridor design. Cherry Hill's stormwater submission does not establish approval. Status in the Q3 evidence ends in March 2026 and does not establish today's completion.

The [full documentary codebook](../docs/capstone_documentary_evidence.json) preserves all 12 records, source URLs, interpretations and unresolved boundaries.''', objective='O9', role='interpretation')
    md('<a id="recommendations-and-limitations"></a>\n\n## Recommendations and limitations\n\n'+CLOSE.split('## Appendix:')[0].replace('## Interpretation bridge','### Interpretation bridge').replace('## Recommendations and evaluation','### Recommendations and evaluation').replace('## Limitations','### Limitations'), role='actions')
    md('''<a id="references-and-reproduction"></a>

## References and reproduction

The report, slides and public dashboards use the same accepted source release. The browser and native Power BI dashboard expose descriptive filters. Fixed lighting standardization, spatial sensitivity, documentary research and recommendation reasoning live in the notebook and slides. The [objective coverage map](../docs/objective_coverage.md) identifies the exact coverage; a filtered dashboard does not recompute the whole report.

### Primary research references

- [SCAG Toolbox Training: High Injury Network](https://www.youtube.com/watch?v=TaJ9Vk6T-yM). Corridor-screening examples, verified video/transcript. The relevant intervals are linked in the research section above.
- [County incident source](https://data.montgomerycountymd.gov/d/bhju-22kf), [driver records](https://data.montgomerycountymd.gov/d/mmzv-x632) and [non-motorist records](https://data.montgomerycountymd.gov/d/n7fk-dce5). Exact accepted acquisition and hashes are preserved in the source manifest.
- [Source and reproduction guide](../docs/data_sources_and_reproduction.md) and [dated analytical tables](../data/capstone-2026-09-11/).

### Official documentary sources
''')
    code("for key,value in DOC['sources'].items():\n    display(Markdown(f\"- **[{value['title']}]({value['url']})** — {value['period']}. {value['role']}.\"))", role='references')
    md('''### Assumptions, validation and future work

The accepted definitions are explicit rather than silently harmonized. Unknown injury remains unknown. Missing comparison cells stay excluded. Reference-piece proximity requires site verification. Dated documents establish only their stated period and scope.

A new source snapshot requires regenerated tables, executed analysis and narrative review. A future priority queue additionally needs approved factors, compatible spatial and temporal grains, documented weights and sensitivity checks. Any treatment evaluation requires comparable outcome definitions, exposure where feasible, comparison sites and attention to regression to the mean.

Historical predictive research is preserved in [Historical_research_2020_2024.ipynb](Historical_research_2020_2024.ipynb). Its 2025 unknown-injury comparability gate failed: **7.5146% observed versus 7.1370% maximum**. It remains non-comparable stress evidence and does not support current future-road-risk claims.

### Final reproduction checks

The checks below reconcile the same accepted aggregate release. They verify source alignment and calculation consistency, not causal identification or the truth of unrecorded outcomes.''')
    code("assert SUMMARY"+FINALCHECK, role='validation')
    notebook=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.12'},'report':{'title':'Montgomery crash safety: technical fieldbook','release_id':'official-2020-2026-20260911T080834','author':'Abdulla Tarek'}})
    nbf.validate(notebook)
    nbf.write(notebook,ROOT/'notebooks_or_analysis/Notebook.ipynb')
    print(f'Authored {len(cells)} cells; execution required.')

if __name__=='__main__':
    build()
