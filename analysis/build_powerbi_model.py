"""Generate the native TMDL import model from the verified aggregate CSV contract.

CSV bytes are embedded in typed M partitions, so this small public model is
portable and has no private path, credential or network refresh dependency.
Regenerate from the verified model contract; do not manually edit generated tables.
"""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path


def quote(name):
    return "'" + name.replace("'", "''") + "'"


MEASURES = {}


def measure(table, name, dax, fmt, description, folder):
    MEASURES.setdefault(table, []).append((name, dax, fmt, description, folder))


def define_measures():
    MEASURES.clear()
    def add(name, dax, fmt='#,##0', description=None):
        measure('Report Counts', name, dax, fmt, description or name, 'Recorded report evidence')
    add('Reports', "SUM('Report Counts'[Report Count])", description='Observed crash reports in the selected years, road-user groups and lighting categories.')
    add('Recorded KSI', "SUM('Report Counts'[KSI Count])", description='Reports with at least one linked driver or non-motorist recorded killed or suspected seriously injured. Passengers are unavailable.')
    add('Recorded KSI share', 'DIVIDE([Recorded KSI], [Reports])', '0.0%', 'Recorded KSI reports divided by all selected reports; a within-report share, not exposure-adjusted risk.')
    add('Selected crash period', 'SWITCH(COUNTROWS(VALUES(\'Crash Years\'[Year])), 0,"No years selected",5,"2020–2024",CONCATENATEX(VALUES(\'Crash Years\'[Year]), \'Crash Years\'[Year], ", ", \'Crash Years\'[Year], ASC))', '@')
    add('Pattern headline', '''VAR AllReports = CALCULATE([Reports], REMOVEFILTERS('Road Users'))
VAR AllKSI = CALCULATE([Recorded KSI], REMOVEFILTERS('Road Users'))
VAR PedReports = CALCULATE([Reports], REMOVEFILTERS('Road Users'), 'Road Users'[User Key] = 1)
VAR PedKSI = CALCULATE([Recorded KSI], REMOVEFILTERS('Road Users'), 'Road Users'[User Key] = 1)
RETURN IF(ISBLANK(AllReports),"No reports in the selected scope", FORMAT(DIVIDE(PedReports,AllReports), "0%") & " of reports involve pedestrians." & UNICHAR(10) & "They account for " & FORMAT(DIVIDE(PedKSI,AllKSI),"0%") & " of recorded KSI reports.")''', '@', 'Pedestrian report and KSI shares across all road-user groups in the selected years and lighting scope.')
    add('Evidence strip', 'IF(ISBLANK([Reports]),"No reports in the selected scope", FORMAT([Reports],"#,##0") & " reports reviewed   /   " & FORMAT([Recorded KSI],"#,##0") & " recorded KSI reports   /   " & FORMAT([Recorded KSI share],"0.00%") & " recorded KSI share")', '@')
    add('Annual headline', '''VAR LatestYear = MAX('Crash Years'[Year])
VAR LatestKSI = CALCULATE([Recorded KSI], 'Crash Years'[Year] = LatestYear)
RETURN IF(ISBLANK(LatestYear) || ISBLANK(LatestKSI), "No reports in the selected scope", "Recorded KSI reports reached " & FORMAT(LatestKSI,"#,##0") & " in " & FORMAT(LatestYear,"0"))''', '@')
    add('Annual change note', '''VAR LatestYear = MAX('Crash Years'[Year])
VAR PriorYear = MAXX(FILTER(ALLSELECTED('Crash Years'[Year]), 'Crash Years'[Year] < LatestYear), 'Crash Years'[Year])
VAR LatestKSI = CALCULATE([Recorded KSI], 'Crash Years'[Year] = LatestYear)
VAR PriorKSI = CALCULATE([Recorded KSI], 'Crash Years'[Year] = PriorYear)
VAR ReportChange = CALCULATE([Reports], 'Crash Years'[Year] = LatestYear) - CALCULATE([Reports], 'Crash Years'[Year] = PriorYear)
VAR KSIChange = LatestKSI - PriorKSI
RETURN IF(ISBLANK(LatestYear) || ISBLANK(LatestKSI), "No reports in the selected scope", IF(ISBLANK(PriorYear), "One year selected: " & FORMAT(LatestKSI,"#,##0") & " recorded KSI reports in " & LatestYear & ".", LatestYear & " vs " & PriorYear & ": " & FORMAT(ABS(KSIChange),"#,##0") & IF(KSIChange>=0," more"," fewer") & " recorded KSI reports; " & FORMAT(ABS(ReportChange),"#,##0") & IF(ReportChange>=0," more"," fewer") & " reports overall."))''', '@')
    add('Pattern scope', '"Selected crash years: " & [Selected crash period] & " • County reported crashes • Linked drivers and non-motorists"', '@')
    add('Road user color', 'IF(SELECTEDVALUE(\'Road Users\'[User Key])=1,"#B84A2B","#5C7580")', '@')
    add('Road user headline', '''VAR GroupRates = ADDCOLUMNS(ALL('Road Users'), "@Share", CALCULATE([Recorded KSI share]))
VAR LeadingGroup = TOPN(1, GroupRates, [@Share], DESC, 'Road Users'[User Key], ASC)
RETURN IF(ISBLANK([Reports]),"No reports in the selected scope", CONCATENATEX(LeadingGroup, SWITCH('Road Users'[User Key], 1,"Pedestrians",2,"Other non-motorists",3,"Cyclists without pedestrians",4,"Reports without non-motorist records") & " have the highest severe-report share"))''','@','Largest within-group recorded KSI share in selected crash years. The leading group can change under year filtering.')
    add('Year color', 'IF(SELECTEDVALUE(\'Crash Years\'[Year])=2024,"#B84A2B","#5C7580")', '@')
    measure('Coverage','Coverage warning','''IF(ISBLANK([Recorded driver records]),"No driver coverage records in the selected years", IF(CONTAINS(VALUES('Crash Years'[Year]),'Crash Years'[Year],2024),
"2024 coding change: 1,141 driver injuries are unknown (6.14%). Compare recorded severity with this coverage break in view.",
"Coverage note: driver injury is unknown for 0 records in 2020–2022 and 1 in 2023. Passenger outcomes are unavailable."))''','@','Visible annual coverage warning; 2024 values are fixed to the documented annual population.','Coverage')
    for name,col,fmt in [('Recorded driver records','Driver Records','#,##0'),('Unknown driver injuries','Unknown Driver Injury','#,##0'),('Incomplete non-KSI reports','Non KSI Incomplete Reports','#,##0')]:
        measure('Coverage',name,f"SUM('Coverage'[{col}])",fmt,'Annual label coverage; responds only to crash-year selection.','Coverage')
    for name,col,fmt in [('Conditional odds ratio','Odds Ratio','0.00'),('Lower 95% limit','Lower Limit','0.00'),('Upper 95% limit','Upper Limit','0.00')]:
        measure('Conditional Estimates',name,f"IF(HASONEVALUE('Analysis Scenarios'[Scenario Key]) && HASONEVALUE('Comparisons'[Term Key]) && COUNTROWS('Conditional Estimates')=1, SELECTEDVALUE('Conditional Estimates'[{col}]))",fmt,'One scenario and contrast only; blank for a multi-record total. Conditional association, not causality or per-trip risk.','Conditional associations')
    measure('Conditional Estimates','Estimate interval','IF(NOT ISBLANK([Conditional odds ratio]), FORMAT([Lower 95% limit],"0.00") & "–" & FORMAT([Upper 95% limit],"0.00"))','@','95% tract-clustered interval for a single contrast.','Conditional associations')
    measure('Conditional Estimates','Context scope','"Fixed model population: " & SELECTEDVALUE(\'Analysis Scenarios\'[Scenario],"Select one scenario") & ". Estimates do not refit when report filters change."','@','Separates descriptive year filtering from precomputed model populations.','Conditional associations')
    measure('Conditional Estimates','Context headline','''VAR PedOR = CALCULATE([Conditional odds ratio], REMOVEFILTERS('Comparisons'), 'Comparisons'[Term Key]=10)
RETURN IF(ISBLANK(PedOR), "Select one fixed model population", "Pedestrian involvement remains associated" & UNICHAR(10) & "with higher recorded severity (odds ratio " & FORMAT(PedOR,"0.0") & ").")''','@','Pedestrian contrast in the selected fixed model population.','Conditional associations')
    for name,col,fmt in [('Case reports','Report Count','#,##0'),('Case recorded KSI','KSI Count','#,##0'),('Case base rank','Base Rank','0'),('Case latitude','Latitude','0.000000'),('Case longitude','Longitude','0.000000')]:
        measure('Review Cases',name,f"IF(HASONEVALUE('Review Cases'[Case Key]),SELECTEDVALUE('Review Cases'[{col}]))",fmt,'Single reviewed reference segment; crash evidence fixed to 2020–2024.','Reviewed cases')
    for name,col in [('Case applicability','Applicability'),('Case next decision','Next Decision'),('Case stage','Recorded Stage'),('Case context period','Latest Context Period'),('Case map meaning','Map Location Meaning')]:
        measure('Review Cases',name,f"SELECTEDVALUE('Review Cases'[{col}], \"Select a road case to inspect its evidence\")",'@','Source-grounded case text, separately dated from crash counts.','Reviewed cases')
    for name,col,fmt in [('Benchmark mean deviance','Mean Deviance','0.000'),('Benchmark mean absolute error','Mean Absolute Error','0.000'),('Benchmark observed count','Observed Count','#,##0'),('Benchmark predicted count','Predicted Count','#,##0.0'),('Benchmark total calibration ratio','Total Calibration Ratio','0.000'),('Benchmark top 20 capture','Top 20 Capture','0.0%'),('Benchmark interval coverage','Interval Coverage','0.0%')]:
        measure('Benchmark Metrics',name,f"IF(HASONEVALUE('Prediction Models'[Model Key]) && HASONEVALUE('Evaluation Periods'[Period Key]) && COUNTROWS('Benchmark Metrics')=1,SELECTEDVALUE('Benchmark Metrics'[{col}]))",fmt,'One model and evaluation window only; uses the independently validated metric row, never an average across model-periods.','Prediction benchmark')
    measure('Benchmark Metrics','Benchmark scope','"Evaluation window: " & SELECTEDVALUE(\'Evaluation Periods\'[Period],"Select exactly one window") & " • " & SELECTEDVALUE(\'Evaluation Periods\'[Evaluation Status],"Multiple scopes selected")','@','Preserves non-comparable 2025 stress status in every selected window.','Prediction benchmark')
    measure('Benchmark Metrics','Benchmark headline','''VAR Poisson = CALCULATE([Benchmark mean deviance], REMOVEFILTERS('Prediction Models'), 'Prediction Models'[Model Key]="poisson")
VAR Baseline = CALCULATE([Benchmark mean deviance], REMOVEFILTERS('Prediction Models'), 'Prediction Models'[Model Key]="shrinkage")
VAR Gain = DIVIDE(Baseline-Poisson,Baseline)
RETURN IF(SELECTEDVALUE('Evaluation Periods'[Period Key])="2025", "2025 fails the label-coverage gate." & UNICHAR(10) & "Treat these scores as a stress result.", IF(ISBLANK(Gain),"Select one evaluation window", "Poisson reduces mean deviance by " & FORMAT(Gain,"0.0%") & UNICHAR(10) & "against the shrinkage baseline in this window."))''','@','Window-responsive comparison; 2025 explicitly replaces the performance headline with its failed comparability gate.','Prediction benchmark')
    measure('Benchmark Metrics','Model color','''VAR Window = SELECTEDVALUE('Evaluation Periods'[Period Key])
RETURN IF(SELECTEDVALUE('Prediction Models'[Model Key])="poisson" && NOT ISBLANK(Window), IF(Window="2025","#B84A2B","#23764F"),"#5C7580")''','@','Selected Poisson development result in green; non-comparable 2025 stress result in rust; comparisons in slate.','Prediction benchmark')
    for name,col in [('Calibration observed','Observed Count'),('Calibration predicted','Predicted Count')]:
        measure('Calibration',name,f"IF(HASONEVALUE('Prediction Models'[Model Key]) && HASONEVALUE('Evaluation Periods'[Period Key]), SUM('Calibration'[{col}]))",'#,##0.0','Quantile-bin totals only within one model and one annual window; pooled windows have no bins.','Calibration')
    measure('Network Segments','Network feature count',"IF(HASONEVALUE('Network Layers'[Network Layer]), COUNTROWS('Network Segments'))",'#,##0','Reference features in one selected source layer; official and project counts never combined.','Network context')
    measure('Network Segments','Network geometric miles',"IF(HASONEVALUE('Network Layers'[Network Layer]), SUM('Network Segments'[Geometry Miles]))",'#,##0.0','Geometric length of selected reference lines; not traffic exposure.','Network context')
    measure('Network Segments','Screened KSI reports',"IF(SELECTEDVALUE('Network Layers'[Network Layer])=\"Project core screen (2020–24)\", SUM('Network Segments'[Project KSI Reports]))",'#,##0','Project core counts only; linked driver/non-motorist KSI reports, fixed 2020–24. No official/project outcome aggregation.','Network context')
    measure('Network Segments','Network scope','"Selected layer: " & SELECTEDVALUE(\'Network Layers\'[Network Layer],"Select one source layer") & " • " & FORMAT([Network feature count],"#,##0") & " reference pieces • " & FORMAT([Network geometric miles],"0.0") & " geometric miles"','@','Dynamic selected-layer counts and reference-line length.','Network context')
    measure('Network Segments','Network headline','IF(NOT HASONEVALUE(\'Network Layers\'[Network Layer]),"Select exactly one source layer", IF(SELECTEDVALUE(\'Network Layers\'[Network Layer])="Official HIN (2015–19)","The official HIN contains 88 historic source features." & UNICHAR(10) & "Use the source period when interpreting this map.","The project core contains half the assigned KSI reports." & UNICHAR(10) & "Tied segments make its exact extent unstable."))','@','Fixed whole-layer takeaway; 88 is a source-feature count, not a count of distinct corridors.','Network context')
    measure('Network Segments','Network map meaning','"Public road-reference lines; not individual crashes. " & SELECTEDVALUE(\'Network Segments\'[Outcome Scope],"Different source populations; select one layer.")','@','Map tooltip preserving geography and outcome scope.','Network context')


