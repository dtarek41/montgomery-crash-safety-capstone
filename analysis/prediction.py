"""Frozen retrospective fixed-area count benchmark; no crash-level exports."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import tempfile

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import poisson
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .core import load_sources, build_crashes, METRIC_CRS, SEVERITIES

FEATURES=[f'{v}_lag{k}' for v in ['ksi','reports'] for k in [1,2,3]]+['log_area_km2','compactness']
BASELINES=['zero','global_mean','trailing_mean','shrinkage']
MODELS=BASELINES+['poisson','boosting']
SETTINGS={'poisson':{'alpha':1.0,'max_iter':1000,'tol':1e-8},
          'boosting':{'loss':'poisson','max_depth':2,'max_leaf_nodes':4,'min_samples_leaf':30,
                      'max_iter':100,'learning_rate':.05,'l2_regularization':1.,'early_stopping':False,'random_state':42}}
EPSILON=1e-9


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def write_json(path,value):
    Path(path).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def execution_sources():
    root=Path(__file__).resolve().parents[1]
    return {name:root/'analysis'/name for name in ['core.py','prediction.py','evaluation_2025.py']}


def bind_execution_fingerprints(data_dir):
    """Version executable transformations without rewriting the original protocol."""
    data_dir=Path(data_dir);target=data_dir/'prediction_execution_manifest.json'
    if target.exists():raise FileExistsError('Execution receipt already exists; never silently replace it.')
    contract=json.loads((data_dir/'prediction_contract.json').read_text(encoding='utf-8'))
    runtime={name:importlib.metadata.version(name) for name in contract['runtime']}
    if runtime!=contract['runtime']:raise ValueError('Installed runtime differs from the original frozen versions.')
    write_json(target,{'created_at_utc':datetime.now(timezone.utc).isoformat(),
        'contract_sha256':sha(data_dir/'prediction_contract.json'),
        'input_manifest_sha256':sha(data_dir/'prediction_input_manifest.json'),
        'runtime':runtime,'source_code_sha256':{name:sha(path) for name,path in execution_sources().items()},
        'timing_note':'Created at the stated time after integrity hardening; not backdated as pre-evaluation code registration.'})


def verify_execution_fingerprints(data_dir):
    data_dir=Path(data_dir)
    receipt=json.loads((data_dir/'prediction_execution_manifest.json').read_text(encoding='utf-8'))
    if receipt['contract_sha256']!=sha(data_dir/'prediction_contract.json') or receipt['input_manifest_sha256']!=sha(data_dir/'prediction_input_manifest.json'):
        raise ValueError('Execution receipt is bound to different frozen inputs.')
    if set(receipt['source_code_sha256'])!=set(execution_sources()):raise ValueError('Incomplete execution-code fingerprint set.')
    for name,path in execution_sources().items():
        if sha(path)!=receipt['source_code_sha256'][name]:raise ValueError('Prediction transformation code changed: '+name)
    for name,version in receipt['runtime'].items():
        if importlib.metadata.version(name)!=version:raise ValueError('Prediction runtime version changed: '+name)


def fixed_areas(cei):
    if cei.crs is None:raise ValueError('Fixed-area source needs its own CRS.')
    areas=cei[['GEOID20','geometry']].rename(columns={'GEOID20':'area_id'}).copy().to_crs(METRIC_CRS)
    areas.area_id=areas.area_id.astype(str)
    if len(areas)!=232 or not areas.area_id.is_unique or not areas.area_id.str.fullmatch(r'24031\d{6}').all():
        raise ValueError('Expected 232 unique Montgomery 2020 tract identifiers.')
    if areas.geometry.is_empty.any() or not areas.geometry.is_valid.all() or areas.area.le(0).any():
        raise ValueError('Invalid fixed-area geometry.')
    # Touching boundaries are valid; overlapping polygon interiors are not.
    pairs=gpd.sjoin(areas,areas,how='inner',predicate='intersects')
    for i,j in zip(pairs.index,pairs.index_right):
        if i<j and areas.geometry.loc[i].intersection(areas.geometry.loc[j]).area>1.:
            raise ValueError('Fixed polygons have overlapping interiors greater than 1 square metre.')
    areas['log_area_km2']=np.log(areas.area/1e6)
    areas['compactness']=4*np.pi*areas.area/areas.length.pow(2)
    centers=areas.geometry.centroid
    x_mid,y_mid=centers.x.median(),centers.y.median()
    areas['spatial_block']=np.where(centers.y.ge(y_mid),'N','S')+np.where(centers.x.ge(x_mid),'E','W')
    return areas.sort_values('area_id').reset_index(drop=True)


def area_panel(facts,areas,years):
    if not facts.report_no.is_unique:raise ValueError('Area counts require unique reports.')
    pts=facts.loc[facts.coordinates_valid,['report_no','longitude','latitude']].copy()
    pts=gpd.GeoDataFrame(pts,geometry=gpd.points_from_xy(pts.longitude,pts.latitude),crs=4326).to_crs(areas.crs)
    match=gpd.sjoin(pts,areas[['area_id','geometry']],how='left',predicate='intersects')
    matches=match.groupby('report_no').area_id.nunique()
    ambiguous=set(matches.index[matches.gt(1)])
    match=match.drop_duplicates('report_no').copy()
    match.loc[match.report_no.isin(ambiguous),'area_id']=pd.NA
    joined=facts.merge(pd.DataFrame(match[['report_no','area_id']]),on='report_no',how='left',validate='one_to_one')
    joined['complete_linked_coverage']=joined.unknown_value_people.eq(0)&joined.drivers_person_count.gt(0)
    joined['known_coverage_ksi']=joined.recorded_ksi&joined.complete_linked_coverage
    joined['ambiguous_area']=joined.report_no.isin(ambiguous)
    annual=joined.groupby(['area_id','year']).agg(reports=('report_no','size'),ksi=('recorded_ksi','sum'),
        known_coverage_ksi=('known_coverage_ksi','sum'),incomplete_reports=('complete_linked_coverage',lambda s:(~s).sum()))
    index=pd.MultiIndex.from_product([areas.area_id,list(years)],names=['area_id','year'])
    panel=annual.reindex(index,fill_value=0).reset_index().merge(pd.DataFrame(areas.drop(columns='geometry')),on='area_id',validate='many_to_one')
    for col in ['reports','ksi','known_coverage_ksi','incomplete_reports']:panel[col]=panel[col].astype(int)
    coverage=[]
    for year,group in joined.groupby('year'):
        assigned=group.area_id.notna()
        row={'year':int(year),'reports':len(group),'ksi':int(group.recorded_ksi.sum()),
             'assigned_reports':int(assigned.sum()),'assigned_ksi':int(group.loc[assigned,'recorded_ksi'].sum()),
             'ambiguous_area_reports':int(group.ambiguous_area.sum()),'invalid_coordinate_reports':int((~group.coordinates_valid).sum()),
             'coordinate_coverage':float(group.coordinates_valid.mean()),'area_coverage':float(assigned.mean()),
             'missing_driver_rate':float(group.drivers_person_count.eq(0).mean())}
        for kind in ['drivers','non_motorists']:
            denominator=group[kind+'_person_count'].sum()
            row[kind+'_unknown_severity_rate']=float(group[kind+'_unknown_value_people'].sum()/denominator) if denominator else None
        coverage.append(row)
    return panel,pd.DataFrame(coverage)


def lag_features(panel):
    panel=panel.sort_values(['area_id','year']).copy()
    if panel.duplicated(['area_id','year']).any():raise ValueError('Duplicate area/year panel rows.')
    expected=set(range(int(panel.year.min()),int(panel.year.max())+1))
    if not all(set(group.year)==expected for _,group in panel.groupby('area_id')):
        raise ValueError('Lag construction requires complete consecutive zero-inclusive years.')
    for col in ['ksi','reports']:
        for lag in [1,2,3]:panel[f'{col}_lag{lag}']=panel.groupby('area_id')[col].shift(lag)
    return panel.dropna(subset=FEATURES).reset_index(drop=True)


def feature_matrix(frame):
    x=frame[FEATURES].copy()
    for col in FEATURES[:6]:x[col]=np.log1p(x[col])
    return x


def fit_predict(name,train,test):
    if name=='zero':return np.zeros(len(test))
    area_mean=test[['ksi_lag1','ksi_lag2','ksi_lag3']].mean(axis=1).to_numpy()
    # The supplied test universe is complete for ordinary temporal folds. In
    # spatial-transfer tests global pseudo-history comes from training areas.
    global_history=test.attrs.get('global_history_mean',float(area_mean.mean()))
    if name=='global_mean':return np.full(len(test),global_history)
    if name=='trailing_mean':return area_mean
    if name=='shrinkage':return (3*area_mean+global_history)/4
    if train.empty or train.year.max()>=test.year.min():raise ValueError('Training targets must precede evaluation year.')
    estimator=make_pipeline(StandardScaler(),PoissonRegressor(**SETTINGS['poisson'])) if name=='poisson' else HistGradientBoostingRegressor(**SETTINGS['boosting'])
    estimator.fit(feature_matrix(train),train.ksi)
    return estimator.predict(feature_matrix(test))


def metric_row(frame,model,year,scope='all'):
    y=frame.ksi.to_numpy();pred=frame.predicted.to_numpy()
    order=frame.sort_values(['predicted','area_id'],ascending=[False,True])
    selected=order.groupby('year',group_keys=False).head(20)
    tie_count=sum(int(group.predicted.eq(group.head(20).predicted.iloc[-1]).sum()) for _,group in order.groupby('year'))
    low,high=poisson.ppf(.1,pred),poisson.ppf(.9,pred)
    return {'model':model,'year':year,'scope':scope,'areas':len(frame),'observed':int(y.sum()),'predicted':float(pred.sum()),
        'poisson_deviance':float(mean_poisson_deviance(y,np.maximum(EPSILON,pred))),
        'mae':float(mean_absolute_error(y,pred)),
        'total_calibration_ratio':float(pred.sum()/y.sum()) if y.sum() else None,
        'top20_per_year_capture':float(selected.ksi.sum()/y.sum()) if y.sum() else None,
        'review_slots_per_year':20,'evaluation_years':int(frame.year.nunique()),
        'cutoff_tied_areas':tie_count,
        'interval80_coverage':float(((y>=low)&(y<=high)).mean()),
        'mean_interval80_width':float((high-low).mean())}


def compare_development(features):
    predictions=[];metrics=[];spatial=[]
    for year in range(2021,2025):
        train=features.loc[features.year.lt(year)]
        test=features.loc[features.year.eq(year)].copy()
        for name in MODELS:
            out=test[['area_id','year','spatial_block','ksi','known_coverage_ksi']].copy()
            out['predicted']=fit_predict(name,train,test);out['model']=name
            predictions.append(out);metrics.append(metric_row(out,name,year))
            for block,group in out.groupby('spatial_block'):spatial.append(metric_row(group,name,year,block))
    predictions=pd.concat(predictions,ignore_index=True)
    pooled=pd.DataFrame([metric_row(group,name,'pooled') for name,group in predictions.groupby('model')])
    metric=pd.DataFrame(metrics)
    baseline=pooled.loc[pooled.model.isin(BASELINES[1:])].sort_values(['poisson_deviance','model']).iloc[0]
    selected=baseline.model;candidates=[]
    for name in ['poisson','boosting']:
        score=pooled.set_index('model').loc[name]
        annual=metric.loc[metric.model.eq(name)].set_index('year')
        reference=metric.loc[metric.model.eq(baseline.model)].set_index('year')
        qualifies=(score.poisson_deviance<=.95*baseline.poisson_deviance and score.mae<=baseline.mae and
                   int(annual.poisson_deviance.lt(reference.poisson_deviance).sum())>=3 and
                   annual.total_calibration_ratio.between(.8,1.2).all())
        candidates.append({'model':name,'qualifies':bool(qualifies),
                           'deviance_improvement':float(1-score.poisson_deviance/baseline.poisson_deviance),
                           'folds_with_lower_deviance':int(annual.poisson_deviance.lt(reference.poisson_deviance).sum()),
                           'mae_no_higher':bool(score.mae<=baseline.mae),
                           'all_annual_calibration_in_band':bool(annual.total_calibration_ratio.between(.8,1.2).all())})
    eligible=[row['model'] for row in candidates if row['qualifies']]
    if eligible:
        ranked=pooled.loc[pooled.model.isin(eligible)].copy()
        ranked['complexity']=ranked.model.map({'poisson':0,'boosting':1})
        selected=ranked.sort_values(['poisson_deviance','complexity']).iloc[0].model
    decision={'selected':selected,'best_historical_baseline':baseline.model,'added_value_established':bool(eligible),'candidates':candidates,
              'selection_data':'2021–24 retrospective development folds only; 2025 not used.'}
    return predictions,metric,pooled,pd.DataFrame(spatial),decision


def spatial_transfer(features):
    rows=[]
    for block in sorted(features.spatial_block.unique()):
        train=features.loc[features.year.lt(2024)&features.spatial_block.ne(block)]
        test=features.loc[features.year.eq(2024)&features.spatial_block.eq(block)].copy()
        remaining=features.loc[features.year.eq(2024)&features.spatial_block.ne(block)]
        test.attrs['global_history_mean']=float(remaining[['ksi_lag1','ksi_lag2','ksi_lag3']].to_numpy().mean())
        for name in MODELS[1:]:
            out=test.copy();out['predicted']=fit_predict(name,train,test)
            rows.append(metric_row(out,name,2024,'held_out_'+block))
    return pd.DataFrame(rows)


def freeze_contract(source_root,output_dir):
    root=Path(__file__).resolve().parents[1]
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    target=out/'prediction_contract.json'
    if target.exists():raise FileExistsError('A frozen contract is not overwritten.')
    tables,manifest=load_sources(Path(source_root))
    cei_path=Path(source_root)/'final/raw_data/CEI/Community_Equity_Index_(CEI).geojson'
    areas=fixed_areas(gpd.read_file(cei_path))
    facts,qa=build_crashes(tables,start='2015-01-01',end='2025-01-01')
    panel,coverage=area_panel(facts,areas,range(2015,2025))
    thresholds={col:float(coverage[col].max()+.01) for col in ['drivers_unknown_severity_rate','non_motorists_unknown_severity_rate','missing_driver_rate']}
    thresholds.update({col:float(coverage[col].min()-.005) for col in ['coordinate_coverage','area_coverage']})
    contract={'frozen_at_utc':datetime.now(timezone.utc).isoformat(),'protocol_sha256':sha(root/'docs/prediction_protocol.md'),
        'original_sources':manifest,'geometry_sha256':sha(cei_path),'severity_map':SEVERITIES,'features':FEATURES,
        'settings':SETTINGS,'evaluation_year':2025,'development_test_years':[2021,2022,2023,2024],
        'comparability_thresholds':thresholds,'development_qa':qa,
        'runtime':{k:importlib.metadata.version(k) for k in ['pandas','numpy','geopandas','shapely','scikit-learn','scipy']}}
    panel.to_csv(out/'prediction_development_panel.csv',index=False)
    coverage.to_csv(out/'prediction_development_coverage.csv',index=False)
    areas.to_crs(4326).to_file(out/'prediction_areas.geojson',driver='GeoJSON')
    write_json(target,contract)
    (out/'prediction_contract.sha256').write_text(sha(target)+'  prediction_contract.json\n',encoding='utf-8')
    bind_input_fingerprints(source_root,out)
    bind_execution_fingerprints(out)
    return contract


def bind_input_fingerprints(source_root,data_dir):
    """Verify derived inputs against frozen originals before binding their hashes.

    For the initial 9 September run this supplement was added after the first
    evaluation as an integrity hardening, not falsely backdated preregistration.
    It preserves the already-frozen design/selection/acquisition receipts.
    """
    data_dir=Path(data_dir);target=data_dir/'prediction_input_manifest.json'
    if target.exists():raise FileExistsError('The input integrity receipt is immutable.')
    contract=json.loads((data_dir/'prediction_contract.json').read_text(encoding='utf-8'))
    tables,manifest=load_sources(Path(source_root))
    if manifest!=contract['original_sources']:raise ValueError('Original source set differs from frozen provenance.')
    cei_path=Path(source_root)/'final/raw_data/CEI/Community_Equity_Index_(CEI).geojson'
    if sha(cei_path)!=contract['geometry_sha256']:raise ValueError('Original geography differs from frozen provenance.')
    areas=fixed_areas(gpd.read_file(cei_path))
    facts,_=build_crashes(tables,start='2015-01-01',end='2025-01-01')
    panel,coverage=area_panel(facts,areas,range(2015,2025))
    files={}
    with tempfile.TemporaryDirectory(prefix='montgomery-input-readback-') as temporary:
        temporary=Path(temporary)
        panel.to_csv(temporary/'prediction_development_panel.csv',index=False)
        coverage.to_csv(temporary/'prediction_development_coverage.csv',index=False)
        areas.to_crs(4326).to_file(temporary/'prediction_areas.geojson',driver='GeoJSON')
        for name in ['prediction_development_panel.csv','prediction_development_coverage.csv','prediction_areas.geojson']:
            if sha(temporary/name)!=sha(data_dir/name):raise ValueError('Derived development input differs from a fresh frozen-source rebuild: '+name)
            files[name]=sha(data_dir/name)
    write_json(target,{'created_at_utc':datetime.now(timezone.utc).isoformat(),
        'contract_sha256':sha(data_dir/'prediction_contract.json'),'files':files,
        'verification':'Each derived input reproduced byte-for-byte from the contract-bound original sources.',
        'timing_note':'Integrity receipt creation time is explicit; no retrospective backdating.'})


def verify_input_fingerprints(data_dir):
    data_dir=Path(data_dir)
    receipt=json.loads((data_dir/'prediction_input_manifest.json').read_text(encoding='utf-8'))
    if receipt['contract_sha256']!=sha(data_dir/'prediction_contract.json'):
        raise ValueError('Input integrity receipt belongs to a different frozen contract.')
    expected={'prediction_development_panel.csv','prediction_development_coverage.csv','prediction_areas.geojson'}
    if set(receipt['files'])!=expected:raise ValueError('Incomplete development-input fingerprint set.')
    for name,fingerprint in receipt['files'].items():
        if sha(data_dir/name)!=fingerprint:raise ValueError('Development input fingerprint changed: '+name)


def run_development(data_dir):
    data_dir=Path(data_dir)
    contract=json.loads((data_dir/'prediction_contract.json').read_text(encoding='utf-8'))
    root=Path(__file__).resolve().parents[1]
    if sha(root/'docs/prediction_protocol.md')!=contract['protocol_sha256']:
        raise ValueError('Protocol changed after freezing; do not silently run a changed design.')
    if contract['features']!=FEATURES or contract['settings']!=SETTINGS or contract['severity_map']!=SEVERITIES:
        raise ValueError('Model or severity settings differ from the frozen contract.')
    verify_input_fingerprints(data_dir)
    verify_execution_fingerprints(data_dir)
    panel=pd.read_csv(data_dir/'prediction_development_panel.csv',dtype={'area_id':'string'})
    features=lag_features(panel)
    pred,metric,pooled,spatial,decision=compare_development(features)
    for name,table in [('prediction_development_predictions',pred),('prediction_development_metrics',metric),
                       ('prediction_development_pooled',pooled),('prediction_spatial_slices',spatial),
                       ('prediction_spatial_transfer',spatial_transfer(features))]:
        table['evaluation_status']='Retrospective spatial-transfer diagnostic' if name=='prediction_spatial_transfer' else 'Retrospective development backtest'
        table.to_csv(data_dir/(name+'.csv'),index=False)
    write_json(data_dir/'prediction_selection.json',decision)
    return decision


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path)
    parser.add_argument('--data-dir',type=Path,required=True)
    parser.add_argument('--freeze',action='store_true')
    parser.add_argument('--bind-inputs',action='store_true')
    parser.add_argument('--bind-runtime',action='store_true')
    args=parser.parse_args()
    if args.bind_runtime:bind_execution_fingerprints(args.data_dir)
    elif args.bind_inputs:bind_input_fingerprints(args.source_root,args.data_dir)
    else:print(json.dumps(freeze_contract(args.source_root,args.data_dir) if args.freeze else run_development(args.data_dir),indent=2))
