"""Run with python -m analysis.rebuild --source-root PATH --output-dir PATH.

Only aggregate outputs are exported by default. Source records, report IDs,
person IDs, and the presentation recording are never exported by this command.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm

from .core import (load_sources, build_crashes, attach_equity, build_segments,
                   assign_crashes, count_and_rank, START, END)
from .diagnostics import (diagnostic_tables, priority_stability_tables,
                          visible_audit, road_user_context, USER_GROUPS,
                          categorical_associations)
from .conditional_diagnostics import conditional_diagnostics

PUBLIC_MOTOR_CLASSES = ['S1100','S1200','S1400','S1630']


def rates(frame, group):
    table=frame.groupby(group,dropna=False).agg(crashes=('report_no','size'),recorded_ksi=('recorded_ksi','sum'))
    table['ksi_share']=table.recorded_ksi/table.crashes
    # Wilson intervals describe a binomial count model; they do not include
    # source undercoverage, reporting changes or spatial dependence.
    n=table.crashes; p=table.ksi_share; z=1.96
    centre=(p+z*z/(2*n))/(1+z*z/n)
    half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    table['wilson_low']=centre-half;table['wilson_high']=centre+half
    return table.reset_index()


def add_priority(segments):
    out=segments.copy()
    components={'ksi_count':1.,'ped_cycle_ksi':.5,'equity_ksi':.25}
    for col in components:
        high=out[col].max()
        out['normalized_'+col]=out[col]/high if high>0 else 0.
    scenarios={'burden_only':(1,0,0),'ped_cycle_emphasis':(1,1,.25),
               'equity_emphasis':(1,.5,1),'base':(1,.5,.25)}
    for name, weights in scenarios.items():
        out['score_'+name]=sum(w*out['normalized_'+c] for w,c in zip(weights,components))/sum(weights)
        order=out.sort_values(['score_'+name,'ksi_count','segment_id'],ascending=[False,False,True]).index
        out.loc[order,'rank_'+name]=np.arange(1,len(out)+1)
        out['rank_'+name]=out['rank_'+name].astype(int)
    return out.sort_values('rank_base').reset_index(drop=True)


def exploratory_model(facts):
    """Appendix-only adjusted associations among police-reported crashes.

    Deliberately small specification: year, harmonized lighting, and any
    pedestrian/cyclist involvement. No sparse road/surface configuration or
    schema-sensitive officer behavior predictor. This is not a prediction or
    causal model and does not feed the spatial score.
    """
    x=facts[['year','light']].copy()
    known_light=['Daylight','Dark - Lighted','Dark - Unlighted','Dawn','Dusk']
    x['light']=x.light.where(x.light.isin(known_light),'Other/unknown lighting')
    x['road_user_context']=np.where(facts.ped_cycle_involved,'Pedestrian/cyclist recorded','No pedestrian/cyclist record')
    references={'year':'2020','light':'Daylight','road_user_context':'No pedestrian/cyclist record'}
    audits=[]
    for col in x:
        x[col]=x[col].astype(str)
        audit=pd.DataFrame({'level':x[col],'recorded_ksi':facts.recorded_ksi}).groupby('level').recorded_ksi.agg(['size','sum'])
        audit['non_ksi']=audit['size']-audit['sum']
        if audit['sum'].min()<10 or audit.non_ksi.min()<10:
            raise ValueError(f'{col}: fewer than 10 events or non-events in a modeled category; specification review required.')
        audits.extend([{'field':col,'level':level,'crashes':int(row['size']),'recorded_ksi':int(row['sum'])} for level,row in audit.iterrows()])
        ref=references[col]
        levels=[ref]+sorted(set(x[col])-{ref})
        x[col]=pd.Categorical(x[col],categories=levels)
    x=pd.get_dummies(x,drop_first=True,dtype=float)
    x=sm.add_constant(x,has_constant='add')
    if np.linalg.matrix_rank(x.to_numpy())!=x.shape[1]:raise ValueError('Model design is not full rank.')
    model=sm.GLM(facts.recorded_ksi.astype(int),x,family=sm.families.Binomial())
    result=model.fit(maxiter=150)
    if not result.converged or not np.isfinite(result.params).all() or abs(result.params).max()>15:
        raise ValueError('Exploratory model convergence or separation diagnostic failed.')
    ci=result.conf_int()
    if not np.isfinite(ci.to_numpy()).all():raise ValueError('Model confidence intervals are nonfinite.')
    table=pd.DataFrame({'term':result.params.index,'odds_ratio':np.exp(result.params.to_numpy()),
                        'ci_low':np.exp(ci[0].to_numpy()),'ci_high':np.exp(ci[1].to_numpy()),
                        'p_value':result.pvalues.to_numpy()})
    table=table.loc[table.term.ne('const')].reset_index(drop=True)
    return table, {'rows':len(facts),'events':int(facts.recorded_ksi.sum()),'parameters':x.shape[1],
                   'reference_group_baseline_odds':{'value':float(np.exp(result.params['const'])),
                       'ci_low':float(np.exp(ci.loc['const',0])),'ci_high':float(np.exp(ci.loc['const',1])),
                       'measure_type':'Baseline odds for all reference categories; not an odds ratio'},
                   'converged':bool(result.converged),'reference_categories':references,
                   'covariance':'model-based','category_support':audits,
                   'purpose':'Appendix-only associations conditional on recorded crash, adjusted for year and lighting; not causal or predictive validation.'}


def hin_summary(ranked,threshold=.5):
    last=int(ranked.cum_ksi_share.searchsorted(threshold))
    subset=ranked.iloc[:last+1]
    return {'threshold':threshold,'segments':len(subset),'miles':float(subset.length_mi.sum()),
            'network_mile_share':float(subset.length_mi.sum()/ranked.length_mi.sum()),
            'assigned_ksi':int(subset.ksi_count.sum()),'assigned_ksi_share':float(subset.ksi_count.sum()/ranked.ksi_count.sum())}


def rebuild(source_root: Path, output_dir: Path, include_model=True):
    source_root=Path(source_root);output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    tables,manifest=load_sources(source_root)
    facts,qa=build_crashes(tables)
    facts['calendar_month']=facts.crash_date_time.dt.to_period('M').astype(str)
    cei_path=source_root/'final/raw_data/CEI/Community_Equity_Index_(CEI).geojson'
    roads_path=source_root/'final/raw_data/shapefile of county/tl_2024_24031_roads.shp'
    cei=gpd.read_file(cei_path);roads=gpd.read_file(roads_path)
    facts,equity_qa=attach_equity(facts,cei)
    selected=roads.loc[roads.MTFCC.isin(PUBLIC_MOTOR_CLASSES)].copy()
    segments,spatial_qa=build_segments(selected)
    assignment=assign_crashes(facts,segments,150.)
    ranked=count_and_rank(facts,assignment,segments)
    priority=add_priority(ranked)
    assigned=facts.merge(assignment,on='report_no',validate='one_to_one')
    spatial_qa.update(assigned_crashes=int(assignment.segment_id.notna().sum()),
                      assigned_ksi=int(ranked.ksi_count.sum()),unassigned_ksi=int(facts.recorded_ksi.sum()-ranked.ksi_count.sum()),
                      assigned_equity_ksi=int(ranked.equity_ksi.sum()),assigned_ped_cycle_ksi=int(ranked.ped_cycle_ksi.sum()),
                      tied_ksi=int((assigned.recorded_ksi & assigned.nearest_tie_count.gt(1)).sum()))
    outputs={
        'yearly':rates(facts,'year'), 'monthly':rates(facts,'month'),
        'calendar_month':rates(facts,'calendar_month'),
        'day_hour':rates(facts,['day_of_week','hour']),
        'substance_by_year':rates(facts,['year','drivers_substance_status']),
        'missingness_by_year':pd.DataFrame([
            {'year':int(year),'field':col,'crashes':len(group),'unknown':int(group[col].eq('Unknown').sum()),
             'unknown_share':float(group[col].eq('Unknown').mean())}
            for year,group in facts.groupby('year')
            for col in ['road_name_reported','route_type','municipality','intersection_type','weather','light','surface_condition','drivers_substance_status','drivers_distraction_status']]),
    }
    for col in ['route_type','municipality','light','intersection_type','weather','surface_condition','drivers_substance_status','drivers_distraction_status','cat_cei']:
        outputs[col]=rates(facts,col)
    user_types=[]
    user_context=road_user_context(facts)
    for label in USER_GROUPS:
        mask=user_context.eq(label)
        user_types.append({'group':label,'crashes':int(mask.sum()),'recorded_ksi':int(facts.loc[mask,'recorded_ksi'].sum()),
                           'ksi_share':float(facts.loc[mask,'recorded_ksi'].mean())})
    outputs['user_types']=pd.DataFrame(user_types)
    assert outputs['user_types'].crashes.sum()==len(facts)
    assert outputs['user_types'].recorded_ksi.sum()==facts.recorded_ksi.sum()
    outputs.update(diagnostic_tables(facts,rates))
    outputs.update(categorical_associations(facts,rates))
    # A scenario subtotal rather than an estimate of all county crash harm.
    outputs['recorded_person_value']=facts.groupby('year').agg(
        recorded_person_value_2020usd=('recorded_person_value_2020usd','sum'),
        unknown_value_people=('unknown_value_people','sum'),
        recorded_people=('drivers_person_count','sum'), non_motorists=('non_motorists_person_count','sum')).reset_index()
    outputs['recorded_person_value']['recorded_people']+=outputs['recorded_person_value'].non_motorists
    outputs['recorded_person_value']=outputs['recorded_person_value'].drop(columns='non_motorists')
    # A named-road table is based on the SAME spatial assignment as HIN.
    named=assigned.merge(segments[['segment_id','road_name']],on='segment_id',how='left',validate='many_to_one')
    outputs['named_roads']=rates(named.loc[named.road_name.notna() & named.road_name.ne('UNKNOWN')],'road_name').sort_values(['recorded_ksi','road_name'],ascending=[False,True])
    outputs['top_segments']=pd.DataFrame(priority.drop(columns='geometry').head(20))
    # Descriptive corridor follow-up: conditions within shortlisted segments.
    diagnoses=[]
    for s in priority.head(10).itertuples():
        rows=assigned.loc[assigned.segment_id.eq(s.segment_id)]
        severe=rows.loc[rows.recorded_ksi]
        diagnoses.append({'segment_id':s.segment_id,'road_name':s.road_name,'crashes':len(rows),'recorded_ksi':len(severe),
                          'pedestrian_involved_ksi':int(severe.non_motorists_pedestrian.sum()),
                          'cyclist_involved_ksi':int(severe.non_motorists_cyclist.sum()),
                          'dark_unlighted_ksi':int(severe.light.eq('Dark - Unlighted').sum()),
                          'unknown_light_ksi':int(severe.light.eq('Unknown').sum()),
                          'substance_recorded_ksi':int(severe.drivers_substance_status.eq('Recorded involvement').sum()),
                          'unknown_substance_ksi':int(severe.drivers_substance_status.eq('Unknown').sum()),
                          'next_step':'Review crash narratives, site conditions, road ownership and suitable treatments.'})
    outputs['shortlist_conditions']=pd.DataFrame(diagnoses)
    sensitivities=[]
    for distance in [50.,100.,150.]:
        a=assignment.copy();a.loc[a.distance_m.gt(distance),'segment_id']=pd.NA
        r=count_and_rank(facts,a,segments)
        sensitivities.append({'scenario':f'Assignment within {distance:g}m',**hin_summary(r),'network_miles':float(r.length_mi.sum()),'total_assigned_ksi':int(r.ksi_count.sum())})
    # Equal-count tie-order sensitivity is essential when a threshold slices a tie.
    for shortest_first,label in [(True,'shortest'),(False,'longest')]:
        alternative=ranked.sort_values(['ksi_count','length_m','segment_id'],ascending=[False,shortest_first,True]).reset_index(drop=True)
        alternative['cum_ksi_share']=alternative.ksi_count.cumsum()/alternative.ksi_count.sum()
        sensitivities.append({'scenario':f'Equal-KSI ties {label} first',**hin_summary(alternative),'network_miles':float(alternative.length_mi.sum()),'total_assigned_ksi':int(alternative.ksi_count.sum())})
    outputs['hin_sensitivity']=pd.DataFrame(sensitivities)
    extended,extended_qa=build_segments(roads.loc[roads.MTFCC.isin(PUBLIC_MOTOR_CLASSES+['S1640','S1740'])].copy())
    extended_assignment=assign_crashes(facts,extended,150.)
    extended_ranked=count_and_rank(facts,extended_assignment,extended)
    outputs['road_scope_sensitivity']=pd.DataFrame([
        {'scope':'Public motor roads and ramps', 'network_miles':float(ranked.length_mi.sum()),
         'total_assigned_ksi':int(ranked.ksi_count.sum()), **hin_summary(ranked)},
        {'scope':'Also service and private roads', 'network_miles':float(extended_ranked.length_mi.sum()),
         'total_assigned_ksi':int(extended_ranked.ksi_count.sum()), **hin_summary(extended_ranked)}])
    base10=set(priority.head(10).segment_id)
    outputs['priority_sensitivity']=pd.DataFrame([
        {'scenario':scenario,'top10_overlap_with_base':len(base10 & set(priority.sort_values('rank_'+scenario).head(10).segment_id)),
         'ksi_weight':weights[0],'ped_cycle_weight':weights[1],'equity_weight':weights[2]}
        for scenario,weights in [('base',(1,.5,.25)),('burden_only',(1,0,0)),('ped_cycle_emphasis',(1,1,.25)),('equity_emphasis',(1,.5,1))]])
    outputs.update(priority_stability_tables(priority))
    model_qa={'status':'not_requested'}
    if include_model:
        outputs['exploratory_odds_ratios'],model_qa=exploratory_model(facts)
        conditional_outputs,conditional_qa=conditional_diagnostics(facts,cei)
        outputs.update(conditional_outputs)
        model_qa['conditional_diagnostic_models']=conditional_qa
    ranked.to_crs(4326).to_file(output_dir/'segments_hin.geojson',driver='GeoJSON')
    priority.to_crs(4326).to_file(output_dir/'segments_priority.geojson',driver='GeoJSON')
    # Contextual input fingerprint covers all shapefile sidecars used to read it.
    for path in [cei_path]+[p for p in roads_path.parent.glob(roads_path.stem+'.*') if p.suffix in ['.shp','.shx','.dbf','.prj','.cpg']]:
        manifest[path.name]={'filename':path.name,'sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest()}
    summary={'period_start':str(START.date()),'period_end_exclusive':str(END.date()),'crash_qa':qa,
             'spatial_qa':spatial_qa,'equity_qa':equity_qa,'core_hin':hin_summary(ranked),
             'core_and_tier_hin':hin_summary(ranked,.65),'model':model_qa,
             'cost_scenario':{'price_base':'2020 USD; no inflation conversion','subtotal_2020usd':float(facts.recorded_person_value_2020usd.sum()),
                              'unknown_value_people':int(facts.unknown_value_people.sum()),'scope':'Recorded-person KABCO proxy for drivers and non-motorists only; not total county crash cost.'},
             'parameters':{'road_classes':PUBLIC_MOTOR_CLASSES,'max_segment_metres':500,'assignment_max_metres':150,
                           'exposure_in_primary_score':False,'priority_weights':{'KSI':1.,'ped_cycle':.5,'equity':.25}},
             'versions':{name:importlib.metadata.version(name) for name in ['pandas','numpy','geopandas','shapely','pyproj','statsmodels']}}
    outputs.update(visible_audit(summary,manifest))
    for filename,table in outputs.items():table.to_csv(output_dir/(filename+'.csv'),index=False)
    (output_dir/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (output_dir/'input_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    artifacts=[name+'.csv' for name in outputs]+['segments_hin.geojson','segments_priority.geojson','summary.json','input_manifest.json']
    (output_dir/'primary_output_manifest.json').write_text(json.dumps({
        'scope':'Files generated by this primary rebuild; draft files outside this list are not current outputs.',
        'files':{name:hashlib.sha256((output_dir/name).read_bytes()).hexdigest() for name in sorted(artifacts)}},indent=2)+'\n',encoding='utf-8')
    return summary,outputs,ranked,priority


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',required=True,type=Path)
    parser.add_argument('--output-dir',required=True,type=Path)
    parser.add_argument('--skip-model',action='store_true')
    args=parser.parse_args()
    summary,*_=rebuild(args.source_root,args.output_dir,not args.skip_model)
    print(json.dumps({'crash_qa':summary['crash_qa'],'spatial_qa':summary['spatial_qa'],'core_hin':summary['core_hin']},indent=2))