def build(powerbi, measure_builder=None, compress=False):
    powerbi=Path(powerbi)
    data=powerbi/'data';definition=powerbi/'Montgomery.SemanticModel'/'definition'
    contract=json.loads((data/'model_contract.json').read_text(encoding='utf-8'))
    (measure_builder or define_measures)()
    table_dir=definition/'tables';table_dir.mkdir(exist_ok=True)
    types={'Int64':('int64','Int64.Type'),'Double':('double','type number'),'Boolean':('boolean','type logical'),'String':('string','type text')}
    fact_tables={'Report Counts','Coverage','Conditional Estimates','Benchmark Metrics','Calibration'}
    for name,info in contract['tables'].items():
        column_names = {c['name'].casefold() for c in info['columns']}
        assert not any(m[0].casefold() in column_names for m in MEASURES.get(name, [])), 'Column/measure name collision: ' + name
        raw=(data/info['file']).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=info['sha256']:raise ValueError('Input changed: '+info['file'])
        lines=[f"/// {info['grain']}",f'table {quote(name)}','']
        for mn,dax,fmt,desc,folder in MEASURES.get(name,[]):
            lines.extend([f'\t/// {desc}',f'\tmeasure {quote(mn)} = ```', *['\t\t\t'+ln for ln in dax.splitlines()], '\t\t\t```', f'\t\tformatString: {fmt}', f'\t\tdisplayFolder: {folder}',''])
        for c in info['columns']:
            cn=c['name'];kind=c['kind']
            description=contract.get('metric_definitions',{}).get(cn, cn+'. '+info['grain'])
            lines.extend([f'\t/// {description}',f'\tcolumn {quote(cn)}',f'\t\tdataType: {types[kind][0]}','\t\tsummarizeBy: none',f'\t\tsourceColumn: {cn}'])
            if c.get('hidden') or 'Key' in cn or name in fact_tables or cn in ['Sort Order','Base Rank','Report Count','KSI Count']:
                lines.append('\t\tisHidden')
            if cn in ['Latitude','Longitude']:
                lines.extend([f'\t\tdataCategory: {cn}','\t\tformatString: 0.000000'])
            if cn=='Source Url':lines.append('\t\tdataCategory: WebUrl')
            if c.get('sort_by'):lines.append('\t\tsortByColumn: '+quote(c['sort_by']))
            if name=='Road Users' and cn=='Road User':lines.append("\t\tsortByColumn: 'User Key'")
            if name=='Evaluation Periods' and cn=='Period':lines.append("\t\tsortByColumn: 'Sort Order'")
            lines.append('')
        payload=gzip.compress(raw,mtime=0) if compress else raw
        encoded=base64.b64encode(payload).decode('ascii')
        binary=f'Binary.FromText("{encoded}", BinaryEncoding.Base64)'
        if compress:binary=f'Binary.Decompress({binary}, Compression.GZip)'
        type_pairs=', '.join('{"'+c['name'].replace('"','""')+'", '+types[c['kind']][1]+'}' for c in info['columns'])
        lines.extend([f'\tpartition {quote(name)} = m','\t\tmode: import','\t\tsource =','\t\t\tlet',
            '\t\t\t\t// Portable aggregate snapshot. SHA256 '+info['sha256'],
            f'\t\t\t\tSource = Csv.Document({binary}, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '\t\t\t\t#"Promoted headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
            f'\t\t\t\t#"Applied types" = Table.TransformColumnTypes(#"Promoted headers", {{{type_pairs}}}, "en-US")',
            '\t\t\tin','\t\t\t\t#"Applied types"','',f'\tannotation SourceAggregateSHA256 = {info["sha256"]}',''])
        (table_dir/(name+'.tmdl')).write_text('\n'.join(lines),encoding='utf-8')
    model=(definition/'model.tmdl').read_text(encoding='utf-8')
    model='\n'.join(line for line in model.splitlines() if not line.startswith('ref table ') and not line.strip().startswith('discourageImplicitMeasures'))
    model=model.replace('model Model','model Model\n\tdiscourageImplicitMeasures: true')
    model += '\n\n'+'\n'.join(f'ref table {quote(n)}' for n in contract['tables'])+'\n'
    (definition/'model.tmdl').write_text(model,encoding='utf-8')
    relationships=[]
    for r in contract['relationships']:
        name=r['fromTable']+' to '+r['toTable']
        relationships.extend([f'relationship {quote(name)}','\tcrossFilteringBehavior: oneDirection',f"\tfromColumn: {quote(r['fromTable'])}.{quote(r['fromColumn'])}",f"\ttoColumn: {quote(r['toTable'])}.{quote(r['toColumn'])}",''])
    (definition/'relationships.tmdl').write_text('\n'.join(relationships),encoding='utf-8')
    return {'tables':len(contract['tables']),'relationships':len(relationships)//5,'measures':sum(map(len,MEASURES.values())),'refresh':'Native Import from embedded public aggregate CSV bytes'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--powerbi-dir',type=Path,required=True)
    args=p.parse_args();print(json.dumps(build(args.powerbi_dir),indent=2))
