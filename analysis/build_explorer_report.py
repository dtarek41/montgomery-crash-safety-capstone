"""Deterministic PBIR companion for the shared Montgomery explorer model."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
from . import build_powerbi_report as b

ROOT=Path(__file__).resolve().parents[1]
SCAFFOLD=ROOT/'analysis/templates/native-pbir-scaffold'
FONT='Segoe UI'; TEXT='#18323F'; MUTED='#536773'; PALE='#F2F5F7'; BLUE='#27667D'; KSI='#AD442C'
b.BODY=FONT; b.HEAD=FONT; b.NAVY=TEXT; b.SLATE=BLUE; b.RUST=KSI; b.PALE=PALE
L=b.literal; C=b.color; O=b.obj; F=b.field; P=b.proj

def instance(**props):return [{'properties':props,'selector':{'id':'default'}}]

class ExplorerPage(b.Page):
    def __init__(self,label):super().__init__(b.uid('explorer_'+label),label)
    def text(self,name,text,x,y,w,h,size=20,bold=False,fill=TEXT,bg=None):
        if isinstance(text,tuple):
            # A value-only card avoids Desktop's dynamic-text editing underline.
            objects={'value':instance(show=L(True),fontFamily=L(FONT),fontSize=L(size*.75),bold=L(bold),fontColor=C(fill),horizontalAlignment=L('left'),textWrap=L(True)),
                'label':instance(show=L(False)),'outline':instance(show=L(False)),'accentBar':instance(show=L(False)),
                'layout':instance(orientation=L(0),rowCount=L(1),columnCount=L(1),paddingUniform=L(0),paddingIndividual=L(False)),
                'padding':instance(paddingUniform=L(0),paddingIndividual=L(False))}
            return self.add(name,'cardVisual',x,y,w,h,objects,{'Data':{'projections':[P(*text)]}},background=bg)
        v=super().text(name,text,x,y,w,h,size,FONT,fill,bg)
        for paragraph in v['visual']['objects']['general'][0]['properties']['paragraphs']:
            for run in paragraph['textRuns']:run['textStyle']['fontWeight']='600' if bold else '400'
        return v
    def cards(self,measures,x=32,y=200,w=1856,h=120):
        # All sizing is explicit: 48px value + 21px label + 4px gap + 16px
        # total content padding = 89px; each of four cells has >=440px width.
        assert h>=89 and w/len(measures)>=250
        objects={'value':instance(show=L(True),fontFamily=L(FONT),fontSize=L(32),bold=L(False),fontColor=C(TEXT),labelDisplayUnits=L('1'),textWrap=L(False)),
            'label':instance(show=L(True),fontFamily=L(FONT),fontSize=L(14),bold=L(False),fontColor=C(MUTED),textWrap=L(False),position=L('belowValue')),
            'outline':instance(show=L(False)),'accentBar':instance(show=L(False)),
            'layout':instance(orientation=L('0'),rowCount=L(1),columnCount=L(len(measures)),paddingUniform=L(0),paddingIndividual=L(False)),
            'padding':instance(paddingUniform=L(8),paddingIndividual=L(False)),
            'spacing':instance(verticalSpacing=L(4))}
        return self.add('metrics','cardVisual',x,y,w,h,objects,{'Data':{'projections':[P('Selections',m) for m in measures]}},background=PALE)
    def chart(self,*args,**kwargs):
        v=super().chart(*args,**kwargs)
        v['visual']['objects']['dataPoint'][0]['properties']['defaultColor']=C(KSI)
        return v
    def table(self,name,columns,x,y,w,h,size=15,widths=None):
        v=super().table(name,columns,x,y,w,h,size)
        v['visual']['objects']['grid'][0]['properties']['rowPadding']=L(4)
        if widths:
            assert len(widths)==len(columns) and sum(widths)<=w
            v['visual']['objects']['columnHeaders'][0]['properties']['autoSizeColumnWidth']=L(False)
            v['visual']['objects']['columnWidth']=[{'properties':{'value':L(width)},'selector':{'metadata':col[0]+'.'+col[1]}} for col,width in zip(columns,widths)]
        return v
    def network_map(self,x,y,w,h):
        v=super().map('network',x,y,w,h,network=True)
        v['visual']['objects']['mapControls'][0]['properties'].update(autoZoom=L(False),centerLatitude=L(39.139663),centerLongitude=L(-77.208617),zoom=L(9.2))
        v['visual']['query']['queryState']['Tooltips']={'projections':[P('Network Vertices',m) for m in ['Map road','Map KSI','Map meaning']]}
        v['visual']['objects']['pathLayer'][0]['properties']['color']={'solid':{'color':{'expr':F('Network Vertices','Layer color')}}}
        v['filterConfig']={'filters':[{'name':b.uid(self.name+'_visible'),'field':F('Network Vertices','Visible line'),'type':'Advanced','filter':{
            'Version':2,'From':[{'Name':'d','Entity':'Network Vertices','Type':0}],
            'Where':[{'Condition':{'Comparison':{'ComparisonKind':0,'Left':F('d','Visible line',alias=True),'Right':{'Literal':{'Value':'1L'}}}}}]},'howCreated':'User'}]}
        return v

def header(p,title,global_filters=True):
    p.text('title',title,32,24,780,48,30,bold=True)
    nav={'pages':O(showByDefault=L(True),showHiddenPages=L(False),showTooltipPages=L(False)),
        'layout':O(orientation=L(0),rowCount=L(1),columnCount=L(6),cellPadding=L(4)),
        'text':[{'properties':{'show':L(True),'fontFamily':L(FONT),'fontSize':L(15),'fontColor':C(TEXT)},'selector':{'id':state}} for state in ['default','selected','hover']],
        'fill':[{'properties':{'show':L(False)},'selector':{'id':'default'}},{'properties':{'show':L(True),'fillColor':C(PALE)},'selector':{'id':'selected'}}],
        'outline':instance(show=L(False))}
    p.add('navigation','pageNavigator',840,24,1048,48,nav)
    if global_filters:
        p.slicer('release','Selections','Release',32,88,616,96,default='Historical baseline 2020–24',label='Source release')
        p.slicer('period','Selections','Period',672,88,480,96,default='All release years',label='Year window')
        p.slicer('user','Selections','Road User',1176,88,712,96,default='All groups',label='Road-user group')
        for v in p.visuals[-3:]:
            column=v['visual']['query']['queryState']['Values']['projections'][0]['field']['Column']['Property']
            v['visual']['syncGroup']={'groupName':'Explorer '+column,'fieldChanges':True,'filterChanges':True}

def overview():
    p=ExplorerPage('Overview');header(p,'Montgomery crash explorer')
    p.cards(['Reports','Recorded KSI','Recorded KSI share','Unknown injury share'])
    p.text('map_title','County road network',32,336,600,40,24,bold=True)
    p.text('map_caption','Select a source layer to compare geographic coverage.',32,384,600,32,18,fill=MUTED)
    p.slicer('layer','Map Layers','Layer',680,336,472,80,default='Project observed screen',label='Map layer')
    p.network_map(32,432,1120,520)
    p.text('annual_title',('Selections','Annual context'),1192,336,696,40,24,bold=True)
    p.chart('annual','Years','Year Label','Year Groups','Group KSI',1192,384,696,244,vertical=True,tooltips=[('Year Groups','Group reports'),('Year Groups','Group KSI share')])
    p.text('users_title','KSI share within each road-user group',1192,648,696,40,24,bold=True)
    p.chart('users','Year Groups','Road User','Year Groups','Group KSI share',1192,696,696,256,tooltips=[('Year Groups','Group reports'),('Year Groups','Group KSI')])
    p.text('screen_summary',('Selections','Screen summary'),32,976,1120,40,20,bold=True)
    p.text('screen_ties',('Selections','Screen tie note'),32,1024,1120,40,17,fill=MUTED)
    p.text('definition','* Current-year totals are partial and provisional.\nKSI = recorded death or suspected serious injury in a report.\nReport shares are not per-trip risk; passengers unavailable.',1192,976,696,88,17,fill=MUTED)
    return p

def network():
    p=ExplorerPage('Network');header(p,'Explore the road network')
    p.cards(['Assigned KSI','Screen pieces','Screen mileage','Screen captured KSI'])
    p.text('map_title','Observed burden and official HIN',32,336,600,40,24,bold=True)
    p.text('map_caption','Public reference lines; no individual crash locations.',32,384,600,32,18,fill=MUTED)
    p.slicer('layer','Map Layers','Layer',680,336,472,80,default='Project observed screen',label='Map layer')
    p.network_map(32,432,1120,520)
    p.text('pieces_title','Pieces in the selected 50% screen',1192,336,696,40,24,bold=True)
    p.text('pieces_note','Sort a column to inspect counts. Rows are road pieces.',1192,384,696,32,18,fill=MUTED)
    v=p.table('pieces',[('Screen Pieces','Road','Column','Road'),('Screen Pieces','Piece ID','Column','Piece ID'),('Screen Pieces','Piece KSI','Measure','KSI'),('Screen Pieces','Piece reports','Measure','Reports')],1192,432,696,520,14)
    v['visual']['query']['sortDefinition']={'sort':[{'field':F('Screen Pieces','Piece KSI'),'direction':'Descending'}],'isDefaultSort':True}
    p.text('tie_note',('Selections','Screen tie note'),32,976,1120,72,19,fill=MUTED)
    p.text('meaning','Official HIN is a fixed 2015–19 source: 88 reference features.\nThe project screen follows selected recorded KSI, not future risk.',1192,976,696,72,18,fill=MUTED)
    return p

def patterns():
    p=ExplorerPage('Patterns');header(p,'Explore recorded crash timing')
    p.cards(['Reports','Recorded KSI','Recorded KSI share','Unknown injury share'])
    p.text('scope','Recorded KSI by local weekday and clock hour',32,336,1280,40,25,bold=True)
    p.text('month_scope','Month filters this page’s time visuals. The four scope metrics above retain the selected year window.',32,384,1280,40,19,fill=MUTED)
    p.slicer('month','Months','Month',1440,336,448,88,single=False,label='Month · time visuals only')
    q={'Rows':{'projections':[P('Weekdays','Weekday','Column')]},'Columns':{'projections':[P('Hours','Hour','Column')]},'Values':{'projections':[P('Time Patterns','Pattern KSI')]}}
    objects={'rowHeaders':O(fontFamily=L(FONT),fontSize=L(13),fontColor=C(TEXT),stepped=L(False),wordWrap=L(False),showExpandCollapseButtons=L(False)),
        'columnHeaders':O(fontFamily=L(FONT),fontSize=L(14),fontColor=C(TEXT),wordWrap=L(False)),
        'values':O(fontFamily=L(FONT),fontSize=L(13),fontColorPrimary=C(TEXT),fontColorSecondary=C(TEXT),wordWrap=L(False)),
        'grid':O(gridVertical=L(False),gridHorizontal=L(False),rowPadding=L(2)),
        'subTotals':O(rowSubtotals=L(False),columnSubtotals=L(False))}
    objects['columnWidth']=[{'properties':{'value':L(64)},'selector':{'metadata':'Time Patterns.Pattern KSI'}},{'properties':{'value':L(96)},'selector':{'metadata':'Weekdays.Weekday'}}]
    # Light-to-medium blue keeps dark labels legible throughout the scale.
    gradient={'linearGradient2':{'min':{'color':{'Literal':{'Value':"'#F2F5F7'"}}},'max':{'color':{'Literal':{'Value':"'#A4C5D4'"}}},'nullColoringStrategy':{'strategy':{'Literal':{'Value':"'noColor'"}}}}}
    expression={'FillRule':{'Input':{'SelectRef':{'ExpressionName':'Time Patterns.Pattern KSI'}},'FillRule':gradient}}
    objects['values'].append({'properties':{'backColor':{'solid':{'color':{'expr':expression}}}},'selector':{'data':[{'dataViewWildcard':{'matchingOption':1}}],'metadata':'Time Patterns.Pattern KSI'}})
    p.add('hour_matrix','pivotTable',32,456,1856,288,objects,q)
    p.text('month_title','Recorded KSI by month',32,768,1120,40,24,bold=True)
    p.chart('months','Months','Month','Time Patterns','Pattern KSI',32,816,1120,224,vertical=True,tooltips=[('Time Patterns','Pattern reports')])
    p.text('guide','Read the counts in context',1200,768,688,40,24,bold=True)
    p.text('limitations','Hour 0 means midnight to 00:59. Weekdays follow the source local calendar.\n\nThese patterns describe reported-crash frequency. They do not measure traffic exposure, per-trip risk or a causal effect.\n\nNo public data table connects month, weekday or hour to a road piece.',1200,824,688,224,20,fill=MUTED)
    return p

def associations():
    p=ExplorerPage('Associations');header(p,'Explore diagnostic associations',False)
    p.slicer('population','Analysis Scenarios','Scenario',32,88,1104,96,default='2020–24 all reports with unique tract',label='Fixed historical analysis population')
    p.slicer('family','Comparisons','Family',1160,88,728,96,default='Road user',label='Comparison family')
    p.text('scope','Historical diagnostic analysis · 2020–2024',32,216,1856,48,28,bold=True,bg=PALE)
    p.text('scope_detail','Changing these controls selects an existing fitted analysis. Dashboard release and period filters do not refit these estimates.',32,272,1856,48,21,fill=MUTED)
    p.text('odds_title','Conditional odds ratio',32,352,888,40,24,bold=True)
    p.text('interval_title','Reference groups and uncertainty',968,352,920,40,24,bold=True)
    p.chart('odds','Comparisons','Comparison','Conditional Estimates','Conditional odds ratio',32,424,888,480,tooltips=[('Conditional Estimates','Lower 95% limit'),('Conditional Estimates','Upper 95% limit')])
    p.table('intervals',[('Comparisons','Comparison','Column','Comparison'),('Comparisons','Reference','Column','Reference'),('Conditional Estimates','Conditional odds ratio','Measure','Odds ratio'),('Conditional Estimates','Estimate interval','Measure','95% interval')],968,424,920,480,16)
    p.text('interpretation','Associations help identify review questions. They do not establish causes or per-trip risk.',32,936,1856,48,25,bold=True)
    p.text('method','Logistic models include road-user group, lighting, reported route and year, with tract-clustered uncertainty.\nSensitivity populations address the 2024 coding change and known linked outcomes; selection and measurement limitations remain.',32,1000,1856,64,19,fill=MUTED)
    return p

def sites():
    p=ExplorerPage('Site review');header(p,'Review evidence before treatment',False)
    p.slicer('case','Review Cases','Review Case',32,88,736,96,default='BEL PRE RD',label='Historical review case')
    p.text('scope','Crash evidence: 2020–24\nDelivery context: FY26 Q3, January–March 2026',816,96,1072,80,23,fill=MUTED)
    p.table('case_counts',[('Review Cases','Review Case','Column','Reference road'),('Review Cases','Case reports','Measure','Reports'),('Review Cases','Case recorded KSI','Measure','Recorded KSI'),('Review Cases','Base Rank','Column','Base policy rank')],32,224,1856,144,20)
    p.text('status_title','Documented delivery context',32,416,888,40,25,bold=True)
    p.table('status',[('Review Cases','Recorded Stage','Column','Recorded stage'),('Review Cases','Applicability','Column','Applicability limit')],32,488,888,304,19,widths=[410,454])
    p.text('decision_title','Next review decision',968,416,920,40,25,bold=True)
    p.table('next_decision',[('Review Cases','Next Decision','Column','Action to verify'),('Review Cases','Documented Gate','Column','Evidence boundary')],968,488,920,304,19,widths=[552,344])
    p.text('source_title','Source-grounded case evidence',32,824,1856,40,24,bold=True)
    p.table('evidence',[('Delivery Evidence','Source Period','Column','Source period'),('Delivery Evidence','Documented Fact','Column','Documented fact'),('Delivery Evidence','Interpretation Limit','Column','Limit')],32,888,1856,176,15,widths=[264,864,700])
    return p

def methods():
    p=ExplorerPage('Methods');header(p,'Source coverage and interpretation')
    p.cards(['Reports','Recorded KSI','Driver records','Unknown driver injuries'])
    p.text('definitions_title','What the measures mean',32,352,888,40,25,bold=True)
    p.text('definitions','Reports: unique incident reports in the selected scope.\n\nRecorded KSI: at least one linked driver or non-motorist recorded killed or suspected seriously injured. Passenger outcomes are unavailable.\n\nRoad screen: smallest deterministic prefix capturing at least half of assigned recorded KSI, sorted by KSI then road-piece ID. Cutoff ties make exact membership uncertain.\n\nRoad geography uses public TIGER reference pieces. Nearest matching uses a 150 m limit. Official HIN is a separate fixed 2015–19 population.',32,424,888,472,22)
    p.text('coverage_title','Driver-injury completeness by year',968,352,920,40,25,bold=True)
    p.table('coverage',[('Years','Year Label','Column','Year'),('Year Coverage','Year driver records','Measure','Driver records'),('Year Coverage','Year unknown injuries','Measure','Unknown injuries'),('Year Coverage','Year unknown share','Measure','Unknown share')],968,424,920,304,16,widths=[112,264,264,256])
    p.text('coverage_note','Source coding changed in 2024. Unknown injury shares are coverage measures, not evidence that severe harm fell. Counts can be revised in later source releases.',968,760,920,112,22,fill=MUTED)
    p.text('source_stamp',('Selections','Source stamp'),32,936,1856,40,20,bold=True)
    p.text('release_identifier',('Selections','Release identifier'),32,984,1856,32,18,fill=MUTED)
    p.text('refresh_note','The HTML companion receives validated weekly repository updates. This native project embeds a dated snapshot; Desktop Refresh reloads that same snapshot.',32,1028,1856,40,17,fill=MUTED)
    return p

def scaffold(output):
    output=Path(output);root=output/'Montgomery.Report';source=SCAFFOLD/'Montgomery.Report'
    (root/'definition/pages').mkdir(parents=True,exist_ok=True)
    for relative in ['.platform','definition.pbir','definition/version.json','definition/report.json','definition/pages/pages.json']:
        path=source/relative
        if path.exists():shutil.copyfile(path,root/relative)
    shutil.copytree(source/'StaticResources/SharedResources',root/'StaticResources/SharedResources',dirs_exist_ok=True)
    shutil.copyfile(SCAFFOLD/'Montgomery.pbip',output/'Montgomery.pbip')
    b.theme(root)
    return root

def build(output,prototype=False):
    root=scaffold(output);pages=[overview()] if prototype else [overview(),network(),patterns(),associations(),sites(),methods()];audit=[p.write(root) for p in pages]
    path=root/'definition/pages/pages.json';state=json.loads(path.read_text());state.update(pageOrder=[p.name for p in pages],activePageName=pages[0].name)
    path.write_text(json.dumps(state,indent=2),encoding='utf8')
    (root.parent/'layout-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
    return audit

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--prototype',action='store_true')
    args=parser.parse_args();print(json.dumps(build(args.output,args.prototype),indent=2))
