"""Portable native model for every supported release/period/road-user selection.

The exact observed-screen rule is precomputed for every contiguous year window
and road-user choice, avoiding expensive geometry-point-by-point DAX ranking.
This is equivalent to the companion's runtime calculation for those controls;
it does not refit a predictive model or add time-to-road linkage.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import pandas as pd

from . import build_powerbi_model as model
from .build_explorer import public_release
from .dashboard_data import observed_screen
from .prediction import sha, write_json

ROOT=Path(__file__).resolve().parents[1]
GROUPS=['Pedestrian involved','Cyclist, no pedestrian','Other non-motorist only','No non-motorist record']


def define_measures():
    model.MEASURES.clear()
    def add(table,name,dax,fmt='#,##0',description=None):
        model.measure(table,name,dax,fmt,description or name,'Explorer evidence')
    for name,col,fmt in [('Reports','Report Count','#,##0'),('Recorded KSI','KSI Count','#,##0'),
        ('Driver records','Driver Count','#,##0'),('Unknown driver injuries','Unknown Count','#,##0'),
        ('Assigned KSI','Assigned KSI Count','#,##0'),('Screen pieces','Screen Piece Count','#,##0'),
        ('Screen captured KSI','Screen KSI Count','#,##0'),('Screen mileage','Screen Miles','0.0'),
        ('Shortest tied mileage','Tie Minimum Miles','0.0'),('Longest tied mileage','Tie Maximum Miles','0.0')]:
        add('Selections',name,f"IF(HASONEVALUE('Selections'[Scope Key]),SELECTEDVALUE('Selections'[{col}]))",fmt)
    add('Selections','Recorded KSI share','DIVIDE([Recorded KSI],[Reports])','0.00%','Within-report severe share, not exposure-adjusted risk.')
    add('Selections','Unknown injury share','DIVIDE([Unknown driver injuries],[Driver records])','0.00%')
    add('Selections','Detail available',"SELECTEDVALUE('Selections'[Has Detail],0)")
    add('Selections','Detail status','IF([Detail available]=1,"Validated detail from the selected official-source snapshot.","Detail is unavailable in the frozen baseline. Choose Latest source to explore these fields.")','@')
    for table_name, prefix in [('Context Counts','Context'),('Vehicle Impact','Impact')]:
        guard="HASONEVALUE('Selections'[Scope Key]) && [Detail available]=1"
        guard += " && HASONEVALUE('Impact Regions'[Region])" if prefix=='Impact' else " && HASONEVALUE('Context Dimensions'[Dimension])"
        for label,col in [('reports','Report Count'),('KSI','KSI Count')]:
            value=f"SUM('{table_name}'[{col}])"
            if prefix=='Impact':value=f'COALESCE({value},0)'
            add(table_name,prefix+' '+label,f"IF({guard},{value})")
        add(table_name,prefix+' KSI share',f'DIVIDE([{prefix} KSI],[{prefix} reports])','0.00%')
    guard="HASONEVALUE('Selections'[Scope Key]) && [Detail available]=1 && HASONEVALUE('Impact Regions'[Region])"
    for label,col in [('Driver vehicles','Vehicle Count'),('Mappable vehicles','Mappable Count')]:
        add('Vehicle Impact',label,f"IF({guard},COALESCE(SUM('Vehicle Impact'[{col}]),0))")
    add('Vehicle Impact','Mappable share','DIVIDE([Mappable vehicles],[Driver vehicles])','0.0%')
    add('Vehicle Impact','Global mappable share',"CALCULATE([Mappable share],REMOVEFILTERS('Impact Regions'), 'Impact Regions'[Region]=\"all\")",'0.00%')
    add('Vehicle Damage','Damage vehicles',f"IF({guard},COALESCE(SUM('Vehicle Damage'[Vehicle Count]),0))")
    add('People Detail','Recorded people',"IF(HASONEVALUE('Selections'[Scope Key]) && [Detail available]=1,COALESCE(SUM('People Detail'[Person Count]),0))")
    add('People Detail','KSI people',"CALCULATE([Recorded people],KEEPFILTERS('People Detail'[Severity] IN {\"K\",\"A\"}))")
    add('People Detail','Unknown people',"CALCULATE([Recorded people],KEEPFILTERS('People Detail'[Severity]=\"Unknown\"))")
    add('People Detail','KSI person share','DIVIDE([KSI people],[Recorded people])','0.00%')
    add('Time Patterns','Selected time count',"VAR _future=SELECTEDVALUE('Selections'[Partial Only],0)=1 && MIN('Months'[Month Key])>SELECTEDVALUE('Selections'[Cutoff Month],12) RETURN IF(NOT _future,IF(SELECTEDVALUE('Time Measure'[Measure],\"Crash reports\")=\"Recorded KSI reports\",[Pattern KSI],[Pattern reports]))")
    add('Selections','Time coverage',"VAR _future=SELECTEDVALUE('Selections'[Partial Only],0)=1 && MIN('Months'[Month Key])>SELECTEDVALUE('Selections'[Cutoff Month],12) RETURN IF(_future,\"Selected month is unavailable after the recorded cutoff; blank visuals do not mean zero. \",\"\") & SELECTEDVALUE('Selections'[Monthly Coverage],\"Choose a unique scope\")",'@')
    add('Context Counts','Selected context count',"IF(SELECTEDVALUE('Context Measure'[Measure],\"Crash reports\")=\"Recorded KSI reports\",[Context KSI],[Context reports])")
    add('Context Counts','Context unknown reports',"CALCULATE([Context reports],REMOVEFILTERS('Context Counts'[Category]),'Context Counts'[Category]=\"Unknown\")")
    add('Matched Windows','Comparable reports',"IF(HASONEVALUE('Selections'[Scope Key]),SUM('Matched Windows'[Report Count]))")
    add('Matched Windows','Comparable KSI',"IF(HASONEVALUE('Selections'[Scope Key]),SUM('Matched Windows'[KSI Count]))")
    add('Matched Windows','Comparable KSI share','DIVIDE([Comparable KSI],[Comparable reports])','0.00%')
    add('Selections','Comparison window',"SELECTEDVALUE('Selections'[Comparison Label],\"Choose a unique scope\")",'@')
    add('Selections','Selected scope',"IF(HASONEVALUE('Selections'[Scope Key]),SELECTEDVALUE('Selections'[Release]) & \" | \" & SELECTEDVALUE('Selections'[Period]) & \" | \" & SELECTEDVALUE('Selections'[Road User]),\"Select one release, period and road-user choice\")",'@')
    add('Selections','Source stamp',"SELECTEDVALUE('Selections'[Source Date],\"No unique data release selected\")",'@')
    add('Selections','Release identifier',"SELECTEDVALUE('Selections'[Release ID],\"No unique data release selected\")",'@')
    add('Selections','Annual context',"SELECTEDVALUE('Selections'[Annual Label],\"Recorded KSI by year\")",'@')
    add('Selections','Screen summary','FORMAT([Screen pieces],"#,##0") & " pieces | " & FORMAT([Screen mileage],"0.0") & " miles | " & FORMAT([Screen captured KSI],"#,##0") & " of " & FORMAT([Assigned KSI],"#,##0") & " assigned KSI"','@')
    add('Selections','Screen tie note','IF(HASONEVALUE(\'Selections\'[Scope Key]), "Equivalent cutoff ties span " & FORMAT([Shortest tied mileage],"0.0") & "–" & FORMAT([Longest tied mileage],"0.0") & " miles. " & FORMAT([Recorded KSI]-[Assigned KSI],"#,##0") & " KSI reports are unassigned.", "Choose a supported release and period.")','@')
    for name,col,fmt in [('Group reports','Report Count','#,##0'),('Group KSI','KSI Count','#,##0')]:
        add('Year Groups',name,f"IF(HASONEVALUE('Selections'[Scope Key]),SUM('Year Groups'[{col}]))",fmt)
    add('Year Groups','Group KSI share','DIVIDE([Group KSI],[Group reports])','0.0%')
    for name,col in [('Pattern reports','Report Count'),('Pattern KSI','KSI Count')]:
        add('Time Patterns',name,f"IF(HASONEVALUE('Selections'[Scope Key]),COALESCE(SUM('Time Patterns'[{col}]),0))")
    for name,col in [('Year driver records','Driver Count'),('Year unknown injuries','Unknown Count')]:
        add('Year Coverage',name,f"IF(HASONEVALUE('Selections'[Scope Key]),SUM('Year Coverage'[{col}]))")
    add('Year Coverage','Year unknown share','DIVIDE([Year unknown injuries],[Year driver records])','0.00%')
    add('Screen Pieces','Piece KSI',"IF(HASONEVALUE('Selections'[Scope Key]),SUM('Screen Pieces'[KSI Count]))")
    add('Screen Pieces','Piece reports',"IF(HASONEVALUE('Selections'[Scope Key]),SUM('Screen Pieces'[Report Count]))")
    add('Network Vertices','Visible line',"""VAR _layer=SELECTEDVALUE('Map Layers'[Layer])
