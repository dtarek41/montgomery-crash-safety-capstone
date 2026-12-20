import numpy as np
import pandas as pd
import geopandas as gpd
import pytest
from shapely.geometry import LineString, Point, Polygon
from analysis.core import (split_line, geometry_key, substance_status, distraction_status,
                           combine_status, assign_crashes, count_and_rank, DISADVANTAGED,
                           load_sources, prepare_people, PERSON_VALUE_2020, build_segments)


def test_realistic_curved_road_split_conserves_length_and_bounds():
    line=LineString([(389120.1341,169132.561),(389436.6893,169401.432),(390441.173,170044.671)])
    parts=split_line(line)
    assert len(parts)==int(np.ceil(line.length/500))
    assert max(p.length for p in parts)<=500+1e-7
    assert sum(p.length for p in parts)==pytest.approx(line.length)
    assert parts[0].coords[0]==line.coords[0]
    assert parts[-1].coords[-1]==line.coords[-1]


def test_reversed_geometry_has_same_identity():
    line=LineString([(0,0),(20,100),(50,140)])
    assert geometry_key(line)==geometry_key(LineString(list(line.coords)[::-1]))


def test_partial_road_alias_overlap_does_not_inflate_network_length():
    roads=gpd.GeoDataFrame({'FULLNAME':['Main Street','State Hwy 1','Parallel Road'],
                           'LINEARID':['1','2','3'],'MTFCC':['S1400']*3},
                          geometry=[LineString([(0,0),(1000,0)]),LineString([(200,0),(800,0)]),
                                    LineString([(0,10),(1000,10)])],crs=6487)
    seg,qa=build_segments(roads)
    assert seg.length_m.sum()==pytest.approx(2000)
    assert qa['partial_overlap_miles_removed']>0
    assert seg.road_aliases.str.contains('MAIN STREET; STATE HWY 1',regex=False).any()
    assert seg.segment_id.is_unique


def test_exact_equity_categories_exclude_neither():
    assert 'Proportionate - Neither Advantaged nor Disadvantaged' not in DISADVANTAGED
    assert len(DISADVANTAGED)==3


@pytest.mark.parametrize('value,expected',[
    ('Not Suspect of Alcohol Use, Not Suspect of Drug Use','None recorded'),
    ('Suspect of Alcohol Use, Not Suspect of Drug Use','Recorded involvement'),
    ('ALCOHOL CONTRIBUTED','Recorded involvement'),
    ('ILLEGAL DRUG PRESENT','Recorded involvement'),
    ('Unknown, Not Suspect of Drug Use','Unknown'),
    (None,'Unknown'),
])
def test_substance_coding_includes_both_schemas(value,expected):
    assert substance_status(value)==expected


def test_unknown_driver_state_is_not_a_negative():
    assert combine_status(pd.Series(['None recorded','Unknown']))=='Unknown'
    assert distraction_status('NO DRIVER PRESENT')=='Unknown'


def test_missing_full_source_does_not_use_repo_samples(tmp_path):
    (tmp_path/'data').mkdir()
    (tmp_path/'data/sample_incidents.csv').write_text('Report Number\n1\n')
    with pytest.raises(FileNotFoundError,match='Full-data source set incomplete'):
        load_sources(tmp_path)


def test_repeated_person_is_counted_once_and_blank_severity_is_not_injury():
    raw=pd.DataFrame({'Report Number':['x','x','y'],'Person ID':['a','a','b'],
                      'Injury Severity':['Suspected Serious Injury','Suspected Serious Injury',None],
                      'Pedestrian Type':['PEDESTRIAN']*3})
    people,qa=prepare_people(raw,'non_motorists')
    assert len(people)==2 and people.is_ksi.sum()==1
    assert qa['duplicate_person_rows_removed']==1
    assert people.loc[people.report_no.eq('y'),'recorded_person_value_2020usd'].isna().all()
    assert PERSON_VALUE_2020['O']==3900


def test_conflicting_person_severity_fails_for_review():
    raw=pd.DataFrame({'Report Number':['x','x'],'Person ID':['a','a'],
                      'Injury Severity':['Suspected Serious Injury','No Apparent Injury'],
                      'Pedestrian Type':['PEDESTRIAN']*2})
    with pytest.raises(ValueError,match='conflicting injury severity'):
        prepare_people(raw,'non_motorists')


@pytest.mark.parametrize('reverse_segments', [False, True])
def test_single_assignment_reused_for_nested_subgroups(reverse_segments):
    # Construct both roads at the exact projected crash point. A round trip
    # via WGS84 can move a point off a shared endpoint by a few nanometres.
    points = gpd.GeoSeries([Point(-77.15, 39.10), Point(-77.14, 39.11)], crs=4326)
    origin = points.to_crs(6487).iloc[0]
    seg = gpd.GeoDataFrame(
        {'segment_id': ['a', 'b'], 'road_name': ['A', 'B'],
         'length_m': [100., 100.], 'length_mi': [.062, .062]},
        geometry=[LineString([origin, (origin.x + 100, origin.y)]),
                  LineString([origin, (origin.x, origin.y + 100)])],
        crs=6487,
    )
    if reverse_segments:
        seg = seg.iloc[::-1].reset_index(drop=True)
    facts=pd.DataFrame({'report_no':['x','y'],'longitude':points.x,'latitude':points.y,'coordinates_valid':[True,True],
                        'recorded_ksi':[True,True],'ped_cycle_involved':[True,False],'disadvantaged':[True,False]})
    assignment=assign_crashes(facts,seg,150)
    assert assignment.segment_id.notna().sum()==1
    assert assignment.loc[assignment.report_no.eq('x'),'nearest_tie_count'].iloc[0]==2
    by_report = assignment.set_index('report_no')
    assert by_report.loc['x', 'segment_id'] == 'a'
    assert by_report.loc['x', 'distance_m'] == 0
    assert pd.isna(by_report.loc['y', 'segment_id'])
    assert by_report.loc['y', 'nearest_tie_count'] == 0
    ranked=count_and_rank(facts,assignment,seg)
    assert ranked.ksi_count.sum()==ranked.ped_cycle_ksi.sum()==ranked.equity_ksi.sum()==1
    assert ranked.ped_cycle_ksi.le(ranked.ksi_count).all()
