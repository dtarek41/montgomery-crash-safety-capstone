"""Counterexamples for report OR semantics, person grain and versioned privacy."""
import copy
import json
import pandas as pd
import pytest
from analysis.dashboard_detail import (aggregate_details, validate_details, load_details,
    impact_region, DIMENSIONS, SCHEMAS)
from analysis.refresh_dashboard import FIELDS, selected_schema, same_data
from analysis.evaluation_2025 import FIELDS as FROZEN_FIELDS, SOURCES
from analysis.prediction import sha, write_json
from analysis.validate_dashboard_publication import allowed_paths


def fixture():
    facts = pd.DataFrame({'report_no':['private-a','private-b'], 'year':[2024,2024],
        'recorded_ksi':[True,False], 'non_motorists_pedestrian':[True,False],
        'non_motorists_cyclist':[False,False], 'non_motorists_other_non_motorist':[False,False]})
    for dim in DIMENSIONS: facts[dim] = 'Unknown'
    drivers = pd.DataFrame({'Report Number':['private-a']*2, 'Person ID':['private-p1','private-p2'],
        'report_no':['private-a']*2, 'Vehicle ID':['private-v1','private-v2'],
        'Vehicle First Impact Location':["TWELVE O'CLOCK", "SIX O'CLOCK"],
        'Vehicle Damage Extent':['DISABLING','UNKNOWN'],
        'Injury Severity':['SUSPECTED SERIOUS INJURY','NO APPARENT INJURY'],
        'Driver Substance Abuse':['UNKNOWN']*2, 'Driver Distracted By':['UNKNOWN']*2})
    nm = pd.DataFrame({'Report Number':['private-a']*2, 'Person ID':['private-p3']*2,
        'Injury Severity':['NO APPARENT INJURY']*2, 'Pedestrian Type':['PEDESTRIAN']*2})
    tables = {'drivers':drivers, 'non_motorists':nm}
    cov = pd.DataFrame({'year':[2024,2024], 'user_group':[0,3], 'reports':[1,1], 'recorded_ksi':[1,0]})
    integrity = {'drivers':{'unique_people':2}, 'non_motorists':{'unique_people':1}, 'recorded_ksi_people':1}
    return facts, tables, cov, integrity


def test_multivehicle_regions_overlap_in_reports_but_partition_vehicles():
    facts,tables,cov,integrity=fixture();frames=aggregate_details(facts,tables)
    validate_details(frames,cov,integrity)
    v=frames['vehicle_impact_counts']
    assert v.loc[v.impact_region.eq('all')].reports.sum()==2  # includes the report with no driver
    assert v.loc[v.impact_region.isin(['front','rear'])].recorded_ksi.sum()==2
    assert v.loc[v.impact_region.eq('all')].recorded_ksi.sum()==1
    assert v.loc[v.impact_region.ne('all')].vehicles.sum()==2
    assert frames['people_counts'].people.sum()==3  # duplicate non-motorist removed
    for frame in frames.values():
        assert 'private-' not in frame.to_csv(index=False)
        assert not {'report_no','person_id','vehicle_id','segment_id','latitude','longitude','month'} & set(frame)


@pytest.mark.parametrize('change',['context','damage','people','negative','extra','new_context','new_light'])
def test_detail_corruption_is_rejected(change):
    facts,tables,cov,integrity=fixture();frames=aggregate_details(facts,tables)
    if change=='context':frames['context_counts'].loc[0,'reports']+=1
    elif change=='damage':frames['vehicle_damage'].loc[0,'vehicles']+=1
    elif change=='people':frames['people_counts'].loc[0,'people']+=1
    elif change=='negative':frames['vehicle_damage'].loc[0,'vehicles']=-1
    elif change=='extra':frames['people_counts']['report_no']='private'
    elif change=='new_context':frames['context_counts'].loc[0,'category']='unreviewed free text'
    else:frames['people_counts'].loc[0,'light']='unreviewed free text'
    with pytest.raises((ValueError,AssertionError)):validate_details(frames,cov,integrity)


def test_vehicle_identity_and_new_unmapped_codes_require_review():
    facts,tables,_,_=fixture();tables['drivers'].loc[1,'Vehicle ID']='private-v1'
    with pytest.raises(ValueError,match='identifiers'):aggregate_details(facts,tables)
    assert impact_region('Roof Top')=='unknown'
    with pytest.raises(ValueError,match='Unreviewed'):impact_region('unreviewed new code')


