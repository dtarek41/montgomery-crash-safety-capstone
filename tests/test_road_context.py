import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString
import pytest

from analysis.road_context import interval_union_length, normalized_road_name, build_study_units, load_esri_snapshot, match_crash_candidates
import json


def test_union_does_not_double_count_overlapping_maintenance_intervals():
    assert interval_union_length([(0,2),(1,3),(5,6)])==4
    assert interval_union_length([])==0


def test_name_normalization_retains_directions_and_numbers():
    assert normalized_road_name('Old Georgetown Road')=='OLD GEORGETOWN RD'
    assert normalized_road_name('Georgia Avenue N')!='GEORGIA AVE S'
    assert normalized_road_name('Georgia Ave (Sb/L)')=='GEORGIA AVE'
    assert normalized_road_name('Georgia Ave (N)')=='GEORGIA AVE N'
    assert normalized_road_name(None)==''


def test_missing_measure_coverage_is_not_mistaken_for_full_authority_match():
    aadt=gpd.GeoDataFrame({'OBJECTID':[1],'ROUTEID_RH':['r'],'BEGIN_SECTION':[0.],
        'END_SECTION':[2.],'MAIN_LINE':[1],**{'AADT_'+str(y):[100] for y in range(2020,2025)}},
        geometry=[LineString([(0,0),(1000,0)])],crs=6487)
    maintenance=gpd.GeoDataFrame({'ROUTEID_RH':['r'],'FROM_MEASURE':[0.],
        'TO_MEASURE':[1.],'MAIN_LINE':[1],'MAINTENANCE_RESPONSIBLITY':['County']},
        geometry=[LineString([(0,0),(500,0)])],crs=6487)
    result=build_study_units(aadt,maintenance)
    assert result.iloc[0].maintenance_measure_coverage==pytest.approx(.5)
    assert not result.iloc[0].eligibility
    assert 'Incomplete maintenance measure coverage' in result.iloc[0].exclusion_reasons


@pytest.mark.parametrize('change,message',[
    ('missing_m','hasM=true'),('nan_m','finite M'),('wrong_range','M range'),
    ('no_crs','CRS is missing'),('duplicate_oid','OBJECTID')])
def test_measured_snapshot_rejects_broken_identity(tmp_path,change,message):
    feature={'attributes':{'OBJECTID':1,'BEGIN_SECTION':0.,'END_SECTION':1.},
             'geometry':{'paths':[[[0,0,0],[100,0,1]]]}}
    raw={'spatialReference':{'wkid':3857},'hasM':True,'features':[feature]}
    if change=='missing_m':raw['hasM']=False
    if change=='nan_m':feature['geometry']['paths'][0][0][2]=None
    if change=='wrong_range':feature['attributes']['END_SECTION']=2.
    if change=='no_crs':raw.pop('spatialReference')
    if change=='duplicate_oid':raw['features'].append(feature)
    path=tmp_path/'source.json';path.write_text(json.dumps(raw),encoding='utf-8')
    with pytest.raises(ValueError,match=message):load_esri_snapshot(path,require_measures=True)


def _facts_and_units(roads,point_y=0.,name='Georgia Ave (SB/L)'):
    # Use a point in Montgomery; create synthetic metre-based nearby lines.
    point=gpd.GeoSeries(gpd.points_from_xy([-77.1],[39.1]),crs=4326).to_crs(6487).iloc[0]
    units=gpd.GeoDataFrame({'unit_id':[f'u{i}' for i in range(len(roads))],
        'eligibility':[True]*len(roads),'ROADNAME':['Georgia Avenue']*len(roads)},
        geometry=[LineString([(point.x-100,point.y+d),(point.x+100,point.y+d)]) for d in roads],crs=6487)
    facts=pd.DataFrame({'report_no':['synthetic'],'coordinates_valid':[True],
        'road_name_reported':[name],'longitude':[-77.1],'latitude':[39.1]})
    return facts,units


@pytest.mark.parametrize('distances,expected',[
    ([50.],'Road-name and location candidate'),([50.01],'Same-name reference road farther than distance threshold'),
    ([10.,15.],'Ambiguous interval candidates'),([10.,15.01],'Road-name and location candidate')])
