"""Native import portability and public scope boundaries."""
import base64
import gzip
import json
import re
from analysis import build_powerbi_model as model
from analysis import build_explorer_report as report
from analysis.prediction import sha


def test_current_redesign_build_has_complete_standalone_scaffold(tmp_path):
    from analysis import build_redesign_report as redesign
    audit=redesign.build(tmp_path)
    root=tmp_path/'Montgomery.Report'
    assert (tmp_path/'Montgomery.pbip').is_file()
    assert (report.SCAFFOLD/'Montgomery.SemanticModel/definition.pbism').is_file()
    state=json.loads((root/'definition/pages/pages.json').read_text())
    assert len(audit)==len(state['pageOrder'])==8
    definition=json.loads((root/'definition/report.json').read_text())
    for package in definition['resourcePackages']:
        for item in package.get('items',[]):
            assert (root/'StaticResources'/package['name']/item['path']).is_file()


def test_compressed_import_roundtrips_exact_csv_and_rebuilds_deterministically(tmp_path):
    data=tmp_path/'data';data.mkdir()
    definition=tmp_path/'Montgomery.SemanticModel/definition';definition.mkdir(parents=True)
    (definition/'model.tmdl').write_text('model Model\n\tculture: en-US\n')
    file=data/'Public.csv';raw='Year,Road,Count\n2026,"Public road, east",0\n2025,"Quoted ""name""",4\n'.encode()
    file.write_bytes(raw)
    (data/'model_contract.json').write_text(json.dumps({'tables':{'Public':{'file':file.name,'sha256':sha(file),'grain':'One public teaching row.',
        'columns':[{'name':'Year','kind':'Int64'},{'name':'Road','kind':'String'},{'name':'Count','kind':'Int64'}]}},'relationships':[]}))
    model.build(tmp_path,model.MEASURES.clear,compress=True)
    path=definition/'tables/Public.tmdl';first=path.read_bytes();text=first.decode()
    encoded=re.search(r'Binary.FromText\("([A-Za-z0-9+/=]+)"',text).group(1)
    assert gzip.decompress(base64.b64decode(encoded))==raw
    assert 'Compression.GZip' in text and sha(file) in text
    assert 'File.Contents' not in text and 'Web.Contents' not in text and str(tmp_path) not in text
    model.build(tmp_path,model.MEASURES.clear,compress=True)
    assert path.read_bytes()==first


def test_native_global_scope_filters_sync_and_local_contexts_stay_separate():
    for factory in [report.overview,report.network,report.patterns,report.methods]:
        page=factory();scope=[]
        for v in page.visuals:
            if v['visual']['visualType']!='slicer':continue
            col=v['visual']['query']['queryState']['Values']['projections'][0]['field']['Column']
            table=col['Expression']['SourceRef']['Entity'];name=col['Property']
            if table=='Selections':
                scope.append(name)
                assert v['visual']['syncGroup']=={'groupName':'Explorer '+name,'fieldChanges':True,'filterChanges':True}
                assert v['visual']['objects']['selection'][0]['properties']['strictSingleSelect']['expr']['Literal']['Value']=='true'
            else:
                assert table=='Map Layers' or (page.label=='Patterns' and table=='Months')
                assert 'syncGroup' not in v['visual']
        assert set(scope)=={'Release','Period','Road User'}
    for factory in [report.associations,report.sites]:
        assert all('Selections' not in json.dumps(v['visual'].get('query',{})) for v in factory().visuals)


def test_native_map_uses_paths_without_conflicting_location_binding():
    for factory in [report.overview,report.network]:
        maps=[v for v in factory().visuals if v['visual']['visualType']=='azureMap']
        assert len(maps)==1
        roles=maps[0]['visual']['query']['queryState']
        assert set(roles)=={'X','Y','PathID','PointOrder','Tooltips'}
        assert maps[0]['filterConfig']['filters'][0]['field']['Measure']['Property']=='Visible line'
