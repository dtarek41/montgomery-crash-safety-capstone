"""Local official-source refresh service. Raw snapshots remain outside the repository."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
from urllib.error import HTTPError, URLError
import uuid
from . import refresh_dashboard as refresh
from . import build_explorer_powerbi as native
from . import native_refresh_bundle as bundle

ROOT=Path(__file__).resolve().parents[1]


def utc():return datetime.now(timezone.utc).isoformat()


def fetch_json(url,params=None):
    for attempt in range(3):
        try:return refresh.get_json(url,params)
        except (HTTPError,URLError,TimeoutError) as exc:
            if isinstance(exc,HTTPError) and exc.code not in (408,429,500,502,503,504):raise
            if attempt==2:raise
            time.sleep(2**attempt)


class Pipeline:
    def __init__(self,state,contract=None):
        self.state=Path(state).resolve()
        if self.state==ROOT or ROOT in self.state.parents:raise ValueError('Runtime state and raw data must stay outside the repository.')
        self.state.mkdir(parents=True,exist_ok=True)
        self.contract=contract or json.loads((ROOT/'powerbi-redesign/data/model_contract.json').read_text())
        self.lock=threading.Lock();self.status={'state':'idle'}

    def record(self,**status):
        self.status={**status,'at_utc':utc()}
        temporary=self.state/'status.tmp';temporary.write_bytes(bundle.encoded(self.status));temporary.replace(self.state/'status.json')

    def check(self):
        with self.lock:
            try:
                self.record(state='checking')
                prior=bundle.current(self.state) if (self.state/'current.json').exists() else None
                versions={}
                for kind,dataset in refresh.SOURCES.items():
                    metadata=fetch_json(refresh.ORIGIN+'/api/views/'+dataset)
                    refresh.selected_schema(metadata,kind,version=2)
                    modified=metadata.get('rowsUpdatedAt')
                    if not isinstance(modified,int) or isinstance(modified,bool) or modified<=0:
                        raise ValueError('Official source version timestamp is missing or invalid.')
                    versions[kind]=modified
                prior_versions={kind:info['rows_updated_at'] for kind,info in prior['source']['sources'].items()} if prior else {}
                current_year=datetime.now(timezone.utc).year
                if prior and versions==prior_versions and prior['source'].get('as_of_year')==current_year:
                    self.record(state='unchanged',release_id=prior['release_id'],source_versions=versions)
                    return prior
                run=self.state/'runs'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8])
                run.mkdir(parents=True)
                self.record(state='acquiring',previous_release=prior['release_id'] if prior else None)
                manifest=refresh.acquire(run/'raw',fetch=fetch_json)
                if prior and manifest.get('as_of_year')==prior['source'].get('as_of_year') and all(manifest['sources'][k]['data_sha256']==prior['source']['sources'][k]['data_sha256'] for k in refresh.SOURCES):
                    # Metadata-only changes do not require repeated geospatial work.
                    # A new year must still rebuild partial-year coverage flags.
                    updated=dict(prior);updated['source']=manifest
                    updated['source_modified_utc']=datetime.fromtimestamp(max(s['rows_updated_at'] for s in manifest['sources'].values()),timezone.utc).isoformat()
                    bundle.promote(self.state,updated,self.contract)
                    self.record(state='unchanged-data',release_id=updated['release_id'],source_versions=versions)
                    return updated
                self.record(state='transforming')
                release=refresh.prepare(run/'raw',run/'validated',ROOT/'data/dashboard/historical-2020-2024')
                self.record(state='building-native',release_id=release['release_id'])
                native.build([ROOT/'data/dashboard/historical-2020-2024',run/'validated'],run/'native')
                payload=bundle.pack(run/'native',release,self.contract)
                self.record(state='validating-native',release_id=release['release_id'])
                receipt=bundle.promote(self.state,payload,self.contract)
                self.record(state='updated',**receipt)
                return payload
            except Exception as exc:
                # Never leak HTTP bodies, private paths, or raw rows to HTTP clients/logs.
                self.record(state='failed',error_type=type(exc).__name__,message='Refresh failed; the last validated release is retained.')
                raise


def serve(state,port=8781,poll_seconds=3600,source_check=True):
    pipeline=Pipeline(state)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}'):
                self.send_error(403);return
            if self.path not in ('/v1/snapshot','/v1/status'):
                self.send_error(404);return
            try:
                payload=pipeline.status if self.path=='/v1/status' else (pipeline.check() if source_check else bundle.current(pipeline.state))
                raw=bundle.encoded(payload);self.send_response(200)
                self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store')
                self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            except Exception:
                self.send_error(503,'Validated refresh unavailable; prior model retained')
    def poll():
        while True:
            time.sleep(poll_seconds)
            try:pipeline.check()
            except Exception:pass
    if source_check and poll_seconds>0:threading.Thread(target=poll,daemon=True,name='official-source-poll').start()
    print(json.dumps({'state':'listening','url':f'http://127.0.0.1:{port}/v1/snapshot','source_check':source_check,'poll_seconds':poll_seconds}),flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',type=Path,required=True);p.add_argument('--port',type=int,default=8781)
    p.add_argument('--poll-seconds',type=int,default=3600);p.add_argument('--fixture-only',action='store_true',help='Isolated verification only; do not check source metadata.')
    a=p.parse_args();serve(a.state,a.port,a.poll_seconds,not a.fixture_only)
