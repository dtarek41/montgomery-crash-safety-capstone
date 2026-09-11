"""Approved navy/ivory report, authored as native PBIR visuals.

The two-page proof is rendered and exercised before expanding native pages.
Decorative panel backgrounds intentionally contain editable native visuals.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
from . import build_powerbi_report as b
from . import build_explorer_report as old

ROOT=Path(__file__).resolve().parents[1]
NAVY='#213547'; DEEP='#152938'; IVORY='#F5F1E9'; WHITE='#FFFCF6'; GOLD='#C5A36A'
INK='#253849'; MUTED='#5C6870'; KSI='#A4443F'; BLUE='#244C70'; TEAL='#246D72'
FONT='Segoe UI'; HEAD='Georgia'
L=b.literal; C=b.color; O=b.obj; F=b.field; P=b.proj
I=old.instance
b.BODY=FONT;b.HEAD=HEAD;b.NAVY=INK;b.SLATE=BLUE;b.RUST=KSI;b.PALE=IVORY;b.WHITE=WHITE
old.TEXT=INK;old.FONT=FONT;old.PALE=IVORY;old.KSI=KSI;old.MUTED=MUTED


class Page(old.ExplorerPage):
    def __init__(self,label):
        super().__init__(label);self.name=b.uid('approved_'+label);self.decorative=set()
    def text(self,name,text,x,y,w,h,size=20,bold=False,fill=INK,bg=None):
        if isinstance(text,str):h=max(h,math.ceil(size*1.6*(text.count('\n')+1)+8))
        v=super().text(name,text,x,y,w,h,size,bold,fill,bg)
        if isinstance(text,tuple):
            v['visual']['objects']['fillCustom']=I(show=L(False),transparency=L(100))
            v['visual']['objects']['value'][0]['properties']['labelDisplayUnits']=L('1')
        else:
            v['visual']['objects']['text']=O(fontSize=L(size*.75),fontFamily=L(FONT),color=C(fill))
        return v
    def backdrop(self,name,x,y,w,h,fill=WHITE,radius=7):
        v=self.add(name,'textbox',x,y,w,h,{'general':O(paragraphs=[])},background=fill)
        v['visual']['visualContainerObjects']['border']=O(show=L(False),radius=L(radius))
        self.decorative.add(v['name']);return v
    def panel(self,name,title,x,y,w,h,dark=False):
        self.backdrop(name+'_body',x,y,w,h,NAVY if dark else WHITE)
        self.backdrop(name+'_head',x,y,w,46,NAVY)
        self.text(name+'_title',title,x+16,y+10,w-32,28,17,bold=True,fill=WHITE)
    def image(self,name,file,x,y,w,h,decorative=False):
        v=self.add(name,'image',x,y,w,h,{'general':O(imageUrl={'expr':{'ResourcePackageItem':{'PackageName':'RegisteredResources','PackageType':1,'ItemName':file}}})})
        if decorative:self.decorative.add(v['name'])
        return v
    def chart(self,*args,**kwargs):
        v=super().chart(*args,**kwargs)
        v['visual']['visualContainerObjects']=b.chrome(WHITE,2)
        for obj in ['categoryAxis','labels']:
            v['visual']['objects'][obj][0]['properties']['fontSize']=L(12)
        v['visual']['objects']['dataPoint'][0]['properties']['defaultColor']=C(KSI)
        return v
    def slicer(self,*args,**kwargs):
        v=super().slicer(*args,**kwargs)
        v['visual']['objects']['header'][0]['properties']['textSize']=L(11)
        v['visual']['objects']['items'][0]['properties']['textSize']=L(12)
        v['visual']['visualContainerObjects']=b.chrome(WHITE,8)
        return v
    def metric(self,name,table,measure,label,note,x,y,w):
        self.backdrop(name+'_tile',x,y,w,136)
        self.text(name+'_label',label,x+18,y+12,w-36,30,16,bold=True)
        self.text(name+'_value',(table,measure),x+18,y+49,w-36,45,38,fill=KSI if 'KSI' in label else INK)
        self.text(name+'_note',note,x+18,y+101,w-36,27,12,fill=MUTED)
    def write(self,root):
        path=root/'definition/pages'/self.name;path.mkdir(parents=True,exist_ok=True)
        interactions=[]
        for source in self.visuals:
            if source['visual']['visualType'] not in ['slicer','advancedSlicerVisual','pageNavigator','textbox','image']:
                interactions.extend({'source':source['name'],'target':target['name'],'type':'NoFilter'} for target in self.visuals if source['name']!=target['name'])
        page={'$schema':b.SCHEMA+'page/2.1.0/schema.json','name':self.name,'displayName':self.label,
              'displayOption':'FitToPage','height':1080,'width':1920,'objects':{'background':O(color=C(NAVY),transparency=L(0))},'visualInteractions':interactions}
        occupied=[]
        for v in self.visuals:
            p=v['position']
            if p['x']<0 or p['y']<0 or p['x']+p['width']>1920 or p['y']+p['height']>1080:raise ValueError('Native visual outside canvas.')
            if v['name'] not in self.decorative:
                for prior in occupied:
                    q=prior['position']
                    if not(p['x']+p['width']<=q['x'] or q['x']+q['width']<=p['x'] or p['y']+p['height']<=q['y'] or q['y']+q['height']<=p['y']):
                        raise ValueError('Unintended content overlap: '+v['name']+' / '+prior['name'])
                occupied.append(v)
        # Validate the entire layout before replacing any existing page files.
        (path/'page.json').write_text(json.dumps(page,indent=2),encoding='utf-8')
        for v in self.visuals:
            vp=path/'visuals'/v['name'];vp.mkdir(parents=True,exist_ok=True)
            (vp/'visual.json').write_text(json.dumps(v,indent=2),encoding='utf-8')
        return {'page':self.label,'id':self.name,'visuals':len(self.visuals),'native_content_visuals':len(occupied),'intentional_backgrounds':len(self.decorative)}


def header(p,title):
    p.image('road_banner','approved-banner-20260910.svg',650,0,1250,146,True)
    p.image('logo','approved-logo-20260910.svg',26,24,90,42)
    p.text('brand','MONTGOMERY',26,66,178,32,19,bold=True,fill=WHITE)
    p.text('brand_small','ROAD SAFETY',26,112,174,20,12,fill=GOLD)
    p.text('eyebrow','EVIDENCE FOR SAFER STREETS',236,24,500,24,13,fill=GOLD)
    v=p.text('title',title,236,56,500,52,30,fill=WHITE)
    for run in v['visual']['objects']['general'][0]['properties']['paragraphs'][0]['textRuns']:run['textStyle']['fontFamily']=HEAD
    p.text('subheading','Explore the detail. Prioritize review.',236,115,500,23,13,fill=GOLD)
    for name,col,x,w,default,label in [('release','Release',764,426,'Latest source 2020–2026 · 2026 partial','Source release'),
        ('period','Period',1206,290,'All release years','Year window'),('user','Road User',1512,362,'All groups','Road users')]:
        v=p.slicer(name,'Selections',col,x,36,w,88,default=default,label=label)
        v['visual']['syncGroup']={'groupName':'Approved '+col,'fieldChanges':True,'filterChanges':True}
    p.text('explore','EXPLORE THE EVIDENCE',26,171,176,28,12,fill=GOLD)
    nav={'pages':O(showByDefault=L(True),showHiddenPages=L(False),showTooltipPages=L(False)),
         'layout':O(orientation=L(1),rowCount=L(8),columnCount=L(1),cellPadding=L(7)),
         'text':[{'properties':{'show':L(True),'fontFamily':L(FONT),'fontSize':L(11),'fontColor':C(WHITE),'horizontalAlignment':L('left')},'selector':{'id':s}} for s in ['default','hover','selected']],
         'fill':[{'properties':{'show':L(True),'fillColor':C('#35516A' if s=='selected' else NAVY)},'selector':{'id':s}} for s in ['default','hover','selected']],
         'outline':I(show=L(False))}
    for key in ['text','fill','outline']:
        nav[key].insert(0,{'properties':dict(nav[key][0]['properties'])})
    p.add('navigation','pageNavigator',14,218,190,548,nav)
    p.text('native_status','LOCAL NATIVE REPORT',26,808,176,32,12,fill=GOLD)
    p.text('native_note','Dated local data.\nRefresh reloads\nthe same snapshot.',26,852,176,96,14,fill=WHITE)
    p.text('native_limit','Current year is partial.\nNo passenger\noutcome records.',26,964,176,96,14,fill='#D2DEE4')
    p.backdrop('canvas',212,146,1686,882,IVORY,12)
    p.text('scope_title',p.label,236,165,550,32,21,bold=True)
    p.text('scope',('Selections','Selected scope'),236,211,1638,28,15,fill=MUTED)
    p.text('footer','MONTGOMERY COUNTY CRASH EXPLORER',236,1042,580,25,13,fill=GOLD)
    p.text('footer_source',('Selections','Source stamp'),856,1042,1018,25,12,fill=WHITE)


def global_metrics(p):
    specs=[('Reports','Crash reports','Unique recorded incidents'),('Recorded KSI','Recorded KSI reports','Fatal or suspected serious injury'),
           ('Recorded KSI share','Recorded KSI share','Within reports, not travel risk'),('Screen mileage','50% screen miles','Deterministic road-piece ranking'),
           ('Unknown injury share','Unknown driver injuries','Share of linked driver records')]
    for i,(measure,label,note) in enumerate(specs):p.metric('kpi'+str(i),'Selections',measure,label,note,236+i*328,248,312)


def restrict(v,table,column,values):
    v['filterConfig']={'filters':[{'name':b.uid(v['name']+'_scope'),'field':F(table,column,'Column'),'type':'Categorical',
        'filter':b.selection(table,column,values),'howCreated':'User'}]}
    return v


def heat(p,name,x,y,w,h,compact=False):
    metric='Pattern reports' if compact else 'Selected time count';col='Two Hour Bin' if compact else 'Hour'
    q={'Rows':{'projections':[P('Weekdays','Weekday','Column')]},'Columns':{'projections':[P('Hours',col,'Column')]},'Values':{'projections':[P('Time Patterns',metric)]}}
    font=9
    objects={'rowHeaders':O(fontFamily=L(FONT),fontSize=L(font),fontColor=C(INK),stepped=L(False),wordWrap=L(False),showExpandCollapseButtons=L(False)),
        'columnHeaders':O(fontFamily=L(FONT),fontSize=L(font),fontColor=C(INK),wordWrap=L(False)),
        'values':O(fontFamily=L(FONT),fontSize=L(font),fontColorPrimary=C(INK),fontColorSecondary=C(INK),wordWrap=L(False)),
        'grid':O(gridVertical=L(False),gridHorizontal=L(False),rowPadding=L(1)),
        'subTotals':O(rowSubtotals=L(False),columnSubtotals=L(False))}
    objects['columnWidth']=[{'properties':{'value':L(40 if compact else 48)},'selector':{'metadata':'Time Patterns.'+metric}},{'properties':{'value':L(50 if compact else 66)},'selector':{'metadata':'Weekdays.Weekday'}}]
    gradient={'linearGradient2':{'min':{'color':{'Literal':{'Value':"'#F5F1E9'"}}},'max':{'color':{'Literal':{'Value':"'#A4C5D4'"}}},'nullColoringStrategy':{'strategy':{'Literal':{'Value':"'noColor'"}}}}}
    expr={'FillRule':{'Input':{'SelectRef':{'ExpressionName':'Time Patterns.'+metric}},'FillRule':gradient}}
    objects['values'].append({'properties':{'backColor':{'solid':{'color':{'expr':expr}}}},'selector':{'data':[{'dataViewWildcard':{'matchingOption':1}}],'metadata':'Time Patterns.'+metric}})
    return p.add(name,'pivotTable',x,y,w,h,objects,q)


def overview():
    p=Page('Overview');header(p,'Road Safety Overview');global_metrics(p)
    p.panel('map','COUNTY ROAD NETWORK',236,404,620,352)
    p.slicer('map_layer','Map Layers','Layer',254,462,584,76,default='Project observed screen',label='Source layer')
    p.network_map(254,548,584,190)
    p.panel('annual','RECORDED SEVERE OUTCOMES',876,404,620,352)
    p.text('annual_scope','KSI reports by year • current year marked *',894,464,584,28,15,fill=MUTED)
    p.chart('annual','Years','Year Label','Year Groups','Group KSI',894,510,584,228,vertical=True,tooltips=[('Year Groups','Group reports'),('Year Groups','Group KSI share')])
    p.panel('insights','WHAT DESERVES ATTENTION',1516,404,358,596,True)
    p.text('insight1','Recorded harm',1534,469,322,31,20,bold=True,fill=GOLD)
    p.text('insight1body','The severe-outcome count includes a report once when at least one linked driver or non-motorist has recorded KSI.',1534,512,322,130,18,fill=WHITE)
    p.text('insight2','A review screen',1534,666,322,31,20,bold=True,fill=GOLD)
    p.text('insight2body',('Selections','Screen summary'),1534,712,322,85,18,fill=WHITE)
    p.text('insight3','Evidence limits',1534,821,322,31,20,bold=True,fill=GOLD)
    p.text('insight3body','A partial-year total is not a full-year comparison. Unknown injuries remain visible. Counts do not measure per-trip risk.',1534,867,322,116,17,fill=WHITE)
    p.panel('users','WITHIN-GROUP KSI REPORT SHARE',236,776,620,224)
    p.chart('users','Year Groups','Road User','Year Groups','Group KSI share',254,836,584,146,tooltips=[('Year Groups','Group reports'),('Year Groups','Group KSI')])
    p.panel('coverage','TWO-HOUR BLOCKS · 00 = 00:00–01:59',876,776,620,224)
    heat(p,'overview_heat',894,833,584,151,True)
    return p


def vehicles():
    p=Page('Vehicles & first impact');header(p,'Vehicles & First Impact')
    specs=[('Vehicle Impact','Impact reports','Related crash reports','All reports, or a matching linked vehicle'),('Vehicle Impact','Impact KSI','Related KSI reports','Each report counted once'),
           ('Vehicle Impact','Impact KSI share','Related KSI share','Within selected reports'),('Vehicle Impact','Driver vehicles','Driver vehicles','Unique linked vehicle records'),
           ('Vehicle Impact','Global mappable share','Impact mapped','All linked driver vehicles in scope')]
    for i,(table,measure,label,note) in enumerate(specs):p.metric('kpi'+str(i),table,measure,label,note,236+i*328,248,312)
    p.panel('impact','FIRST IMPACT LOCATION',236,404,620,596)
    p.text('car_instruction','Choose a first-impact region using the native buttons.',254,464,584,30,16,fill=MUTED)
    p.image('car','approved-car-20260910.svg',270,508,280,320)
    obj={'selection':O(singleSelect=L(True),strictSingleSelect=L(True),selectAllCheckboxEnabled=L(False)),
         'general':O(filter={'filter':b.selection('Impact Regions','Region Label',['All locations'])}),
         'layout':O(orientation=L('1'),rowCount=L(10),columnCount=L(1),cellPadding=L(5),style=L('Cards')),
         'value':[{'properties':{'show':L(True),'fontFamily':L(FONT),'fontSize':L(11),'fontColor':C(WHITE if s=='selected' else INK),'textWrap':L(False)},'selector':{'id':s}} for s in ['default','hover','selected']],
         'fillCustom':[{'properties':{'show':L(True),'fillColor':C(NAVY if s=='selected' else '#EEE7D9')},'selector':{'id':s}} for s in ['default','hover','selected']],
         'outline':I(show=L(False)),'shapeCustomRectangle':I(tileShape=L('rectangleRounded'),rectangleRoundedCurve=L(5))}
    p.add('impact_selector','advancedSlicerVisual',566,508,268,418,obj,{'Values':{'projections':[P('Impact Regions','Region Label','Column')]}})
    p.text('orientation','Front faces upward. Left / right follow the driver. Special and unknown impact values stay separate.',254,935,584,60,14,fill=MUTED)
    p.panel('damage','SELECTED VEHICLE DETAIL',876,404,620,596)
    p.text('damage_scope','Damage extent • driver-vehicle records',894,464,584,28,15,fill=MUTED)
    p.chart('damage','Vehicle Damage','Damage','Vehicle Damage','Damage vehicles',894,514,584,260)
    p.text('vehicle_trend_title','Related KSI reports by year',894,791,584,28,16,bold=True)
    p.chart('vehicle_trend','Vehicle Impact','Year','Vehicle Impact','Impact KSI',894,838,584,144,vertical=True)
    p.panel('meaning','READ THIS SELECTION',1516,404,358,596,True)
    p.text('grain_title','Two counting units',1534,470,322,31,20,bold=True,fill=GOLD)
    p.text('grain','All locations includes all crash reports, even without linked drivers. A named region includes reports with any matching driver vehicle. Damage bars count vehicles.',1534,518,322,160,18,fill=WHITE)
    p.text('overlap_title','Regions can overlap',1534,703,322,31,20,bold=True,fill=GOLD)
    p.text('overlap','One crash can involve vehicles struck in different regions. Do not add regional report counts. Vehicle counts partition across regions.',1534,750,322,126,18,fill=WHITE)
    p.text('detail_status',('Selections','Detail status'),1534,902,322,83,15,fill=GOLD)
    return p


def trends():
    p=Page('Trends & seasonality');header(p,'Trends & Seasonality');global_metrics(p)
    p.slicer('month','Months','Month',236,405,360,84,single=False,label='Month · time views only')
    p.slicer('time_measure','Time Measure','Measure',612,405,430,84,default='Crash reports',label='Local time measure')
    p.text('local_note','Month choices filter time visuals. The common-window comparison remains fixed to its labelled months.',1066,417,808,61,17,fill=MUTED)
    p.panel('monthly','MONTHLY RECORDED COUNTS',236,510,620,242)
    v=p.chart('month_chart','Months','Month','Time Patterns','Selected time count',254,565,584,169,vertical=True)
    v['visual']['objects']['dataPoint'][0]['properties']['defaultColor']=C(BLUE)
    p.panel('matched','COMMON COMPLETE-MONTH WINDOW',876,510,998,242)
    p.text('matched_label',('Selections','Comparison window'),894,565,962,42,16)
    p.table('matched_table',[('Matched Windows','Year','Column','Year'),('Matched Windows','Comparable reports','Measure','Reports'),('Matched Windows','Comparable KSI','Measure','KSI reports'),('Matched Windows','Comparable KSI share','Measure','KSI share')],894,615,962,119,12,widths=[160,250,250,260])
    p.text('time_coverage',('Selections','Time coverage'),254,755,1602,44,15,fill=MUTED)
    p.panel('time','WEEKDAY AND LOCAL HOUR',236,808,1638,220)
    heat(p,'time_heat',254,861,1602,151)
    return p


def people():
    p=Page('People & road users');header(p,'People & Road Users')
    specs=[('People Detail','Recorded people','Recorded people','Drivers and non-motorists'),('People Detail','KSI people','Recorded KSI people','People with fatal / serious injury'),
           ('People Detail','KSI person share','KSI person share','Share of recorded people'),('People Detail','Unknown people','Unknown injury people','Unknown is retained'),('Selections','Reports','Global crash reports','Ignores the local lighting choice')]
    for i,(t,m,label,note) in enumerate(specs):p.metric('kpi'+str(i),t,m,label,note,236+i*328,248,312)
    p.slicer('person_light','People Detail','Light',236,404,620,84,single=False,label='Lighting · person views only')
    p.text('people_scope','Person type and injury share this lighting filter. Report involvement below retains the global scope.',876,415,998,66,17,fill=MUTED)
    p.panel('types','RECORDED PERSON TYPE',236,510,620,244);p.chart('types','People Detail','Person Type','People Detail','Recorded people',254,571,584,165)
    p.panel('injury','RECORDED PERSON INJURY',876,510,620,244);p.chart('injury','People Detail','Injury Label','People Detail','Recorded people',894,571,584,165)
    p.panel('meaning','PEOPLE AND REPORTS',1516,510,358,490,True)
    p.text('people_meaning','Several people can be linked to one crash. Person KSI totals use a person denominator.\n\nThe source contains drivers and non-motorists. Passenger outcomes are unavailable.',1534,578,322,221,18,fill=WHITE)
    p.text('injury_codes','Unknown injury stays separate from no apparent injury. Classifications reflect the recorded source.',1534,827,322,150,17,fill=GOLD)
    p.panel('involvement','MUTUALLY EXCLUSIVE REPORT INVOLVEMENT',236,774,1260,226)
    p.table('groups',[('Year Groups','Road User','Column','Road-user group'),('Year Groups','Group reports','Measure','Reports'),('Year Groups','Group KSI','Measure','KSI reports'),('Year Groups','Group KSI share','Measure','KSI share')],254,830,1224,152,12,widths=[530,220,220,220])
    return p


def context_table(p,name,dimension,x,y,w,h):
    v=p.table(name,[('Context Counts','Category','Column','Recorded category'),('Context Counts','Context reports','Measure','Reports'),('Context Counts','Context KSI','Measure','KSI reports'),('Context Counts','Context KSI share','Measure','KSI share')],x,y,w,h,12,widths=[w*.46,w*.18,w*.18,w*.17])
    v['visual']['objects']['grid'][0]['properties']['rowPadding']=L(2)
    if dimension:restrict(v,'Context Dimensions','Dimension',[dimension])
    return v


def circumstances():
    p=Page('Circumstances');header(p,'Crash Circumstances');global_metrics(p)
    v=p.slicer('circumstance','Context Dimensions','Dimension Label',236,404,520,84,default='Recorded substance',label='Recorded circumstance · one dimension')
    restrict(v,'Context Dimensions','Dimension',['drivers_substance_status','drivers_distraction_status'])
    v=p.slicer('status','Context Counts','Category',776,404,530,84,single=False,label='Status · these comparisons only')
    restrict(v,'Context Counts','Category',['None recorded','Recorded involvement','Unknown'])
    p.slicer('context_measure','Context Measure','Measure',1326,404,548,84,default='Crash reports',label='Count measure')
    p.panel('counts','RECORDED STATUS COUNTS',236,508,620,280)
    v=p.chart('status_counts','Context Counts','Category','Context Counts','Selected context count',254,570,584,200)
    v['visual']['objects']['dataPoint'][0]['properties']['defaultColor']=C(BLUE)
    p.panel('shares','WITHIN-STATUS KSI SHARE',876,508,620,280)
    p.chart('status_share','Context Counts','Category','Context Counts','Context KSI share',894,570,584,200,tooltips=[('Context Counts','Context reports'),('Context Counts','Context KSI')])
    p.panel('meaning','RECORDING AND COVERAGE',1516,508,358,494,True)
    p.text('unknown_label','UNKNOWN STATUS REPORTS',1534,568,322,33,15,fill=GOLD)
    p.text('unknown_count',('Context Counts','Context unknown reports'),1534,612,322,46,30,fill=WHITE)
    p.text('meaning1','Unknown remains visible for this dimension, even when a status is selected. None recorded stays separate.',1534,674,322,118,17,fill=WHITE)
    p.text('meaning2','Independent dimensions do not show joint overlap. Officer-recorded involvement does not establish cause.',1534,812,322,110,17,fill=WHITE)
    p.text('detail_status',('Selections','Detail status'),1534,939,322,48,13,fill=GOLD)
    p.panel('exact','SELECTED COUNTS AND DENOMINATORS',236,808,1260,194)
    context_table(p,'exact',None,254,865,1224,118)
    return p


def environment():
    p=Page('Road & environment');header(p,'Road & Environment');global_metrics(p)
    v=p.slicer('condition','Context Dimensions','Dimension Label',236,404,620,86,default='Lighting',label='Condition · one dimension')
    restrict(v,'Context Dimensions','Dimension',['light','weather','surface_condition','traffic_control','intersection_type','route_type'])
    p.slicer('category','Context Counts','Category',876,404,620,86,single=False,label='Category · this page only')
    p.panel('categories','RECORDED CATEGORY COUNTS',236,512,1016,488);context_table(p,'context',None,254,577,980,405)
    p.panel('shares','WITHIN-CATEGORY KSI SHARE',1272,512,602,488)
    p.chart('category_share','Context Counts','Category','Context Counts','Context KSI share',1290,580,566,308,tooltips=[('Context Counts','Context reports'),('Context Counts','Context KSI')])
    p.text('share_note','Counts and denominators remain visible. Differences do not establish exposure-adjusted risk or cause.',1290,915,566,70,17,fill=MUTED)
    p.text('environment_status',('Selections','Detail status'),1516,415,358,70,15,fill=MUTED)
    return p


def network():
    p=Page('Network & site review');header(p,'Network & Site Review');global_metrics(p)
    p.panel('network','OBSERVED SCREEN AND OFFICIAL HIN',236,404,620,400)
    p.slicer('map_layer','Map Layers','Layer',254,461,584,77,default='Project observed screen',label='Source layer')
    p.network_map(254,547,584,239)
    p.panel('ranking','PIECES IN THE SELECTED 50% SCREEN',876,404,998,400)
    p.slicer('road_search','Screen Pieces','Road',894,461,962,77,single=False,label='Road · narrows this map and table')
    p.table('ranking',[('Screen Pieces','Rank','Column','Rank'),('Screen Pieces','Road','Column','Road'),('Screen Pieces','Piece reports','Measure','Reports'),('Screen Pieces','Piece KSI','Measure','KSI'),('Screen Pieces','Length Miles','Column','Miles')],894,553,962,166,13,widths=[75,430,140,100,160])
    p.text('tie_note',('Selections','Screen tie note'),894,735,962,51,17)
    p.panel('case','DATED SITE REVIEW · 2020–25 COUNTS · STATUS THROUGH MARCH 2026 · UNAFFECTED BY FILTERS',236,824,1638,202)
    # These dated documentary examples are not a live/filterable model result.
    # Preserve historical case tables as audit inputs; author current cards from
    # the same accepted complete-year case export as the notebook and deck.
    with (ROOT/'data/capstone-2026-09-11/review_cases.csv').open(encoding='utf-8',newline='') as stream:
        cases={r['case_id']:r for r in csv.DictReader(stream) if r['population']=='Complete 2020-2025'}
    if set(cases)!={'bel_pre','randolph','cherry_hill'}:
        raise ValueError('The three dated current case records are required.')
    for name,label,x,w in [('road','Fixed case',254,220),('reports','Reports',490,100),('ksi','KSI',606,70),('question','Owner / review question',700,1156)]:
        p.text('case_header_'+name,label,x,876,w,32,15,bold=True,fill=BLUE)
    questions={
        'bel_pre':'MCDOT: verify Plaza Del Mercado–Argyle Middle design overlap and the separate Rippling Brook signal package.',
        'randolph':'Outside Connecticut–Georgia: verify the actual project/agency; do not transfer the corridor delivery status.',
        'cherry_hill':'Q3 scope/funding delay at 35%→70% design: verify current stage, full extent and County/State roles.'}
    for i,key in enumerate(['bel_pre','randolph','cherry_hill']):
        row=cases[key];y=912+i*32
        for name,value,x,w in [('road',row['road_name'],254,220),('reports',row['reports'],490,100),('ksi',row['recorded_ksi'],606,70),('question',questions[key],700,1156)]:
            p.text('dated_case_'+key+'_'+name,value,x,y,w,29,15)
    return p


def methods():
    p=Page('Methods & freshness');header(p,'Methods & Freshness')
    p.panel('definitions','DEFINITIONS AND BOUNDARIES',236,248,808,590)
    p.text('definition1','Reports and recorded KSI',256,310,766,40,23,bold=True)
    p.text('definition2','One KSI report has at least one linked driver or non-motorist with recorded fatal or suspected serious injury. Passenger outcomes are unavailable. Unknown injuries are retained.',256,361,766,102,20)
    p.text('definition3','Observed road burden',256,480,766,40,23,bold=True)
    p.text('definition4','The project ranks 43,019 reference pieces and takes the smallest prefix reaching 50% of assigned KSI, with piece-ID tie order. The mileage range covers equivalent cutoff ties. Nearest-road assignment uses a 150 m threshold; unassigned reports remain in overall totals.',256,533,766,154,19)
    p.text('definition5','Filter boundaries',256,705,766,40,23,bold=True)
    p.text('definition6','Global scope filters compatible views. Month, impact, lighting and condition choices stay local. HIN stays at 2015–19; dated case cards use fixed 2020–25 counts and March 2026 status.',256,755,766,70,17)
    p.panel('coverage','DRIVER INJURY COVERAGE',1064,248,810,354)
    p.table('coverage',[('Years','Year Label','Column','Year'),('Year Coverage','Year driver records','Measure','Drivers'),('Year Coverage','Year unknown injuries','Measure','Unknown'),('Year Coverage','Year unknown share','Measure','Unknown share')],1082,312,774,272,14,widths=[125,210,205,210])
    p.panel('updates','DATED SOURCE AND REFRESH',1064,622,810,216)
    p.text('snapshot','Desktop Refresh reloads this dated snapshot. The notebook adds fixed lighting standardization, spatial sensitivity, HIN proximity and documentary analysis; these do not recalculate under report filters. The companion adds all-road search and CSV export.',1082,685,774,133,19)
    p.panel('release','SOURCE VERSION',236,858,1638,168)
    p.text('source',('Selections','Source stamp'),254,918,1602,41,18)
    p.text('identifier',('Selections','Release identifier'),254,970,1602,34,16,fill=MUTED)
    return p


def build(output,proof=False):
    root=old.scaffold(output)
    resources=root/'StaticResources/RegisteredResources'
    report=json.loads((root/'definition/report.json').read_text(encoding='utf-8'))
    package=next(p for p in report['resourcePackages'] if p['name']=='RegisteredResources')
    for name in ['approved-car','approved-banner','approved-logo']:
        file=name+'-20260910.svg';shutil.copyfile(ROOT/'assets/dashboard'/(name+'.svg'),resources/file)
        package['items'].append({'name':file,'path':file,'type':'Image'})
    (root/'definition/report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    pages=[overview(),vehicles()] if proof else [overview(),trends(),people(),circumstances(),vehicles(),environment(),network(),methods()]
    audit=[p.write(root) for p in pages]
    state={'$schema':b.SCHEMA+'pagesMetadata/1.0.0/schema.json','pageOrder':[p.name for p in pages],'activePageName':pages[0].name}
    (root/'definition/pages/pages.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    (root.parent/'layout-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    return audit


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--proof',action='store_true')
    args=p.parse_args();print(json.dumps(build(args.output,args.proof),indent=2))
