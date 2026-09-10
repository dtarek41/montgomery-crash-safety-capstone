"""Audited official route/measure units and conservative crash-location candidates.

An exact LRS maintenance join is different from assigning a crash to a roadway.
The latter remains an attribute-and-proximity inference, explicitly audited.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import CRS
from shapely.geometry import LineString, MultiLineString

from .core import METRIC_CRS, METRES_PER_MILE


def load_esri_snapshot(path, *, require_measures=False, measure_tolerance=.001):
    raw=json.loads(Path(path).read_text(encoding='utf-8'))
    sr=raw.get('spatialReference') or {}
    reference=sr.get('wkt') or sr.get('latestWkid') or sr.get('wkid')
    if reference is None:
        raise ValueError('Source CRS is missing.')
    crs=CRS.from_user_input(reference)
    measured=raw.get('hasM') is True
    if require_measures and not measured:
        raise ValueError('The route/measure join requires a source with hasM=true.')
    rows=[]
    for feature in raw['features']:
        paths=feature['geometry']['paths']
        lines=[LineString([(p[0],p[1]) for p in part]) for part in paths if len(part)>=2]
        if not lines:
            raise ValueError('Empty source route geometry.')
        vertices=[point for part in paths for point in part]
        if not all(len(p)>=2 and all(isinstance(v,(int,float)) and np.isfinite(v) for v in p[:2]) for p in vertices):
            raise ValueError('Nonfinite or missing coordinate in source geometry.')
        # Acquisition requests returnZ=false, so M is the third ordinate.
        if measured and not all(len(p)==3 and isinstance(p[2],(int,float)) and np.isfinite(p[2]) for p in vertices):
            raise ValueError('Every measured source vertex must have a finite M value.')
        measures=[p[2] for p in vertices] if measured else []
        row=dict(feature['attributes'])
        row['geometry']=lines[0] if len(lines)==1 else MultiLineString(lines)
        row['source_m_min']=min(measures) if measures else np.nan
        row['source_m_max']=max(measures) if measures else np.nan
        if require_measures:
            bounds=next(((a,b) for a,b in [('BEGIN_SECTION','END_SECTION'),('FROM_MEASURE','TO_MEASURE')]
                         if a in row and b in row),None)
            if bounds:
                lower,upper=(row[k] for k in bounds)
                if not all(isinstance(v,(int,float)) and np.isfinite(v) for v in (lower,upper)) or upper<=lower:
                    raise ValueError('Source measure interval must be finite and positive.')
                if abs(row['source_m_min']-lower)>measure_tolerance or abs(row['source_m_max']-upper)>measure_tolerance:
                    raise ValueError('Geometry M range disagrees with the source interval.')
        rows.append(row)
    frame=gpd.GeoDataFrame(rows,crs=crs)
    if 'OBJECTID' in frame and (frame.OBJECTID.isna().any() or not frame.OBJECTID.is_unique):
        raise ValueError('Source OBJECTID values must be nonmissing and unique.')
    if frame.geometry.is_empty.any() or not frame.geometry.is_valid.all():
        raise ValueError('Source has invalid or empty line geometry.')
    return frame.to_crs(METRIC_CRS)


def interval_union_length(intervals):
    if not intervals:
        return 0.
    ordered=sorted(intervals)
    start,end=ordered[0]
    total=0.
    for a,b in ordered[1:]:
        if a>end:
            total+=end-start
            start,end=a,b
        else:
            end=max(end,b)
    return total+end-start


def build_study_units(aadt, maintenance, measure_tolerance=.001):
    """One row per explicit AADT route interval; no fanout into crash counts.

    The tolerance is 0.001 source mile for rounding of interval coverage. It is
    not a tolerance for geographic identity. Conflicting overlapping intervals
    are excluded, not averaged or allocated to two units.
    """
    aadt=aadt.copy()
    for frame,start_key,end_key in [(aadt,'BEGIN_SECTION','END_SECTION'),(maintenance,'FROM_MEASURE','TO_MEASURE')]:
        if frame.ROUTEID_RH.isna().any():
            raise ValueError('A route/measure join requires nonmissing route identities.')
        if not np.isfinite(frame[[start_key,end_key]].to_numpy(dtype=float)).all() or frame[end_key].le(frame[start_key]).any():
            raise ValueError('Route measures must define finite positive intervals.')
        if 'OBJECTID' in frame and (frame.OBJECTID.isna().any() or not frame.OBJECTID.is_unique):
            raise ValueError('Route source OBJECTID values must be nonmissing and unique.')
    if aadt.duplicated(['ROUTEID_RH','BEGIN_SECTION','END_SECTION','MAIN_LINE']).any():
        raise ValueError('AADT has duplicate exact route-interval identities.')
    if aadt.END_SECTION.le(aadt.BEGIN_SECTION).any():
        raise ValueError('AADT has nonpositive measure intervals.')
    conflicts=set()
    for _, group in aadt.groupby('ROUTEID_RH'):
        entries=list(group.sort_values('BEGIN_SECTION').itertuples())
        for i,a in enumerate(entries):
            for b in entries[i+1:]:
                if b.BEGIN_SECTION>=a.END_SECTION:
                    break
                if min(a.END_SECTION,b.END_SECTION)-max(a.BEGIN_SECTION,b.BEGIN_SECTION)>1e-8:
                    conflicts.update([a.OBJECTID,b.OBJECTID])
    maintenance_groups={key:group for key,group in maintenance.groupby('ROUTEID_RH')}
    rows=[]
    for record in aadt.to_dict('records'):
        start,end=record['BEGIN_SECTION'],record['END_SECTION']
        same=maintenance_groups.get(record['ROUTEID_RH'])
        overlaps=same.loc[same.FROM_MEASURE.lt(end)&same.TO_MEASURE.gt(start)] if same is not None else maintenance.iloc[:0]
        intervals=[(max(start,r.FROM_MEASURE),min(end,r.TO_MEASURE)) for r in overlaps.itertuples()]
        covered=interval_union_length(intervals)
        labels=overlaps.MAINTENANCE_RESPONSIBLITY.astype('string').str.strip().replace('',pd.NA)
        known=labels.notna()
        authorities=sorted(labels.dropna().unique())
        known_covered=interval_union_length([interval for interval,is_known in zip(intervals,known) if is_known])
        unknown_covered=interval_union_length([interval for interval,is_known in zip(intervals,known) if not is_known])
        unknown_length=unknown_covered+max(0.,end-start-covered)
        same_mainline=bool(len(overlaps) and overlaps.MAIN_LINE.eq(record['MAIN_LINE']).all())
        reasons=[]
        if record['MAIN_LINE']!=1:reasons.append('Not a mainline interval')
        if len(authorities)!=1:reasons.append('Missing or multiple maintenance responsibilities')
        if known_covered<end-start-measure_tolerance or unknown_length>measure_tolerance:
            reasons.append('Incomplete known maintenance responsibility coverage')
        if not same_mainline:reasons.append('Maintenance mainline coding mismatch')
        if covered<end-start-measure_tolerance:reasons.append('Incomplete maintenance measure coverage')
        if record['OBJECTID'] in conflicts:reasons.append('Overlapping conflicting AADT intervals')
        if any(pd.isna(record['AADT_'+str(y)]) or record['AADT_'+str(y)]<=0 for y in range(2020,2025)):
            reasons.append('Missing/nonpositive 2020–24 AADT')
        identity=f"{record['ROUTEID_RH']}|{start:.6f}|{end:.6f}|{record['MAIN_LINE']}"
        record.update(unit_id=hashlib.sha256(identity.encode()).hexdigest()[:24],
            length_m=float(record['geometry'].length),measure_length_mi=float(end-start),
            maintenance_records=len(overlaps),maintenance_authorities='; '.join(authorities),
            maintenance_single_authority=authorities[0] if len(authorities)==1 and same_mainline and known_covered>=end-start-measure_tolerance and unknown_length<=measure_tolerance else 'Unresolved',
            maintenance_measure_coverage=min(1.,covered/(end-start)),
            maintenance_known_measure_coverage=min(1.,known_covered/(end-start)),
            maintenance_unknown_measure_coverage=min(1.,unknown_length/(end-start)),
            maintenance_mainline_agreement=same_mainline,
            eligibility=not reasons,exclusion_reasons='; '.join(reasons),
            short_interval_under_point_one_mile=(end-start)<.1,
            source_version_scope='Fixed official reference geometry; historical road continuity not established.',
            authority_scope='Maintenance responsibility only; ownership/approval roles need separate evidence.')
        rows.append(record)
    result=gpd.GeoDataFrame(rows,crs=aadt.crs)
    if not result.unit_id.is_unique:
        raise ValueError('Rounded route-interval unit identities collide.')
    return result


def normalized_road_name(value):
    """Normalize names for the bidirectional AADT mainline, not carriageway use.

    Preserve compass directions within road names. The explicit terminal 2024
    carriageway markers (e.g. '(SB/L)') are removed from the name key only and
    retained separately by the matcher; AADT describes both traffic directions.
    """
    if pd.isna(value):
        return ''
    value=re.sub(r'\s*\([NSEW]B/L\)\s*$','',str(value).upper())
    value=re.sub(r'[^A-Z0-9 ]',' ',value)
    tokens=value.split()
    equivalents={'ROAD':'RD','AVENUE':'AVE','BOULEVARD':'BLVD','STREET':'ST',
                  'DRIVE':'DR','LANE':'LN','PARKWAY':'PKWY','COURT':'CT',
                  'PLACE':'PL','HIGHWAY':'HWY','TERRACE':'TER','CIRCLE':'CIR'}
    return ' '.join(equivalents.get(token,token) for token in tokens)


def match_crash_candidates(facts, units, max_distance=50., ambiguity_margin=5.):
    """Candidate attribution requires road-name agreement as well as proximity.

    Unknown road names remain unmatched. Competing distinct interval candidates
    within five metres of the closest candidate remain unresolved. No result is
    promoted to an authoritative crash route-event or ownership observation.
    """
    if not facts.report_no.is_unique or not units.unit_id.is_unique:
        raise ValueError('Report and unit keys must each be unique before matching.')
    if max_distance<=0 or ambiguity_margin<0:
        raise ValueError('Distance must be positive and ambiguity margin nonnegative.')
    if units.crs is None:
        raise ValueError('Candidate reference geometry must declare its source CRS.')
    # Resolve geographic competition before analytical eligibility. Otherwise a
    # nearby eligible road can silently steal reports from an excluded interval.
    roads=units.to_crs(METRIC_CRS).copy().reset_index(drop=True)
    roads['name_key']=roads.ROADNAME.map(normalized_road_name)
    points=facts.loc[facts.coordinates_valid,['report_no','road_name_reported','longitude','latitude']].copy()
    points['name_key']=points.road_name_reported.map(normalized_road_name)
    points['reported_carriageway_suffix']=points.road_name_reported.str.upper().str.extract(r'\(([NSEW]B/L)\)\s*$',expand=False)
    points=gpd.GeoDataFrame(points,geometry=gpd.points_from_xy(points.longitude,points.latitude),crs=4326).to_crs(roads.crs)
    nearby=gpd.sjoin(points,roads[['unit_id','eligibility','name_key','geometry']],how='inner',predicate='dwithin',distance=max_distance)
    nearby=nearby.loc[nearby.name_key_left.eq(nearby.name_key_right)&~nearby.name_key_left.isin(['','UNKNOWN'])].copy()
    target_geometry=roads.geometry
    nearby['distance_m']=[point.distance(target_geometry.loc[index]) for point,index in zip(nearby.geometry,nearby.index_right)]
    nearby=nearby.sort_values(['report_no','distance_m','unit_id'])
    nearby['candidate_order']=nearby.groupby('report_no').cumcount()
    nearest=nearby.loc[nearby.candidate_order.eq(0),['report_no','unit_id','eligibility','distance_m','reported_carriageway_suffix']].copy()
    nearest=nearest.rename(columns={'eligibility':'nearest_unit_eligible'})
    nearest['nearest_candidate_unit_id']=nearest.unit_id
    second=nearby.loc[nearby.candidate_order.eq(1)].set_index('report_no').distance_m
    nearest['second_distance_m']=nearest.report_no.map(second)
    ambiguous=nearest.second_distance_m.notna() & (nearest.second_distance_m-nearest.distance_m).le(ambiguity_margin)
    nearest['assignment_status']=np.select([ambiguous,~nearest.nearest_unit_eligible],
        ['Ambiguous interval candidates','Nearest same-name interval is ineligible'],default='Road-name and location candidate')
    nearest.loc[ambiguous|~nearest.nearest_unit_eligible,'unit_id']=pd.NA
    result=facts[['report_no','coordinates_valid','road_name_reported']].merge(nearest,on='report_no',how='left',validate='one_to_one')
    name_keys=result.road_name_reported.map(normalized_road_name)
    reason=np.select([~result.coordinates_valid,name_keys.isin(['','UNKNOWN']),~name_keys.isin(roads.name_key)],
                     ['Invalid coordinates','Missing or unknown reported road name','Reported road name absent from reference universe'],
                     default='Same-name reference road farther than distance threshold')
    result['assignment_status']=result.assignment_status.fillna(pd.Series(reason,index=result.index))
    result=result.drop(columns=['coordinates_valid','road_name_reported'])
    result['identity_limit']='Inferred crash-to-road attribution, not a verified route-event record.'
    return result
