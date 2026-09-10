"""Validate the current release inventory and independently reconcile new tables."""
import argparse
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import poisson
from .validate_outputs import validate as validate_primary
from .prediction import sha,verify_input_fingerprints,verify_execution_fingerprints,BASELINES,EPSILON
from .evaluation_2025 import DEVELOPMENT_STATUS

STRESS_STATUS='Non-comparable later-period stress result'


def independent_metrics(frame):
    y=frame.ksi.to_numpy();mu=frame.predicted.to_numpy();safe=np.maximum(mu,EPSILON)
    review=frame.sort_values(['predicted','area_id'],ascending=[False,True]).groupby('year').head(20)
    low,high=poisson.ppf(.1,mu),poisson.ppf(.9,mu)
    return {'areas':len(frame),'observed':y.sum(),'predicted':mu.sum(),
        'poisson_deviance':2*np.mean(xlogy(y,y/safe)-y+safe),
        'mae':np.abs(y-mu).mean(),'total_calibration_ratio':mu.sum()/y.sum(),
        'top20_per_year_capture':review.ksi.sum()/y.sum(),
        'interval80_coverage':((y>=low)&(y<=high)).mean(),'mean_interval80_width':(high-low).mean()}


def reconcile_metrics(predictions,metrics,pooled=False):
    for _,row in metrics.iterrows():
        subset=predictions.loc[predictions.model.eq(row.model)]
        if not pooled:subset=subset.loc[subset.year.eq(int(row.year))]
        expected=independent_metrics(subset)
        for field,value in expected.items():
            assert np.isclose(row[field],value,rtol=1e-10,atol=1e-10),(row.model,row.year,field)