VAR _pieces=VALUES('Network Vertices'[Piece Key])
RETURN IF(_layer="Official HIN (2015–19)",1,IF(HASONEVALUE('Selections'[Scope Key]),IF(CALCULATE(COUNTROWS('Screen Pieces'),TREATAS(_pieces,'Screen Pieces'[Piece Key]))>0,1,0),0))""")
    add('Network Vertices','Map road',"SELECTEDVALUE('Network Vertices'[Road],\"Reference road geometry\")",'@')
    add('Network Vertices','Map KSI',"IF(SELECTEDVALUE('Map Layers'[Layer])=\"Project observed screen\",CALCULATE([Piece KSI],TREATAS(VALUES('Network Vertices'[Piece Key]),'Screen Pieces'[Piece Key])))")
    add('Network Vertices','Map meaning',"IF(SELECTEDVALUE('Map Layers'[Layer])=\"Official HIN (2015–19)\",\"Fixed official 2015–19 HIN; different source population.\",\"Project observed-burden screen for the selected scope; not a forecast.\")",'@')
    add('Network Vertices','Layer color',"IF(SELECTEDVALUE('Map Layers'[Layer])=\"Official HIN (2015–19)\",\"#6655AA\",\"#AD442C\")",'@')
    for name,col,fmt in [('Conditional odds ratio','Odds Ratio','0.00'),('Lower 95% limit','Lower Limit','0.00'),('Upper 95% limit','Upper Limit','0.00')]:
        add('Conditional Estimates',name,f"IF(HASONEVALUE('Analysis Scenarios'[Scenario Key])&&HASONEVALUE('Comparisons'[Term Key]),SELECTEDVALUE('Conditional Estimates'[{col}]))",fmt,'Fixed historical diagnostic association; no refit or causal interpretation.')
    add('Conditional Estimates','Estimate interval','IF(NOT ISBLANK([Conditional odds ratio]),FORMAT([Lower 95% limit],"0.00") & "–" & FORMAT([Upper 95% limit],"0.00"))','@')
    for name,col in [('Case reports','Report Count'),('Case recorded KSI','KSI Count')]:
        add('Review Cases',name,f"IF(HASONEVALUE('Review Cases'[Case Key]),SELECTEDVALUE('Review Cases'[{col}]))")


def build(releases,output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    data=output/'data'; data.mkdir(exist_ok=True)
    tables={}; rels=[]
    def table(name,frame,grain,hidden=(),sorts=None):
        file=name.replace(' ','_')+'.csv';frame.to_csv(data/file,index=False)
        cols=[]
        for c in frame:
            kind='Int64' if pd.api.types.is_integer_dtype(frame[c]) else 'Double' if pd.api.types.is_numeric_dtype(frame[c]) else 'String'
            cols.append({'name':c,'kind':kind,**({'hidden':True} if c in hidden else {}),**({'sort_by':sorts[c]} if sorts and c in sorts else {})})
        tables[name]={'file':file,'rows':len(frame),'sha256':sha(data/file),'grain':grain,'columns':cols}
    def relation(child,col,parent,pcol=None):rels.append({'fromTable':child,'fromColumn':col,'toTable':parent,'toColumn':pcol or col})
    selections=[]; pattern_frames=[]; year_frames=[]; coverage_frames=[]; screen_frames=[]; matched_frames=[]; ever_ksi=set(); partial_years=set(); scope=0; geom=None
    detail_frames={name:[] for name in ['Context Counts','Vehicle Impact','Vehicle Damage','People Detail']}
    for release_number,path in enumerate(releases):
        release,g=public_release(path)
        if geom is not None and g!=geom:raise ValueError('Release road geometry differs from the canonical baseline.')
        geom=g
        patterns=pd.DataFrame(release['patterns']);counts=pd.DataFrame(release['segment_counts']);coverage=pd.DataFrame(release['coverage'])
        details=release.get('details')
        roads=pd.DataFrame(g['segments'],columns=g['segment_columns']); keys={s:i+1 for i,s in enumerate(sorted(roads.segment_id))}
        population=release['meta']['population'];partial=set(population.get('partial_years',[]));partial_years|=partial
        years=population['years'];periods=[('All release years',min(years),max(years))]
        periods += [((str(a) if a==b else f'{a}–{b}')+(f' ({b} partial)' if b in partial else ''),a,b) for a in years for b in years if a<=b]
        ever_ksi |= set(counts.loc[counts.recorded_ksi.gt(0)&counts.segment_id.ne('UNASSIGNED'),'segment_id'])
        for period,first,last in periods:
            for user in [None,0,1,2,3]:
                scope+=1
                def select(f):return f.loc[f.year.between(first,last)&(True if user is None else f.user_group.eq(user))].copy()
                cov=select(coverage); selected=select(counts); pat=select(patterns);rank,summary=observed_screen(selected,roads)
                source=release['meta']['source']; source_date='Historical extract stamp: 2 Aug 2025' if release_number==0 else 'Source acquired: '+source.get('completed_at_utc',source.get('retrieved_at_utc',''))
                if population.get('latest_recorded_date'):source_date+=' | Latest reported crash date: '+population['latest_recorded_date']
                latest_label=f'Latest source 2020–{max(years)}'+(f' · {max(partial)} partial' if partial else '')
                annual_label='Recorded KSI by year'+(f' · {last} partial*' if last in partial else '')
                final_year=max(years);previous=final_year-1
                complete_months=int(population['latest_recorded_date'][5:7])-1 if final_year in partial else 12
                cutoff_month=complete_months+1 if final_year in partial else 12
                partial_only=int(first==last and last==final_year and final_year in partial)
                monthly_coverage=(f'{final_year} records through {population["latest_recorded_date"]}; {cutoff_month:02d} is partial. Later months are unavailable.' if partial_only else
                    f'Unequal pooled coverage: months 01–{complete_months:02d} include {last-first+1} years; {cutoff_month:02d} includes partial {final_year}; later months include {last-first} years.' if final_year in partial and last==final_year else 'Matching calendar-month boundaries across selected years.')
                monthly_coverage+=' A recorded cutoff does not guarantee source completeness or establish seasonality.'
                compatible=first<=previous and last>=final_year and complete_months>=1
                comparison_label=(f'Jan–{["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][complete_months-1]} in both {previous} and {final_year}; common complete months.' if compatible else 'Select a window containing the latest and preceding years to compare common complete months.')
                if compatible:
                    matched=pat.loc[pat.year.isin([previous,final_year])&pat.month.le(complete_months)].groupby('year',as_index=False)[['reports','recorded_ksi']].sum().rename(columns={'year':'Year','reports':'Report Count','recorded_ksi':'KSI Count'})
                    matched.insert(0,'Scope Key',scope);matched_frames.append(matched)
                selections.append({'Scope Key':scope,'Release':'Historical baseline 2020–24' if release_number==0 else latest_label,'Period':period,'Road User':'All groups' if user is None else GROUPS[user],
                    'First Year':first,'Last Year':last,'Source Date':source_date,'Release ID':release['meta']['release_id'],'Report Count':int(cov.reports.sum()),'KSI Count':int(cov.recorded_ksi.sum()),
                    'Annual Label':annual_label, 'Has Detail':int(details is not None),'Comparison Label':comparison_label,
                    'Partial Only':partial_only,'Cutoff Month':cutoff_month,'Monthly Coverage':monthly_coverage,
                    'Driver Count':int(cov.driver_records.sum()),'Unknown Count':int(cov.unknown_driver_injuries.sum()),'Assigned KSI Count':summary['assigned_ksi'],
                    'Screen Piece Count':summary['selected_pieces'],'Screen KSI Count':summary['selected_ksi'],'Screen Miles':summary['selected_miles'],
                    'Tie Minimum Miles':summary['shortest_tie_miles'],'Tie Maximum Miles':summary['longest_tie_miles']})
                pat=pat.groupby(['year','month','day_of_week','hour'],as_index=False)[['reports','recorded_ksi']].sum().rename(columns={'year':'Year','month':'Month Key','day_of_week':'Weekday Key','hour':'Hour','reports':'Report Count','recorded_ksi':'KSI Count'});pat.insert(0,'Scope Key',scope);pattern_frames.append(pat)
                yg=cov.groupby(['year','user_group'],as_index=False)[['reports','recorded_ksi']].sum();yg['Road User']=yg.user_group.map(dict(enumerate(GROUPS)));yg=yg.drop(columns='user_group').rename(columns={'year':'Year','reports':'Report Count','recorded_ksi':'KSI Count'});yg.insert(0,'Scope Key',scope);year_frames.append(yg)
                yc=cov.groupby('year',as_index=False)[['driver_records','unknown_driver_injuries']].sum().rename(columns={'year':'Year','driver_records':'Driver Count','unknown_driver_injuries':'Unknown Count'});yc.insert(0,'Scope Key',scope);coverage_frames.append(yc)
                sr=rank.loc[rank.in_screen].copy();sr['Piece Key']=sr.segment_id.map(keys);sr['Road']=sr.segment_id.map(roads.set_index('segment_id').road_name).fillna('Unnamed road');sr['Rank']=range(1,len(sr)+1);sr.insert(0,'Scope Key',scope)
                sr=sr.rename(columns={'segment_id':'Piece ID','length_mi':'Length Miles','reports':'Report Count','recorded_ksi':'KSI Count'}).drop(columns='in_screen');screen_frames.append(sr)
                if details:
                    specs=[('context_counts','Context Counts',['dimension','category']),
                           ('vehicle_impact_counts','Vehicle Impact',['year','impact_region']),
                           ('vehicle_damage','Vehicle Damage',['impact_region','damage_category']),
                           ('people_counts','People Detail',['person_type','severity','light'])]
                    renames={'year':'Year','dimension':'Dimension','category':'Category','impact_region':'Region',
                             'damage_category':'Damage','person_type':'Person Type','severity':'Severity','light':'Light',
                             'reports':'Report Count','recorded_ksi':'KSI Count','vehicles':'Vehicle Count','mappable_vehicles':'Mappable Count','people':'Person Count'}
                    for src,target,dims in specs:
                        f=select(pd.DataFrame(details[src])); metrics=[c for c in f if c not in ['year','user_group',*dims]]
                        f=f.groupby(dims,as_index=False,observed=True)[metrics].sum().rename(columns=renames)
                        f.insert(0,'Scope Key',scope);detail_frames[target].append(f)
    table('Selections',pd.DataFrame(selections),'One row per supported release, contiguous period and road-user choice. Select exactly one combination.',hidden=[k for k in selections[0] if k not in ['Release','Period','Road User']])
    table('Time Patterns',pd.concat(pattern_frames,ignore_index=True),'Scope by local year/month/weekday/hour; no road key.',hidden=['Scope Key','Report Count','KSI Count'])
    table('Matched Windows',pd.concat(matched_frames,ignore_index=True),'Scope by latest two release years over their common complete-month window. No month-slicer relationship.',hidden=['Scope Key','Report Count','KSI Count']);relation('Matched Windows','Scope Key','Selections')
    table('Time Measure',pd.DataFrame({'Measure':['Crash reports','Recorded KSI reports']}),'Disconnected choice for local time-pattern measures.')
    table('Context Measure',pd.DataFrame({'Measure':['Crash reports','Recorded KSI reports']}),'Disconnected count choice for the selected context dimension.')
    table('Year Groups',pd.concat(year_frames,ignore_index=True),'Scope by year and mutually exclusive road-user group.',hidden=['Scope Key','Report Count','KSI Count'])
    table('Year Coverage',pd.concat(coverage_frames,ignore_index=True),'Scope by year; driver injury coverage.',hidden=['Scope Key','Driver Count','Unknown Count'])
    table('Screen Pieces',pd.concat(screen_frames,ignore_index=True),'Scope by selected public reference road piece; deterministic observed KSI screen.',hidden=['Scope Key','Piece Key','Report Count','KSI Count'])
    for t in ['Time Patterns','Year Groups','Year Coverage','Screen Pieces']:relation(t,'Scope Key','Selections')
    if not all(detail_frames.values()):raise ValueError('The approved report requires one validated detail release.')
    for name,frames in detail_frames.items():
        frame=pd.concat(frames,ignore_index=True)
        if name=='People Detail':
            frame['Injury Label']=frame['Severity'].map({'O':'No apparent injury','C':'Possible injury','B':'Suspected minor injury','A':'Suspected serious injury','K':'Fatal injury','Unknown':'Unknown','U':'Unknown'})
            if frame['Injury Label'].isna().any():raise ValueError('Unreviewed injury severity label.')
        table(name,frame,'Independent validated detail cube at scope and declared category grain; no road or cross-cube category join.',hidden=['Scope Key',*[c for c in frame if c.endswith(' Count')]])
        relation(name,'Scope Key','Selections')
    from .dashboard_detail import REGIONS, DIMENSIONS
    labels={'all':'All locations','unknown':'Unknown / other'}
    table('Impact Regions',pd.DataFrame({'Region':list(REGIONS),'Region Label':[labels.get(r,r.replace('-',' ').title()) for r in REGIONS],'Region Order':range(len(REGIONS))}),'One first-impact region. Report totals overlap across regions.',sorts={'Region Label':'Region Order'})
    relation('Vehicle Impact','Region','Impact Regions');relation('Vehicle Damage','Region','Impact Regions')
    table('Context Dimensions',pd.DataFrame({'Dimension':list(DIMENSIONS),'Dimension Label':['Lighting','Weather','Road surface','Traffic control','Intersection type','Route type','Recorded substance','Recorded distraction']}),'Independent report context dimensions.')
    relation('Context Counts','Dimension','Context Dimensions')
    years=sorted({r['Year'] for frame in year_frames for r in frame.to_dict('records')});table('Years',pd.DataFrame({'Year':years,'Year Label':[str(y)+('*' if y in partial_years else '') for y in years]}),'Calendar year; asterisk marks partial current-year source coverage.',sorts={'Year Label':'Year'})
    for t in ['Time Patterns','Year Groups','Year Coverage']:relation(t,'Year','Years')
    table('Months',pd.DataFrame({'Month Key':range(1,13),'Month':['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']}),'Calendar month in time-pattern aggregates.',sorts={'Month':'Month Key'});relation('Time Patterns','Month Key','Months')
    table('Weekdays',pd.DataFrame({'Weekday Key':range(7),'Weekday':['Mon','Tue','Wed','Thu','Fri','Sat','Sun']}),'Source local weekday.',sorts={'Weekday':'Weekday Key'});relation('Time Patterns','Weekday Key','Weekdays')
    table('Hours',pd.DataFrame({'Hour':range(24),'Two Hour Bin':[str(h//2*2).zfill(2) for h in range(24)]}),'Source local clock hour and two-hour display bins.');relation('Time Patterns','Hour','Hours')
    # Only ever-KSI pieces can enter any supported project screen. Retain every
    # vertex of those pieces, plus every official HIN vertex. Full all-road
    # geometry remains in the account-free companion and canonical data layer.
    rows=[]
    project_geo=pd.read_csv(Path(releases[0])/'project_map_geometry.csv',dtype={'segment_id':str});official_geo=pd.read_csv(Path(releases[0])/'official_map_geometry.csv',dtype={'segment_id':str})
    for layer,frame in [('Project observed screen',project_geo.loc[project_geo.segment_id.isin(ever_ksi)]),('Official HIN (2015–19)',official_geo)]:
        for record in frame.itertuples():
            obj=json.loads(record.geometry);parts=[obj['coordinates']] if obj['type']=='LineString' else obj['coordinates'];piece=keys[record.segment_id] if layer.startswith('Project') else 50000+int(float(record.segment_id))
            for part,line in enumerate(parts):
                for order,point in enumerate(line):rows.append({'Layer':layer,'Piece Key':piece,'Road':record.road_name,'Path Key':str(piece)+'_'+str(part),'Vertex Order':order,'Latitude':point[1],'Longitude':point[0]})
    table('Map Layers',pd.DataFrame({'Layer':['Project observed screen','Official HIN (2015–19)']}),'Separate map source choices; official HIN ignores project outcome filters.')
    table('Network Vertices',pd.DataFrame(rows),'One public road-reference vertex per path and original vertex order. No crash locations.',hidden=['Piece Key']);relation('Network Vertices','Layer','Map Layers')
    context=ROOT/'data/dashboard/historical-context'
    old=json.loads((context/'model_contract.json').read_text(encoding='utf-8'))
    for name in ['Analysis Scenarios','Comparisons','Conditional Estimates','Review Cases','Delivery Evidence']:
        info=old['tables'][name];file=context/info['file']
        if sha(file)!=info['sha256']:raise ValueError('Fixed historical context changed.')
        table(name,pd.read_csv(file),info['grain'])
    relation('Conditional Estimates','Scenario Key','Analysis Scenarios');relation('Conditional Estimates','Term Key','Comparisons');relation('Delivery Evidence','Case Key','Review Cases')
    write_json(data/'model_contract.json',{'tables':tables,'relationships':rels,'scope_semantics':'Native deterministic screen lookup covers every supported release/contiguous-period/road-user combination, matching the companion calculation. No featured predictive model.',
        'source_releases':[json.loads((Path(r)/'release.json').read_text())['release_id'] for r in releases],'full_public_reference_pieces':43019,'native_project_candidates':len(ever_ksi)})
    definition=output/'Montgomery.SemanticModel/definition';definition.mkdir(parents=True,exist_ok=True)
    (definition/'database.tmdl').write_text('database\n\tcompatibilityLevel: 1606\n',encoding='utf8')
    (definition/'model.tmdl').write_text('model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n',encoding='utf8')
    shutil.copyfile(ROOT/'analysis/templates/native-pbir-scaffold/Montgomery.SemanticModel/definition.pbism',output/'Montgomery.SemanticModel/definition.pbism')
    result=model.build(output,define_measures,compress=True)
    return {**result,'scope_combinations':scope,'native_vertices':len(rows),'project_candidates':len(ever_ksi),'output':str(output)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--release',type=Path,action='append',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(build(a.release,a.output),indent=2))
