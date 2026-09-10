import pytest
from analysis import acquire_public_data as source


def test_duplicate_feature_rows_cannot_pass_a_set_based_completeness_check(tmp_path, monkeypatch):
    metadata={'fields':[{'name':'OBJECTID'}]}
    responses=iter([metadata,{'title':'Mock public source'},
        {'objectIdFieldName':'OBJECTID','objectIds':[1,2]},
        {'features':[{'attributes':{'OBJECTID':1}}, {'attributes':{'OBJECTID':2}},
                     {'attributes':{'OBJECTID':2}}]}])
    monkeypatch.setattr(source,'get_json',lambda *args,**kwargs:next(responses))
    with pytest.raises(ValueError,match='duplicate object rows'):
        source.acquire('aadt_segments',tmp_path)
    assert not (tmp_path/'aadt_segments/acquisition_manifest.json').exists()
