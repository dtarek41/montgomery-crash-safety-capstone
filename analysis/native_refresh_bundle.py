"""One immutable, validated aggregate bundle for each native model refresh."""
from __future__ import annotations
import base64
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import uuid
from datetime import datetime, timezone
import pandas as pd


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')


def schema(contract):
    return {'tables':{name:info['columns'] for name,info in contract['tables'].items()},
            'relationships':contract['relationships']}


def schema_hash(contract):
    return hashlib.sha256(encoded(schema(contract))).hexdigest()


def pack(project,release,expected_contract):
    data=Path(project)/'data'
    contract=json.loads((data/'model_contract.json').read_text(encoding='utf-8'))
    if schema(contract)!=schema(expected_contract):
        raise ValueError('Native aggregate schema changed; review and migrate before promotion.')
    result={'version':1,'schema_sha256':schema_hash(contract),'release_id':release['release_id'],
            'source_releases':contract['source_releases'],'source':release['source'],
            'data_through':release.get('latest_recorded_date') or release['source'].get('latest_recorded_date'),
            'tables':{}}
    versions=[s.get('rows_updated_at') for s in release['source']['sources'].values()]
    if not versions or any(not isinstance(v,int) or isinstance(v,bool) or v<=0 for v in versions):
        raise ValueError('Official source version timestamp is missing or invalid.')
    updated=max(versions)
    result['source_modified_utc']=datetime.fromtimestamp(updated,timezone.utc).isoformat()
    for name,info in contract['tables'].items():
        file=Path(info['file'])
        if file.name!=str(file):raise ValueError('Native aggregate filename must be a basename.')
        raw=(data/file).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=info['sha256']:raise ValueError('Native aggregate checksum mismatch.')
        result['tables'][name]={**info,'csv_gzip_base64':base64.b64encode(gzip.compress(raw,mtime=0)).decode('ascii')}
    validate(result,expected_contract)
    return result


def validate(payload,expected_contract):
    if payload.get('version')!=1 or payload.get('schema_sha256')!=schema_hash(expected_contract):
        raise ValueError('Native bundle schema mismatch.')
    if set(payload.get('tables',{}))!=set(expected_contract['tables']):raise ValueError('Native table set mismatch.')
    releases=payload.get('source_releases')
    if releases!=[expected_contract['source_releases'][0],payload.get('release_id')]:
        raise ValueError('Native aggregate source releases do not match the claimed release.')
    frames={}
    for name,expected in expected_contract['tables'].items():
        info=payload['tables'][name]
        if info['columns']!=expected['columns']:raise ValueError('Native column schema mismatch.')
        try:
            raw=gzip.decompress(base64.b64decode(info['csv_gzip_base64'],validate=True))
            if hashlib.sha256(raw).hexdigest()!=info['sha256']:raise ValueError('Native bundle checksum mismatch.')
            frame=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False)
            if list(frame.columns)!=[c['name'] for c in expected['columns']] or len(frame)!=info['rows']:
                raise ValueError('Native aggregate shape mismatch.')
            for column in expected['columns']:
                series=frame[column['name']];nonempty=series[series!='']
                if column['kind'] in ('Int64','Double'):
                    numeric=pd.to_numeric(nonempty,errors='raise')
                    if column['kind']=='Int64' and (numeric%1!=0).any():raise ValueError('Noninteger aggregate value.')
                    if not numeric.map(lambda n: float('-inf')<n<float('inf')).all():raise ValueError('Nonfinite aggregate value.')
                elif column['kind']=='Boolean' and not nonempty.str.lower().isin(['true','false']).all():
                    raise ValueError('Invalid Boolean aggregate value.')
            frames[name]=frame
        except Exception as exc:
            if isinstance(exc,ValueError):raise
            raise ValueError('Invalid aggregate payload.') from exc
    if 'Selections' in frames and set(frames['Selections']['Release ID'])!=set(releases):
        raise ValueError('Native rows do not match the claimed source releases.')
    for rel in expected_contract['relationships']:
        one=frames[rel['toTable']][rel['toColumn']]
        many=frames[rel['fromTable']][rel['fromColumn']]
        if one.duplicated().any() or (one=='').any():raise ValueError('Invalid dimension key.')
        if not set(many).issubset(set(one)):raise ValueError('Orphan aggregate key.')
    return {'tables':len(frames),'rows':sum(len(f) for f in frames.values()),'release_id':payload['release_id']}


def promote(state,payload,expected_contract):
    """Publish immutable bytes, then atomically replace a small pointer."""
    validate(payload,expected_contract)
    state=Path(state);bundles=state/'bundles';bundles.mkdir(parents=True,exist_ok=True)
    raw=encoded(payload);digest=hashlib.sha256(raw).hexdigest();file=bundles/(digest+'.json')
    if file.exists():
        if file.read_bytes()!=raw:raise ValueError('Immutable bundle checksum mismatch.')
    else:
        staged=bundles/(digest+'.'+uuid.uuid4().hex+'.tmp')
        with staged.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(staged,file)
    pointer={'bundle':file.name,'sha256':digest,'release_id':payload['release_id']}
    staged=state/('current.'+uuid.uuid4().hex+'.tmp')
    with staged.open('xb') as stream:stream.write(encoded(pointer));stream.flush();os.fsync(stream.fileno())
    os.replace(staged,state/'current.json')
    return pointer


def current(state):
    state=Path(state);pointer=json.loads((state/'current.json').read_text())
    name=pointer['bundle']
    if name!=pointer['sha256']+'.json' or len(pointer['sha256'])!=64 or any(c not in '0123456789abcdef' for c in pointer['sha256']):
        raise ValueError('Invalid immutable bundle pointer.')
    raw=(state/'bundles'/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pointer['sha256']:raise ValueError('Current bundle checksum mismatch.')
    payload=json.loads(raw)
    if payload['release_id']!=pointer['release_id']:raise ValueError('Current release pointer mismatch.')
    return payload
