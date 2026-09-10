"""Failure-path checks for the automatic public release boundary."""
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import pytest

from analysis import refresh_dashboard as refresh
from analysis.build_explorer import SCHEMAS
from analysis.prediction import sha, write_json


def fake_source(change=None):
    reads={}; queries=[]
    def fetch(url,params=None):
        kind=next(k for k,d in refresh.SOURCES.items() if d in url)
        if '/api/views/' in url:
            reads[kind]=reads.get(kind,0)+1
            return {'columns':[{'fieldName':f,'name':n,'dataTypeName':refresh.TYPES.get(f,'text')} for f,n in refresh.FIELDS[kind].items()],
                    'rowsUpdatedAt':2 if change=='version' and reads[kind]>1 else 1}
        if params['$select']=='count(1) AS n':
            return [{'n':2 if change=='count' and reads.get(kind,0)>1 else 1}]
        queries.append(params)
        row={f:'value' for f in refresh.FIELDS[kind]}
        row['report_number']='private-test-report';row['crash_date_time']='2020-01-01T01:00:00'
        if kind!='incidents':row['person_id']='private-test-person';row['injury_severity']='NO APPARENT INJURY'
        return [row]
    return fetch,queries


@pytest.mark.parametrize('change',['version','count'])
def test_source_drift_after_acquisition_prevents_completed_receipt(tmp_path,change):
    fetch,_=fake_source(change)
    with pytest.raises(ValueError,match='changed during'):
        refresh.acquire(tmp_path/'snapshot',fetch)
    assert not (tmp_path/'snapshot/acquisition.json').exists()


def test_private_capture_uses_stable_row_order_and_omits_row_identifier(tmp_path):
    fetch,queries=fake_source();refresh.acquire(tmp_path/'snapshot',fetch)
    assert len(queries)==3 and all(q['$order'].endswith(',:id') for q in queries)
    assert all(':id' not in q['$select'] for q in queries)
    tables,_=refresh.load_private(tmp_path/'snapshot')
    assert all(len(t)==1 for t in tables.values())


@pytest.mark.parametrize('corruption',['orphan','date','severity','duplicate'])
def test_source_linkage_date_codes_and_conflicting_people_block_release(tmp_path,corruption):
    fetch,_=fake_source();root=tmp_path/'snapshot';refresh.acquire(root,fetch)
    file=root/'drivers.json';records=json.loads(file.read_text())
    if corruption=='orphan':records[0]['report_number']='different-private-report'
    elif corruption=='date':records[0]['crash_date_time']='2020-01-01T02:00:00'
    elif corruption=='severity':records[0]['injury_severity']='UNREVIEWED NEW CODE'
    else:records.append({**records[0],'driver_distracted_by':'conflicting context'})
    write_json(file,records);receipt=json.loads((root/'acquisition.json').read_text());receipt['sources']['drivers']['data_sha256']=sha(file);write_json(root/'acquisition.json',receipt)
    with pytest.raises(ValueError):refresh.load_private(root)


def candidate(root,stamp='20260910T120000',extra=False,last_year=2025,last_reports=1001,partial=None):
    root.mkdir(parents=True)
    files={}
    for table,cols in SCHEMAS.items():
        rows=[]
        for year in range(2020,last_year+1):
            n=last_reports if year==last_year else 1001;k=min(10,n)
            row={c:0 for c in cols};row.update(year=year,user_group=0,reports=n,recorded_ksi=k)
            if 'driver_records' in cols:row['driver_records']=n
            if 'assigned_reports' in cols:row.update(assigned_reports=n,assigned_ksi=k)
            if table=='segment_counts':row['segment_id']='public-piece'
            if table=='patterns':row.update(month=1,day_of_week=0,hour=1)
            if extra and table=='patterns':row['Report Number']='private-content'
            rows.append(row)
        f=pd.DataFrame(rows);file=root/(table+'.csv');f.to_csv(file,index=False)
        files[file.name]={'sha256':sha(file),'rows':len(f),'columns':list(f)}
    meta={'release_id':f'official-2020-{last_year}-'+stamp,'population':{'years':list(range(2020,last_year+1)),**({'partial_years':partial} if partial is not None else {})},
          'integrity':{'crashes':(last_year-2020)*1001+last_reports,'recorded_ksi_crashes':(last_year-2020)*10+min(10,last_reports)},'files':files,
          'source':{'completed_at_utc':'2026-09-10T12:00:00+00:00','sources':{k:{'data_sha256':stamp+k,'rows':1001} for k in refresh.SOURCES}}}
    write_json(root/'release.json',meta)
    return meta


