import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from analysis.prediction import area_panel, lag_features, fit_predict, metric_row, FEATURES, verify_input_fingerprints, sha, write_json
from analysis.evaluation_2025 import comparability_gates, calibration_table, coverage_sensitivity, DEVELOPMENT_STATUS
import analysis.prediction as prediction


def test_polygon_boundary_is_unassigned_even_when_category_would_match():
    areas=gpd.GeoDataFrame({'area_id':['a','b'],'log_area_km2':[0.,0.],
        'compactness':[.7,.7],'spatial_block':['NW','NE']},geometry=[box(-78,38,-77,40),box(-77,38,-76,40)],crs=4326)
    facts=pd.DataFrame({'report_no':['inside','boundary'],'coordinates_valid':[True,True],
        'longitude':[-77.5,-77.],'latitude':[39.,39.],'year':[2020,2020],
        'recorded_ksi':[True,True],'unknown_value_people':[0,0],'drivers_person_count':[1,1],
        'drivers_unknown_value_people':[0,0],'non_motorists_person_count':[0,0],'non_motorists_unknown_value_people':[0,0]})
    panel,qa=area_panel(facts,areas,[2020,2021])
    assert len(panel)==4
    assert panel.ksi.sum()==1
    assert qa.iloc[0].ambiguous_area_reports==1
    assert qa.iloc[0].assigned_reports==1
    assert panel.loc[panel.area_id.eq('b'),'reports'].eq(0).all()


def _panel():
    return pd.DataFrame({'area_id':['a']*5,'year':range(2015,2020),'ksi':[1,2,3,4,5],
        'reports':[10,20,30,40,50],'log_area_km2':[1.]*5,'compactness':[.7]*5})


def test_lags_never_use_the_target_year_and_missing_year_is_rejected():
    panel=_panel();features=lag_features(panel)
    assert list(features.year)==[2018,2019]
    assert list(features.iloc[0][['ksi_lag1','ksi_lag2','ksi_lag3']])==[3,2,1]
    panel.loc[panel.year.eq(2019),'ksi']=10000
    pd.testing.assert_frame_equal(features[FEATURES],lag_features(panel)[FEATURES])
    with pytest.raises(ValueError,match='consecutive'):lag_features(panel.drop(index=2))


def test_temporal_fit_guard_and_baseline_needs_no_future_targets():
    f=lag_features(_panel());test=f.loc[f.year.eq(2019)].copy()
    assert fit_predict('trailing_mean',f,test)[0]==3.
    with pytest.raises(ValueError,match='precede'):fit_predict('poisson',f,test)
    test.ksi=10000
    assert fit_predict('trailing_mean',f,test)[0]==3.


def test_pooled_capture_respects_each_year_review_budget():
    frame=pd.DataFrame({'year':np.repeat([2021,2022],25),'area_id':list(map(str,range(25)))*2,
        'ksi':np.ones(50),'predicted':np.r_[np.arange(25)+100,np.arange(25)+1]})
    result=metric_row(frame,'example','pooled')
    assert result['top20_per_year_capture']==pytest.approx(.8)
    assert result['evaluation_years']==2
    assert result['review_slots_per_year']==20


def test_comparability_gate_does_not_accept_integrity_as_proof_of_comparability():
    qa=pd.DataFrame([{'year':2025,'drivers_unknown_severity_rate':.075,'area_coverage':.999}])
    result=comparability_gates(qa,{'drivers_unknown_severity_rate':.071,'area_coverage':.99})
    assert result.set_index('check').passed.to_dict()=={'drivers_unknown_severity_rate':False,'area_coverage':True}


def test_calibration_keeps_tied_predictions_together_without_using_outcomes():
    frame=pd.DataFrame({'model':['baseline']*10,'year':[2025]*10,'ksi':list(range(10)),
                        'predicted':[1.]*10,'evaluation_status':['Non-comparable later-period stress result']*10})
    result=calibration_table(frame)
    assert len(result)==1
    assert result.iloc[0].observed==45
    assert result.iloc[0].predicted==10
    assert result.iloc[0].evaluation_status=='Non-comparable later-period stress result'


def test_calibration_and_sensitivity_retain_status_and_reject_mixed_groups():
    stress='Non-comparable later-period stress result'
    frame=pd.DataFrame({'model':['poisson']*4,'year':[2024,2024,2025,2025],
        'area_id':['a','b','a','b'],'ksi':[1,2,2,1],'known_coverage_ksi':[1,1,1,1],
        'predicted':[1.,2.,1.,2.],'lower80':[0.]*4,'upper80':[4.]*4,
        'evaluation_status':[DEVELOPMENT_STATUS]*2+[stress]*2})
    for result in [calibration_table(frame),coverage_sensitivity(frame,'poisson')]:
        assert result.groupby('year').evaluation_status.unique().map(list).to_dict()=={2024:[DEVELOPMENT_STATUS],2025:[stress]}
    for invalid in [frame.drop(columns='evaluation_status'),frame.assign(evaluation_status=[DEVELOPMENT_STATUS,None,stress,stress]),
                    frame.assign(evaluation_status=[DEVELOPMENT_STATUS,stress,stress,stress])]:
        with pytest.raises(ValueError,match='evaluation status'):calibration_table(invalid)
        with pytest.raises(ValueError,match='evaluation status'):coverage_sensitivity(invalid,'poisson')


def test_modified_panel_cannot_bypass_the_frozen_contract(tmp_path):
    contract=tmp_path/'prediction_contract.json';contract.write_text('{}',encoding='utf-8')
    names=['prediction_development_panel.csv','prediction_development_coverage.csv','prediction_areas.geojson']
    for name in names:(tmp_path/name).write_text('original',encoding='utf-8')
    write_json(tmp_path/'prediction_input_manifest.json',{'contract_sha256':sha(contract),'files':{name:sha(tmp_path/name) for name in names}})
    verify_input_fingerprints(tmp_path)
    (tmp_path/names[0]).write_text('changed',encoding='utf-8')
    with pytest.raises(ValueError,match='fingerprint changed'):verify_input_fingerprints(tmp_path)


def test_code_and_runtime_changes_cannot_reuse_an_execution_receipt(tmp_path,monkeypatch):
    for name in ['prediction_contract.json','prediction_input_manifest.json']:(tmp_path/name).write_text('{}',encoding='utf-8')
    source=tmp_path/'model.py';source.write_text('original model',encoding='utf-8')
    monkeypatch.setattr(prediction,'execution_sources',lambda:{'model.py':source})
    monkeypatch.setattr(prediction.importlib.metadata,'version',lambda name:'1.0')
    write_json(tmp_path/'prediction_execution_manifest.json',{'contract_sha256':sha(tmp_path/'prediction_contract.json'),
        'input_manifest_sha256':sha(tmp_path/'prediction_input_manifest.json'),'runtime':{'library':'1.0'},
        'source_code_sha256':{'model.py':sha(source)}})
    prediction.verify_execution_fingerprints(tmp_path)
    source.write_text('altered model',encoding='utf-8')
    with pytest.raises(ValueError,match='transformation code changed'):prediction.verify_execution_fingerprints(tmp_path)
    source.write_text('original model',encoding='utf-8')
    monkeypatch.setattr(prediction.importlib.metadata,'version',lambda name:'2.0')
    with pytest.raises(ValueError,match='runtime version changed'):prediction.verify_execution_fingerprints(tmp_path)
