"""Acquire a separate official 2025-only snapshot and evaluate a locked model.

Raw report/person keys and coordinates stay in the explicitly private snapshot
folder. Only aggregate quality checks and area-level predictions are exported.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import poisson

from .core import build_crashes, report_keys, clean_text, SEVERITIES
from .prediction import (sha,write_json,fixed_areas,area_panel,lag_features,fit_predict,
                         metric_row,FEATURES,SETTINGS,BASELINES,verify_input_fingerprints,verify_execution_fingerprints)

ORIGIN='https://data.montgomerycountymd.gov'
WHERE="crash_date_time >= '2025-01-01T00:00:00' AND crash_date_time < '2026-01-01T00:00:00'"
SOURCES={'incidents':'bhju-22kf','drivers':'mmzv-x632','non_motorists':'n7fk-dce5'}
FIELDS={
    'incidents':{'report_number':'Report Number','crash_date_time':'Crash Date/Time','acrs_report_type':'ACRS Report Type',
        'road_name':'Road Name','route_type':'Route Type','municipality':'Municipality','intersection_type':'Intersection Type',
        'light':'Light','weather':'Weather','surface_condition':'Surface Condition','traffic_control':'Traffic Control',
        'latitude':'Latitude','longitude':'Longitude'},
    'drivers':{'report_number':'Report Number','crash_date_time':'Crash Date/Time','person_id':'Person ID',
        'injury_severity':'Injury Severity','driver_substance_abuse':'Driver Substance Abuse','driver_distracted_by':'Driver Distracted By'},
    'non_motorists':{'report_number':'Report Number','crash_date_time':'Crash Date/Time','person_id':'Person ID',
        'injury_severity':'Injury Severity','pedestrian_type':'Pedestrian Type'}}


def get_json(url,params=None):
    request=Request(url+('?' +urlencode(params) if params else ''),
        headers={'User-Agent':'Montgomery-Portfolio-Research/1.0 (public data; no authentication)'})
    with urlopen(request,timeout=60) as response:return json.load(response)


def verify_lock(data_dir):
    data_dir=Path(data_dir);root=Path(__file__).resolve().parents[1]
    contract=json.loads((data_dir/'prediction_contract.json').read_text(encoding='utf-8'))
    if sha(data_dir/'prediction_contract.json')!=(data_dir/'prediction_contract.sha256').read_text(encoding='utf-8').split()[0]:
        raise ValueError('Frozen contract fingerprint does not match.')
    if sha(root/'docs/prediction_protocol.md')!=contract['protocol_sha256']:
        raise ValueError('Frozen protocol text has changed.')
    if contract['features']!=FEATURES or contract['settings']!=SETTINGS or contract['severity_map']!=SEVERITIES:
        raise ValueError('Frozen model or label specification has changed.')
    verify_input_fingerprints(data_dir)
    verify_execution_fingerprints(data_dir)
    selection_path=data_dir/'prediction_selection.json'
    if not selection_path.is_file():raise ValueError('Complete and lock pre-2025 selection before acquiring the test data.')
    return contract,json.loads(selection_path.read_text(encoding='utf-8'))


def acquire(private_dir,data_dir):
    contract,selection=verify_lock(data_dir)
    private_dir=Path(private_dir)
    private_dir.mkdir(parents=True,exist_ok=False)
    (private_dir/'DO_NOT_PUBLISH.txt').write_text('Private research snapshot: report/person identifiers and crash coordinates. Publish aggregates and provenance only.\n',encoding='utf-8')
    manifest={'retrieved_at_utc':datetime.now(timezone.utc).isoformat(),'calendar_year':2025,
        'purpose':'Separate later-period evaluation; does not replace the 2020–24 fixed baseline.',
        'contract_sha256':sha(Path(data_dir)/'prediction_contract.json'),
        'selection_sha256':sha(Path(data_dir)/'prediction_selection.json'),'selected_model':selection['selected'],
        'sources':{}}
    for kind,dataset in SOURCES.items():
        url=ORIGIN+'/resource/'+dataset+'.json'
        metadata=get_json(ORIGIN+'/api/views/'+dataset)
        columns={col['fieldName']:col for col in metadata['columns']}
        for field,label in FIELDS[kind].items():
            if field not in columns or columns[field]['name']!=label:
                raise ValueError('Official source schema differs from the frozen field contract: '+kind)
        count=int(get_json(url,{'$select':'count(1) AS n','$where':WHERE})[0]['n'])
        params={'$where':WHERE,'$select':','.join(FIELDS[kind]),'$order':'report_number'+(',person_id' if kind!='incidents' else ''),'$limit':10000}
        rows=[]
        for offset in range(0,count,10000):
            page=get_json(url,{**params,'$offset':offset})
            if len(page)!=min(10000,count-offset):raise ValueError('Truncated later-period page: '+kind)
            rows.extend(page)
        if len(rows)!=count:raise ValueError('Later-period acquisition count mismatch.')
        write_json(private_dir/(kind+'.json'),rows)
        write_json(private_dir/(kind+'_metadata.json'),metadata)
        manifest['sources'][kind]={'dataset_id':dataset,'api_url':url,'metadata_url':ORIGIN+'/api/views/'+dataset,
            'query':params,'rows':count,'rows_updated_at':metadata.get('rowsUpdatedAt'),
            'license':metadata.get('license'),'description':metadata.get('description'),
            'data_sha256':sha(private_dir/(kind+'.json')),'metadata_sha256':sha(private_dir/(kind+'_metadata.json'))}
    # A cross-table snapshot cannot be transactional, but a revision or count
    # change during acquisition invalidates it instead of hiding mixed versions.
    for kind,dataset in SOURCES.items():
        source=manifest['sources'][kind]
        latest=get_json(source['metadata_url'])
        count=int(get_json(source['api_url'],{'$select':'count(1) AS n','$where':WHERE})[0]['n'])
        if latest.get('rowsUpdatedAt')!=source['rows_updated_at'] or count!=source['rows']:
            raise ValueError('Source changed during later-period acquisition; version remains incomplete.')
    manifest['completed_at_utc']=datetime.now(timezone.utc).isoformat()
    write_json(private_dir/'evaluation_acquisition_manifest.json',manifest)
    return manifest


def load_snapshot(private_dir):
    private_dir=Path(private_dir)
    manifest=json.loads((private_dir/'evaluation_acquisition_manifest.json').read_text(encoding='utf-8'))
    tables={};codes=[]
    for kind in SOURCES:
        path=private_dir/(kind+'.json')
        if sha(path)!=manifest['sources'][kind]['data_sha256']:raise ValueError('Evaluation source fingerprint changed.')
        if sha(private_dir/(kind+'_metadata.json'))!=manifest['sources'][kind]['metadata_sha256']:
            raise ValueError('Evaluation metadata fingerprint changed.')
        frame=pd.DataFrame(json.loads(path.read_text(encoding='utf-8'))).reindex(columns=FIELDS[kind]).rename(columns=FIELDS[kind])
        dates=pd.to_datetime(frame['Crash Date/Time'],format='mixed',errors='coerce')
        if not (dates.ge('2025-01-01')&dates.lt('2026-01-01')).all():raise ValueError('Later-period source has an invalid or out-of-period date.')
        frame['Report Number']=frame['Report Number'].astype('string')
        if kind!='incidents':
            frame['Person ID']=frame['Person ID'].astype('string')
            labels=clean_text(frame['Injury Severity']).str.upper()
            extra=set(labels)-set(SEVERITIES)-{'UNKNOWN'}
            if extra:raise ValueError('New nonempty injury-severity codes require adjudication; frozen evaluation stopped.')
            codes.extend({'table':kind,'source_label':label,'people':int(n)} for label,n in labels.value_counts().items())
        tables[kind]=report_keys(frame)
    return tables,manifest,pd.DataFrame(codes)


def comparability_gates(coverage,thresholds):
    if len(coverage)!=1 or int(coverage.iloc[0].year)!=2025:raise ValueError('Expected one complete 2025 coverage row.')
    rows=[]
    for name,limit in thresholds.items():
        value=float(coverage.iloc[0][name]);lower=name in ['coordinate_coverage','area_coverage']
        rows.append({'check':name,'value':value,'limit':limit,'rule':'at least' if lower else 'at most',
                     'passed':bool(value>=limit if lower else value<=limit)})
    return pd.DataFrame(rows)


DEVELOPMENT_STATUS='Retrospective development backtest'


def group_status(group):
    if 'evaluation_status' not in group or group.evaluation_status.isna().any():
        raise ValueError('Every prediction requires an explicit evaluation status.')
    statuses=group.evaluation_status.astype(str).str.strip().unique()
    if len(statuses)!=1 or not statuses[0]:
        raise ValueError('Expected one unambiguous evaluation status per model/year group.')
    return statuses[0]


def calibration_table(predictions):
    tables=[]
    for (model,year),group in predictions.groupby(['model','year']):
        status=group_status(group)
        group=group.copy()
        # Quantile cutpoints depend on predictions only, never observed outcomes.
        if group.predicted.nunique()==1:group['bin']='All predictions tied'
        else:group['bin']=pd.qcut(group.predicted,5,duplicates='drop').astype(str)
        rows=group.groupby('bin',observed=True).agg(areas=('ksi','size'),observed=('ksi','sum'),predicted=('predicted','sum'),
                                                   minimum_prediction=('predicted','min'),maximum_prediction=('predicted','max')).reset_index()
        rows['model']=model;rows['year']=year;rows['evaluation_status']=status;tables.append(rows)
    return pd.concat(tables,ignore_index=True)


def coverage_sensitivity(predictions,selected):
    rows=[]
    for year,group in predictions.loc[predictions.model.eq(selected)].groupby('year'):
        status=group_status(group)
        primary=metric_row(group,selected,int(year))
        changed=group.copy();changed['ksi']=changed.known_coverage_ksi
        known=metric_row(changed,selected,int(year),'complete linked injury and driver subset')
        for row in [primary,known]:row['evaluation_status']=status
        rows.extend([primary,known])
    return pd.DataFrame(rows)


def evaluate(private_dir,data_dir,cei_path):
    data_dir=Path(data_dir)
    contract,selection=verify_lock(data_dir)
    if sha(cei_path)!=contract['geometry_sha256']:raise ValueError('Fixed evaluation geography changed.')
    tables,manifest,codes=load_snapshot(private_dir)
    if manifest['contract_sha256']!=sha(data_dir/'prediction_contract.json'):
        raise ValueError('Evaluation snapshot belongs to a different frozen contract.')
    if manifest['selection_sha256']!=sha(data_dir/'prediction_selection.json'):
        raise ValueError('Model selection changed after the evaluation was acquired.')
    facts,qa=build_crashes(tables,start='2025-01-01',end='2026-01-01')
    areas=fixed_areas(gpd.read_file(cei_path))
    panel,coverage=area_panel(facts,areas,[2025])
    gates=comparability_gates(coverage,contract['comparability_thresholds'])
    earlier=pd.read_csv(data_dir/'prediction_development_panel.csv',dtype={'area_id':'string'})
    panel.area_id=panel.area_id.astype('string')
    features=lag_features(pd.concat([earlier,panel],ignore_index=True))
    train=features.loc[features.year.lt(2025)];test=features.loc[features.year.eq(2025)].copy()
    all_predictions=[];metrics=[]
    for name in list(dict.fromkeys(BASELINES[1:]+[selection['selected']])):
        out=test[['area_id','year','spatial_block','ksi','known_coverage_ksi']].copy()
        out['predicted']=fit_predict(name,train,test);out['model']=name
        out['lower80']=poisson.ppf(.1,out.predicted);out['upper80']=poisson.ppf(.9,out.predicted)
        all_predictions.append(out);metrics.append(metric_row(out,name,2025))
    predictions=pd.concat(all_predictions,ignore_index=True)
    status='Comparable later-period benchmark' if gates.passed.all() else 'Non-comparable later-period stress result'
    for name,table in [('prediction_2025_panel',panel),('prediction_2025_coverage',coverage),('prediction_2025_gates',gates),
                       ('prediction_2025_source_codes',codes),('prediction_2025_predictions',predictions),
                       ('prediction_2025_metrics',pd.DataFrame(metrics))]:
        table['evaluation_status']=status;table.to_csv(data_dir/(name+'.csv'),index=False)
    development=pd.read_csv(data_dir/'prediction_development_predictions.csv',dtype={'area_id':'string'})
    development['evaluation_status']=DEVELOPMENT_STATUS
    calibration_table(pd.concat([development,predictions],ignore_index=True)).to_csv(data_dir/'prediction_calibration.csv',index=False)
    coverage_sensitivity(pd.concat([development,predictions],ignore_index=True),selection['selected']).to_csv(
        data_dir/'prediction_coverage_sensitivity.csv',index=False)
    result={'status':status,'selected_model':selection['selected'],'no_reselection_on_2025':True,
            'comparability_passed':bool(gates.passed.all()),'integrity_qa':qa,
            'contract_sha256':sha(data_dir/'prediction_contract.json'),'selection_sha256':sha(data_dir/'prediction_selection.json'),
            'limitations':['Recorded driver/non-motorist KSI only; passengers unavailable.','Later revised source is not prospective observation.',
                           'Area counts do not identify a site, treatment, cause, or per-trip risk.']}
    write_json(data_dir/'prediction_2025_result.json',result)
    write_json(data_dir/'prediction_2025_source_manifest.json',manifest)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private-dir',type=Path,required=True)
    parser.add_argument('--data-dir',type=Path,required=True)
    parser.add_argument('--cei-path',type=Path)
    parser.add_argument('--acquire',action='store_true')
    args=parser.parse_args()
    result=acquire(args.private_dir,args.data_dir) if args.acquire else evaluate(args.private_dir,args.data_dir,args.cei_path)
    print(json.dumps({key:result[key] for key in ['status','selected_model','comparability_passed','retrieved_at_utc','completed_at_utc'] if key in result},indent=2))