def test_regenerated_hash_cannot_allow_extra_private_column(tmp_path):
    candidate(tmp_path/'candidate',extra=True)
    with pytest.raises(ValueError,match='schema'):refresh.validate_release(tmp_path/'candidate')


def public_previous(tmp_path):
    data=tmp_path/'public/data';data.mkdir(parents=True)
    old=candidate(data/'official-2020-2025-20260909T120000','20260909T120000')
    write_json(data/'latest.json',{'release_id':old['release_id'],'release_sha256':sha(data/old['release_id']/'release.json')})
    html=tmp_path/'public/dashboard.html';html.write_text('last good dashboard')
    return data,html


@pytest.mark.parametrize('failure',['build','copy','pointer'])
def test_failed_promotion_restores_last_good_and_allows_retry(tmp_path,monkeypatch,failure):
    data,html=public_previous(tmp_path);source=tmp_path/'private/candidate';meta=candidate(source)
    old_pointer=(data/'latest.json').read_bytes();old_html=html.read_bytes()
    def html_build(releases,out):Path(out).write_text('next dashboard')
    monkeypatch.setattr(refresh,'build_explorer',html_build)
    original_copy=refresh.shutil.copytree;original_replace=Path.replace
    if failure=='build':
        monkeypatch.setattr(refresh,'build_explorer',lambda *a: (_ for _ in ()).throw(OSError('fixture failure')))
    elif failure=='copy':
        monkeypatch.setattr(refresh.shutil,'copytree',lambda *a: (_ for _ in ()).throw(OSError('fixture failure')))
    else:
        def fail_pointer(self,target):
            if Path(target)==data/'latest.json':raise OSError('fixture failure')
            return original_replace(self,target)
        monkeypatch.setattr(Path,'replace',fail_pointer)
    with pytest.raises(OSError):refresh.promote(source,data,html)
    assert (data/'latest.json').read_bytes()==old_pointer and html.read_bytes()==old_html
    assert not (data/meta['release_id']).exists()
    monkeypatch.setattr(refresh,'build_explorer',html_build);monkeypatch.setattr(refresh.shutil,'copytree',original_copy);monkeypatch.setattr(Path,'replace',original_replace)
    assert refresh.promote(source,data,html)['status']=='promoted'
    assert html.read_text()=='next dashboard'
    assert refresh.promote(source,data,html)['status']=='unchanged'


def test_malformed_or_historical_latest_pointer_stops_before_writes(tmp_path):
    data,html=public_previous(tmp_path);source=tmp_path/'private/candidate';candidate(source)
    write_json(data/'latest.json',{'release_id':'../../elsewhere'})
    with pytest.raises(ValueError,match='pointer'):refresh.promote(source,data,html)
    assert html.read_text()=='last good dashboard'


def test_acquisition_window_advances_at_year_rollover():
    end,where=refresh.acquisition_window(datetime(2026,12,31,tzinfo=timezone.utc))
    assert end=='2027-01-01' and "< '2027-01-01T00:00:00'" in where
    end,where=refresh.acquisition_window(datetime(2027,1,1,tzinfo=timezone.utc))
    assert end=='2028-01-01' and "< '2028-01-01T00:00:00'" in where


@pytest.mark.parametrize('count',[1,999])
def test_small_current_year_requires_partial_label_but_prior_year_remains_gated(tmp_path,count):
    root=tmp_path/'partial';candidate(root,last_year=2026,last_reports=count,partial=[2026])
    assert refresh.validate_release(root)['population']['partial_years']==[2026]
    meta=json.loads((root/'release.json').read_text());meta['population'].pop('partial_years');write_json(root/'release.json',meta)
    with pytest.raises(ValueError,match='partial'):refresh.validate_release(root)
    root=tmp_path/'prior';candidate(root,last_reports=count)
    with pytest.raises(ValueError,match='completeness'):refresh.validate_release(root)


@pytest.mark.parametrize('field',['as_of_year','latest_recorded_date','source_cutoff'])
def test_source_receipt_cannot_mislabel_verified_record_dates(tmp_path,field):
    fetch,_=fake_source();root=tmp_path/'snapshot';refresh.acquire(root,fetch)
    meta=json.loads((root/'acquisition.json').read_text())
    if field=='source_cutoff':meta['sources']['drivers']['latest_recorded_date']='2026-01-01'
    else:meta[field]=2025 if field=='as_of_year' else '2026-01-01'
    write_json(root/'acquisition.json',meta)
    with pytest.raises(ValueError,match='year|cutoff'):refresh.load_private(root)