def test_version_two_contract_is_separate_from_frozen_analysis():
    assert 'vehicle_id' not in FROZEN_FIELDS['drivers'] and 'vehicle_id' in FIELDS['drivers']
    meta={'columns':[{'fieldName':k,'name':v,'dataTypeName':'calendar_date' if k=='crash_date_time' else 'text'} for k,v in FIELDS['drivers'].items()]}
    assert 'vehicle_id' in selected_schema(meta,'drivers',2)
    meta['columns'][-1]['name']='Different meaning'
    with pytest.raises(ValueError,match='schema'):selected_schema(meta,'drivers',2)
    source={'sources':{k:{'data_sha256':k} for k in SOURCES}}
    assert not same_data(source,{'source':source},2)
    assert same_data(source,{'source':source,'public_schema_version':2},2)


def test_legacy_details_unavailable_and_v2_hash_schema_strict(tmp_path):
    facts,tables,cov,integrity=fixture();frames=aggregate_details(facts,tables)
    assert load_details(tmp_path,{},cov) is None
    meta={'public_schema_version':2,'integrity':integrity,'files':{}}
    for name,frame in frames.items():
        path=tmp_path/(name+'.csv');frame.to_csv(path,index=False)
        meta['files'][path.name]={'sha256':sha(path),'rows':len(frame),'columns':list(frame)}
    assert load_details(tmp_path,meta,cov) is not None
    path=tmp_path/'people_counts.csv';bad=frames['people_counts'].assign(person_id='private');bad.to_csv(path,index=False)
    meta['files'][path.name].update(sha256=sha(path),columns=list(bad))
    with pytest.raises(ValueError,match='schema'):load_details(tmp_path,meta,cov)
    rid='official-2020-2026-20260910T120000'
    advanced='data/dashboard/'+rid+'/people_counts.csv'
    assert advanced not in allowed_paths(rid,1) and advanced in allowed_paths(rid,2)
    assert not any('private' in p for p in allowed_paths(rid,2))


@pytest.mark.parametrize('label', [
    'Flashing School Zone Signal',
    'Intersection Ahead Warning Sign, Other',
    'School Zone, School Zone Sign',
    'Bicycle Crossing Sign, Stop Sign',
    'Bicycle Crossing Sign, Stop Sign, Yield Sign',
    'Other Pavement Marking (Excluding Edgelines, Centerlines, Or Lane Lines), Yield Sign',
    'Flashing School Zone Signal, Stop Sign',
    'Person (Including Flagger, Law Enforcement, Crossing Guard, Etc., Yield Sign',
])
def test_reviewed_controls_preserve_one_report_per_category(label):
    facts, tables, cov, integrity = fixture()
    facts.loc[0, 'traffic_control'] = label
    frames = aggregate_details(facts, tables)
    validate_details(frames, cov, integrity)
    controls = frames['context_counts'].query("dimension == 'traffic_control'")
    assert controls.set_index('category').reports.to_dict() == {label: 1, 'Unknown': 1}
    assert controls.recorded_ksi.sum() == 1


@pytest.mark.parametrize('label', [
    'Stop Sign, private-new-value', 'Stop Sign, Unknown', 'Stop Sign, Stop Sign',
    'Yield Sign, Stop Sign', 'Stop Sign,Yield Sign', 'Stop Sign, Yield Sign, ',
    'Bicycle Crossing Sign, Stop Sign, Traffic Signal, Yield Sign',
    'Crossing Guard, Stop Sign', 'Stop Sign, yield sign', 'Stop Sign, Yield Sign\n',
])
def test_unreviewed_controls_fail_without_logging_the_value(label):
    facts, tables, cov, integrity = fixture()
    frames = aggregate_details(facts, tables)
    ctx = frames['context_counts']
    ctx.loc[ctx.dimension.eq('traffic_control'), 'category'] = label
    with pytest.raises(ValueError) as error:
        validate_details(frames, cov, integrity)
    assert str(error.value) == 'Unreviewed context category requires review: traffic_control'


def test_traffic_control_combinations_do_not_extend_other_dimensions():
    facts, tables, cov, integrity = fixture()
    facts.loc[0, 'weather'] = 'Clear, Cloudy'
    with pytest.raises(ValueError, match='review: weather'):
        validate_details(aggregate_details(facts, tables), cov, integrity)
