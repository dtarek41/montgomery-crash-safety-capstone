"""Crash-level preparation and deterministic spatial screening.

Inputs are local, explicitly selected full extracts. No network requests or
implicit sample fallback occur. Monetary values are scenario proxies for the
recorded people, not a complete county societal-cost estimate.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import normalize, union_all
from shapely.ops import substring

METRIC_CRS = 'EPSG:6487'
METRES_PER_MILE = 1609.344
START = pd.Timestamp('2020-01-01')
END = pd.Timestamp('2025-01-01')
CRASH_FILES = {
    'incidents': 'Crash_Reporting_-_Incidents_Data_20250802.csv',
    'drivers': 'Crash_Reporting_-_Drivers_Data_20250802.csv',
    'non_motorists': 'Crash_Reporting_-_Non-Motorists_Data_20250802.csv',
}
SEVERITIES = {
    'FATAL INJURY': 'K', 'FATAL': 'K', 'K': 'K',
    'SUSPECTED SERIOUS INJURY': 'A', 'INCAPACITATING INJURY': 'A', 'A': 'A',
    'SUSPECTED MINOR INJURY': 'B', 'NON-INCAPACITATING INJURY': 'B', 'B': 'B',
    'POSSIBLE INJURY': 'C', 'C': 'C',
    'NO APPARENT INJURY': 'O', 'NO INJURY': 'O', 'O': 'O',
}
SEVERITY_ORDER = {'K': 5, 'A': 4, 'B': 3, 'C': 2, 'O': 1, 'Unknown': 0}
# USDOT 2022 BCA guidance, Table A-1, original 2020-dollar values.
# U means injured with unknown severity; a blank field does not establish injury.
PERSON_VALUE_2020 = {'K': 11_600_000., 'A': 554_800., 'B': 151_100., 'C': 77_200., 'O': 3_900.}
DISADVANTAGED = {
    'Slightly Disproportionate - Disadvantaged',
    'Moderately Disproportionate - Disadvantaged',
    'Highly Disproportionate - Disadvantaged',
}


def clean_text(series: pd.Series) -> pd.Series:
    """Keep missingness explicit; never infer numeric type from category values."""
    s = series.astype('string').str.strip().str.replace(r'\s+', ' ', regex=True)
    return s.mask(s.str.lower().isin(['', 'nan', 'none', 'unknown', 'n/a', 'not reported']), pd.NA).fillna('Unknown')


def report_keys(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    key = df['Report Number'].astype('string').str.strip()
    if key.isna().any() or key.eq('').any():
        raise ValueError('Report Number contains missing keys.')
    df['report_no'] = key
    return df


def load_sources(source_root: Path) -> tuple[dict, dict]:
    """Require one named source root; verify all three files before loading any."""
    source_root = Path(source_root).resolve()
    paths = {name: source_root/'Datasets'/filename for name, filename in CRASH_FILES.items()}
    missing = [path.name for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError('Full-data source set incomplete: '+', '.join(missing))
    tables, manifest = {}, {}
    for name, path in paths.items():
        df = pd.read_csv(path, dtype={'Report Number': 'string', 'Person ID': 'string'}, low_memory=False)
        tables[name] = report_keys(df)
        manifest[name] = {
            'filename': path.name, 'sha256': hashlib.file_digest(path.open('rb'), 'sha256').hexdigest(),
            'rows': len(df), 'columns': len(df.columns), 'unique_reports': int(df['Report Number'].nunique()),
        }
    return tables, manifest


def substance_status(value) -> str:
    """Officer-recorded substance evidence, including the 2024 coding format.

    This does not establish a legal DUI finding. Unknown and partly unknown
    negative records remain Unknown. Exact tokens prevent 'Not Suspect' from
    being mistaken for 'Suspect'.
    """
    if pd.isna(value):
        return 'Unknown'
    tokens = {part.strip().upper() for part in str(value).split(',')}
    positive = {
        'ALCOHOL PRESENT', 'ALCOHOL CONTRIBUTED', 'ILLEGAL DRUG PRESENT',
        'ILLEGAL DRUG CONTRIBUTED', 'COMBINED SUBSTANCE PRESENT',
        'COMBINATION CONTRIBUTED', 'MEDICATION PRESENT', 'MEDICATION CONTRIBUTED',
        'SUSPECT OF ALCOHOL USE', 'SUSPECT OF DRUG USE',
    }
    if tokens & positive:
        return 'Recorded involvement'
    if tokens == {'NONE DETECTED'} or tokens == {'NOT SUSPECT OF ALCOHOL USE', 'NOT SUSPECT OF DRUG USE'}:
        return 'None recorded'
    return 'Unknown'


def distraction_status(value) -> str:
    if pd.isna(value):
        return 'Unknown'
    value = str(value).strip().upper()
    if value == 'NOT DISTRACTED':
        return 'None recorded'
    if value in {'', 'UNKNOWN', 'N/A', 'NO DRIVER PRESENT', 'NAN'}:
        return 'Unknown'
    return 'Recorded involvement'


def combine_status(values: pd.Series) -> str:
    """Any positive evidence wins; a negative requires all linked values known."""
    if values.eq('Recorded involvement').any():
        return 'Recorded involvement'
    if len(values) and values.eq('None recorded').all():
        return 'None recorded'
    return 'Unknown'


def prepare_people(df: pd.DataFrame, kind: str) -> tuple[pd.DataFrame, dict]:
    df = report_keys(df)
    df['Person ID']=df['Person ID'].astype('string').str.strip()
    if df['Person ID'].isna().any() or df['Person ID'].eq('').any():
        raise ValueError(f'{kind}: missing Person ID prevents person-grain validation.')
    df['severity'] = clean_text(df['Injury Severity']).str.upper().map(SEVERITIES).fillna('Unknown')
    df['_severity_rank'] = df['severity'].map(SEVERITY_ORDER)
    duplicate_mask = df.duplicated(['report_no', 'Person ID'], keep=False)
    conflicts = df.loc[duplicate_mask].groupby(['report_no', 'Person ID'])['severity'].nunique()
    # Do not invent which of two conflicting injury assessments is final.
    if conflicts.gt(1).any():
        raise ValueError(f'{kind}: repeated person keys have conflicting injury severity; adjudication required.')
    duplicate_rows = int(df.duplicated(['report_no', 'Person ID']).sum())
    df = df.drop_duplicates(['report_no', 'Person ID']).copy()
    df['is_ksi'] = df['severity'].isin(['K', 'A'])
    df['is_fatal'] = df['severity'].eq('K')
    df['recorded_person_value_2020usd'] = df['severity'].map(PERSON_VALUE_2020)
    df['value_missing'] = df['recorded_person_value_2020usd'].isna()
    if kind == 'drivers':
        df['substance_status'] = df['Driver Substance Abuse'].map(substance_status)
        df['distraction_status'] = df['Driver Distracted By'].map(distraction_status)
    else:
        person_type = clean_text(df['Pedestrian Type']).str.upper()
        df['pedestrian'] = person_type.eq('PEDESTRIAN')
        df['cyclist'] = person_type.isin(['BICYCLIST', 'OTHER PEDALCYCLIST', 'CYCLIST (NON-ELECTRIC)', 'CYCLIST (ELECTRIC)'])
        df['other_non_motorist'] = ~(df['pedestrian'] | df['cyclist'])
    return df.drop(columns='_severity_rank'), {
        'duplicate_person_rows_removed': duplicate_rows,
        'unique_people': len(df),
        'unknown_injury_severity': int(df['severity'].eq('Unknown').sum()),
    }


def build_crashes(tables: dict, *, start=START, end=END) -> tuple[pd.DataFrame, dict]:
    """Prepare one explicit half-open period; the primary default stays 2020–24."""
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    if start>=end:
        raise ValueError('Crash period must have a start before its exclusive end.')
    inc = report_keys(tables['incidents'])
    if inc['report_no'].duplicated().any():
        raise ValueError('Incidents must contain one row per report.')
    dates = pd.to_datetime(inc['Crash Date/Time'], format='mixed', errors='coerce')
    if dates.isna().any():
        raise ValueError('Unparseable crash dates would silently change the analysis period.')
    inc['crash_date_time'] = dates
    facts = inc.loc[dates.ge(start) & dates.lt(end), ['report_no', 'crash_date_time']].copy()
    rename = {'ACRS Report Type':'report_type', 'Road Name':'road_name_reported', 'Route Type':'route_type',
              'Municipality':'municipality', 'Intersection Type':'intersection_type', 'Light':'light',
              'Weather':'weather', 'Surface Condition':'surface_condition', 'Traffic Control':'traffic_control'}
    for raw, clean in rename.items():
        facts[clean] = clean_text(inc.loc[facts.index, raw]).str.title()
    for raw, clean in [('Latitude','latitude'), ('Longitude','longitude')]:
        facts[clean] = pd.to_numeric(inc.loc[facts.index, raw], errors='coerce')
    facts['coordinates_valid'] = facts['latitude'].between(38,40) & facts['longitude'].between(-80,-75)
    facts['year'] = facts['crash_date_time'].dt.year
    facts['month'] = facts['crash_date_time'].dt.month
    facts['hour'] = facts['crash_date_time'].dt.hour
    facts['day_of_week'] = facts['crash_date_time'].dt.dayofweek
    facts['light'] = facts['light'].replace({'Dark - Not Lighted':'Dark - Unlighted', 'Dark - No Street Lights':'Dark - Unlighted', 'Dark - With Street Lights':'Dark - Lighted', 'Dark Lights On':'Dark - Lighted', 'Dark No Lights':'Dark - Unlighted', 'Dark Unknown Lighting':'Dark - Unknown Lighting', 'Dark - Unknown':'Dark - Unknown Lighting', 'Dark -- Unknown Lighting':'Dark - Unknown Lighting'})
    facts['route_type'] = facts['route_type'].replace({'Maryland (State) Route':'Maryland (State)', 'County Route':'County', 'Municipality Route':'Municipality', 'Interstate Route':'Interstate', 'Us (State) Route':'Us (State)'})
    facts['weather'] = facts['weather'].replace({'Raining':'Rain','Foggy':'Fog/Smog/Smoke','Fog, Smog, Smoke':'Fog/Smog/Smoke'})
    facts['surface_condition'] = facts['surface_condition'].replace({'Ice':'Snow/Ice','Snow':'Snow/Ice','Slush':'Snow/Ice','Ice/Frost':'Snow/Ice'})
    facts['intersection_type'] = facts['intersection_type'].replace({'Not Intersection':'Non-Intersection','Non Intersection':'Non-Intersection'})
    checks = {'raw_incidents':len(inc), 'raw_date_min':str(dates.min()), 'raw_date_max':str(dates.max())}
    for kind in ['drivers', 'non_motorists']:
        raw = report_keys(tables[kind])
        checks[kind+'_orphan_reports'] = len(set(raw.report_no) - set(inc.report_no))
        if checks[kind+'_orphan_reports']:
            raise ValueError(f'{kind}: child reports missing from incident extract; source snapshots may differ.')
        raw = raw.loc[raw.report_no.isin(facts.report_no)].copy()
        people, checks[kind] = prepare_people(raw, kind)
        agg = people.groupby('report_no').agg(
            person_count=('Person ID','size'), ksi_people=('is_ksi','sum'), fatal_people=('is_fatal','sum'),
            recorded_value=('recorded_person_value_2020usd',lambda s: s.sum(min_count=1)),
            unknown_value_people=('value_missing','sum'),
        )
        if kind == 'drivers':
            for flag in ['substance_status','distraction_status']:
                agg[flag] = people.groupby('report_no')[flag].agg(combine_status)
        else:
            for flag in ['pedestrian','cyclist','other_non_motorist']:
                agg[flag] = people.groupby('report_no')[flag].any()
        agg = agg.add_prefix(kind+'_')
        facts = facts.merge(agg,left_on='report_no',right_index=True,how='left',validate='one_to_one')
        for count in ['person_count','ksi_people','fatal_people','unknown_value_people']:
            facts[kind+'_'+count] = facts[kind+'_'+count].fillna(0).astype(int)
        # Absence contributes zero to a recorded-person subtotal; it does not
        # establish that the crash had no additional unobserved casualties.
        facts[kind+'_recorded_value'] = facts[kind+'_recorded_value'].fillna(0)
    for flag in ['pedestrian','cyclist','other_non_motorist']:
        facts['non_motorists_'+flag] = facts['non_motorists_'+flag].astype('boolean').fillna(False).astype(bool)
    for flag in ['substance_status','distraction_status']:
        facts['drivers_'+flag] = facts['drivers_'+flag].fillna('Unknown')
    facts['ksi_people'] = facts['drivers_ksi_people'] + facts['non_motorists_ksi_people']
    facts['recorded_ksi'] = facts['ksi_people'].gt(0)
    facts['ped_cycle_involved'] = facts['non_motorists_pedestrian'] | facts['non_motorists_cyclist']
    facts['recorded_person_value_2020usd'] = facts['drivers_recorded_value'] + facts['non_motorists_recorded_value']
    facts['unknown_value_people'] = facts['drivers_unknown_value_people'] + facts['non_motorists_unknown_value_people']
    facts['fatal_report_without_recorded_fatal_person'] = facts.report_type.eq('Fatal Crash') & (facts.drivers_fatal_people+facts.non_motorists_fatal_people).eq(0)
    checks.update(crashes=len(facts), recorded_ksi_crashes=int(facts.recorded_ksi.sum()),
                  recorded_ksi_people=int(facts.ksi_people.sum()),
                  fatal_reports_without_recorded_fatal_person=int(facts.fatal_report_without_recorded_fatal_person.sum()),
                  missing_driver_crashes=int(facts.drivers_person_count.eq(0).sum()),
                  invalid_coordinates=int((~facts.coordinates_valid).sum()))
    assert len(facts)==facts.report_no.nunique()
    return facts.reset_index(drop=True), checks


def split_line(geometry, max_length: float = 500.) -> list:
    """Cut by along-line distances, avoiding floating-point split-point failure."""
    if max_length <= 0:
        raise ValueError('max_length must be positive.')
    if geometry is None or geometry.is_empty or geometry.length == 0:
        return []
    if geometry.geom_type == 'MultiLineString':
        return [part for line in geometry.geoms for part in split_line(line,max_length)]
    if geometry.geom_type != 'LineString':
        raise ValueError('Road geometry must be a line.')
    cuts = np.linspace(0,geometry.length,int(np.ceil(geometry.length/max_length))+1)
    parts = [substring(geometry,float(a),float(b)) for a,b in zip(cuts[:-1],cuts[1:])]
    assert max(p.length for p in parts) <= max_length + 1e-7
    assert np.isclose(sum(p.length for p in parts),geometry.length,atol=1e-6)
    return parts


def geometry_key(geometry) -> str:
    return hashlib.sha256(normalize(geometry).wkb).hexdigest()[:24]


def build_segments(roads: gpd.GeoDataFrame, max_length: float = 500.) -> tuple[gpd.GeoDataFrame,dict]:
    if roads.crs is None:
        raise ValueError('Road CRS must be explicitly supplied by its source.')
    roads = roads.to_crs(METRIC_CRS).copy()
    roads['source_geometry_id'] = roads.geometry.map(geometry_key)
    roads['road_name'] = clean_text(roads['FULLNAME']).str.upper()
    # For duplicate geometry under a route alias, choose a stable descriptive
    # name where available. Deduplicate before cutting so reversal is harmless.
    roads['_alias'] = roads.road_name.str.match(r'^(STATE|US) HWY|^UNKNOWN$').astype(int)
    roads = roads.sort_values(['source_geometry_id','_alias','road_name','LINEARID'])
    duplicates = int(roads.source_geometry_id.duplicated().sum())
    roads = roads.drop_duplicates('source_geometry_id').copy()
    # Full-line deduplication is insufficient: route aliases can share only a
    # portion of a line. Node exact coincident geometry into unique edges.
    # Parallel carriageways remain separate; crossing nodes are not evidence
    # of at-grade junctions. The union is solely a length/geometry operation.
    network = union_all(roads.geometry.to_numpy())
    edges = list(network.geoms) if hasattr(network,'geoms') else [network]
    edge_frame = gpd.GeoDataFrame({'edge_id':np.arange(len(edges))},geometry=edges,crs=METRIC_CRS)
    midpoints = edge_frame.copy()
    midpoints.geometry = midpoints.geometry.interpolate(.5,normalized=True)
    labels = gpd.sjoin_nearest(midpoints,roads[['road_name','MTFCC','LINEARID','geometry']],
                              how='left',max_distance=1e-5)
    if labels.road_name.isna().any():
        raise ValueError('A dissolved road edge has no source identity within numerical tolerance.')
    alias_map = labels.groupby('edge_id').road_name.agg(lambda s:sorted(set(s)))
    source_map = labels.groupby('edge_id').LINEARID.agg(lambda s:sorted(set(s.astype(str))))
    class_map = labels.groupby('edge_id').MTFCC.agg(lambda s:sorted(set(s)))
    rows=[]
    for edge in edge_frame.itertuples():
        aliases=alias_map.loc[edge.edge_id]
        preferred=sorted(aliases,key=lambda name:(name.startswith(('STATE HWY','US HWY','UNKNOWN')),name))[0]
        for part in split_line(normalize(edge.geometry),max_length):
            rows.append({'segment_id':geometry_key(part),'road_name':preferred,
                         'road_aliases':'; '.join(aliases),
                         'road_classes':'; '.join(class_map.loc[edge.edge_id]),
                         'source_line_ids':'; '.join(source_map.loc[edge.edge_id]),
                         'geometry':part,'length_m':part.length})
    seg = gpd.GeoDataFrame(rows,geometry='geometry',crs=METRIC_CRS)
    seg = seg.sort_values(['segment_id','road_name']).drop_duplicates('segment_id').reset_index(drop=True)
    seg['length_mi'] = seg.length_m/METRES_PER_MILE
    assert np.isclose(seg.length_m.sum(),network.length,atol=1e-5)
    return seg, {'duplicate_source_geometries_removed':duplicates,'segments':len(seg),
                 'max_segment_m':float(seg.length_m.max()),'network_miles':float(seg.length_mi.sum()),
                 'source_line_miles_after_exact_dedup':float(roads.length.sum()/METRES_PER_MILE),
                 'partial_overlap_miles_removed':float((roads.length.sum()-network.length)/METRES_PER_MILE),
                 'road_classes':roads.MTFCC.value_counts().to_dict()}


def assign_crashes(facts: pd.DataFrame, segments: gpd.GeoDataFrame, max_distance: float=150.) -> pd.DataFrame:
    """Return at most one segment per report, including explicit unmatched rows."""
    pts = facts.loc[facts.coordinates_valid,['report_no','longitude','latitude']].copy()
    pts = gpd.GeoDataFrame(pts,geometry=gpd.points_from_xy(pts.longitude,pts.latitude),crs=4326).to_crs(segments.crs)
    joined = gpd.sjoin_nearest(pts,segments[['segment_id','geometry']],how='left',max_distance=max_distance,distance_col='distance_m')
    ties = joined.groupby('report_no').segment_id.count()
    joined = joined.sort_values(['report_no','distance_m','segment_id'],na_position='last').drop_duplicates('report_no')
    joined['nearest_tie_count'] = joined.report_no.map(ties).astype(int)
    out = facts[['report_no']].merge(pd.DataFrame(joined[['report_no','segment_id','distance_m','nearest_tie_count']]),on='report_no',how='left',validate='one_to_one')
    out['nearest_tie_count'] = out.nearest_tie_count.fillna(0).astype(int)
    assert out.report_no.is_unique
    return out


def attach_equity(facts: pd.DataFrame, cei: gpd.GeoDataFrame) -> tuple[pd.DataFrame,dict]:
    if cei.crs is None or 'cat_cei' not in cei:
        raise ValueError('CEI requires source CRS and explicit cat_cei categories.')
    cei=cei.to_crs(4326).copy()
    cei['disadvantaged'] = cei.cat_cei.isin(DISADVANTAGED)
    pts=facts.loc[facts.coordinates_valid,['report_no','longitude','latitude']].copy()
    pts=gpd.GeoDataFrame(pts,geometry=gpd.points_from_xy(pts.longitude,pts.latitude),crs=4326)
    j=gpd.sjoin(pts,cei[['cat_cei','disadvantaged','geometry']],how='left',predicate='intersects')
    category_count=j.groupby('report_no').cat_cei.nunique()
    ambiguous=set(category_count.index[category_count.gt(1)])
    j=j.sort_values('report_no').drop_duplicates('report_no')
    j.loc[j.report_no.isin(ambiguous),['cat_cei','disadvantaged']]=[pd.NA,pd.NA]
    out=facts.merge(pd.DataFrame(j[['report_no','cat_cei','disadvantaged']]),on='report_no',how='left',validate='one_to_one')
    out['disadvantaged']=out.disadvantaged.astype('boolean')
    checks={'tracts':len(cei),'disadvantaged_tracts':int(cei.disadvantaged.sum()),
            'matched_crashes':int(out.cat_cei.notna().sum()),'ambiguous_boundary_crashes':len(ambiguous),
            'unmatched_ksi':int((out.recorded_ksi & out.cat_cei.isna()).sum()),
            'disadvantaged_ksi':int((out.recorded_ksi & out.disadvantaged.fillna(False)).sum())}
    return out,checks


def count_and_rank(facts: pd.DataFrame, assignment: pd.DataFrame, segments: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    assigned=facts.merge(assignment,on='report_no',validate='one_to_one')
    assigned['ped_cycle_ksi'] = assigned.recorded_ksi & assigned.ped_cycle_involved
    assigned['equity_ksi'] = assigned.recorded_ksi & assigned.disadvantaged.fillna(False)
    counts=assigned.groupby('segment_id').agg(crashes=('report_no','size'),ksi_count=('recorded_ksi','sum'),
                                              ped_cycle_ksi=('ped_cycle_ksi','sum'),equity_ksi=('equity_ksi','sum'))
    seg=segments.merge(counts,left_on='segment_id',right_index=True,how='left',validate='one_to_one')
    for c in counts.columns:seg[c]=seg[c].fillna(0).astype(int)
    assert seg.ped_cycle_ksi.le(seg.ksi_count).all()
    assert seg.equity_ksi.le(seg.ksi_count).all()
    assert seg.ksi_count.sum()==int((assigned.recorded_ksi & assigned.segment_id.notna()).sum())
    # IDs break equal-count ties without deliberately minimizing selected miles.
    # This order is reproducible, not a claim that tied segments differ in risk.
    seg=seg.sort_values(['ksi_count','segment_id'],ascending=[False,True]).reset_index(drop=True)
    seg['cum_ksi']=seg.ksi_count.cumsum()
    seg['cum_ksi_share']=seg.cum_ksi/seg.ksi_count.sum() if seg.ksi_count.sum() else 0.
    seg['cum_mile_share']=seg.length_mi.cumsum()/seg.length_mi.sum()
    seg['hin']='base'
    if seg.ksi_count.sum():
        for threshold,label in [(.65,'tier'),(.5,'core')]:
            last=int(seg.cum_ksi_share.searchsorted(threshold))
            seg.loc[:last,'hin']=label
    return seg
