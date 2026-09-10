"""Counterexamples for the public aggregate and dynamic-screen contract."""
import pandas as pd
import pytest
from analysis.dashboard_data import aggregate_facts, observed_screen
from analysis.refresh_dashboard import selected_schema, same_data, private_destination
from analysis.evaluation_2025 import FIELDS, SOURCES


def test_screen_ties_cross_threshold_with_minimum_prefix_and_permutation_stability():
    geometry = pd.DataFrame({'segment_id': ['a','b','c','d','e'], 'length_mi': [10.,1.,3.,6.,2.]})
    counts = pd.DataFrame({'segment_id': ['a','b','c','d','e','UNASSIGNED'], 'reports': [8,5,4,3,2,10], 'recorded_ksi': [3,2,2,2,1,9]})
    ranked, info = observed_screen(counts, geometry)
    assert ranked.loc[ranked.in_screen].segment_id.tolist() == ['a','b']
    assert info['assigned_ksi'] == 10 and info['selected_ksi'] == 5
    assert info['cutoff_tied_pieces'] == 3 and info['selected_from_cutoff_tie'] == 1
    assert info['shortest_tie_miles'] == 11 and info['longest_tie_miles'] == 16
    assert ranked.loc[ranked.in_screen].recorded_ksi.iloc[:-1].sum() < .5*info['assigned_ksi']
    other, changed = observed_screen(counts.sample(frac=1,random_state=4), geometry.sample(frac=1,random_state=8))
    pd.testing.assert_frame_equal(ranked, other)
    assert info == changed


@pytest.mark.parametrize('rows', [[], [('UNASSIGNED',5,2)], [('a',5,0)]])
def test_no_assigned_ksi_produces_empty_screen(rows):
    counts = pd.DataFrame(rows,columns=['segment_id','reports','recorded_ksi'])
    ranked, info = observed_screen(counts, pd.DataFrame({'segment_id':['a'],'length_mi':[1.]}))
    assert not ranked.in_screen.any()
    assert info['selected_pieces'] == info['selected_ksi'] == info['selected_miles'] == 0
    assert info['cutoff_ksi'] is None


def test_reject_unknown_road_ids_duplicate_reference_and_invalid_threshold():
    geometry = pd.DataFrame({'segment_id':['a'],'length_mi':[1.]})
    counts = pd.DataFrame({'segment_id':['x'],'reports':[1],'recorded_ksi':[1]})
    with pytest.raises(ValueError,match='Unknown segment'): observed_screen(counts,geometry)
    counts.segment_id='a'
    with pytest.raises(ValueError,match='Duplicate'): observed_screen(counts,pd.concat([geometry,geometry]))
    for share in [0,-1,1.01]:
        with pytest.raises(ValueError,match='share'): observed_screen(counts,geometry,share)


def test_public_grains_reconcile_without_record_ids_or_road_time_join():
    facts=pd.DataFrame({'report_no':['private-A','private-B','private-C','private-D'],
        'year':[2020,2020,2021,2021],'month':[1,2,3,4],'day_of_week':[0,1,2,3],'hour':[4,5,6,7],
        'recorded_ksi':[True,True,False,True],'drivers_person_count':[1,2,0,1],
        'drivers_unknown_value_people':[0,1,0,0], 'non_motorists_pedestrian':[True,False,False,False],
        'non_motorists_cyclist':[True,True,False,False], 'non_motorists_other_non_motorist':[True,True,True,False]})
    assignments=pd.DataFrame({'report_no':facts.report_no,'segment_id':['a',None,'a','b'],'nearest_tie_count':[1,0,2,1]})
    result=aggregate_facts(facts,assignments)
    for frame in result.values():
        assert frame.reports.sum()==4 and frame.recorded_ksi.sum()==3
        assert 'report_no' not in frame and 'private-' not in frame.to_csv(index=False)
    assert 'UNASSIGNED' in set(result['segment_counts'].segment_id)
    assert 'segment_id' not in result['patterns']
    assert not {'month','hour','day_of_week'} & set(result['segment_counts'])
    coverage=result['coverage']
    assert coverage.assigned_ksi.sum()==2 and coverage.unknown_driver_injuries.sum()==1
    assert coverage.missing_driver_reports.sum()==1 and coverage.assignment_tied_reports.sum()==1
    with pytest.raises(ValueError,match='one explicit'): aggregate_facts(facts,assignments.iloc[:-1])
    with pytest.raises(ValueError,match='unique'): aggregate_facts(pd.concat([facts,facts.iloc[:1]]),assignments)


def test_schema_requires_field_type_and_label_not_only_presence():
    fields=FIELDS['drivers']
    metadata={'columns':[{'fieldName':f,'name':label,'dataTypeName':'calendar_date' if f=='crash_date_time' else 'text'} for f,label in fields.items()]}
    assert selected_schema(metadata,'drivers')['person_id']['type']=='text'
    metadata['columns'][0]['dataTypeName']='number'
    with pytest.raises(ValueError,match='schema'): selected_schema(metadata,'drivers')


def test_unchanged_detection_uses_all_source_bytes_not_retrieval_timestamp():
    source={'sources':{k:{'data_sha256':k} for k in SOURCES},'retrieved_at_utc':'later'}
    prior={'source':{'sources':{k:{'data_sha256':k} for k in SOURCES},'retrieved_at_utc':'earlier'}}
    assert same_data(source,prior)
    source['sources']['drivers']['data_sha256']='corrected-old-record'
    assert not same_data(source,prior)


def test_raw_acquisition_rejects_repository_destination():
    from analysis.refresh_dashboard import ROOT
    with pytest.raises(ValueError,match='outside'): private_destination(ROOT/'accidental-private-data')
