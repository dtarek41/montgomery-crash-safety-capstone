"""Build compact, source-reconciled aggregate tables for the native Power BI model."""
import argparse
import json
from pathlib import Path
import geopandas as gpd
import pandas as pd
from .prediction import sha,write_json
from .core import METRIC_CRS
from .road_context import load_esri_snapshot


def build(data_dir,output_dir,supplemental_dir=None):
    source,target=Path(data_dir),Path(output_dir);target.mkdir(parents=True,exist_ok=True)
    inventory=json.loads((source/'validated_output_inventory.json').read_text(encoding='utf-8'))
    def read(name):
        filename=name+'.csv'
        if sha(source/filename)!=inventory['files'][filename]:raise ValueError('Report input changed: '+filename)
        return pd.read_csv(source/filename)
    tables={};grains={};relationships=[]
    def table(name,frame,grain):tables[name]=frame;grains[name]=grain
    def relation(fact,fk,dimension,pk):relationships.append({'fromTable':fact,'fromColumn':fk,'toTable':dimension,'toColumn':pk})
    users=['Pedestrian involved','Other non-motorist only','Cyclist, no pedestrian','No non-motorist record']
    user_keys={name:i+1 for i,name in enumerate(users)}
    reports=read('year_user_lighting_rates')
    light_names=sorted(reports.light.unique());light_keys={name:i+1 for i,name in enumerate(light_names)}
    table('Crash Years',pd.DataFrame({'Year':range(2020,2025)}),'One row per crash calendar year; only 2020–2024.')
    table('Road Users',pd.DataFrame({'User Key':range(1,5),'Road User':users}),'Four mutually exclusive recorded road-user groups; pedestrian first.')
    table('Lighting',pd.DataFrame({'Lighting Key':range(1,len(light_names)+1),'Lighting':light_names}),'One row per source lighting category, including unknowns.')
    counts=reports[['year','road_user_context','light','crashes','recorded_ksi']].copy()
    counts['road_user_context']=counts.road_user_context.map(user_keys);counts['light']=counts.light.map(light_keys)
    counts.columns=['Year','User Key','Lighting Key','Report Count','KSI Count']
    assert counts['Report Count'].sum()==48878 and counts['KSI Count'].sum()==1114
    table('Report Counts',counts,'One row per year × road-user group × lighting; observed report counts, no raw identifiers.')
    for fk,dim,pk in [('Year','Crash Years','Year'),('User Key','Road Users','User Key'),('Lighting Key','Lighting','Lighting Key')]:relation('Report Counts',fk,dim,pk)
    coverage=read('coverage_by_year')[['year','recorded_driver_people','unknown_driver_injury_people','reports_without_driver_record',
                                     'no_recorded_ksi_with_incomplete_linked_coverage']]
    coverage.columns=['Year','Driver Records','Unknown Driver Injury','Reports Without Driver','Non KSI Incomplete Reports']
    table('Coverage',coverage,'One row per crash year; annual linkage/label coverage, unaffected by road-user or lighting selection.')
    relation('Coverage','Year','Crash Years','Year')
    estimates=read('conditional_odds')
    scenarios=list(estimates.scenario.unique());scenario_keys={s:i+1 for i,s in enumerate(scenarios)}
    table('Analysis Scenarios',pd.DataFrame({'Scenario Key':range(1,4),'Scenario':scenarios}),
          'One row per fixed conditional-model population; independent of descriptive crash-year filtering.')
    terms=sorted(estimates.term.unique());term_keys={t:i+1 for i,t in enumerate(terms)}
    family_names={'road_user':'Road user','lighting':'Lighting','reported_route':'Reported route','year':'Year'}
    records=[]
    for term in terms:
        prefix=next(k for k in family_names if term.startswith(k+'_'))
        records.append({'Term Key':term_keys[term],'Family':family_names[prefix],'Comparison':term[len(prefix)+1:],
                        'Reference':{'road_user':'No non-motorist record','lighting':'Daylight','reported_route':'County','year':'2020'}[prefix]})
    table('Comparisons',pd.DataFrame(records),'One nominal contrast against its stated reference; intercept intentionally excluded.')
    estimates=estimates.assign(scenario=estimates.scenario.map(scenario_keys),term=estimates.term.map(term_keys))
    estimates=estimates[['scenario','term','odds_ratio','ci_low','ci_high']]
    estimates.columns=['Scenario Key','Term Key','Odds Ratio','Lower Limit','Upper Limit']
    table('Conditional Estimates',estimates,'One estimate per scenario × contrast; nonadditive odds ratio and 95% cluster-robust limits.')
    relation('Conditional Estimates','Scenario Key','Analysis Scenarios','Scenario Key');relation('Conditional Estimates','Term Key','Comparisons','Term Key')
    cases=read('delivery_cases')
    geo_name='delivery_case_geometry.geojson'
    if sha(source/geo_name)!=inventory['files'][geo_name]:raise ValueError('Case geometry changed')
    geometry=gpd.read_file(source/geo_name).to_crs(METRIC_CRS)
    geometry=geometry.loc[geometry.layer.eq('project_candidate')].copy()
    assert len(geometry)==3 and geometry.case_id.is_unique
    midpoints=geometry.geometry.interpolate(.5,normalized=True).to_crs(4326)
    geometry['Latitude']=midpoints.y;geometry['Longitude']=midpoints.x
    cases=cases.merge(geometry[['case_id','Latitude','Longitude']],on='case_id',validate='one_to_one')
    mapping={'case_id':'Case Key','road_name':'Review Case','candidate_2020_24_reports':'Report Count','candidate_2020_24_recorded_ksi':'KSI Count',
        'candidate_base_rank':'Base Rank','candidate_length_within_20m_official_hin_share':'Overlap at 20 Metres',
        'candidate_to_official_hin_minimum_metres':'Minimum Corridor Distance','stage':'Recorded Stage','next_decision':'Next Decision',
        'status_applies_to_candidate':'Applicability','latest_context_period':'Latest Context Period','official_limits':'Official Corridor Limits',
        'responsible_delivery_role':'Reported Delivery Role','delivery_gate':'Documented Gate','Latitude':'Latitude','Longitude':'Longitude'}
    cases=cases[list(mapping)].rename(columns=mapping)
    cases['Map Location Meaning']='Reference road-segment midpoint; not an individual crash location'
    table('Review Cases',cases,'Three deliberately reviewed road-segment cases; crash counts 2020–24, official context separately dated.')
    evidence=read('governance_evidence');evidence=evidence.loc[evidence.case_id.isin(cases['Case Key'])]
    evidence=evidence.rename(columns={'case_id':'Case Key','evidence_id':'Evidence Key'})
    # Keep source-grounded fields with readable names; every row remains dated.
    evidence=evidence.rename(columns={c:c.replace('_',' ').title() for c in evidence if '_' in c})
    table('Delivery Evidence',evidence,'One dated official-source claim; eight case-specific claims, with page and link preserved.')
    relation('Delivery Evidence','Case Key','Review Cases','Case Key')
    models={'zero':'Zero-count diagnostic','global_mean':'Common historical mean','trailing_mean':'Trailing three-year mean',
            'shrinkage':'Shrinkage baseline','poisson':'Poisson regression','boosting':'Boosted count model'}
    table('Prediction Models',pd.DataFrame({'Model Key':list(models),'Model':list(models.values())}),
          'One fixed model or baseline; model choices frozen before separate 2025 evaluation.')
    parts=[]
    for name in ['prediction_development_metrics','prediction_development_pooled','prediction_2025_metrics']:
        frame=read(name);frame['year']=frame.year.astype(str);parts.append(frame)
    metrics=pd.concat(parts,ignore_index=True)
    periods=metrics[['year','evaluation_status']].drop_duplicates().rename(columns={'year':'Period Key','evaluation_status':'Evaluation Status'})
    assert periods['Period Key'].is_unique
    periods['Period']=periods['Period Key'].replace({'pooled':'2021–2024 pooled backtests','2025':'2025 — non-comparable stress'})
    periods['Sort Order']=periods['Period Key'].map(lambda x:0 if x=='pooled' else int(x))
    table('Evaluation Periods',periods,'One evaluation window; pooled development, annual development and separate non-comparable 2025 remain distinct.')
    selected={'model':'Model Key','year':'Period Key','areas':'Area Years','observed':'Observed Count','predicted':'Predicted Count',
        'poisson_deviance':'Mean Deviance','mae':'Mean Absolute Error','total_calibration_ratio':'Total Calibration Ratio',
        'top20_per_year_capture':'Top 20 Capture','interval80_coverage':'Interval Coverage','evaluation_status':'Evaluation Status'}
    metrics=metrics[list(selected)].rename(columns=selected)
    assert not metrics.duplicated(['Model Key','Period Key']).any()
    table('Benchmark Metrics',metrics,'One row per model × evaluation window; metrics are nonadditive; top 20 means 20 areas per year.')
    relation('Benchmark Metrics','Model Key','Prediction Models','Model Key');relation('Benchmark Metrics','Period Key','Evaluation Periods','Period Key')
    calibration=read('prediction_calibration').rename(columns={'model':'Model Key','year':'Period Key','bin':'Prediction Bin',
        'areas':'Areas','observed':'Observed Count','predicted':'Predicted Count','minimum_prediction':'Minimum Prediction',
        'maximum_prediction':'Maximum Prediction','evaluation_status':'Evaluation Status'})
    calibration['Period Key']=calibration['Period Key'].astype(str)
    table('Calibration',calibration,'Prediction-only quantile bins within one model-year; no pooled-bin construction.')
    relation('Calibration','Model Key','Prediction Models','Model Key');relation('Calibration','Period Key','Evaluation Periods','Period Key')
    network_source=None
    if supplemental_dir is not None:
        official_dir=Path(supplemental_dir)/'county/official_hin_2015_19'
        network_source=json.loads((official_dir/'acquisition_manifest.json').read_text(encoding='utf-8'))
        official_file='county_features.esri.json'
        expected=next(f['sha256'] for f in network_source['files'] if f['file']==official_file)
        assert sha(official_dir/official_file)==expected
        official=load_esri_snapshot(official_dir/official_file).to_crs(4326)
        assert len(official)==88 and official.FID.is_unique
        assert sha(source/'segments_hin.geojson')==inventory['files']['segments_hin.geojson']
        core=gpd.read_file(source/'segments_hin.geojson').to_crs(4326)
        core=core.loc[core.hin.eq('core')].copy()
        assert len(core)==464 and core.segment_id.is_unique and int(core.ksi_count.sum())==554
        network_rows=[];vertices=[]
        layers=['Official HIN (2015–19)','Project core screen (2020–24)']
        for frame,layer in [(official,layers[0]),(core,layers[1])]:
            frame=frame.assign(geometry_miles=frame.to_crs(METRIC_CRS).length/1609.344)
            for _,row in frame.iterrows():
                is_official=layer==layers[0]
                key='official-'+str(int(row.FID)) if is_official else 'core-'+row.segment_id
                network_rows.append({'Segment Key':key,'Network Layer':layer,
                    'Road':row.ROAD_NAME if is_official else row.road_name,
                    'Source Feature':str(int(row.FID)) if is_official else row.segment_id,
                    'Source Period':'2015–2019 plan-era official HIN' if is_official else '2020–2024 project screening',
                    'Geometry Miles':row.geometry_miles,
                    'Project KSI Reports':pd.NA if is_official else int(row.ksi_count),
                    'Project Reports':pd.NA if is_official else int(row.crashes),
                    'Official Source KSI':int(row.KSI_201520) if is_official else pd.NA,
                    'Source Class':str(row.HIN_P) if is_official else 'Project core; deterministic tie allocation',
                    'Outcome Scope':'Official historic source metric; population/exclusions differ from project' if is_official else 'Linked recorded driver/non-motorist KSI reports; passengers unavailable',
                    'Source Url':network_source['source_url'] if is_official else 'https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html'})
                parts=list(row.geometry.geoms) if row.geometry.geom_type=='MultiLineString' else [row.geometry]
                for part_index,part in enumerate(parts):
                    path_key=key+'-'+str(part_index)
                    for order,(lon,lat,*_) in enumerate(part.coords):
                        vertices.append({'Segment Key':key,'Path Key':path_key,'Vertex Order':order,'Latitude':lat,'Longitude':lon})
        segments=pd.DataFrame(network_rows)
        for col in ['Project KSI Reports','Project Reports','Official Source KSI']:segments[col]=segments[col].astype('Int64')
        vertices=pd.DataFrame(vertices)
        assert len(vertices)==6647 and not vertices.duplicated(['Path Key','Vertex Order']).any()
        table('Network Layers',pd.DataFrame({'Network Layer':layers}),'Two mutually exclusive source populations; fixed periods, never sum their injury metrics.')
        table('Network Segments',segments,'552 source reference segments: 88 official HIN features and 464 project core pieces; no spatial identity join between these layers.')
        table('Network Vertices',vertices,'6,647 ordered WGS84 reference-polyline vertices; path key includes source and part; not individual crash coordinates.')
        relation('Network Segments','Network Layer','Network Layers','Network Layer')
        relation('Network Vertices','Segment Key','Network Segments','Segment Key')
    artifacts={}
    for name,frame in tables.items():
        assert not frame.columns.duplicated().any() and len(frame)>0
        path=target/(name.replace(' ','_')+'.csv');frame.to_csv(path,index=False)
        artifacts[name]={'file':path.name,'sha256':sha(path),'rows':len(frame),'grain':grains[name],
            'columns':[{ 'name':c,'kind':'Int64' if pd.api.types.is_integer_dtype(frame[c]) else 'Double' if pd.api.types.is_float_dtype(frame[c]) else 'Boolean' if pd.api.types.is_bool_dtype(frame[c]) else 'String'} for c in frame]}
    for r in relationships:
        parent=tables[r['toTable']][r['toColumn']];child=tables[r['fromTable']][r['fromColumn']]
        assert parent.notna().all() and parent.is_unique and child.isin(parent).all(),r
    result={'source_inventory_sha256':sha(source/'validated_output_inventory.json'),'tables':artifacts,'relationships':relationships,
        'metric_definitions':{
            'Report Count':'Count of crash reports, not people or trips. Descriptive crash period 2020–2024.',
            'KSI Count':'Count of reports with at least one linked driver or non-motorist recorded killed or suspected seriously injured. A report is counted once. Passengers are unavailable; this is not a count of injured people or per-trip risk.',
            'Recorded KSI share':'KSI reports divided by all reports in the same selected scope. Sum the numerator and denominator before dividing; never average row shares.',
            'Coverage':'Driver/non-motorist linkage and recorded injury-label coverage; passengers are unavailable. Unknown injury is not an observed absence of injury. Coverage is annual and does not cross-filter by road-user or lighting.',
            'Conditional Estimates':'Precomputed conditional report-severity odds ratios and 95% tract-clustered intervals, one fixed population and comparison per estimate; associations do not identify causal effects.',
            'Benchmark Metrics':'Precomputed area-year report-count evaluation metrics; one model and evaluation window per record. Pooled backtests and 2025 non-comparable stress results remain separate.'},
        'source_scope':{'crash_extract_filename_stamp':'20250802','crash_extract_retrieval_timestamp':None,'descriptive_crash_years':[2020,2021,2022,2023,2024],
            'case_context':'Official document periods are retained per case/evidence record and do not imply a current project status.',
            'coverage_break':'2024 coding change: 1,141 of 18,592 driver injury records are unknown. Coverage populations are not interchangeable with report counts.'},
        'network_source':network_source,
        'precision_note':'Double is deliberate for scientific estimates, ratios and reference coordinates; fixed four-decimal currency truncation is inappropriate.',
        'privacy':'Only aggregates, public reference road midpoints and curated official claims. No report/person/vehicle identifiers.'}
    write_json(target/'model_contract.json',result)
    return {'tables':len(tables),'relationships':len(relationships),'rows':sum(len(t) for t in tables.values())}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--supplemental-dir',type=Path,required=True)
    args=p.parse_args();print(json.dumps(build(args.data_dir,args.output_dir,args.supplemental_dir),indent=2))
