"""Deterministic native PBIR authoring from the reviewed five-page design brief."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

NAVY='#112E3A';RUST='#B84A2B';SLATE='#5C7580';PALE='#F3F6F7';WHITE='#FFFFFF'
BODY='Nunito Sans';HEAD='Barlow Condensed'
SCHEMA='https://developer.microsoft.com/json-schemas/fabric/item/report/definition/'


def literal(v):
    value=('true' if v else 'false') if isinstance(v,bool) else str(v)+'D' if isinstance(v,(int,float)) else "'"+v.replace("'","''")+"'"
    return {'expr':{'Literal':{'Value':value}}}


def color(v):return {'solid':{'color':literal(v)}}
def obj(**properties):return [{'properties':properties}]
def field(table,name,kind='Measure',alias=False):return {kind:{'Expression':{'SourceRef':{'Source' if alias else 'Entity':table}},'Property':name}}
def proj(table,name,kind='Measure',label=None):return {'field':field(table,name,kind),'queryRef':table+'.'+name,'nativeQueryRef':name,**({'displayName':label} if label else {})}
def uid(name):return hashlib.sha256(name.encode()).hexdigest()[:20]


def chrome(background=None,padding=0):
    return {'background':obj(show=literal(background is not None),color=color(background or WHITE),transparency=literal(0)),
            'border':obj(show=literal(False),radius=literal(0)),
            'padding':obj(**{k:literal(padding) for k in ['top','bottom','left','right']}),
            'visualHeader':obj(show=literal(False)),'title':obj(show=literal(False))}


def selection(table,col,values):
    return {'Version':2,'From':[{'Name':'d','Entity':table,'Type':0}],
            'Where':[{'Condition':{'In':{'Expressions':[field('d',col,'Column',True)],
            'Values':[[{'Literal':{'Value':str(v)+'L' if isinstance(v,int) else "'"+str(v).replace("'","''")+"'"}}] for v in values]}}}]}


class Page:
    def __init__(self,name,label):self.name=name;self.label=label;self.visuals=[]
    def add(self,name,typ,x,y,w,h,objects=None,query=None,background=None):
        v={'$schema':SCHEMA+'visualContainer/2.9.0/schema.json','name':uid(self.name+'_'+name),
            'position':{'x':x,'y':y,'width':w,'height':h,'z':len(self.visuals),'tabOrder':len(self.visuals)},
            'visual':{'visualType':typ,'objects':objects or {},'visualContainerObjects':chrome(background)}}
        if query:v['visual']['query']={'queryState':query}
        self.visuals.append(v);return v
    def text(self,name,text,x,y,w,h,size=24,font=BODY,fill=NAVY,bg=None):
        runs=[];values=[]
        for i,line in enumerate(text.split('\n') if isinstance(text,str) else [text]):
            if isinstance(line,tuple):
                table,measure=line
                value={'propertyIdentifier':{'objectName':'values','propertyName':'expr'},'selector':{'id':'value'+str(i)}}
                values.append({'properties':{'expr':{'expr':field(table,measure)}},'selector':{'id':'value'+str(i)}})
            else:value=line
            runs.append({'textRuns':[{'value':value,'textStyle':{'fontFamily':font,'fontSize':str(size)+'px','color':fill,'fontWeight':'800' if font==HEAD else '600'}}],'horizontalTextAlignment':'left'})
        objects={'general':obj(paragraphs=runs)}
        if values:objects['values']=values
        return self.add(name,'textbox',x,y,w,h,objects,background=bg)
    def slicer(self,name,table,col,x,y,w,h=112,default=None,single=True,label=None):
        objects={'data':obj(mode=literal('Dropdown')),'header':obj(show=literal(True),text=literal(label or col),fontFamily=literal(BODY),textSize=literal(16),fontColor=color(NAVY)),
                 'items':obj(fontFamily=literal(BODY),textSize=literal(16),fontColor=color(NAVY),padding=literal(4)),
                 'selection':obj(singleSelect=literal(False),strictSingleSelect=literal(single),selectAllCheckboxEnabled=literal(not single))}
        if default is not None:objects['general']=obj(filter={'filter':selection(table,col,[default])})
        v=self.add(name,'slicer',x,y,w,h,objects,{'Values':{'projections':[proj(table,col,'Column')]}})
        v['visual']['visualContainerObjects']=chrome(WHITE,8)
        return v
    def chart(self,name,table,cat,mtable,metric,x,y,w,h,vertical=False,ascending=False,color_measure=None,tooltips=None):
        objects={'categoryAxis':obj(show=literal(True),axisType=literal('Categorical'),showAxisTitle=literal(False),fontFamily=literal(BODY),fontSize=literal(17),labelColor=color(NAVY),gridlineShow=literal(False),maxMarginFactor=literal(48),innerPadding=literal(35)),
                 'valueAxis':obj(show=literal(False),start=literal(0),showAxisTitle=literal(False),gridlineShow=literal(False)),
                 'labels':obj(show=literal(True),color=color(NAVY),fontFamily=literal(BODY),fontSize=literal(19),labelDisplayUnits=literal('1'),labelPosition=literal('OutsideEnd')),
                 'legend':obj(show=literal(False)),'dataPoint':obj(defaultColor=color(SLATE))}
        if color_measure:objects['dataPoint'].append({'properties':{'fill':{'solid':{'color':{'expr':field(*color_measure)}}}},'selector':{'data':[{'dataViewWildcard':{'matchingOption':1}}]}})
        q={'Category':{'projections':[proj(table,cat,'Column')]},'Y':{'projections':[proj(mtable,metric)]}}
        if tooltips:q['Tooltips']={'projections':[proj(*t) for t in tooltips]}
        v=self.add(name,'clusteredColumnChart' if vertical else 'clusteredBarChart',x,y,w,h,objects,q)
        v['visual']['query']['sortDefinition']={'sort':[{'field':field(table,cat,'Column') if vertical else field(mtable,metric),'direction':'Ascending' if ascending or vertical else 'Descending'}],'isDefaultSort':True}
        v['visual']['visualContainerObjects']['visualTooltip']=obj(show=literal(True))
        return v
    def table(self,name,columns,x,y,w,h,size=15):
        objects={'columnHeaders':obj(autoSizeColumnWidth=literal(True),columnAdjustment=literal('growToFit'),fontFamily=literal(BODY),fontSize=literal(size),fontColor=color(NAVY),backColor=color(PALE),wordWrap=literal(True)),
                 'values':obj(fontFamily=literal(BODY),fontSize=literal(size),fontColorPrimary=color(NAVY),fontColorSecondary=color(NAVY),backColorPrimary=color(WHITE),backColorSecondary=color(PALE),wordWrap=literal(True)),
                 'grid':obj(gridVertical=literal(False),gridHorizontal=literal(False),rowPadding=literal(12)),
                 'total':obj(totals=literal(False))}
        return self.add(name,'tableEx',x,y,w,h,objects,{'Values':{'projections':[proj(*c) for c in columns]}})
    def map(self,name,x,y,w,h,network=False):
        if network:
            q={'Y':{'projections':[proj('Network Vertices','Latitude','Column')]},'X':{'projections':[proj('Network Vertices','Longitude','Column')]},
               'PathID':{'projections':[proj('Network Vertices','Path Key','Column')]},'PointOrder':{'projections':[proj('Network Vertices','Vertex Order','Column')]},
               'Tooltips':{'projections':[proj('Network Segments','Network map meaning')]}}
        else:
            q={'Category':{'projections':[proj('Review Cases','Review Case','Column')]},
               'Y':{'projections':[proj('Review Cases','Case latitude')]},'X':{'projections':[proj('Review Cases','Case longitude')]},
               'Tooltips':{'projections':[proj('Review Cases',m) for m in ['Case reports','Case recorded KSI','Case map meaning']]}}
        objects={'mapControls':obj(defaultStyle=literal('grayscale_light'),showLabels=literal(True),showNavigationControls=literal(True),showStylePicker=literal(False),autoZoom=literal(True),showSelectionControl=literal(False)),
                 'bubbleLayer':obj(show=literal(not network),bubbleRadius=literal(12),fillColor=color(RUST),clusteringEnabled=literal(False)),
                 'pathLayer':obj(show=literal(network),strokeWidth=literal(4),color=color(RUST)),
                 'legend':obj(show=literal(False))}
        v=self.add(name,'azureMap',x,y,w,h,objects,q)
        v['visual']['visualContainerObjects']['visualTooltip']=obj(show=literal(True))
        return v
    def write(self,root):
        path=root/'definition'/'pages'/self.name;path.mkdir(parents=True,exist_ok=True)
        page={'$schema':SCHEMA+'page/2.1.0/schema.json','name':self.name,'displayName':self.label,'displayOption':'FitToPage','height':1080,'width':1920,
              'objects':{'background':obj(color=color(WHITE),transparency=literal(0))}}
        # Explicitly use only the slicer to filter Pattern/Context/Benchmark;
        # map selection can filter the case narrative on Places.
        interactions=[]
        for source in self.visuals:
            typ=source['visual']['visualType']
            if typ not in ['slicer','textbox']:
                for target in self.visuals:
                    if source['name']!=target['name']:
                        interactions.append({'source':source['name'],'target':target['name'],'type':'DataFilter' if typ=='azureMap' and self.label=='Places' and target['visual']['visualType']!='slicer' else 'NoFilter'})
        page['visualInteractions']=interactions
        (path/'page.json').write_text(json.dumps(page,indent=2),encoding='utf-8')
        occupied=[]
        for v in self.visuals:
            p=v['position'];assert p['x']>=0 and p['y']>=0 and p['x']+p['width']<=1920 and p['y']+p['height']<=1080
            for prev in occupied:
                assert p['x']+p['width']<=prev['x'] or prev['x']+prev['width']<=p['x'] or p['y']+p['height']<=prev['y'] or prev['y']+prev['height']<=p['y'], 'Content overlap'
            occupied.append(p)
            vp=path/'visuals'/v['name'];vp.mkdir(parents=True,exist_ok=True)
            (vp/'visual.json').write_text(json.dumps(v,indent=2),encoding='utf-8')
        return {'name':self.name,'label':self.label,'visuals':len(self.visuals),'content_area_share':sum(p['width']*p['height'] for p in occupied)/(1824*984)}


def header(p,active,headline,scope):
    p.text('brand','MONTGOMERY  /  SAFETY EVIDENCE TO ACTION',48,48,1040,48,22)
    nav={'pages':obj(showByDefault=literal(True),showHiddenPages=literal(False),showTooltipPages=literal(False)),
        'layout':obj(orientation=literal('0'),cellPadding=literal(8)),
        'text':[{'properties':{'show':literal(True),'fontFamily':literal(BODY),'fontSize':literal(16),'fontColor':color(NAVY)},'selector':{'id':'default'}}],
        'fill':[{'properties':{'show':literal(False)},'selector':{'id':'default'}},{'properties':{'show':literal(True),'fillColor':color(PALE)},'selector':{'id':'selected'}}],
        'outline':[{'properties':{'show':literal(False)},'selector':{'id':'default'}}]}
    p.add('nav','pageNavigator',1136,48,736,48,nav)
    p.text('headline',headline,48,120,1460,136,54,HEAD)
    p.text('scope',scope,48,272,1824,40,21)


def pattern():
    p=Page('d9be816ba0742354e328','Pattern')
    header(p,'Pattern',('Report Counts','Pattern headline'),('Report Counts','Pattern scope'))
    p.slicer('years','Crash Years','Year',1572,136,300,single=False,label='Crash years')
    p.text('strip',('Report Counts','Evidence strip'),48,336,1824,48,25,bg=PALE)
    p.text('lefttitle',('Report Counts','Road user headline'),48,400,1040,64,36,HEAD)
    p.text('leftscope',"Recorded KSI reports as a share of each group's reports",48,464,1040,40,22)
    p.chart('users','Road Users','Road User','Report Counts','Recorded KSI share',48,520,1040,336,color_measure=('Report Counts','Road user color'),tooltips=[('Report Counts','Reports'),('Report Counts','Recorded KSI')])
    p.text('righttitle',('Report Counts','Annual headline'),1136,408,736,88,36,HEAD)
    p.chart('years_chart','Crash Years','Year','Report Counts','Recorded KSI',1136,520,736,336,vertical=True,color_measure=('Report Counts','Year color'),tooltips=[('Report Counts','Reports'),('Report Counts','Recorded KSI share')])
    p.text('change',('Report Counts','Annual change note'),48,880,1824,56,31,HEAD,bg=PALE)
    p.text('quality',('Coverage','Coverage warning'),48,944,1824,48,22,fill=RUST)
    p.text('definition','KSI = killed or suspected seriously injured, counted once per report. Passengers unavailable. Reported-crash shares are not per-trip risk.\nCounty extracts named 20250802 • Select crash years above; use page tabs to explore context, places and benchmarks.',48,1000,1824,72,19)
    return p


def context():
    p=Page(uid('context'),'Context')
    header(p,'Context',('Conditional Estimates','Context headline'),('Conditional Estimates','Context scope'))
    p.visuals[2]['position']['width']=1160
    p.slicer('population','Analysis Scenarios','Scenario',1264,136,608,default='2020–24 all reports with unique tract',label='Fixed model population')
    p.slicer('family','Comparisons','Family',48,328,1040,112,default='Road user',label='Compare within one family')
    p.text('guide','Conditional odds ratio = association with recorded KSI\nReference group = 1.00; estimates include 95% uncertainty.',1136,328,736,112,23,bg=PALE)
    p.text('charttitle','Compare associations within the selected family',48,456,1040,64,36,HEAD)
    p.chart('odds','Comparisons','Comparison','Conditional Estimates','Conditional odds ratio',48,536,1040,320,tooltips=[('Conditional Estimates','Lower 95% limit'),('Conditional Estimates','Upper 95% limit')])
    p.table('intervals',[('Comparisons','Comparison','Column','Comparison'),('Comparisons','Reference','Column','Reference'),('Conditional Estimates','Conditional odds ratio','Measure','Odds ratio'),('Conditional Estimates','Estimate interval','Measure','95% interval')],1136,456,736,400,size=16)
    p.text('interpretation','Adjustment retains strong pedestrian associations; this does not estimate per-trip risk or a causal effect.',48,880,1824,64,30,HEAD,bg=PALE)
    p.text('quality','Sensitivity checks address the 2024 coding change and known linked outcomes. Neither resolves all selection or measurement bias.',48,960,1824,48,22,fill=RUST)
    p.text('source','Fixed logistic models: road-user group, lighting, reported route and year; tract-clustered uncertainty. References: no non-motorist record, daylight, County, 2020.\nKSI is recorded at report level from linked drivers and non-motorists; passengers are unavailable. Changing the population selects an existing fit.',48,1016,1824,64,18)
    return p


def places():
    p=Page(uid('places'),'Places')
    header(p,'Places','A nearby project is not proof\nthat a priority segment is covered.','Case crash evidence: fixed 2020–2024 • Official delivery context: FY26 Q3, January–March 2026')
    p.visuals[2]['position']['width']=1160
    p.slicer('case','Review Cases','Review Case',1264,136,608,default='RANDOLPH RD',label='Review case')
    p.table('counts',[('Review Cases','Review Case','Column','Review case'),('Review Cases','Case reports','Measure','2020–24 reports'),('Review Cases','Case recorded KSI','Measure','KSI reports'),('Review Cases','Case base rank','Measure','Base rank')],48,328,1824,112,size=16)
    p.map('case_map',48,464,1040,400)
    p.text('applicabilitytitle','Does this status apply to the candidate?',1136,464,736,64,34,HEAD)
    p.text('applicability',('Review Cases','Case applicability'),1136,536,736,104,24,fill=RUST)
    p.text('decisiontitle','Next review decision',1136,648,736,56,32,HEAD)
    p.text('decision',('Review Cases','Case next decision'),1136,720,736,144,24)
    p.text('stage',('Review Cases','Case stage'),48,888,1824,64,28,HEAD,bg=PALE)
    p.text('source','Map markers are public road-reference midpoints, not crashes or official corridor boundaries. Compare full networks on the Network page.\nCase context: County FY26 Q3 Vision Zero progress report, pp. 6, 8–9; FY25 annual report, pp. 24–25. Source links and claim-level limits accompany the dataset.',48,968,1824,96,20)
    return p


def benchmark():
    p=Page(uid('benchmark'),'Benchmark')
    header(p,'Benchmark',('Benchmark Metrics','Benchmark headline'),('Benchmark Metrics','Benchmark scope'))
    p.visuals[2]['position']['width']=1160
    p.slicer('window','Evaluation Periods','Period',1264,136,608,default='2021–2024 pooled backtests',label='Evaluation window')
    p.text('frozen','Development selection is fixed: Poisson • 232 tracts • 2021–2024 backtests • Top-20 capture selects 20 areas each year',48,336,1824,64,24,bg=PALE)
    p.text('scoretitle','Poisson deviance: lower is better',48,424,1040,64,36,HEAD)
    ch=p.chart('scores','Prediction Models','Model','Benchmark Metrics','Benchmark mean deviance',48,504,1040,352,ascending=True,color_measure=('Benchmark Metrics','Model color'),tooltips=[('Benchmark Metrics','Benchmark observed count'),('Benchmark Metrics','Benchmark predicted count')])
    ch['filterConfig']={'filters':[{'name':uid('visiblemodels'),'field':field('Prediction Models','Model Key','Column'),'type':'Categorical','filter':selection('Prediction Models','Model Key',['global_mean','trailing_mean','shrinkage','poisson','boosting']),'howCreated':'User'}]}
    p.table('diagnostics',[('Prediction Models','Model','Column','Model'),('Benchmark Metrics','Benchmark mean absolute error','Measure','MAE'),('Benchmark Metrics','Benchmark total calibration ratio','Measure','Predicted / observed'),('Benchmark Metrics','Benchmark top 20 capture','Measure','Top-20 capture')],1136,424,736,432,size=15)
    p.text('gate','2025 failed gate: 7.5146% of driver records have unknown injury severity (limit 7.1370%).',48,880,1824,64,31,HEAD,fill=RUST,bg=PALE)
    p.text('scope','The 2025 window is a non-comparable later-period stress result. It did not select the model and does not validate a forward forecast.',48,960,1824,48,22,fill=RUST)
    p.text('source','Frozen before 2025 evaluation: three-year lagged KSI/report histories, tract geometry, fixed model candidates and selection criteria. No demographic or equity predictors.\nPooled rows are independently calculated backtest records; annual scores are not averaged in this report. Zero-count diagnostic excluded from the main chart scale.',48,1016,1824,64,18)
    return p


def network():
    p=Page(uid('network'),'Network')
    header(p,'Network',('Network Segments','Network headline'),('Network Segments','Network scope'))
    p.visuals[2]['position']['width']=1160
    p.slicer('layer','Network Layers','Network Layer',1264,136,608,default='Official HIN (2015–19)',label='One source layer at a time')
    p.text('legend','RUST LINES  /  Selected reference network • Use the layer control to compare official historic HIN and the separate project core.',48,336,1824,64,24,bg=PALE)
    p.map('network_map',48,424,1184,472,network=True)
    p.text('sourcetitle','Two different screening populations',1280,424,592,64,34,HEAD)
    p.text('sources','Official HIN: 88 plan-era features from the County layer, based on 2015–19. Its outcome and exclusions differ from this project.\n\nProject core: 464 TIGER pieces using 2020–24 linked recorded KSI reports. 554 of 1,107 assigned KSI reports fall here.',1280,504,592,248,24)
    p.text('stability','The core is 57.6 geometric miles. Tied counts allow 28.1–88.5 miles at the same target; exact membership is uncertain.',1280,776,592,120,24,fill=RUST)
    p.text('decision','Use this map to locate review areas; confirm corridor extent, exposure and project coverage before recommending treatment.',48,920,1824,64,30,HEAD,bg=PALE)
    p.text('source','Official County HIN layer: edited January 2023, retrieved 9 September 2026. Project roads: TIGER/Line 2024; underlying network 43,019 pieces.\nReference lines preserve source vertex order. Seven project KSI reports were not assigned to a network piece. Neither map establishes per-trip risk or treatment benefit.',48,1000,1824,72,19)
    return p


def theme(root):
    content={'name':'Montgomery','dataColors':[RUST,SLATE,NAVY,'#B8C6CC'],
        'textClasses':{key:{'fontFace':HEAD if key in ['title','callout'] else BODY,'fontSize':size,'color':NAVY} for key,size in [('title',24),('callout',32),('header',16),('label',16)]},
        'visualStyles':{'*':{'*':{'border':[{'show':False}],'dropShadow':[{'show':False}],'background':[{'show':False}],'padding':[{'top':0,'bottom':0,'left':0,'right':0}],'visualHeader':[{'show':False}]}}}}
    suffix=hashlib.sha256(json.dumps(content,sort_keys=True).encode()).hexdigest()[:10]
    name='Montgomery-'+suffix+'.json';content['name']=name
    content['$schema']='https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.157.json'
    resources=root/'StaticResources'/'RegisteredResources';resources.mkdir(exist_ok=True)
    (resources/name).write_text(json.dumps(content,indent=2),encoding='utf-8')
    report_path=root/'definition'/'report.json';report=json.loads(report_path.read_text(encoding='utf-8'))
    report['themeCollection']['customTheme']={'name':name,'reportVersionAtImport':copy.deepcopy(report['themeCollection']['baseTheme']['reportVersionAtImport']),'type':'RegisteredResources'}
    report['resourcePackages']=[p for p in report['resourcePackages'] if p['type']!='RegisteredResources']+[{'name':'RegisteredResources','type':'RegisteredResources','items':[{'name':name,'path':name,'type':'CustomTheme'}]}]
    report_path.write_text(json.dumps(report,indent=2),encoding='utf-8')


def build(root):
    root=Path(root);theme(root);pages=[pattern(),context(),network(),places(),benchmark()]
    audit=[p.write(root) for p in pages]
    pages_path=root/'definition'/'pages'/'pages.json';state=json.loads(pages_path.read_text(encoding='utf-8'))
    state.update(pageOrder=[p.name for p in pages],activePageName=pages[0].name);pages_path.write_text(json.dumps(state,indent=2),encoding='utf-8')
    (root.parent/'_brief'/'layout-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    return audit


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report-dir',type=Path,required=True)
    args=p.parse_args();print(json.dumps(build(args.report_dir),indent=2))