def test_attribute_location_and_ambiguity_boundaries(distances,expected):
    facts,units=_facts_and_units(distances)
    result=match_crash_candidates(facts,units).iloc[0]
    assert result.assignment_status==expected
    if expected=='Road-name and location candidate':
        assert result.unit_id=='u0'
        assert result.reported_carriageway_suffix=='SB/L'
    else:assert pd.isna(result.unit_id)


def test_unmatched_reasons_are_explicit_and_no_fallback_to_nearest():
    facts,units=_facts_and_units([0.],name='Unknown')
    assert match_crash_candidates(facts,units).iloc[0].assignment_status=='Missing or unknown reported road name'
    facts.road_name_reported='Different Road'
    assert match_crash_candidates(facts,units).iloc[0].assignment_status=='Reported road name absent from reference universe'
    facts.coordinates_valid=False
    assert match_crash_candidates(facts,units).iloc[0].assignment_status=='Invalid coordinates'
    facts.coordinates_valid=True
    assert match_crash_candidates(facts,units.iloc[:0]).unit_id.isna().all()


@pytest.mark.parametrize('unknown',[None,'','   '])
def test_unknown_authority_cannot_borrow_adjacent_known_coverage(unknown):
    aadt=gpd.GeoDataFrame({'OBJECTID':[1],'ROUTEID_RH':['r'],'BEGIN_SECTION':[0.],
        'END_SECTION':[2.],'MAIN_LINE':[1],**{'AADT_'+str(y):[100] for y in range(2020,2025)}},
        geometry=[LineString([(0,0),(1000,0)])],crs=6487)
    maintenance=gpd.GeoDataFrame({'ROUTEID_RH':['r','r'],'FROM_MEASURE':[0.,1.],
        'TO_MEASURE':[1.,2.],'MAIN_LINE':[1,1],'MAINTENANCE_RESPONSIBLITY':['County',unknown]},
        geometry=[LineString([(0,0),(500,0)]),LineString([(500,0),(1000,0)])],crs=6487)
    row=build_study_units(aadt,maintenance).iloc[0]
    assert row.maintenance_measure_coverage==1
    assert row.maintenance_known_measure_coverage==.5
    assert row.maintenance_unknown_measure_coverage==.5
    assert not row.eligibility and row.maintenance_single_authority=='Unresolved'
    assert 'Incomplete known maintenance responsibility coverage' in row.exclusion_reasons
    maintenance.MAINTENANCE_RESPONSIBLITY=unknown
    row=build_study_units(aadt,maintenance).iloc[0]
    assert not row.eligibility and row.maintenance_single_authority=='Unresolved'


@pytest.mark.parametrize('distances,eligible,expected',[
    ([0.,20.],[False,True],'Nearest same-name interval is ineligible'),
    ([2.,10.,14.],[False,True,True],'Nearest same-name interval is ineligible'),
    ([10.,14.],[True,False],'Ambiguous interval candidates'),
    ([10.,51.],[True,False],'Road-name and location candidate')])
def test_candidate_identity_precedes_analytical_eligibility(distances,eligible,expected):
    facts,units=_facts_and_units(distances);units.eligibility=eligible
    row=match_crash_candidates(facts,units).iloc[0]
    assert row.assignment_status==expected
    assert row.nearest_candidate_unit_id=='u0'
    assert row.unit_id=='u0' if expected=='Road-name and location candidate' else pd.isna(row.unit_id)


def test_candidate_distances_use_metres_regardless_of_declared_source_crs():
    facts,units=_facts_and_units([20.,35.])
    metric=match_crash_candidates(facts,units)
    geographic=match_crash_candidates(facts,units.to_crs(4326))
    assert metric.unit_id.equals(geographic.unit_id)
    assert metric.assignment_status.equals(geographic.assignment_status)
    assert geographic.iloc[0].distance_m==pytest.approx(20.,abs=1e-6)
    with pytest.raises(ValueError,match='source CRS'):
        match_crash_candidates(facts,units.set_crs(None,allow_override=True))