def validate(data_dir):
    root=Path(data_dir)
    read=lambda name:pd.read_csv(root/(name+'.csv'),dtype={'area_id':'string'})
    js=lambda name:json.loads((root/(name+'.json')).read_text(encoding='utf-8'))
    inventory=js('validated_output_inventory')
    banned={'reportno','reportnumber','personid','vehicleid','driverlicense','drivername'}
    for name,fingerprint in inventory['files'].items():
        assert Path(name).name==name and sha(root/name)==fingerprint,name
        if name.endswith('.csv'):
            columns=pd.read_csv(root/name,nrows=0).columns
            assert not banned & {re.sub('[^a-z]','',c.lower()) for c in columns},name
    primary=validate_primary(root)
    annual=read('yearly').set_index('year')
    d=read('yearly_decomposition')
    assert np.allclose(d.report_volume_component+d.severity_share_component,d.recorded_ksi_change)
    for _,row in d.iterrows():
        assert row.recorded_ksi_change==annual.loc[row.to_year,'recorded_ksi']-annual.loc[row.from_year,'recorded_ksi']
    composition=read('composition_decomposition')
    for _,group in composition.groupby(['context_family','from_year','to_year']):
        assert group.total_share_change_pp.nunique()==1
        assert np.isclose(group.mix_component_pp.sum()+group.within_group_component_pp.sum(),group.total_share_change_pp.iloc[0])
    strata=read('year_user_lighting_rates').groupby('year')[['crashes','recorded_ksi']].sum()
    pd.testing.assert_frame_equal(strata,annual[['crashes','recorded_ksi']],check_dtype=False)
    odds=read('conditional_odds');assert 'const' not in set(odds.term)
    assert len(odds)==41 and odds.scenario.nunique()==3 and not odds.duplicated(['scenario','term']).any()
    assert np.isfinite(odds[['odds_ratio','ci_low','ci_high']]).all().all()
    assert odds.ci_low.gt(0).all() and odds.ci_low.le(odds.odds_ratio).all() and odds.odds_ratio.le(odds.ci_high).all()
    for model in js('summary')['model']['conditional_diagnostic_models']:
        assert model['converged'] and model['tract_clusters']==232
        assert model['reference_group_baseline_odds']['value']>0
    units=read('aadt_study_universe');eligible=units.loc[units.eligibility]
    assert len(units)==1131 and units.unit_id.is_unique and len(eligible)==740
    assert eligible.MAIN_LINE.eq(1).all() and eligible.maintenance_mainline_agreement.all()
    assert eligible.maintenance_known_measure_coverage.ge(.999).all()
    assert eligible.maintenance_unknown_measure_coverage.le(.001).all()
    assert eligible.maintenance_single_authority.str.strip().ne('Unresolved').all()
    assert eligible.exclusion_reasons.isna().all()
    assert eligible[['AADT_'+str(y) for y in range(2020,2025)]].gt(0).all().all()
    coverage=read('aadt_candidate_coverage')
    assert not coverage.duplicated(['year','assignment_status']).any()
    totals=coverage.groupby('year')[['reports','ksi']].sum()
    assert np.array_equal(totals.to_numpy(),annual[['crashes','recorded_ksi']].to_numpy())
    audit=js('supplemental_audit')
    for label,key in [('Road-name and location candidate','candidate_reports'),('Ambiguous interval candidates','ambiguous_reports'),
                      ('Nearest same-name interval is ineligible','nearest_ineligible_reports')]:
        assert coverage.loc[coverage.assignment_status.eq(label),'reports'].sum()==audit[key]
    cases=read('delivery_cases').set_index('case_id');assert set(cases.index)=={'bel_pre','randolph','cherry_hill'}
    assert cases.loc['bel_pre','candidate_length_within_20m_official_hin_share']==1
    assert cases.loc['randolph','candidate_length_within_50m_official_hin_share']==0
    assert cases.loc['randolph','candidate_to_official_hin_minimum_metres']>250
    evidence=read('governance_evidence');assert evidence.evidence_id.is_unique and len(evidence)==12
    verify_input_fingerprints(root);verify_execution_fingerprints(root)
    panel=read('prediction_development_panel');assert len(panel)==2320
    assert not panel.duplicated(['area_id','year']).any() and panel.groupby('year').area_id.nunique().eq(232).all()
    assert set(panel.year)==set(range(2015,2025)) and panel.ksi.eq(0).any()
    pc=read('prediction_development_coverage').set_index('year')
    assert np.array_equal(panel.groupby('year')[['reports','ksi']].sum().to_numpy(),pc[['assigned_reports','assigned_ksi']].to_numpy())
    predictions=read('prediction_development_predictions')
    assert len(predictions)==5568 and not predictions.duplicated(['model','year','area_id']).any()
    assert predictions.groupby(['model','year']).area_id.nunique().eq(232).all()
    assert np.isfinite(predictions.predicted).all() and predictions.predicted.ge(0).all()
    assert predictions.evaluation_status.eq(DEVELOPMENT_STATUS).all()
    metrics=read('prediction_development_metrics');pooled=read('prediction_development_pooled')
    reconcile_metrics(predictions,metrics);reconcile_metrics(predictions,pooled,pooled=True)
    decision=js('prediction_selection')
    baseline=pooled.loc[pooled.model.isin(BASELINES[1:])].sort_values(['poisson_deviance','model']).iloc[0]
    assert decision['best_historical_baseline']==baseline.model
    qualifying=[]
    for candidate in decision['candidates']:
        name=candidate['model'];score=pooled.set_index('model').loc[name]
        scores=metrics.loc[metrics.model.eq(name)].set_index('year')
        refs=metrics.loc[metrics.model.eq(baseline.model)].set_index('year')
        improvement=1-score.poisson_deviance/baseline.poisson_deviance
        wins=int(scores.poisson_deviance.lt(refs.poisson_deviance).sum())
        good=bool(improvement>=.05 and score.mae<=baseline.mae and wins>=3 and scores.total_calibration_ratio.between(.8,1.2).all())
        assert np.isclose(candidate['deviance_improvement'],improvement) and candidate['folds_with_lower_deviance']==wins
        assert candidate['qualifies']==good
        if good:qualifying.append(name)
    expected=pooled.loc[pooled.model.isin(qualifying)].sort_values('poisson_deviance').iloc[0].model if qualifying else baseline.model
    assert decision['selected']==expected
    transfer=read('prediction_spatial_transfer')
    assert transfer.groupby('model').areas.sum().eq(232).all() and transfer.scope.nunique()==4
    future=read('prediction_2025_predictions');gates=read('prediction_2025_gates');result=js('prediction_2025_result')
    assert future.groupby('model').area_id.nunique().eq(232).all() and future.evaluation_status.eq(STRESS_STATUS).all()
    assert not future.duplicated(['model','year','area_id']).any() and np.isfinite(future.predicted).all() and future.predicted.ge(0).all()
    assert not gates.passed.all() and result['status']==STRESS_STATUS and result['no_reselection_on_2025']
    assert result['selection_sha256']==sha(root/'prediction_selection.json')
    for _,gate in gates.iterrows():
        assert bool(gate.passed)==(gate.value>=gate.limit if gate.rule=='at least' else gate.value<=gate.limit)
    reconcile_metrics(future,read('prediction_2025_metrics'))
    for name in ['prediction_calibration','prediction_coverage_sensitivity']:
        frame=read(name);assert frame.evaluation_status.notna().all()
        assert frame.loc[frame.year.eq(2025),'evaluation_status'].eq(STRESS_STATUS).all()
        assert frame.loc[frame.year.lt(2025),'evaluation_status'].eq(DEVELOPMENT_STATUS).all()
        assert frame.groupby(['model','year']).evaluation_status.nunique().eq(1).all()
    return {'status':'pass','primary':primary['status'],'inventoried_files':len(inventory['files']),
        'development_metric_rows_reconciled':len(metrics)+len(pooled),'later_metric_rows_reconciled':future.model.nunique(),
        'current_aadt_candidate_reports':audit['candidate_reports'],'selected_model':decision['selected'],'later_evaluation_status':result['status']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',type=Path,required=True)
    print(json.dumps(validate(p.parse_args().data_dir),indent=2))
