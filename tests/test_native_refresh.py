import copy
import hashlib
import json
import shutil
from pathlib import Path
import pytest
from analysis import native_refresh_bundle as bundle


@pytest.fixture
def sample(tmp_path):
    data=tmp_path/'project'/'data';data.mkdir(parents=True)
    raw=b'Key,Count\n1,10\n2,20\n'
    (data/'Counts.csv').write_bytes(raw)
    contract={'tables':{'Counts':{'file':'Counts.csv','rows':2,'sha256':hashlib.sha256(raw).hexdigest(),'grain':'Key',
        'columns':[{'name':'Key','kind':'Int64'},{'name':'Count','kind':'Int64'}]}},'relationships':[],'source_releases':['fixed','official-test']}
    (data/'model_contract.json').write_text(json.dumps(contract))
    release={'release_id':'official-test','source':{'retrieved_at_utc':'2026-09-11T00:00:00Z','completed_at_utc':'2026-09-11T00:01:00Z',
        'sources':{'incidents':{'rows_updated_at':123}}},'latest_recorded_date':'2026-09-09'}
    return data.parent,contract,release


def test_complete_bundle_and_idempotent_promotion(sample,tmp_path):
    project,contract,release=sample
    payload=bundle.pack(project,release,contract)
    assert bundle.validate(payload,contract)['rows']==2
    state=tmp_path/'state'
    a=bundle.promote(state,payload,contract)
    assert bundle.promote(state,payload,contract)==a
    assert bundle.current(state)==payload


def test_failed_validation_keeps_last_good(sample,tmp_path):
    project,contract,release=sample
    payload=bundle.pack(project,release,contract)
    state=tmp_path/'state';bundle.promote(state,payload,contract)
    bad=copy.deepcopy(payload);bad['tables']['Counts']['csv_gzip_base64']='broken'
    with pytest.raises(ValueError):bundle.promote(state,bad,contract)
    assert bundle.current(state)==payload


def test_source_contract_drift_rejected(sample):
    project,contract,release=sample
    expected=copy.deepcopy(contract);expected['tables']['Counts']['columns'][1]['name']='Other'
    with pytest.raises(ValueError,match='schema'):bundle.pack(project,release,expected)


def test_changed_count_replaces_whole_snapshot(sample,tmp_path):
    project,contract,release=sample
    first=bundle.pack(project,release,contract);state=tmp_path/'state';bundle.promote(state,first,contract)
    raw=b'Key,Count\n2,30\n';(project/'data/Counts.csv').write_bytes(raw)
    contract['tables']['Counts'].update(rows=1,sha256=hashlib.sha256(raw).hexdigest())
    (project/'data/model_contract.json').write_text(json.dumps(contract))
    release['release_id']='official-test-2'
    contract['source_releases'][1]=release['release_id']
    (project/'data/model_contract.json').write_text(json.dumps(contract))
    second=bundle.pack(project,release,contract);bundle.promote(state,second,contract)
    assert bundle.current(state)['tables']['Counts']['rows']==1
    assert bundle.current(state)['release_id']=='official-test-2'
    assert len(list((state/'bundles').glob('*.json')))==2


def test_wrong_native_release_is_rejected(sample):
    project,contract,release=sample
    release['release_id']='another-candidate'
    with pytest.raises(ValueError,match='source releases'):bundle.pack(project,release,contract)


def test_interrupted_pointer_promotion_preserves_prior(sample,tmp_path,monkeypatch):
    project,contract,release=sample
    payload=bundle.pack(project,release,contract);state=tmp_path/'state';bundle.promote(state,payload,contract)
    newer=copy.deepcopy(payload);newer['source_modified_utc']='2026-09-12T00:00:00Z'
    replace=bundle.os.replace
    def fail_pointer(src,dst):
        if str(dst).endswith('current.json'):raise OSError('Simulated interrupted promotion')
        return replace(src,dst)
    monkeypatch.setattr(bundle.os,'replace',fail_pointer)
    with pytest.raises(OSError):bundle.promote(state,newer,contract)
    assert bundle.current(state)==payload


