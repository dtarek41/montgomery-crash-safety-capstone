"""Meaningful counterexamples for diagnostic accounting and selection ambiguity."""
import numpy as np
import pandas as pd
import pytest

from analysis.diagnostics import (count_change_decomposition,
    composition_decomposition, priority_stability_tables, road_user_context,
    categorical_associations)
from analysis.rebuild import add_priority, rates


def test_count_decomposition_allows_offsetting_changes_with_no_net_change():
    annual=pd.DataFrame({'year':[1,2],'crashes':[100,200],'recorded_ksi':[10,10]})
    row=count_change_decomposition(annual).iloc[0]
    assert row.recorded_ksi_change==0
    assert row.report_volume_component==pytest.approx(7.5)
    assert row.severity_share_component==pytest.approx(-7.5)


def test_composition_change_with_constant_group_rates():
    table=pd.DataFrame({'context_family':['user']*4,'context':['a','b','a','b'],
        'year':[1,1,2,2], 'crashes':[80,20,20,80], 'recorded_ksi':[8,10,2,40]})
    result=composition_decomposition(table,[(1,2)])
    assert result.mix_component_pp.sum()==pytest.approx(24.)
    assert result.within_group_component_pp.sum()==pytest.approx(0.)
    assert result.total_share_change_pp.unique()==pytest.approx([24.])


def test_missing_group_denominator_is_not_an_imputed_zero_rate():
    table=pd.DataFrame({'context_family':['user']*3,'context':['a','b','a'],
        'year':[1,1,2], 'crashes':[80,20,100], 'recorded_ksi':[8,10,10]})
    result=composition_decomposition(table,[(1,2)])
    assert len(result)==1 and result.iloc[0].status.startswith('Unavailable:')
    assert 'mix_component_pp' not in result.columns


def test_sparse_non_events_are_flagged_in_composition_comparison():
    table=pd.DataFrame({'context_family':['user']*2,'context':['a','a'],
        'year':[1,2], 'crashes':[20,20], 'recorded_ksi':[19,18]})
    result=composition_decomposition(table,[(1,2)])
    assert result.status.eq('Sparse cell: descriptive only').all()


def test_recorded_user_groups_are_exclusive_when_both_types_occur():
    facts=pd.DataFrame({'non_motorists_pedestrian':[True,False,False,False],
        'non_motorists_cyclist':[True,True,False,False],
        'non_motorists_other_non_motorist':[True,True,True,False]})
    assert road_user_context(facts).tolist()==[
        'Pedestrian involved','Cyclist, no pedestrian','Other non-motorist only','No non-motorist record']


def test_priority_tie_bounds_cover_every_permitted_boundary_selection():
    from itertools import combinations
    frame=pd.DataFrame({'segment_id':['a','b','c','d','e'], 'road_name':['A','B','C','D','E'],
        'ksi_count':[3,2,2,2,1], 'ped_cycle_ksi':[0,0,2,1,1],
        'equity_ksi':[0,0,2,0,1], 'length_m':[100.]*5})
    priority=add_priority(frame)
    audit=priority_stability_tables(priority,top_n=3)['priority_cutoff_ties']
    base=set(priority.head(3).segment_id)
    for row in audit.itertuples():
        score='score_'+row.scenario
        cutoff=priority.sort_values('rank_'+row.scenario).iloc[2]
        prefix=set(priority.loc[(priority[score]>cutoff[score]) |
            ((priority[score]==cutoff[score]) & (priority.ksi_count>cutoff.ksi_count)), 'segment_id'])
        boundary=set(priority.loc[(priority[score]==cutoff[score]) &
            (priority.ksi_count==cutoff.ksi_count),'segment_id'])
        overlaps=[len(base & (prefix | set(c))) for c in combinations(boundary,3-len(prefix))]
        assert min(overlaps)==row.overlap_min_if_ids_reordered
        assert max(overlaps)==row.overlap_max_if_ids_reordered


def test_equal_scores_with_different_ksi_do_not_create_id_selection_ambiguity():
    frame=pd.DataFrame({'segment_id':['a','b','c'], 'road_name':['A','B','C'],
        'ksi_count':[3,2,1], 'ped_cycle_ksi':[0]*3,'equity_ksi':[0]*3,'length_m':[100.]*3})
    for scenario in ['base','burden_only','ped_cycle_emphasis','equity_emphasis']:
        frame['score_'+scenario]=1.
        frame['rank_'+scenario]=[1,2,3]
    audit=priority_stability_tables(frame,top_n=1)['priority_cutoff_ties']
    assert audit.boundary_tied_segments.eq(1).all()
    assert not audit.selection_ambiguous_at_cutoff.any()


def test_nominal_association_is_invariant_to_category_names():
    frame=pd.DataFrame({'report_no':range(100),'year':[2020]*100,
        'recorded_ksi':[True]*10+[False]*40+[True]*30+[False]*20,
        'light':['Daylight']*50+['Dark - Lighted']*50,
        'weather':['Clear']*100,'surface_condition':['Dry']*100,'route_type':['County']*100,
        'non_motorists_pedestrian':[False]*100,'non_motorists_cyclist':[False]*100,
        'non_motorists_other_non_motorist':[False]*100,
        'unknown_value_people':[0]*100,'drivers_person_count':[1]*100})
    result=categorical_associations(frame,rates)['categorical_association_screen']
    before=result.loc[result.field.eq('light'),'cramers_v'].to_numpy()
    frame['light']=frame.light.map({'Daylight':'Category 900','Dark - Lighted':'Category 1'})
    changed=categorical_associations(frame,rates)['categorical_association_screen']
    after=changed.loc[changed.field.eq('light'),'cramers_v'].to_numpy()
    assert np.allclose(before,after)
    assert before[0]==pytest.approx(np.sqrt(1/6))
    assert result.loc[result.field.eq('weather'),'cramers_v'].isna().all()
