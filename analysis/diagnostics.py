"""Aggregate diagnostic evidence; accounting and associations are not causes.

All inputs are the existing prepared report-grain facts or ranked segment table.
This module does not read raw records, fit a predictive model, or infer exposure.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

USER_GROUPS = ['Pedestrian involved', 'Cyclist, no pedestrian',
               'Other non-motorist only', 'No non-motorist record']
PRIORITY_SCENARIOS = ['base', 'burden_only', 'ped_cycle_emphasis', 'equity_emphasis']


def road_user_context(facts):
    """Mutually exclusive recorded involvement, pedestrian first when both occur."""
    return pd.Series(np.select(
        [facts.non_motorists_pedestrian, facts.non_motorists_cyclist,
         facts.non_motorists_other_non_motorist], USER_GROUPS[:3],
        default=USER_GROUPS[3]), index=facts.index, name='road_user_context')


def count_change_decomposition(yearly, comparisons=None):
    """Exact symmetric decomposition of K=N*p, in recorded-KSI-report units."""
    annual = yearly.set_index('year').sort_index()
    if comparisons is None:
        years = annual.index.tolist()
        comparisons = list(zip(years[:-1], years[1:]))
        if len(years) > 2:
            comparisons.append((years[0], years[-1]))
    rows = []
    for start, end in comparisons:
        a, b = annual.loc[start], annual.loc[end]
        n0, n1 = a.crashes, b.crashes
        if n0 <= 0 or n1 <= 0:
            raise ValueError('Both comparison periods need a nonzero report denominator.')
        p0, p1 = a.recorded_ksi/n0, b.recorded_ksi/n1
        volume = (n1-n0)*(p0+p1)/2
        share = (p1-p0)*(n0+n1)/2
        change = b.recorded_ksi-a.recorded_ksi
        if not np.isclose(volume+share, change):
            raise AssertionError('Count decomposition does not reconcile.')
        rows.append({'from_year':int(start), 'to_year':int(end),
            'report_change':int(n1-n0), 'recorded_ksi_change':int(change),
            'share_change_pp':100*(p1-p0), 'report_volume_component':volume,
            'severity_share_component':share,
            'interpretation':'Accounting components, not exposure or causal effects.'})
    return pd.DataFrame(rows)


def composition_decomposition(context_rates, comparisons):
    """Exact change in recorded severity share: composition plus within-group.

    Context families are separate decompositions of the same total. Their
    components must not be added together. No rate is imputed for an absent cell.
    """
    rows = []
    for family, table in context_rates.groupby('context_family', sort=False):
        for start, end in comparisons:
            pair = table.loc[table.year.isin([start, end])]
            n = pair.pivot(index='context', columns='year', values='crashes')
            k = pair.pivot(index='context', columns='year', values='recorded_ksi')
            if start not in n or end not in n or n.isna().any().any() or n.le(0).any().any():
                rows.append({'context_family':family, 'from_year':start, 'to_year':end,
                    'status':'Unavailable: a category lacks a denominator in one period.'})
                continue
            w0, w1 = n[start]/n[start].sum(), n[end]/n[end].sum()
            p0, p1 = k[start]/n[start], k[end]/n[end]
            mix = (w1-w0)*(p0+p1)/2
            within = (p1-p0)*(w0+w1)/2
            delta = k[end].sum()/n[end].sum()-k[start].sum()/n[start].sum()
            if not np.isclose(mix.sum()+within.sum(), delta):
                raise AssertionError('Composition decomposition does not reconcile.')
            for context in n.index:
                rows.append({'context_family':family, 'from_year':start, 'to_year':end,
                    'context':context, 'crashes_from':int(n.at[context,start]),
                    'crashes_to':int(n.at[context,end]), 'share_from':float(p0[context]),
                    'share_to':float(p1[context]), 'mix_component_pp':100*mix[context],
                    'within_group_component_pp':100*within[context],
                    'total_share_change_pp':100*delta,
                    'status':'Sparse cell: descriptive only' if (
                        min(k.loc[context]) < 10 or min(n.loc[context]-k.loc[context]) < 10
                    ) else 'Descriptive comparison'})
    return pd.DataFrame(rows)


def diagnostic_tables(facts, rates):
    """Reuse the pipeline rate calculation; export only report-level aggregates."""
    yearly = rates(facts, 'year')
    decomposition = count_change_decomposition(yearly)
    comparisons = list(decomposition[['from_year','to_year']].itertuples(index=False,name=None))
    contexts = facts[['year','report_no','recorded_ksi']].copy()
    contexts['road_user'] = road_user_context(facts)
    # Keep Unknown distinct rather than merging it with observed lighting.
    contexts['lighting'] = facts.light
    rates_by_context = []
    for family in ['road_user','lighting']:
        table = rates(contexts, ['year',family]).rename(columns={family:'context'})
        table['context_family'] = family
        table['sparse_cell'] = table.recorded_ksi.lt(10) | (table.crashes-table.recorded_ksi).lt(10)
        table['unknown_category'] = table.context.isin(['Unknown','Dark - Unknown Lighting'])
        rates_by_context.append(table)
    context_rates = pd.concat(rates_by_context, ignore_index=True)
    coverage = []
    for year, group in facts.groupby('year'):
        uncertain = group.unknown_value_people.gt(0) | group.drivers_person_count.eq(0)
        unresolved_negative = ~group.recorded_ksi & uncertain
        coverage.append({'year':int(year), 'crashes':len(group),
            'recorded_ksi':int(group.recorded_ksi.sum()),
            'recorded_driver_people':int(group.drivers_person_count.sum()),
            'unknown_driver_injury_people':int(group.drivers_unknown_value_people.sum()),
            'recorded_non_motorist_people':int(group.non_motorists_person_count.sum()),
            'unknown_non_motorist_injury_people':int(group.non_motorists_unknown_value_people.sum()),
            'reports_without_driver_record':int(group.drivers_person_count.eq(0).sum()),
            'reports_with_unknown_recorded_person_injury':int(group.unknown_value_people.gt(0).sum()),
            'no_recorded_ksi_with_incomplete_linked_coverage':int(unresolved_negative.sum()),
            'fatal_report_without_recorded_fatal_person':int(group.fatal_report_without_recorded_fatal_person.sum()),
            'unknown_light_reports':int(group.light.isin(['Unknown','Dark - Unknown Lighting']).sum()),
            'unknown_substance_reports':int(group.drivers_substance_status.eq('Unknown').sum()),
            'unknown_distraction_reports':int(group.drivers_distraction_status.eq('Unknown').sum()),
            'scope_note':'Flags describe available linked records; passengers remain unavailable in every year.'})
    return {'yearly_decomposition':decomposition, 'year_context_rates':context_rates,
        'composition_decomposition':composition_decomposition(context_rates, comparisons),
        'coverage_by_year':pd.DataFrame(coverage)}


def categorical_associations(facts, rates):
    """Predeclared descriptive category screen, not independent-significance tests.

    Cramer's V is calculated from a contingency table, never numerical category
    codes. Its pooled value is an effect summary, not adjustment for year, road
    user or spatial clustering. No p-values or causal acceptance flags are used.
    """
    frame=facts.copy()
    frame['road_user_context']=road_user_context(frame)
    fields=['road_user_context','light','weather','surface_condition','route_type']
    summary=[]
    for period, subset in [('2020–24',frame)]+[(str(y),g) for y,g in frame.groupby('year')]:
        for field in fields:
            tab=pd.crosstab(subset[field],subset.recorded_ksi).reindex(columns=[False,True],fill_value=0)
            observed=tab.to_numpy(dtype=float)
            expected=observed.sum(axis=1,keepdims=True)*observed.sum(axis=0,keepdims=True)/observed.sum()
            valid=(expected>0).all() and len(tab)>1
            chi=float(((observed-expected)**2/expected).sum()) if valid else np.nan
            v=float(np.sqrt(chi/observed.sum())) if valid else np.nan
            summary.append({'period':period,'field':field,'crashes':len(subset),
                'categories':len(tab),'cramers_v':v,
                'cells_expected_below_5':int((expected<5).sum()),
                'unknown_reports':int(subset[field].isin(['Unknown','Dark - Unknown Lighting']).sum()),
                'interpretation':'Descriptive association; no independence test, causal effect or feature-importance claim.'})
    strata=frame[['report_no','recorded_ksi','year','light','road_user_context']]
    strata=rates(strata,['year','road_user_context','light'])
    strata['sparse_cell']=strata.recorded_ksi.lt(10)|(strata.crashes-strata.recorded_ksi).lt(10)
    # Label-coverage sensitivity is deliberately separate from official totals.
    known=frame.unknown_value_people.eq(0)&frame.drivers_person_count.gt(0)
    sensitivity=[]
    for label, subset in [('All reports',frame),('Known linked-person injury and driver record',frame.loc[known])]:
        table=rates(subset,['year','road_user_context'])
        table['coverage_subset']=label
        sensitivity.append(table)
    return {'categorical_association_screen':pd.DataFrame(summary),
            'year_user_lighting_rates':strata,
            'label_coverage_sensitivity':pd.concat(sensitivity,ignore_index=True)}


def priority_stability_tables(priority, top_n=10):
    """Audit exact score/KSI cutoff ties, not merely equal scores.

    Overlap bounds vary only the ID tie-breaker in a scenario, keeping the
    published base selection fixed. Bounds do not test alternative road data.
    """
    if not priority.segment_id.is_unique:
        raise ValueError('Priority stability requires unique segment IDs.')
    if not 0 < top_n <= len(priority):
        raise ValueError('top_n must be between one and the number of segments.')
    base = set(priority.sort_values('rank_base').head(top_n).segment_id)
    ties, selections = [], {}
    for scenario in PRIORITY_SCENARIOS:
        score = 'score_'+scenario
        ordered = priority.sort_values('rank_'+scenario)
        selected = set(ordered.head(top_n).segment_id)
        selections[scenario] = selected
        cutoff = ordered.iloc[top_n-1]
        same_score = priority[score].eq(cutoff[score])
        prefix = set(priority.loc[priority[score].gt(cutoff[score]) |
            (same_score & priority.ksi_count.gt(cutoff.ksi_count)), 'segment_id'])
        boundary = set(priority.loc[same_score & priority.ksi_count.eq(cutoff.ksi_count),'segment_id'])
        slots = top_n-len(prefix)
        fixed = len(prefix & base)
        lo = fixed+max(0, slots-len(boundary-base))
        hi = fixed+min(slots, len(boundary & base))
        actual = len(selected & base)
        assert lo <= actual <= hi
        ties.append({'scenario':scenario, 'top_n':top_n, 'deterministic_overlap_with_base':actual,
            'cutoff_score':float(cutoff[score]), 'cutoff_ksi':int(cutoff.ksi_count),
            'fixed_prefix_segments':len(prefix), 'boundary_tied_segments':len(boundary),
            'boundary_slots':slots, 'overlap_min_if_ids_reordered':lo,
            'overlap_max_if_ids_reordered':hi,
            'selection_ambiguous_at_cutoff':len(boundary)>slots})
    union = set.union(*selections.values())
    cols = ['segment_id','road_name','ksi_count','ped_cycle_ksi','equity_ksi','length_m']
    cols += ['rank_'+scenario for scenario in PRIORITY_SCENARIOS]
    candidates = pd.DataFrame(priority.loc[priority.segment_id.isin(union),cols].copy())
    candidates['top_n_scenario_count'] = candidates.segment_id.map(
        lambda segment:sum(segment in selection for selection in selections.values()))
    candidates['all_tested_scenarios'] = candidates.top_n_scenario_count.eq(len(PRIORITY_SCENARIOS))
    candidates = candidates.sort_values(['top_n_scenario_count','rank_base'],ascending=[False,True])
    return {'priority_cutoff_ties':pd.DataFrame(ties),
            'priority_candidate_stability':candidates.reset_index(drop=True)}


def visible_audit(summary, manifest):
    """Display existing controls without rebuilding or duplicating data preparation."""
    q, s, e = (summary[key] for key in ['crash_qa','spatial_qa','equity_qa'])
    rows = [
        ('Source population','Full incident extract',q['raw_incidents'],'One report per incident; dates must parse.'),
        ('Period population','2020–24 reports',q['crashes'],'Complete calendar years; no sample fallback.'),
        ('Recorded outcome','Reports with recorded KSI',q['recorded_ksi_crashes'],'Driver/non-motorist outcome; passengers unavailable.'),
        ('Recorded outcome','Recorded KSI people',q['recorded_ksi_people'],'Person count differs from report count.'),
        ('Join coverage','Driver orphan reports',q['drivers_orphan_reports'],'Child reports checked against full incident extract.'),
        ('Join coverage','Non-motorist orphan reports',q['non_motorists_orphan_reports'],'Person tables aggregate before validated one-to-one report joins.'),
        ('Person grain','Duplicate non-motorist rows removed',q['non_motorists']['duplicate_person_rows_removed'],'Repeated report/person key, same severity; conflicts fail.'),
        ('Coverage gap','Reports without driver records',q['missing_driver_crashes'],'Absence is not zero unobserved injury.'),
        ('Coverage gap','Unknown driver injury records',q['drivers']['unknown_injury_severity'],'Inspect year distribution before comparisons/model labels.'),
        ('Coverage gap','Fatal reports without linked fatal person',q['fatal_reports_without_recorded_fatal_person'],'Do not silently equate report and person outcome definitions.'),
        ('Road geometry','Unique road pieces',s['segments'],'Coincident geometry removed; pieces are no longer than 500 m.'),
        ('Road assignment','Assigned recorded KSI reports',s['assigned_ksi'],'One nearest segment within 150 m; proximity is not verified road identity.'),
        ('Road assignment','Unassigned recorded KSI reports',s['unassigned_ksi'],'Retained in county descriptive totals.'),
        ('Road assignment','KSI reports with tied nearest segments',s['tied_ksi'],'Deterministic segment ID resolves equal-distance ties.'),
        ('Equity context','KSI reports outside matched CEI polygons',e['unmatched_ksi'],'Area context; not personal disadvantage or causal evidence.'),
    ]
    table = pd.DataFrame(rows,columns=['stage','check','value','interpretation'])
    fingerprints = pd.DataFrame([{'source':name, **entry} for name,entry in manifest.items()])
    return {'preparation_audit':table,'source_fingerprints':fingerprints}