def test_model_regeneration_is_idempotent_and_has_one_import(tmp_path):
    from analysis.build_refreshable_model import build
    root=Path(__file__).resolve().parents[1]/'powerbi-redesign'
    project=tmp_path/'project';(project/'data').mkdir(parents=True)
    shutil.copyfile(root/'data/model_contract.json',project/'data/model_contract.json')
    shutil.copytree(root/'Montgomery.SemanticModel/definition',project/'Montgomery.SemanticModel/definition')
    build(project)
    definition=project/'Montgomery.SemanticModel/definition'
    first={f.relative_to(definition):f.read_bytes() for f in definition.rglob('*.tmdl')}
    build(project)
    second={f.relative_to(definition):f.read_bytes() for f in definition.rglob('*.tmdl')}
    assert first==second
    text='\n'.join(raw.decode().replace('\r\n','\n') for raw in second.values())
    assert text.count('Web.Contents(')==1
    assert text.count(' = m\n')==1
    assert text.count(' = calculated\n')==26


def test_failed_source_check_keeps_published_snapshot(sample,tmp_path,monkeypatch):
    from analysis import native_refresh_service as service
    project,contract,release=sample
    payload=bundle.pack(project,release,contract);state=tmp_path/'state';bundle.promote(state,payload,contract)
    def unavailable(*args,**kwargs):raise TimeoutError('source unavailable')
    monkeypatch.setattr(service,'fetch_json',unavailable)
    pipeline=service.Pipeline(state,contract)
    with pytest.raises(TimeoutError):pipeline.check()
    assert bundle.current(state)==payload
    assert pipeline.status['state']=='failed'


def test_invalid_source_version_is_rejected(sample):
    project,contract,release=sample
    release['source']['sources']['incidents']['rows_updated_at']=None
    with pytest.raises(ValueError,match='timestamp'):bundle.pack(project,release,contract)


@pytest.mark.parametrize('year_changed',[False,True])
def test_metadata_only_change_rebuilds_coverage_at_year_rollover(sample,tmp_path,monkeypatch,year_changed):
    from analysis import native_refresh_service as service
    project,contract,release=sample
    year=service.datetime.now(service.timezone.utc).year
    release['source']['as_of_year']=year-int(year_changed)
    release['source']['sources']['incidents']['data_sha256']='same-raw-content'
    payload=bundle.pack(project,release,contract)
    state=tmp_path/'state';bundle.promote(state,payload,contract)
    manifest=copy.deepcopy(release['source']);manifest['as_of_year']=year
    manifest['sources']['incidents']['rows_updated_at']=124
    monkeypatch.setattr(service.refresh,'SOURCES',{'incidents':'fixture'})
    monkeypatch.setattr(service,'fetch_json',lambda *a,**k:{'rowsUpdatedAt':124})
    monkeypatch.setattr(service.refresh,'selected_schema',lambda *a,**k:None)
    monkeypatch.setattr(service.refresh,'acquire',lambda *a,**k:manifest)
    updated_release={**release,'release_id':'official-next','source':manifest}
    monkeypatch.setattr(service.refresh,'prepare',lambda *a,**k:updated_release)
    builds=[]
    def build_native(inputs,destination):
        builds.append(destination)
        shutil.copytree(project,destination)
        updated_contract=copy.deepcopy(contract)
        updated_contract['source_releases'][1]='official-next'
        (destination/'data/model_contract.json').write_text(json.dumps(updated_contract))
    monkeypatch.setattr(service.native,'build',build_native)
    result=service.Pipeline(state,contract).check()
    assert len(builds)==int(year_changed)
    assert result['release_id']==('official-next' if year_changed else 'official-test')
    assert bundle.current(state)==result
