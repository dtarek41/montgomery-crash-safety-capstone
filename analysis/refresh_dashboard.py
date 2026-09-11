"""Acquire current available source snapshots privately; promote verified aggregates.

Raw snapshots must be outside the repository. No source records enter stdout,
exceptions, public manifests, workflow artifacts or Git. A failed acquisition
or validation does not change the last-good pointer or reviewer artifact.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import uuid

import geopandas as gpd
import pandas as pd
from shapely.geometry import shape

from .core import METRIC_CRS, SEVERITIES, clean_text, report_keys
from .dashboard_data import build_release
from .evaluation_2025 import FIELDS as FROZEN_FIELDS, SOURCES, ORIGIN, get_json
from .dashboard_detail import load_details
from .prediction import sha, write_json
from .build_explorer import SCHEMAS, build as build_explorer

ROOT = Path(__file__).resolve().parents[1]
START = '2020-01-01'
TYPES = {'crash_date_time': 'calendar_date', 'latitude': 'number', 'longitude': 'number'}
# Dashboard-owned extension. The frozen later-period evaluation remains unchanged.
FIELDS = {kind: dict(fields) for kind, fields in FROZEN_FIELDS.items()}
FIELDS['drivers'].update({'vehicle_id': 'Vehicle ID',
    'vehicle_first_impact_location': 'Vehicle First Impact Location',
    'vehicle_damage_extent': 'Vehicle Damage Extent'})


def acquisition_window(now=None):
    """Include the current available year, always labelled partial/provisional."""
    now = now or datetime.now(timezone.utc)
    end = f'{now.year + 1}-01-01'
    return end, f"crash_date_time >= '{START}T00:00:00' AND crash_date_time < '{end}T00:00:00'"


def selected_schema(metadata, kind, version=1):
    if version not in (1, 2): raise ValueError('Unsupported acquisition schema version.')
    fields = FIELDS if version == 2 else FROZEN_FIELDS
    columns = {c['fieldName']: c for c in metadata['columns']}
    expected = {f: {'name': label, 'type': TYPES.get(f, 'text')} for f, label in fields[kind].items()}
    actual = {f: {'name': columns.get(f, {}).get('name'), 'type': columns.get(f, {}).get('dataTypeName')} for f in expected}
    if actual != expected:
        raise ValueError('Required source schema changed: ' + kind)
    return actual


def private_destination(path):
    path = Path(path).resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError('Raw acquisition destination must be outside the repository.')
    if path.exists():
        raise ValueError('Use a new private snapshot directory; existing evidence is preserved.')
    return path


def acquire(path, fetch=get_json, now=None):
    now = now or datetime.now(timezone.utc)
    end, where = acquisition_window(now)
    path = private_destination(path)
    path.mkdir(parents=True)
    (path / 'DO_NOT_PUBLISH.txt').write_text('Private raw report/person records and crash coordinates. Never commit or upload.\n', encoding='utf-8')
    manifest = {'kind': 'official current-source snapshot; provisional including partial current year', 'retrieved_at_utc': now.isoformat(),
                'as_of_year': now.year, 'acquisition_schema_version': 2,
                'start_inclusive': START, 'end_exclusive': end, 'sources': {}}
    for kind, dataset in SOURCES.items():
        api = ORIGIN + '/resource/' + dataset + '.json'
        metadata_url = ORIGIN + '/api/views/' + dataset
        metadata = fetch(metadata_url)
        schema = selected_schema(metadata, kind, version=2)
        count = int(fetch(api, {'$select': 'count(1) AS n', '$where': where})[0]['n'])
        if count <= 0:
            raise ValueError('Source window unexpectedly empty: ' + kind)
        query = {'$where': where, '$select': ','.join(FIELDS[kind]),
                 '$order': 'report_number' + (',person_id' if kind != 'incidents' else '') + ',:id', '$limit': 10000}
        rows = []
        for offset in range(0, count, 10000):
            page = fetch(api, {**query, '$offset': offset})
            if not isinstance(page, list) or len(page) != min(10000, count - offset):
                raise ValueError('Truncated source page: ' + kind)
            rows.extend(page)
        write_json(path / (kind + '.json'), rows)
        write_json(path / (kind + '_metadata.json'), metadata)
        manifest['sources'][kind] = {'dataset_id': dataset, 'api_url': api, 'metadata_url': metadata_url,
            'rows': count, 'rows_updated_at': metadata.get('rowsUpdatedAt'), 'selected_schema': schema,
            'query': query, 'license': metadata.get('license'), 'data_sha256': sha(path / (kind + '.json')),
            'metadata_sha256': sha(path / (kind + '_metadata.json'))}
        dates=pd.to_datetime([row.get('crash_date_time') for row in rows],format='mixed',errors='coerce')
        if dates.isna().any() or dates.max().date()>now.date():
            raise ValueError('Invalid or future-dated source records: '+kind)
        manifest['sources'][kind]['latest_recorded_date']=dates.max().date().isoformat()
    # Recheck every table after the last page of the last source is acquired.
    for kind, info in manifest['sources'].items():
        after = fetch(info['metadata_url'])
        count = int(fetch(info['api_url'], {'$select': 'count(1) AS n', '$where': where})[0]['n'])
        if count != info['rows'] or after.get('rowsUpdatedAt') != info['rows_updated_at'] or selected_schema(after, kind, version=2) != info['selected_schema']:
            raise ValueError('Source changed during acquisition: ' + kind)
    manifest['completed_at_utc'] = datetime.now(timezone.utc).isoformat()
    manifest['latest_recorded_date']=manifest['sources']['incidents']['latest_recorded_date']
    write_json(path / 'acquisition.json', manifest)
    return manifest


def load_private(path):
    path = Path(path)
    manifest = json.loads((path / 'acquisition.json').read_text(encoding='utf-8'))
    version = manifest.get('acquisition_schema_version', 1)
    if version not in (1, 2) or set(manifest.get('sources', {})) != set(SOURCES):
        raise ValueError('Unsupported or incomplete acquisition receipt.')
    fields = FIELDS if version == 2 else FROZEN_FIELDS
    as_of=datetime.fromisoformat(manifest['retrieved_at_utc'])
    end, _ = acquisition_window(as_of)
    if manifest.get('as_of_year')!=as_of.year:
        raise ValueError('Acquisition year differs from its source date.')
    if (manifest['start_inclusive'], manifest['end_exclusive']) != (START, end):
        raise ValueError('Source window differs from the declared dashboard contract.')
    tables = {}
    for kind, info in manifest['sources'].items():
        source = path / (kind + '.json')
        if sha(source) != info['data_sha256'] or sha(path / (kind + '_metadata.json')) != info['metadata_sha256']:
            raise ValueError('Private source fingerprint changed: ' + kind)
        metadata = json.loads((path / (kind + '_metadata.json')).read_text(encoding='utf-8'))
        if selected_schema(metadata, kind, version) != info['selected_schema'] or info['query']['$select'] != ','.join(fields[kind]):
            raise ValueError('Acquired field contract differs from the receipt: ' + kind)
        records = json.loads(source.read_text(encoding='utf-8'))
        if len(records) != info['rows'] or any(set(row) - set(fields[kind]) for row in records):
            raise ValueError('Source row count or selected fields differ from receipt: ' + kind)
        frame = pd.DataFrame(records).reindex(columns=fields[kind]).rename(columns=fields[kind])
        dates = pd.to_datetime(frame['Crash Date/Time'], format='mixed', errors='coerce')
        if not (dates.ge(START) & dates.lt(end)).all() or (dates.dt.date>as_of.date()).any():
            raise ValueError('Invalid or out-of-window source date: ' + kind)
        if info.get('latest_recorded_date')!=dates.max().date().isoformat():
            raise ValueError('Source cutoff label differs from its records: '+kind)
        if kind != 'incidents':
            labels = clean_text(frame['Injury Severity']).str.upper()
            if set(labels) - set(SEVERITIES) - {'UNKNOWN'}:
                raise ValueError('Unrecognized injury severity requires review: ' + kind)
            # Same identity with different user type/context/date must not be arbitrarily resolved.
            duplicates = frame.loc[frame.duplicated(['Report Number', 'Person ID'], keep=False)].fillna('Unknown')
            if len(duplicates) and duplicates.groupby(['Report Number', 'Person ID']).nunique().gt(1).any().any():
                raise ValueError('Conflicting duplicate person records: ' + kind)
        tables[kind] = report_keys(frame)
    incidents = tables['incidents']
    latest=pd.to_datetime(incidents['Crash Date/Time'],format='mixed').max().date().isoformat()
    if manifest.get('latest_recorded_date')!=latest:
        raise ValueError('Incident source cutoff label differs from its records.')
    if not incidents.report_no.is_unique:
        raise ValueError('Duplicate incident report keys.')
    parent_dates = pd.to_datetime(incidents.set_index('report_no')['Crash Date/Time'], format='mixed')
    for kind in ['drivers', 'non_motorists']:
        child = tables[kind]
        if not child.report_no.isin(parent_dates.index).all():
            raise ValueError('Child records have no matching incident: ' + kind)
        if not pd.to_datetime(child['Crash Date/Time'], format='mixed').eq(child.report_no.map(parent_dates)).all():
            raise ValueError('Parent and child crash times differ: ' + kind)
    if version == 2:
        ids = tables['drivers']['Vehicle ID'].astype('string').str.strip()
        if ids.isna().any() or ids.eq('').any() or not ids.is_unique:
            raise ValueError('Vehicle identifiers must be present and unique.')
    return tables, manifest


def reference_geometry(baseline):
    baseline = Path(baseline)
    meta = json.loads((baseline / 'release.json').read_text(encoding='utf-8'))
    for name in ['geometry.json', 'project_map_geometry.csv', 'official_map_geometry.csv']:
        if sha(baseline / name) != meta['files'][name]['sha256']:
            raise ValueError('Fixed public road reference changed.')
    # Use full precision source geometry, not simplified display lines.
    frozen = ROOT / 'data/validated/segments_hin.geojson'
    if sha(frozen) != meta['reference_geometry']['project_geometry_sha256']:
        raise ValueError('Original fixed road geometry fingerprint changed.')
    roads = gpd.read_file(frozen).to_crs(METRIC_CRS)[['segment_id', 'road_name', 'length_mi', 'geometry']]
    table = pd.read_csv(baseline / 'official_map_geometry.csv', dtype={'segment_id': str})
    official = gpd.GeoDataFrame({'FID': table.segment_id.astype(float).astype(int), 'ROAD_NAME': table.road_name},
                               geometry=[shape(json.loads(g)) for g in table.geometry], crs=4326).to_crs(METRIC_CRS)
    return roads, official, meta['reference_geometry']


def same_data(manifest, prior, public_schema_version=None):
    if prior and (not isinstance(prior.get('source', {}).get('sources'), dict) or set(prior['source']['sources']) != set(SOURCES)):
        raise ValueError('Latest pointer does not identify a valid official source snapshot.')
    return bool(prior) and (public_schema_version is None or prior.get('public_schema_version', 1) == public_schema_version) and all(manifest['sources'][k]['data_sha256'] == prior['source']['sources'][k]['data_sha256'] for k in SOURCES)


def validate_release(path):
    path = Path(path)
    meta = json.loads((path / 'release.json').read_text(encoding='utf-8'))
    match=re.fullmatch(r'official-2020-(\d{4})-\d{8}T\d{6}', meta.get('release_id',''))
    if not match:
        raise ValueError('Invalid immutable official release identifier.')
    last_year=int(match.group(1));as_of_year=meta['source'].get('as_of_year',datetime.fromisoformat(meta['source']['completed_at_utc']).year)
    if not 2025<=last_year<=as_of_year or meta['population']['years'] != list(range(2020,last_year+1)):
        raise ValueError('Expected contiguous historical and current available year coverage.')
    if last_year==as_of_year and meta['population'].get('partial_years')!=[as_of_year]:
        raise ValueError('The current year must be explicitly labelled partial.')
    frames = {}
    for kind in ['patterns', 'segment_counts', 'coverage']:
        p = path / (kind + '.csv')
        spec = meta['files'][p.name]
        if sha(p) != spec['sha256']:
            raise ValueError('Public aggregate hash mismatch.')
        f = pd.read_csv(p, dtype={'segment_id': str})
        if list(f.columns) != SCHEMAS[kind] or spec['columns'] != SCHEMAS[kind] or len(f) != spec['rows']:
            raise ValueError('Aggregate schema or row count mismatch.')
        if any(c in f.columns for c in ['report_no', 'person_id', 'latitude', 'longitude', 'crash_date_time']):
            raise ValueError('Private identifiers or crash coordinates in public data.')
        if int(f.reports.sum()) != meta['integrity']['crashes'] or int(f.recorded_ksi.sum()) != meta['integrity']['recorded_ksi_crashes']:
            raise ValueError('Release totals differ between facts.')
        frames[kind] = f
    cov = frames['coverage']
    load_details(path, meta, cov)
    for year, f in cov.groupby('year'):
        minimum=1 if year==as_of_year else 1000
        if f.reports.sum() < minimum or f.assigned_reports.sum()/f.reports.sum() < .95:
            raise ValueError('Source completeness or geographic assignment needs review.')
        if f.unknown_driver_injuries.sum()/max(1, f.driver_records.sum()) > .15:
            raise ValueError('Driver injury missingness exceeds the dashboard review threshold.')
    return meta


def prepare(snapshot, candidate, baseline):
    tables, source = load_private(snapshot)
    roads, official, geometry_receipt = reference_geometry(baseline)
    stamp = source['completed_at_utc'].replace('-', '').replace(':', '').split('.')[0].replace('+0000', '')
    last_year=pd.to_datetime(tables['incidents']['Crash Date/Time'],format='mixed').dt.year.max()
    release_id = f'official-2020-{last_year}-' + stamp
    candidate = Path(candidate)
    if candidate.exists():
        raise ValueError('Candidate directory already exists.')
    meta = build_release(tables, source, roads, official, geometry_receipt, candidate, release_id, START, source['end_exclusive'],
                         include_details=source.get('acquisition_schema_version', 1) == 2)
    meta['population']['partial_years']=[int(y) for y in meta['population']['years'] if y==source['as_of_year']]
    meta['population']['latest_recorded_date']=source['latest_recorded_date']
    meta['population']['status']='Provisional source records; the current year is partial. Do not compare a partial-year total as if it were a complete year.'
    # A single canonical reference layer is shared by all source releases.
    for name in ['geometry.json', 'project_map_geometry.csv', 'official_map_geometry.csv']:
        shutil.copyfile(Path(baseline) / name, candidate / name)
        meta['files'][name]['sha256'] = sha(candidate / name)
    meta['refresh_status'] = 'Dated official-source snapshot. The repository workflow checks weekly; download the newest HTML to receive a successfully validated release. An open or previously downloaded file does not update itself.'
    meta['dashboard_review_thresholds'] = {'minimum_completed_year_reports': 1000, 'minimum_partial_year_reports':1, 'minimum_road_assignment_share': .95,
                                          'maximum_unknown_driver_injury_share': .15,
                                          'meaning': 'Operational review gates, not prediction comparability or evidence that complete severity is observed.'}
    write_json(candidate / 'release.json', meta)
    validate_release(candidate)
    return meta


def promote(candidate, data_root, dashboard_output):
    candidate, data_root, dashboard_output = Path(candidate), Path(data_root), Path(dashboard_output)
    meta = validate_release(candidate)
    baseline = data_root / 'historical-2020-2024'
    pointer = data_root / 'latest.json'
    prior = None
    if pointer.exists():
        old = json.loads(pointer.read_text(encoding='utf-8'))
        if not re.fullmatch(r'official-2020-\d{4}-\d{8}T\d{6}', old.get('release_id','')):
            raise ValueError('Latest pointer does not identify a valid official source snapshot.')
        prior_path = data_root / old['release_id'] / 'release.json'
        if sha(prior_path) != old['release_sha256']:
            raise ValueError('Latest release receipt fingerprint differs from its pointer.')
        prior = validate_release(prior_path.parent)
    if same_data(meta['source'], prior, meta.get('public_schema_version', 1)):
        return {'status': 'unchanged', 'release_id': prior['release_id']}
    if prior:
        meta['change_from_previous'] = {'release_id': prior['release_id'],
            'reports_delta': meta['integrity']['crashes'] - prior['integrity']['crashes'],
            'recorded_ksi_delta': meta['integrity']['recorded_ksi_crashes'] - prior['integrity']['recorded_ksi_crashes'],
            'source_row_deltas': {k: meta['source']['sources'][k]['rows'] - prior['source']['sources'][k]['rows'] for k in SOURCES},
            'note': 'Full scoped re-extraction includes corrections and deletions, not only newly appended records.'}
        write_json(candidate / 'release.json', meta)
    validate_release(candidate)
    destination = data_root.resolve() / meta['release_id']
    if destination.exists():
        raise ValueError('An immutable release with this ID already exists.')
    # Build before any public pointer or dashboard mutation. Git publication is
    # one subsequent commit; a failed push does not replace the remote release.
    prepared_html = candidate.parent / (candidate.name + '-explorer.html')
    build_explorer([baseline, candidate], prepared_html)
    # All preparation occurs outside the public tree. Roll back both public
    # files if one final replacement fails; preserve failed staged evidence.
    staged = candidate.parent / (candidate.name + '-promotion-' + uuid.uuid4().hex)
    shutil.copytree(candidate, staged)
    if sha(staged / 'release.json') != sha(candidate / 'release.json'):
        raise ValueError('Staged release copy failed verification.')
    pointer_stage = candidate.parent / (staged.name + '-latest.json')
    write_json(pointer_stage, {'release_id': meta['release_id'], 'release_sha256': sha(staged / 'release.json'),
                              'source_completed_at_utc': meta['source']['completed_at_utc']})
    old_files = {p: p.read_bytes() if p.exists() else None for p in [dashboard_output,pointer]}
    moved = False
    try:
        dashboard_output.parent.mkdir(parents=True, exist_ok=True)
        staged.replace(destination)
        moved = True
        prepared_html.replace(dashboard_output)
        pointer_stage.replace(pointer)
    except Exception:
        for path, content in old_files.items():
            if content is not None:
                path.write_bytes(content)
            elif path.exists():
                # Only a newly created file, never pre-existing material.
                path.unlink()
        if moved:
            # Recoverable move of the exact newly created release, not deletion.
            if destination.parent != data_root.resolve():
                raise ValueError('Unexpected release recovery path.')
            destination.replace(staged)
        raise
    return {'status': 'promoted', 'release_id': meta['release_id'], 'reports': meta['integrity']['crashes'],
            'recorded_ksi': meta['integrity']['recorded_ksi_crashes']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('acquire'); a.add_argument('--private-dir', type=Path, required=True)
    b = sub.add_parser('prepare'); b.add_argument('--snapshot', type=Path, required=True); b.add_argument('--candidate', type=Path, required=True); b.add_argument('--baseline', type=Path, required=True)
    c = sub.add_parser('promote'); c.add_argument('--candidate', type=Path, required=True); c.add_argument('--data-root', type=Path, required=True); c.add_argument('--dashboard-output', type=Path, required=True)
    a = p.parse_args(); args = vars(a); command = args.pop('command')
    try:
        if command == 'acquire':
            m = acquire(args['private_dir']); result = {'status': 'acquired', 'rows': {k: v['rows'] for k, v in m['sources'].items()}}
        elif command == 'prepare':
            m = prepare(**args); result = {'status': 'validated candidate', 'release_id': m['release_id'], 'reports': m['integrity']['crashes'], 'recorded_ksi': m['integrity']['recorded_ksi_crashes']}
        else:
            result = promote(**args)
        print(json.dumps(result, indent=2))
    except Exception as exc:
        # HTTP errors may contain request information; no response bodies or raw rows.
        print(json.dumps({'status': 'failed', 'error_type': type(exc).__name__, 'message': str(exc) if isinstance(exc, ValueError) else 'Source or build step failed; previous public release retained.'}))
        raise SystemExit(1)
