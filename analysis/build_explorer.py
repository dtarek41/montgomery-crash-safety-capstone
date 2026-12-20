"""Build a self-contained, account-free explorer from verified public aggregates."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    'patterns': ['year','month','day_of_week','hour','user_group','reports','recorded_ksi','driver_records','unknown_driver_injuries','missing_driver_reports'],
    'segment_counts': ['year','user_group','segment_id','reports','recorded_ksi'],
    'coverage': ['year','user_group','reports','recorded_ksi','driver_records','unknown_driver_injuries','missing_driver_reports','assigned_reports','assignment_tied_reports','assigned_ksi'],
}
GEOMETRY_KEYS = {'crs','display_coordinate_precision_metres','bounds','segment_columns','segments','official_columns','official','official_period','warning'}


def safe_geometry(value):
    if set(value) != GEOMETRY_KEYS or value['segment_columns'] != ['segment_id','road_name','length_mi','parts'] or value['official_columns'] != ['feature_key','road_name','parts']:
        raise ValueError('Unexpected public road geometry schema.')
    if len(value['segments']) != 43019 or len(value['official']) != 88:
        raise ValueError('Unexpected fixed reference geometry universe.')
    if len({r[0] for r in value['segments']}) != len(value['segments']):
        raise ValueError('Duplicate public geometry keys.')
    for kind, arity in [('segments',4),('official',3)]:
        for row in value[kind]:
            if not isinstance(row,list) or len(row) != arity or not all(isinstance(row[i],str) for i in [0,1]):
                raise ValueError('Invalid public road feature shape.')
            if not isinstance(row[-1],list) or not row[-1]:
                raise ValueError('Missing road geometry.')
            for line in row[-1]:
                if not isinstance(line,list) or len(line)<2 or any(not isinstance(p,list) or len(p)!=2 or not all(isinstance(x,(int,float)) for x in p) for p in line):
                    raise ValueError('Invalid road-reference line coordinates.')
    return value


def public_release(path):
    path = Path(path)
    receipt = json.loads((path / 'release.json').read_text(encoding='utf-8'))
    # Embed only the fields consumed by the viewer. Full audit receipts remain
    # separate; arbitrary source metadata or raw examples cannot enter HTML.
    source = receipt['source']
    safe_source = {k: source[k] for k in ['kind','filename_stamp','retrieved_at_utc','completed_at_utc','latest_recorded_date'] if k in source}
    result = {'meta': {'release_id': receipt['release_id'], 'built_at_utc': receipt['built_at_utc'],
                       'population': {k:receipt['population'][k] for k in ['start_inclusive','end_exclusive','years','partial_years','latest_recorded_date','status'] if k in receipt['population']},
                       'source': safe_source}}
    if 'refresh_status' in receipt:
        result['meta']['refresh_status'] = receipt['refresh_status']
    result['meta']['public_schema_version'] = receipt.get('public_schema_version', 1)
    for name in ['patterns', 'segment_counts', 'coverage']:
        file = path / (name + '.csv')
        spec = receipt['files'][file.name]
        if sha256(file.read_bytes()).hexdigest() != spec['sha256']:
            raise ValueError('Aggregate hash mismatch: ' + name)
        with file.open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            rows = [{k: v if k == 'segment_id' else int(v) for k, v in r.items()} for r in reader]
        if len(rows) != spec['rows'] or list(reader.fieldnames) != SCHEMAS[name] or spec['columns'] != SCHEMAS[name]:
            raise ValueError('Aggregate schema or row count mismatch: ' + name)
        result[name] = rows
    from .dashboard_detail import load_details
    import pandas as pd
    details = load_details(path, receipt, pd.DataFrame(result['coverage']))
    result['details'] = None if details is None else {name: frame.to_dict('records') for name, frame in details.items()}
    file = path / 'geometry.json'
    if sha256(file.read_bytes()).hexdigest() != receipt['files'][file.name]['sha256']:
        raise ValueError('Public geometry hash mismatch.')
    return result, safe_geometry(json.loads(file.read_text(encoding='utf-8')))


def compact_release(release):
    """Store field names once per table in the offline HTML only.

    The CSVs and public_release() keep their named records for other consumers.
    The explorer restores these records before applying any filters.
    """
    packed = dict(release)
    for name, columns in SCHEMAS.items():
        rows = release[name]
        if any(list(row) != columns for row in rows):
            raise ValueError('Unexpected column order in viewer table: ' + name)
        packed[name] = {'columns': columns, 'rows': [list(row.values()) for row in rows]}
    return packed


def build(releases, output):
    data, geometry = [], None
    for path in releases:
        release, candidate_geometry = public_release(path)
        if geometry is not None and candidate_geometry != geometry:
            raise ValueError('Releases must share explicitly identical reference geometry.')
        data.append(compact_release(release))
        geometry = candidate_geometry
    if not data or data[0]['meta']['release_id'] != 'historical-2020-2024' or len(data)>2:
        raise ValueError('Viewer requires historical baseline first and at most one separately labelled latest release.')
    payload = json.dumps({'releases': data, 'geometry': geometry}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    template = (ROOT / 'dashboard' / 'explorer.template.html').read_text(encoding='utf-8')
    if template.count('/*__DATA__*/null') != 1:
        raise ValueError('Expected one embedded data placeholder.')
    app = (ROOT / 'dashboard/explorer.js').read_text(encoding='utf-8')
    helpers = (ROOT / 'dashboard/explorer-helpers.js').read_text(encoding='utf-8')
    style = (ROOT / 'dashboard/explorer.css').read_text(encoding='utf-8')
    if app.count('/*__HELPERS__*/') != 1 or template.count('/*__APP__*/') != 1 or template.count('/*__STYLE__*/') != 1:
        raise ValueError('Expected exactly one source placeholder per dashboard component.')
    template = template.replace('/*__APP__*/', app.replace('/*__HELPERS__*/', helpers)).replace('/*__STYLE__*/', style)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Stable bytes are required by the publication validator on Windows and Linux.
    output.write_bytes(template.replace('/*__DATA__*/null', payload).encode('utf-8'))
    return {'path': str(output), 'bytes': output.stat().st_size,
            'sha256': sha256(output.read_bytes()).hexdigest(),
            'releases': [r['meta']['release_id'] for r in data]}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release', type=Path, action='append', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(build(a.release, a.output), indent=2))
