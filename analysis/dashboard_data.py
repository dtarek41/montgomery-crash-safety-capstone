"""Privacy-scoped aggregates shared by the offline explorer and native BI model.

Pattern grain includes month/day/hour but no road key. Road-screen grain has
year and road-user group only: precise location and time cannot be cross-filtered.
The frozen analysis package is read, never rewritten by this module.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import mapping

from .core import METRIC_CRS, assign_crashes, build_crashes, load_sources
from .diagnostics import USER_GROUPS, road_user_context
from .expanded import verify_supplemental
from .prediction import sha, write_json
from .road_context import load_esri_snapshot

PATTERN_KEYS = ['year', 'month', 'day_of_week', 'hour', 'user_group']
SEGMENT_KEYS = ['year', 'user_group', 'segment_id']
METRICS = {'reports': ('report_no', 'size'), 'recorded_ksi': ('recorded_ksi', 'sum'),
           'driver_records': ('drivers_person_count', 'sum'),
           'unknown_driver_injuries': ('drivers_unknown_value_people', 'sum'),
           'missing_driver_reports': ('drivers_person_count', lambda s: s.eq(0).sum())}


def aggregate_facts(facts, assignment):
    if not facts.report_no.is_unique or not assignment.report_no.is_unique:
        raise ValueError('Dashboard aggregates require unique report and assignment keys.')
    if set(facts.report_no) != set(assignment.report_no):
        raise ValueError('Every report needs one explicit assignment outcome.')
    facts = facts.copy()
    facts['user_group'] = road_user_context(facts).map({v: i for i, v in enumerate(USER_GROUPS)})
    if facts.user_group.isna().any():
        raise ValueError('Unsupported road-user group.')
    patterns = facts.groupby(PATTERN_KEYS, observed=True).agg(**METRICS).reset_index()
    linked = facts.merge(assignment[['report_no', 'segment_id', 'nearest_tie_count']],
                         on='report_no', validate='one_to_one')
    linked['segment_id'] = linked.segment_id.fillna('UNASSIGNED')
    roads = linked.groupby(SEGMENT_KEYS, observed=True).agg(
        reports=('report_no', 'size'), recorded_ksi=('recorded_ksi', 'sum')).reset_index()
    coverage = linked.groupby(['year', 'user_group'], observed=True).agg(**METRICS,
        assigned_reports=('segment_id', lambda s: s.ne('UNASSIGNED').sum()),
        assignment_tied_reports=('nearest_tie_count', lambda s: s.gt(1).sum())).reset_index()
    assigned_ksi = linked.assign(assigned_ksi=linked.recorded_ksi & linked.segment_id.ne('UNASSIGNED')).groupby(
        ['year', 'user_group'], observed=True).assigned_ksi.sum().reset_index()
    coverage = coverage.merge(assigned_ksi, on=['year', 'user_group'], validate='one_to_one')
    for table in [patterns, roads, coverage]:
        for col in table:
            if col != 'segment_id': table[col] = table[col].astype(int)
    for dimension in [['year', 'user_group'], ['year']]:
        for measure in ['reports', 'recorded_ksi']:
            expected = patterns.groupby(dimension)[measure].sum()
            pd.testing.assert_series_equal(expected, roads.groupby(dimension)[measure].sum())
            pd.testing.assert_series_equal(expected, coverage.groupby(dimension)[measure].sum())
    if int(patterns.reports.sum()) != len(facts) or int(patterns.recorded_ksi.sum()) != int(facts.recorded_ksi.sum()):
        raise ValueError('Dashboard totals do not reconcile with the declared source population.')
    return {'patterns': patterns, 'segment_counts': roads, 'coverage': coverage}


def observed_screen(counts, geometry, threshold=.5):
    """Cumulative assigned recorded KSI with deterministic, disclosed ties."""
    if not 0 < threshold <= 1: raise ValueError('Screen share must be in (0, 1].')
    if not geometry.segment_id.is_unique: raise ValueError('Duplicate reference segments.')
    totals = counts.loc[counts.segment_id.ne('UNASSIGNED')].groupby('segment_id').agg(
        reports=('reports', 'sum'), recorded_ksi=('recorded_ksi', 'sum')).reset_index()
    if not totals.segment_id.isin(geometry.segment_id).all(): raise ValueError('Unknown segment key.')
    ranked = geometry[['segment_id', 'length_mi']].merge(totals, on='segment_id', how='left', validate='one_to_one')
    ranked[['reports', 'recorded_ksi']] = ranked[['reports', 'recorded_ksi']].fillna(0).astype(int)
    ranked = ranked.sort_values(['recorded_ksi', 'segment_id'], ascending=[False, True]).reset_index(drop=True)
    total = int(ranked.recorded_ksi.sum())
    ranked['in_screen'] = False
    summary = {'assigned_ksi': total, 'selected_pieces': 0, 'selected_ksi': 0, 'selected_miles': 0.,
               'threshold': threshold, 'cutoff_ksi': None, 'cutoff_tied_pieces': 0,
               'selected_from_cutoff_tie': 0, 'shortest_tie_miles': 0., 'longest_tie_miles': 0.}
    if not total: return ranked, summary
    last = int(ranked.recorded_ksi.cumsum().searchsorted(threshold*total))
    ranked.loc[:last, 'in_screen'] = True
    cutoff = int(ranked.loc[last, 'recorded_ksi'])
    above = ranked.loc[ranked.recorded_ksi.gt(cutoff)]
    tied = ranked.loc[ranked.recorded_ksi.eq(cutoff)]
    required = last+1-len(above)
    lengths = tied.length_mi.sort_values()
    chosen = ranked.loc[ranked.in_screen]
    summary.update(selected_pieces=len(chosen), selected_ksi=int(chosen.recorded_ksi.sum()),
        selected_miles=float(chosen.length_mi.sum()), cutoff_ksi=cutoff, cutoff_tied_pieces=len(tied),
        selected_from_cutoff_tie=required,
        shortest_tie_miles=float(above.length_mi.sum()+lengths.head(required).sum()),
        longest_tie_miles=float(above.length_mi.sum()+lengths.tail(required).sum()))
    return ranked, summary


def load_geometry(data_dir, supplemental_root):
    data_dir = Path(data_dir)
    inventory = json.loads((data_dir/'validated_output_inventory.json').read_text(encoding='utf-8'))
    segment_path = data_dir/'segments_hin.geojson'
    if sha(segment_path) != inventory['files'][segment_path.name]: raise ValueError('Frozen road geometry changed.')
    segments = gpd.read_file(segment_path).to_crs(METRIC_CRS)
    segments = segments[['segment_id', 'road_name', 'length_mi', 'geometry']].sort_values('segment_id').reset_index(drop=True)
    if len(segments) != 43019 or not segments.segment_id.is_unique or not segments.is_valid.all():
        raise ValueError('Unexpected fixed road universe.')
    receipt = verify_supplemental(Path(supplemental_root)/'county', 'official_hin_2015_19')
    official = load_esri_snapshot(Path(supplemental_root)/'county/official_hin_2015_19/county_features.esri.json').to_crs(METRIC_CRS)
    if len(official) != 88 or not official.FID.is_unique: raise ValueError('Unexpected historic official HIN.')
    return segments, official, {'project_geometry_sha256': sha(segment_path), 'official_hin_receipt': receipt}


def export_geometry(segments, official, output):
    """Road-reference coordinates only. Keep every vertex; round display to 1 cm."""
    def parts(geom):
        lines = list(geom.geoms) if geom.geom_type == 'MultiLineString' else [geom]
        return [[[round(x, 2), round(y, 2)] for x, y, *_ in line.coords] for line in lines]
    geometry = {'crs': METRIC_CRS, 'display_coordinate_precision_metres': .01,
        'bounds': [float(v) for v in segments.total_bounds],
        'segment_columns': ['segment_id', 'road_name', 'length_mi', 'parts'],
        'segments': [[row.segment_id, row.road_name, float(row.length_mi), parts(row.geometry)] for row in segments.itertuples()],
        'official_columns': ['feature_key', 'road_name', 'parts'],
        'official': [[str(int(row.FID)), row.ROAD_NAME, parts(row.geometry)] for row in official.itertuples()],
        'official_period': '2015–2019',
        'warning': 'Public road-reference geometry; never individual crash locations. Official and project networks are separate.'}
    (output/'geometry.json').write_text(json.dumps(geometry, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
    # Native map data uses per-feature valid WGS84 geometry, not strings to geocode.
    for kind, frame, key, road in [('project', segments, 'segment_id', 'road_name'),
                                   ('official', official, 'FID', 'ROAD_NAME')]:
        wgs = frame.to_crs(4326)
        rows = [{'segment_id': str(row[key]), 'road_name': row[road],
                 'geometry': json.dumps(mapping(row.geometry), separators=(',', ':'))} for _, row in wgs.iterrows()]
        if max(len(row['geometry']) for row in rows) > 32766: raise ValueError('Native map geometry exceeds text-cell limit.')
        pd.DataFrame(rows).to_csv(output/(kind+'_map_geometry.csv'), index=False)


def build_release(tables, source_receipt, segments, official, geometry_receipt, output, release_id, start, end, include_details=False):
    output = Path(output)
    facts, qa = build_crashes(tables, start=start, end=end)
    assignment = assign_crashes(facts, segments, 150.)
    aggregates = aggregate_facts(facts, assignment)
    if include_details:
        from .dashboard_detail import aggregate_details, validate_details
        details = aggregate_details(facts, tables)
        validate_details(details, aggregates['coverage'], qa)
        aggregates.update(details)
    _, screen = observed_screen(aggregates['segment_counts'], segments)
    output.mkdir(parents=True, exist_ok=False)
    files = {}
    for name, frame in aggregates.items():
        file = output/(name+'.csv'); frame.to_csv(file, index=False)
        files[file.name] = {'sha256': sha(file), 'rows': len(frame), 'columns': list(frame.columns)}
    export_geometry(segments, official, output)
    for name in ['geometry.json', 'project_map_geometry.csv', 'official_map_geometry.csv']:
        files[name] = {'sha256': sha(output/name)}
    metadata = {'release_id': release_id, 'built_at_utc': datetime.now(timezone.utc).isoformat(),
        'population': {'start_inclusive': start, 'end_exclusive': end, 'years': sorted(map(int, facts.year.unique()))},
        'source': source_receipt, 'reference_geometry': geometry_receipt, 'integrity': qa,
        'default_observed_screen': screen, 'user_groups': USER_GROUPS,
        'grains': {'patterns': PATTERN_KEYS, 'segment_counts': SEGMENT_KEYS,
                   'coverage': ['year', 'user_group']},
        'definitions': {'reports': 'Unique recorded crash reports, not people or exposure.',
            'recorded_ksi': 'Reports with at least one linked driver/non-motorist killed or suspected seriously injured; passengers unavailable.',
            'screen': 'Smallest deterministic count-ranked set reaching 50% of assigned recorded KSI. Equal-count ties are interchangeable; no future-risk or official designation.',
            'time': 'Reported local crash date/time; calendar fields as supplied by the source, not converted to Bahrain or UTC.'},
        'limits': ['Injury missingness is retained; unknown does not mean uninjured.',
            'Official HIN is a fixed 2015–19 source layer; project counts must not be added to its historic metrics.',
            'Network filters support year and road-user group only; month/day/hour have no public road join.',
            'Weekly source declarations do not establish a real-time feed or a scheduled deployment.',
            'Road assignment is nearest geometry within 150m with deterministic ties, not a verified road identity.'],
        'files': files, 'code_sha256': sha(Path(__file__))}
    if include_details:
        from .dashboard_detail import VERSION, GRAINS
        metadata['public_schema_version'] = VERSION
        metadata['grains'].update(GRAINS)
        metadata['definitions'].update({
            'vehicles': 'Unique driver-vehicle records; vehicles without a linked driver record are unavailable.',
            'impact_region': 'First impact location, driver orientation with front upward. Special, missing and non-mappable values appear as Unknown. A report qualifies when any linked driver vehicle matches. Regional report totals overlap.',
            'people': 'Unique linked drivers and non-motorists, separately classified by recorded severity. Passengers unavailable. KSI people and KSI reports have different denominators.',
            'context_counts': 'Separate report-level category cubes. Each dimension reconciles independently to report and recorded-KSI-report totals. Categories do not cross-filter other cubes or the road screen.'})
        metadata['detail_code_sha256'] = sha(Path(__file__).with_name('dashboard_detail.py'))
    write_json(output/'release.json', metadata)
    return metadata


def frozen_release(source_root, data_dir, supplemental_root, output):
    tables, source = load_sources(Path(source_root))
    contract = json.loads((Path(data_dir)/'prediction_contract.json').read_text(encoding='utf-8'))
    if source != contract['original_sources']: raise ValueError('Historical source fingerprints differ.')
    segments, official, geometry_receipt = load_geometry(data_dir, supplemental_root)
    return build_release(tables, {'kind': 'frozen historical baseline', 'filename_stamp': '20250802',
        'retrieved_at_utc': None, 'original_sources': source}, segments, official, geometry_receipt,
        output, 'historical-2020-2024', '2020-01-01', '2025-01-01')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source-root', 'data-dir', 'supplemental-root', 'output']:
        parser.add_argument('--'+name, type=Path, required=True)
    result = frozen_release(**vars(parser.parse_args()))
    print(json.dumps({'release_id': result['release_id'], 'reports': result['integrity']['crashes'],
                      'recorded_ksi': result['integrity']['recorded_ksi_crashes'],
                      'screen': result['default_observed_screen']}, indent=2))
