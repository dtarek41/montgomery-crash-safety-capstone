import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
const {SKILL_DIR,RUNTIME_PYTHON,RUNTIME_NODE_MODULES,CAPSTONE_BUILD}=process.env;
if(!SKILL_DIR||!RUNTIME_PYTHON||!RUNTIME_NODE_MODULES||!CAPSTONE_BUILD)throw new Error('Set bundled runtime and private build paths.');
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(path.join(RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')));
const {resolvePresentationFont,applyPresentationChartFont,finalizePresentation}=await import(pathToFileURL(path.join(SKILL_DIR,'container_tools/artifact_tool_utils.mjs')));
const root=process.cwd(),data=path.join(root,'data/capstone-2026-09-11'),build=CAPSTONE_BUILD;
await fs.mkdir(build,{recursive:true});
const hash=b=>createHash('sha256').update(b).digest('hex');
const summary=JSON.parse(await fs.readFile(path.join(data,'summary.json'),'utf8'));
const doc=JSON.parse(await fs.readFile(path.join(root,'docs/capstone_documentary_evidence.json'),'utf8'));
function csv(str){const rows=[];let row=[],value='',quoted=false;for(let i=0;i<str.length;i++){const c=str[i];if(c==='"'){if(quoted&&str[i+1]==='"'){value+='"';i++;}else quoted=!quoted;}else if(c===','&&!quoted){row.push(value);value='';}else if(c==='\n'&&!quoted){row.push(value.replace(/\r$/,''));rows.push(row);row=[];value='';}else value+=c;}if(value||row.length){row.push(value);rows.push(row);}const keys=rows.shift();return rows.filter(r=>r.length===keys.length).map(r=>Object.fromEntries(r.map((v,i)=>[keys[i],v!==''&&/^-?\d+(\.\d+)?(e[+-]?\d+)?$/i.test(v)?Number(v):v==='True'?true:v==='False'?false:v])));}
const d={};for(const [name,info] of Object.entries(summary.files)){const bytes=await fs.readFile(path.join(data,name));if(hash(bytes)!==info.sha256)throw new Error('Analysis table changed: '+name);if(!['screen_ranking.csv','screen_stability.csv'].includes(name))d[name.replace('.csv','')]=csv(bytes.toString('utf8'));}
const complete=name=>d[name].filter(r=>r.population==='Complete 2020-2025');
const full='Complete 2020–2025. 59,195 reports and 1,351 recorded KSI reports. Snapshot acquired 11 September 2026.';
const partial='Provisional 2026, through 9 September. Same source snapshot, acquired 11 September 2026.';
const sourceUrl='https://data.montgomerycountymd.gov/Public-Safety/Crash-Reporting-Incidents-Data/bhju-22kf';
const C={navy:'#142C3C',ivory:'#FAF7EF',gold:'#A77722',muted:'#586975',pale:'#E9E3D7',white:'#FFFFFF'};
const head=resolvePresentationFont({fontFamily:'Barlow Condensed'}),body=resolvePresentationFont({fontFamily:'Nunito Sans'});
const p=Presentation.create({slideSize:{width:1920,height:1080}}),chartOwners=[],tableOwners=[],manifest=[],links=[];
const f=n=>Number(n).toLocaleString('en-US',{maximumFractionDigits:0}),pct=(n,k=1)=>(100*n).toFixed(k)+'%';
let s;
function text(value,x,y,w,h,size=32,bold=false,color=C.navy,font=body){const t=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});t.text=String(value);t.text.style={typeface:font,fontSize:size,bold,color,autoFit:'none'};return t;}
function slide(title,{section='Analysis',objective='',scope=full,refs=[],note='',dark=false}={}){
 s=p.slides.add();s.background.fill=dark?C.navy:C.ivory;const n=p.slides.items.length;
 text(section+(objective?' / '+objective:''),76,34,1768,42,23,true,dark?C.pale:C.muted);
 text(title,72,105,1776,174,70,true,dark?C.ivory:C.navy,head);
 if(scope)text(scope,76,302,1772,74,28,false,dark?C.pale:C.muted);
 const label=refs.map(r=>r.replace('.csv','').replaceAll('_',' ')).join(', ');
 text(label?'Source: '+label+'. See appendix and linked notebook.':'',76,1016,1680,42,21,false,dark?C.pale:C.muted);
 text(n,1778,1016,70,36,23,false,dark?C.pale:C.muted);
 const urls=refs.filter(r=>doc.sources[r]).map(r=>doc.sources[r].url);
 s.speakerNotes.textFrame.setText(note+'\nPopulation: '+scope+'\nEvidence: '+refs.join(', ')+'\n'+[sourceUrl,...urls].join('\n')+'\nIndependent portfolio analysis by Abdulla Tarek, September 2026, with substantial AI assistance.');
 manifest.push({slide:n,section,objective,title,scope,evidence:refs,interpretation:note});return s;
}
function takeaway(value,y=909,size=35){text(value,76,y,1772,92,size,true,C.navy,head);}
function table(values,widths,{x=76,y=408,w=1772,h=448,size=30}={}){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values:values.map(r=>r.map(String))});t.borders.assign({fill:'none',width:0});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){const cell=t.getCell(r,c);cell.fill=r===0?C.pale:C.ivory;cell.text.style={typeface:body,fontSize:size,bold:r===0,color:C.navy};}
 tableOwners.push(p.slides.items.length);return t;
}
function bar(categories,values,{x=76,y=413,w=1772,h=430,max,color=C.gold,colors,horizontal=false,format='#,##0',size=28,name='Recorded KSI reports'}={}){
 values=values.map(v=>Number(Number(v).toPrecision(12)));if(horizontal){categories=[...categories].reverse();values=[...values].reverse();if(colors)colors=[...colors].reverse();}
 const c=s.charts.add('bar',{position:{left:x,top:y,width:w,height:h},categories,series:[{name,values,fill:color,points:colors?.map((fill,idx)=>({idx,fill})),valuesFormatCode:format,line:{fill:'none',width:0}}],barOptions:{direction:horizontal?'bar':'column',grouping:'clustered',gapWidth:120},hasLegend:false,
 xAxis:{visible:true,textStyle:{typeface:body,fontSize:28,fill:C.navy},majorGridlines:null,line:{fill:'none',width:0}},yAxis:{visible:false,tickLabelPosition:'none',min:0,max,majorGridlines:null,line:{fill:'none',width:0}},
 dataLabels:{showValue:true,position:'outEnd',numberFormatCode:format,textStyle:{typeface:body,fontSize:size,bold:true,fill:C.navy}},chartFill:C.ivory,plotAreaFill:C.ivory,chartLine:{fill:'none'},plotAreaLine:{fill:'none'}});
 applyPresentationChartFont(c,{fontFamily:body});chartOwners.push(p.slides.items.length);return c;
}
function paragraphs(rows,{x=76,y=408,w=1772,gap=162,size=37}={}){for(let i=0;i<rows.length;i++){text(rows[i][0],x,y+i*gap,w,52,43,true,C.navy,head);text(rows[i][1],x,y+i*gap+58,w,gap-65,size);}}

slide('Montgomery crash safety\nEvidence for the next review',{section:'Independent portfolio analysis',scope:'',refs:[],dark:true});
text('Recorded harm, reported circumstances\nand responsibility for follow-up',76,407,1700,150,48,false,C.ivory);
text('Abdulla Tarek',76,770,1700,75,48,true,C.ivory,head);
text('Data & BI Analyst / Analytics Educator\n11 September 2026',76,865,1700,105,31,false,C.pale);

slide('A safety review connects data\nto the responsible road program',{section:'Introduction',scope:'For Montgomery County Vision Zero and transportation program leads',refs:['Q3','SHA193','FHWA'],note:'The audience can commission a bounded review, request data reconciliation and coordinate state assets. This portfolio is not an agency plan or a completed RSA.'});
paragraphs([['The County already has an implementation program','Dated plans describe corridors in study, design and construction.'],['Road authority shapes the next step','MDOT SHA leads state-road projects. Exact asset and approval roles still require confirmation.'],['This project contributes a review scope','Reported patterns and verified locations help specify the next monitoring or field-review task.']],{size:36,gap:170});

slide('1,351 recorded KSI reports need\na defensible monitoring and review scope',{section:'Problem statement',refs:['population_flow.csv','injury_coverage.csv'],note:'KSI is one report with any linked driver/non-motorist K/A injury. Passengers are unavailable. Report counts lack travel exposure.'});
table([['Complete-year evidence','Count','Decision constraint'],['Crash reports',f(summary.complete_reports),'Changing injury-code coverage'],['Reports containing recorded KSI',f(summary.complete_ksi_reports),'A report can contain several injured people'],['Linked KSI people',f(summary.complete_ksi_people),'Drivers and non-motorists only']],[660,300,812],{h:420});
takeaway('The task is to identify useful review questions and locations.\nThe evidence does not identify a treatment or estimate crashes prevented.');

slide('Objectives: understand the reported harm',{section:'Objectives',scope:'Decision questions 1–5',refs:['objectives.csv']});
table([['Objective','Question'],['1  Annual burden','How did complete-year counts and recorded KSI share change?'],['2  Timing','When is harm recorded, including a matched provisional-year comparison?'],['3  Road users','Which involvement groups carry disproportionate recorded harm?'],['4  Circumstances','Which reported substance, distraction and intersection signals are usable?'],['5  Vehicles','What do first impact and damage show at vehicle grain?']],[410,1362],{y:392,h:558,size:32});

slide('Objectives: connect patterns\nto places and feasible action',{section:'Objectives',scope:'Decision questions 6–9',refs:['objectives.csv']});
table([['Objective','Question'],['6  Lighting and environment','Do darkness contrasts persist within supported year/road-user comparisons?'],['7  Road concentration','How stable is the observed screen under distance, threshold and tie choices?'],['8  HIN and selected cases','Which geometric and project-location comparisons are valid?'],['9  Documentary delivery analysis','What do official ownership, status and dependencies imply for follow-up?']],[570,1202],{y:408,h:484,size:31});

const annual=d.annual.filter(r=>!r.partial),coverage=d.injury_coverage;
slide('2025 has 13 fewer recorded KSI reports\nand 318 fewer crash reports than 2024',{objective:'O1',refs:['annual.csv','annual_decomposition.csv'],note:'2024: 10,629 reports and 250 KSI reports; 2025: 10,311 and 237. Symmetric accounting components: -7.394 from report volume and -5.606 from KSI share. No causal or exposure attribution.'});
bar(annual.map(r=>String(r.year)),annual.map(r=>r.recorded_ksi),{max:300});
takeaway('Recorded KSI share falls from 2.35% to 2.30%.\nBoth report volume and recorded share contribute to the 13-report difference.');

slide('Unknown driver-injury share rises after 2023\nThe reporting-system contribution is unresolved',{objective:'O1',scope:'Driver-person denominator. Complete 2020–2025, with provisional 2026 shown separately.',refs:['injury_coverage.csv','FY24'],note:'FY24 page 39 documents an ACRS system/field revision in January 2024. It does not establish the cause or size of this specific unknown-injury change. Values independently reproduced.'});
bar(coverage.map(r=>String(r.year)+(r.year===2026?'*':'')),coverage.map(r=>r.unknown_driver_injury_share),{max:.11,format:'0.00%',name:'Unknown driver injury share',colors:coverage.map(r=>r.year<2024?C.muted:C.gold)});
takeaway('Counts and coding coverage belong in the same monitoring view.\n*2026 is partial. The system change and observed unknown coverage are separate evidence.');

slide('The matched 2026 window contains\n12 more recorded KSI reports',{objective:'O2',scope:'January–August in both years. Provisional source acquired 11 September 2026.',refs:['matched_months.csv'],note:'2025: 6,567 reports and 150 KSI reports; 2026: 6,612 and 162. Exclude partial September and future months from both years. This does not predict full-year outcomes.'});
bar(['2025 Jan–Aug','2026 Jan–Aug'],d.matched_months.map(r=>r.recorded_ksi),{x:76,w:1040,max:200});
text('150 to 162',1212,438,620,110,74,true,C.navy,head);
text('Reports: 6,567 to 6,612\nKSI share: 2.28% to 2.45%',1212,578,620,146,35);
takeaway('The provisional comparison is a monitoring signal.\nA partial year and changing labels limit a full-year interpretation.');

const months=complete('month').sort((a,b)=>a.month-b.month);
slide('October has the most recorded KSI\nreports in the complete-year pool',{objective:'O2',refs:['month.csv'],note:'October: 141 KSI reports among 5,643 reports. Pool only complete 2020–2025. Counts have no monthly travel-exposure denominator and do not establish seasonality.'});
bar(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],months.map(r=>r.recorded_ksi),{max:170,colors:months.map(r=>r.month===10?C.gold:C.muted),size:27});
takeaway('October contains 141 KSI reports among 5,643 reports.\nUse the pattern to schedule observation, with a contrasting period and traffic counts.');

const weekdays=complete('weekday').sort((a,b)=>a.day_of_week-b.day_of_week);
slide('Friday contains 209 recorded KSI reports\nTime patterns guide observation windows',{objective:'O2',refs:['weekday.csv','hour.csv'],note:'Weekday 0 means Monday. Peak report hour differs from potentially high small-cell KSI share. The analytical tables retain the full hourly table. No per-hour risk inference.'});
bar(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],weekdays.map(r=>r.recorded_ksi),{max:250,colors:weekdays.map(r=>r.day_of_week===4?C.gold:C.muted)});
takeaway('Time identifies when to look.\nRoad users, circumstances and vehicle records clarify what to examine.');

const users=complete('road_users'),ped=users.find(r=>r.road_user==='Pedestrian involved');
slide('Pedestrians appear in 4.08% of reports\nand 28.28% of recorded KSI reports',{objective:'O3',refs:['road_users.csv'],note:'Pedestrian-first mutually exclusive assignment. Underlying involvement can overlap. No non-motorist record is not proof of absence. 382/2,415 = 15.82% within pedestrian-involved reports.'});
bar(['Share of all reports','Share of all KSI reports'],[ped.report_share,ped.ksi_burden_share],{x:76,w:1050,max:.35,format:'0.0%',colors:[C.muted,C.gold],name:'Pedestrian involvement share'});
text('382 / 2,415',1200,432,650,120,74,true,C.navy,head);text('Recorded KSI reports /\npedestrian-involved reports',1200,584,650,120,36);
takeaway('Pedestrian crossing movements and accessibility belong in the review scope.\nThe percentages describe recorded reports and do not measure per-trip risk.');

slide('Report involvement and injured people\nanswer different questions',{objective:'O3',refs:['road_users.csv','people_severity.csv'],note:'Linked driver and non-motorist people only. There are 387 KSI pedestrian people; the 382 pedestrian-involved KSI reports can include injury to another linked person. Overall, 1,351 reports and 1,435 people are distinct counts.'});
table([['Unit and question','Pedestrian result','Interpretation'],['Reports containing a pedestrian','382 KSI / 2,415 reports','Each report enters one involvement group'],['Linked pedestrian people','387 KSI / 2,529 people','Each classified pedestrian person counts once'],['All linked KSI people','1,435','Passengers are unavailable']],[630,490,652],{h:458,size:32});
takeaway('The dashboard keeps report and person measures separate.\nA KSI report does not identify which involved person sustained the injury.');

const context=complete('contexts'),distraction=context.filter(r=>r.dimension==='drivers_distraction_status');
slide('Unknown distraction covers nearly\nhalf of recorded KSI reports',{objective:'O4',refs:['contexts.csv'],note:'Unknown: 23,472/59,195 reports (39.65%) and 664/1,351 KSI reports (49.15%). None recorded means no positive involvement recorded, not confirmed absence. Unknown is retained separately.'});
table([['Recorded distraction category','Reports','KSI reports','KSI within reports'],...distraction.map(r=>[r.category,f(r.reports),f(r.recorded_ksi),pct(r.ksi_share)])],[742,340,340,350],{h:430});
takeaway('“None recorded” means no positive involvement was recorded.\nThe unknown category requires a coding check before mechanism-specific allocation.');

const substance=context.filter(r=>r.dimension==='drivers_substance_status');
slide('Substance-involved reports contain\n172 recorded KSI reports out of 3,519',{objective:'O4',refs:['contexts.csv'],note:'172/3,519 = 4.89%. The category derives from any driver with positive recorded involvement. Confounding, reporting and unknowns preclude causal attribution. Intersection context is unknown in 57.69% of reports.'});
table([['Recorded substance category','Reports','KSI reports','KSI within reports'],...substance.map(r=>[r.category,f(r.reports),f(r.recorded_ksi),pct(r.ksi_share)])],[742,340,340,350],{h:430});
takeaway('The 4.89% share supports a narrative-review question.\nUnknown intersection type in 57.69% of reports also limits precise mechanism attribution.');

const impact=complete('vehicle_impact_counts').filter(r=>r.impact_region!=='all').sort((a,b)=>b.vehicles-a.vehicles);
slide('Front is the most recorded first-impact\nregion at driver-vehicle grain',{objective:'O5',scope:'103,093 driver-vehicles in complete 2020–2025. First-impact regions partition vehicles.',refs:['vehicle_impact_counts.csv'],note:'Front: 37,374/103,093 vehicles (36.25%); front-qualified reports: 34,213, including 945 KSI reports. Regions partition vehicles, but report counts overlap. Unknown first impact: 5,372 vehicles.'});
bar(impact.map(r=>r.impact_region.replaceAll('-',' ')),impact.map(r=>r.vehicles),{horizontal:true,max:45000,h:488,y:391,colors:impact.map(r=>r.impact_region==='front'?C.gold:C.muted),name:'Driver-vehicles'});
takeaway('Front: 37,374 driver-vehicles, or 36.25%.\nReports with vehicles in several regions overlap across region selections.',922,33);

const damage=complete('vehicle_damage').filter(r=>r.impact_region==='all').sort((a,b)=>b.vehicles-a.vehicles);
slide('Disabling damage is the largest\nrecorded vehicle-damage category',{objective:'O5',scope:'103,093 driver-vehicles in complete 2020–2025. All first-impact locations.',refs:['vehicle_damage.csv','vehicle_impact_counts.csv'],note:'Disabling: 40,283/103,093 vehicles (39.07%). Damage is recorded vehicle condition, not a causal mechanism. The all-locations impact row is not another category to sum.'});
bar(damage.map(r=>r.damage_category),damage.map(r=>r.vehicles),{horizontal:true,max:49000,y:391,h:488,colors:damage.map(r=>r.damage_category==='Disabling'?C.gold:C.muted),name:'Driver-vehicles'});
takeaway('Damage and first impact can structure a small record review.\nNarratives and movements are needed before inferring a collision mechanism.',922,33);

const lights=context.filter(r=>r.dimension==='light'&&['Daylight','Dark - Lighted','Dark - Unlighted'].includes(r.category));
slide('Darkness has a higher recorded KSI share\nwithin the observed reports',{objective:'O6',refs:['contexts.csv'],note:'Unstandardized reported shares: daylight 751/38,291, dark-lighted 429/15,014, dark-unlighted 82/2,274. No travel-exposure denominator.'});
bar(lights.map(r=>r.category),lights.map(r=>r.ksi_share),{format:'0.00%',max:.045,name:'Recorded KSI share'});
takeaway('The next check uses the same supported year and road-user mix.\nThese raw differences alone do not establish a lighting effect.');

const std=d.lighting_standardization.filter(r=>r.population==='2020-2025 all reports');
slide('Darkness contrasts persist within\nsupported year and road-user comparisons',{objective:'O6',refs:['lighting_standardization.csv'],note:'Direct standardization requires at least 20 reports in each lighting cell. Weights use the combined daylight-plus-comparison report distribution over jointly supported year × road-user strata. Different contrasts have different target populations.'});
table([['Comparison-specific target','Daylight','Darkness','Difference'],...std.map(r=>[r.comparison.replace('Dark - ','Dark, '),pct(r.daylight_standardized_share,2),pct(r.dark_standardized_share,2),r.difference_pp.toFixed(2)+' pp'])],[752,320,340,360],{y:411,h:305,size:34});
text('Dark-lighted: 52,277 supported reports, 1,028 excluded\nDark-unlighted: 38,371 supported reports, 2,194 excluded',76,752,1772,112,35);
takeaway('Each contrast has its own daylight baseline and combined-pair weights.\nAbsent or sparse comparison cells stay excluded. No causal or exposure adjustment.');

slide('The darkness differences remain\nin each sensitivity population',{objective:'O6',refs:['lighting_standardization.csv'],note:'Positive differences persist in pre-2024, post-2023 and known-linked-injury populations. Cell support differs. Known linked outcomes form a selected subset, not recovered truth.'});
const sensitivity=['2020-2023 before coding break','2024-2025 after coding break','2020-2025 known linked injury'];
table([['Population','Dark-lighted minus daylight','Dark-unlighted minus daylight'],...sensitivity.map(label=>[label.replace(' before coding break','').replace(' after coding break',''),...['Dark - Lighted','Dark - Unlighted'].map(light=>d.lighting_standardization.find(r=>r.population===label&&r.comparison===light).difference_pp.toFixed(2)+' pp')])],[760,506,506],{h:425,size:31});
takeaway('The direction is consistent across these supported subsets.\nThis strengthens the review question without measuring a treatment benefit.');

slide('Weather and surface patterns still\nneed exposure and location context',{objective:'O6',refs:['contexts.csv'],note:'Clear weather: 1,039 KSI reports (2.41%); rain: 125 (1.93%). Dry surface: 1,067/41,280; unknown surface: 8,504/59,195 (14.37%). Reporting and exposure differences prevent causal weather or surface interpretation.'});
const environmental=context.filter(r=>(r.dimension==='weather'&&['Clear','Rain'].includes(r.category))||(r.dimension==='surface_condition'&&['Dry','Unknown'].includes(r.category)));
table([['Reported condition','Reports','KSI reports','KSI within reports'],...environmental.map(r=>[(r.dimension==='weather'?'Weather: ':'Surface: ')+r.category,f(r.reports),f(r.recorded_ksi),pct(r.ksi_share)])],[742,340,340,350],{h:443,size:31});
takeaway('A site review needs actual visibility, surface and traffic observations.\nThe next step connects these questions to verified road locations and responsible owners.');

const screen=complete('screen_thresholds').find(r=>r.threshold===.5);
slide('538 reference pieces contain half\nof the KSI reports assigned to roads',{objective:'O7',refs:['screen_thresholds.csv','assignment_sensitivity.csv'],note:'Nearest-road assignment within 150 m: 672/1,344 assigned KSI reports, on 538 pieces totaling 66.0259 geometric miles. Seven of 1,351 KSI reports are unassigned. Unequal pieces, assignment uncertainty and outcome-defined selection limit interpretation.'});
text('672 / 1,344',76,407,1772,146,116,true,C.navy,head);
text('Recorded KSI reports captured / assigned to the reference roads',76,579,1772,68,40);
table([['Selected pieces','Geometric miles','KSI reports unassigned'],[f(screen.selected_pieces),screen.selected_miles.toFixed(2),'7 of 1,351']],[610,580,582],{y:704,h:164,size:35});
takeaway('The 50% target is an analytical workload choice.\nGeometric mileage is not travel exposure or an official HIN measure.');

slide('Equal-count ties change the same-burden\nscreen from 33.31 to 101.76 miles',{objective:'O7',refs:['screen_thresholds.csv'],note:'At the 50% screen and 150 m assignment radius, the cutoff is one KSI report. There are 1,089 tied pieces, of which 417 are selected. Shortest/longest tie ordering changes mileage but preserves the 672 KSI reports captured. Stable identifier ordering provides reproducibility, not a risk ranking.'});
bar(['Shortest tied pieces first','Stable identifier order','Longest tied pieces first'],[screen.shortest_tie_miles,screen.selected_miles,screen.longest_tie_miles],{max:120,format:'0.00',name:'Geometric miles',colors:[C.muted,C.gold,C.muted]});
takeaway('The cutoff selects 417 of 1,089 pieces with one KSI report each.\nA chosen tied piece is not necessarily riskier than an excluded one.');

const distances=complete('assignment_sensitivity');
slide('Tighter road matching leaves more\nKSI reports outside the assigned screen',{objective:'O7',refs:['assignment_sensitivity.csv','screen_robustness_grid.csv'],note:'Assignment radii of 50, 100 and 150 m leave 40, 11 and 7 KSI reports unassigned. The appendix crosses all three radii with 40%, 50% and 60% targets and retains tie-length bounds.'});
table([['Maximum distance','Assigned reports','Assigned KSI','50% screen pieces'],...distances.map(r=>[r.maximum_assignment_metres+' m',`${f(r.assigned_reports)} / 59,195`,`${f(r.assigned_ksi)} / 1,351`,f(r.selected_pieces)])],[460,460,442,410],{h:422,size:32});
takeaway('The three historical cases remain selected in all nine parameter settings.\nThat covers deterministic tie ordering, not every possible ordering of equal-count pieces.');

slide('The legacy HIN and the project screen\nanswer different population questions',{objective:'O8',scope:'Official HIN: 2015–2019 reference. Project screen: complete 2020–2025 recorded KSI.',refs:['HIN','screen_thresholds.csv'],note:'Maps use public reference geometry with identical EPSG:6487 bounds and scale. Legacy HIN: 88 features. Project 50% screen: 538 pieces. Neither panel shows individual crash coordinates.'});
text('Official plan-era HIN',76,397,850,66,43,true,C.navy,head);text('Project observed screen',1004,397,844,66,43,true,C.navy,head);
const mapPath=path.join(root,'assets/presentation/capstone-network-2026-09-11.png');
s.images.add({blob:new Uint8Array(await fs.readFile(mapPath)),contentType:'image/png',alt:'Public road-reference maps with identical projected bounds. Official 2015–19 HIN lines on the left and the complete2020–2025 project 50%screen on the right. Gold is each selected network, gray is the common roads. No crash locations.',fit:'contain',position:{left:76,top:470,width:1772,height:445}});
takeaway('The reference service contains 88 plan-era features.\nThe project screen is a separate descriptive selection from a different period.',929,31);

const proximity=complete('legacy_hin_proximity').filter(r=>r.selection==='50% screen');
slide('Legacy-line proximity changes\nwith the geometric buffer',{objective:'O8',refs:['legacy_hin_proximity.csv','HIN'],note:'At least 90% of reference-piece length must lie within 20 m or 50 m of the union of legacy HIN geometry. Qualifying pieces contain 148 or 189 of the 672 screened KSI reports. This is not official HIN membership, current-network outcome capture or confirmed project coverage.'});
table([['Proximity rule','Qualifying screen pieces','KSI on qualifying pieces'],...proximity.map(r=>[`${r.buffer_metres} m buffer, ≥90% of piece length`,f(r.pieces_near_hin),`${f(r.assigned_ksi_on_pieces_near_hin)} / 672`])],[832,480,460],{h:348,size:33});
takeaway('Proximity helps check a location match.\nIt does not establish official HIN membership, current outcome capture or design coverage.');

const cases=complete('review_cases');
slide('The Randolph candidate lies outside\nthe cited Connecticut–Georgia corridor',{objective:'O8',scope:'Cases selected from 2020–2024 research. Counts recomputed for complete 2020–2025.',refs:['review_cases.csv','FY25','Q3'],note:'Complete-year case counts: Bel Pre 60/3, Randolph 27/3, Cherry Hill 8/2 reports/KSI reports. The historical selection basis is retained. Randolph is at least 252.0579 m from the cited HIN interval, with 0% of its length within 20 m. Full reference proximity for the other cases does not establish current design limits.'});
table([['Selected case','Reports / KSI','Correspondence to cited HIN line'],...cases.map(r=>[r.road_name,`${r.reports} / ${r.recorded_ksi}`,r.case_id==='randolph'?'Outside the cited corridor':'Entire piece within 20 m of reference line'])],[460,360,952],{h:423,size:32});
takeaway('The historical selection basis remains visible.\nA shared road name cannot transfer another corridor’s completed work or design status.');

slide('Documentary evidence gives the cases\ndifferent delivery questions',{objective:'O9',scope:'Official FY25 and FY26 Q3 records. Q3 status covers January–March 2026.',refs:['FY25','Q3'],note:'Purposive coded corpus; the unit is one action/project statement. Source, date, page, theme, owner, status and applicability are retained. Single coding with independent source review; no representative theme frequency or invented interviews.'});
table([['Case','Documented stage','Decision question'],['Bel Pre','Design and separate signal construction','Does the active package cover this exact candidate?'],['Randolph','Work/design on Connecticut–Georgia','Which project actually covers the outside candidate?'],['Cherry Hill','35%→70% advancement explicitly delayed','What scope/funding decision and approval unlock the next milestone?']],[340,700,732],{h:457,size:32});
takeaway('These are dated status records. Subsequent completion remains unverified.\nDesign, construction, dependencies and explicit delay are distinct states.');

slide('State-road work requires SHA coordination\nand a current project-status check',{objective:'O9',scope:'Authoritative project announcements and dated FY26 Q3 delivery context.',refs:['SHA193','SHA650','Q3'],note:'SHA project examples cover MD193 Georgia–US29 and MD650 University–Powder Mill. The County Q3 record lists a US29 lighting MOU dependency. Project leadership can differ from road ownership; confirm exact asset and approval roles.'});
table([['Official example','Named agency or dependency','Implication for this analysis'],['MD193, Georgia–US29','MDOT SHA pedestrian safety project','Route state design questions through SHA'],['MD650, University–Powder Mill','SHA construction announcement, July 2025','Check current package and completion record'],['US29 infill lighting','SHA review / MOU pending in Q3','Resolve coordination before adding a scope']],[590,580,602],{h:445,size:31});
takeaway('Documentary authority shapes who can act on a finding.\nAn agency announcement does not establish current completion or a treatment effect.');

slide('The evidence supports a review scope\nEngineering choices still need site evidence',{objective:'O7–O9',scope:'Interpretation bridge',refs:['FHWA','review_cases.csv'],note:'Project counts and contrasts identify review questions. Treatment selection requires narratives, movements, speed, visibility, accessibility, exposure, design limits and agency assessment. No completed RSA is claimed.'});
paragraphs([['Observed pattern','The screen and supported contrasts identify locations or cohorts worth examining.'],['Verified applicability','Exact geometry, active design limits and asset roles determine who should receive the task.'],['Decision evidence','Field conditions and a documented owner response are needed before selecting a treatment.']],{gap:174,size:37});

slide('A reviewed measurement baseline\nwould make future monitoring defensible',{section:'Recommendations',scope:'Action 1. Vision Zero analytics, MCPD and state data partners.',refs:['injury_coverage.csv','contexts.csv','FY24'],note:'Project-derived action. No artificial quality target is imposed. The owner defines accepted mappings and coverage conditions before comparative claims. The historical 2025 prediction remains below its validation gate.'});
paragraphs([['Evidence and task','Unknown injury rises after 2023. Reconcile injury, distraction and intersection definitions before pooling trends.'],['Concrete output','A dated mapping note, counts and unknown shares by year, with owner-approved comparability conditions.'],['Success and guardrail','Approve or reject a comparable denominator explicitly. Keep adverse missingness visible. Reject comparisons when coverage checks fail.']],{gap:174,size:35});

slide('A scoped field review can test\npedestrian and nighttime conditions',{section:'Recommendations',scope:'Action 2. MCDOT review lead, with SHA for state assets.',refs:['road_users.csv','lighting_standardization.csv','vehicle_impact_counts.csv','FHWA'],note:'Project-derived review questions arise from pedestrian burden, darkness contrasts and impact patterns. Choose a verified candidate and corroborating records. Proposed observations are process outputs, not claimed crash benefits.'});
paragraphs([['Evidence and scope','Pedestrian involvement and supported darkness contrasts warrant crossing, accessibility and visibility questions at verified sites.'],['Feasible next information','Check narratives and movements, compare daylight/dark conditions, count traffic and pedestrians, and inspect active lighting/design packages.'],['Success and guardrail','Agree an observation scope and responsible asset lead. Record measured conditions before any engineering recommendation.']],{gap:174,size:35});

slide('Bel Pre needs an exact overlap check\nwith its active design packages',{section:'Recommendations',scope:'Action 3. MCDOT Bel Pre project lead. Selected piece: 60 reports and 3 recorded KSI, 2020–2025.',refs:['review_cases.csv','Q3'],note:'Bel Pre case: reference piece 4adc8d70c8dba43f4a9ae863. FY26 Q3 identifies Plaza Del Mercado–Argyle Middle design and a separate Rippling Brook signal package. Neither proximity nor counts establish treatment need.'});
paragraphs([['Interpretation','Historical HIN proximity supports a location check. It does not confirm that the current design covers the whole candidate.'],['Action and feasibility','Overlay the piece with Plaza Del Mercado–Argyle Middle design limits and the separate Rippling Brook signal package. Confirm current stage.'],['Success and guardrail','Record covered and uncovered sublimits on an approved scope map and assign the next milestone. Avoid duplicate work or assumed coverage.']],{gap:174,size:35});

slide('Randolph needs a corrected\nlocation-to-project link',{section:'Recommendations',scope:'Action 4. MCDOT location/data lead. Selected piece: 27 reports and 3 recorded KSI, 2020–2025.',refs:['review_cases.csv','FY25','Q3'],note:'Randolph candidate e3c5bf6c7da4464f3b1d9181 is outside the Connecticut–Georgia corridor. Verify the actual road, project and agency; retain an unassigned status if the link cannot be established. Do not borrow the corridor sign, marking or design status.'});
paragraphs([['Interpretation','The selected reference piece lies outside the cited Connecticut–Georgia HIN interval. The documented work cannot be attached to it.'],['Action and feasibility','Reconcile candidate coordinates, road identity and actual project limits. Confirm which agency and asset lead should receive it.'],['Success and guardrail','Create a verified project link or leave the case explicitly unassigned. Remove the incorrect status link before using the review register.']],{gap:174,size:35});

slide('Cherry Hill needs a dated\nscope and funding decision',{section:'Recommendations',scope:'Action 5. MCDOT project management. Selected piece: 8 reports and 2 recorded KSI, 2020–2025.',refs:['review_cases.csv','FY25','Q3'],note:'Cherry Hill case 07f4261530937bd265fe2ac9 was selected for its documented delay contrast, not as an optimal top-ten site. Q3 explicitly links delayed 35%-to-70% advancement to management, scope and funding. Stormwater submission is not approval. Current status requires follow-up.'});
paragraphs([['Interpretation','The Q3 record identifies a real design-advancement delay. The small candidate count does not establish a crash consequence.'],['Action and feasibility','Reconcile the full project extent and County/State roles. Track the scope/funding decision, stormwater approval and next design milestone.'],['Success and guardrail','Maintain an owner and dated dependency record, including the current decision status. Do not attribute observed harm to the historical delay.']],{gap:174,size:35});

slide('A review register can preserve\nselection reasons and evaluation conditions',{section:'Recommendations',scope:'Action 6. Vision Zero program monitoring lead.',refs:['screen_robustness_grid.csv','HIN','FHWA'],note:'Project-derived register proposal, with FHWA process guidance identified separately. Any future treatment evaluation should prespecify comparable multi-year periods, exposure where feasible, comparison sites and regression-to-the-mean handling. No numerical benefit target is invented.'});
paragraphs([['Selection record','Keep the distance, target-fraction and tie sensitivities. Record why each verified site enters or leaves the workload.'],['Program coordination','Reconcile the project screen with the latest adopted HIN and current delivery packages. Agency review determines the actual workload.'],['Evaluation guardrail','Before evaluating a treatment, specify comparable multi-year outcomes, exposure where feasible and suitable comparison sites. Account for regression to the mean.']],{gap:174,size:35});

slide('The remaining limits affect\nwhat the recommendations can claim',{section:'Limitations',refs:['summary.json','lighting_standardization.csv'],scope:'Measurement, population and comparison boundaries'});
table([['Boundary','Consequence'],['Missing passengers and unknown injury labels','Recorded KSI is a partial outcome'],['Provisional 2026 and source revisions','A dated snapshot cannot establish a full-year trend'],['No travel exposure','Counts and report shares cannot establish per-trip risk'],['Supported lighting subsets','Comparisons use different target populations and remain descriptive']],[710,1062],{h:493,size:32});

slide('Spatial and documentary uncertainty\nremains attached to each selected case',{section:'Limitations',refs:['screen_thresholds.csv','review_cases.csv','Q3','HIN'],scope:'Location, delivery and causal boundaries'});
table([['Boundary','Consequence'],['Nearest-road matching and unequal pieces','Exact ranking and mileage depend on analytical choices'],['Small counts and outcome-defined selection','Later declines may include regression to the mean'],['Legacy geometry and dated project status','Proximity cannot verify design coverage or current completion'],['Observational portfolio study','No treatment benefit, crashes prevented or validated future risk']],[780,992],{h:493,size:32});

slide('Thank you',{section:'Montgomery crash safety',scope:'',refs:[],dark:true});
text('The requested decision',76,411,1740,82,48,true,C.ivory,head);
text('Agree the monitoring baseline and a bounded review scope,\nthen assign the correct owner for each verified case.',76,529,1740,162,47,false,C.ivory);
text('Abdulla Tarek\nIndependent portfolio analysis, September 2026',76,834,1740,117,32,false,C.pale);

slide('Appendix: the metric and source contract',{section:'Appendix',scope:'Counting units and the dated release',refs:['population_flow.csv','aggregate_reconciliation.csv'],note:'The notebook records exact raw-source provenance and aggregate reconciliation. HIN geometric references are separate from crash populations. Code and analytical modules are available in the repository.'});
table([['Measure or source','Contract'],['Recorded KSI report','One report with any linked driver/non-motorist K/A injury'],['Recorded KSI people','Linked drivers/non-motorists with K/A injury, each person once'],['Complete-year analysis','2020–2025, 59,195 reports / 1,351 KSI reports'],['Provisional 2026','6,766 reports / 167 KSI reports, through 9 September'],['Release','official-2020-2026-20260911T080834']],[620,1152],{y:390,h:560,size:30});

slide('Appendix: nine screen settings\nretain their coverage and tie bounds',{section:'Appendix',objective:'O7',refs:['screen_robustness_grid.csv'],scope:'Complete 2020–2025. Stable-identifier tie order for selected pieces. Geometric miles.'});
table([['Distance / target','Assigned KSI','Selected pieces','Selected miles','Tie-mile range'],...complete('screen_robustness_grid').map(r=>[`${r.maximum_assignment_metres} m / ${pct(r.threshold,0)}`,f(r.assigned_ksi),f(r.selected_pieces),r.selected_miles.toFixed(1),r.shortest_tie_miles.toFixed(1)+'–'+r.longest_tie_miles.toFixed(1)])],[430,330,360,322,330],{y:382,h:594,size:27});

slide('Appendix: lighting support\ndefines each comparison’s target',{section:'Appendix',objective:'O6',refs:['lighting_standardization.csv'],scope:'Minimum 20 reports in each lighting condition within a supported year × road-user cell.'});
table([['Population / comparison','Supported','Excluded','Strata','Dark − day'],...d.lighting_standardization.map(r=>[r.population.replace(' all reports',' full').replace(' before coding break','').replace(' after coding break','').replace(' known linked injury',' known injury')+' / '+r.comparison.replace('Dark - ',''),f(r.supported_reports),f(r.excluded_pair_reports),f(r.supported_strata),r.difference_pp.toFixed(2)+' pp'])],[842,280,250,150,250],{y:382,h:594,size:27});

slide('Appendix: documentary coding\nkeeps observation separate from inference',{section:'Appendix',objective:'O9',refs:['FY24','FY25','Q3','SHA193','SHA650','FHWA'],scope:'12 purposively selected official action/project statements. No interviews or site inspection.'});
paragraphs([['Traceable coding unit','Source, date/period, page, theme, exact corridor, responsible role and stated delivery stage.'],['Interpretation and disagreement','Keep candidate applicability, unknown authority and dated completion status explicit. Official casualty headlines use different populations.'],['Review boundary','Independent source review checked material statements. No inter-rater statistic, representative theme frequency or agency-performance score is claimed.']],{gap:174,size:35});

slide('Appendix: sources and reproduction',{section:'Appendix',scope:'The notebook, aggregate tables, source guide and documentary codebook provide the full audit trail.',refs:['aggregate_reconciliation.csv','HIN','FY24','FY25','Q3','SHA193','SHA650','FHWA'],note:'Public repository: https://github.com/dtarek41/montgomery-crash-safety-capstone . Executed notebook: notebooks_or_analysis/Notebook.ipynb. Dated analytical tables: data/capstone-2026-09-11. The historical research notebook retains its original period and failed 2025 prediction gate. The work used substantial AI assistance.'});
paragraphs([['Quantitative evidence','County incident, driver and non-motorist tables. Public Census road reference. Exact snapshot manifests and seven aggregate reconciliations.'],['Documentary evidence','County FY24/FY25 annual reports, FY26 Q3 delivery update, the plan-era HIN service, SHA project announcements and FHWA RSA guidance.'],['Reproducibility and authorship','Executed notebook and public aggregate evidence accompany the editable deck. The original and revised work used substantial AI assistance.']],{gap:174,size:35});

slide('Appendix: open the source evidence',{section:'Appendix',scope:'Official data, dated documents and the project reproduction trail. Each source title is a link.',refs:[]});
const sourceLinks=[
 ['Executed notebook and project guide','github.com/dtarek41/montgomery-crash-safety-capstone','https://github.com/dtarek41/montgomery-crash-safety-capstone'],
 ['County crash incidents','data.montgomerycountymd.gov / bhju-22kf','https://data.montgomerycountymd.gov/d/bhju-22kf'],
 ['County driver records','data.montgomerycountymd.gov / mmzv-x632','https://data.montgomerycountymd.gov/d/mmzv-x632'],
 ['County non-motorist records','data.montgomerycountymd.gov / n7fk-dce5','https://data.montgomerycountymd.gov/d/n7fk-dce5'],
 ['Plan-era HIN reference','ArcGIS item 277b381cf56748edb573aae0fa9c3375','https://www.arcgis.com/home/item.html?id=277b381cf56748edb573aae0fa9c3375'],
 ['Complete analytical tables','Dated 11 September 2026 release','https://github.com/dtarek41/montgomery-crash-safety-capstone/tree/main/data/capstone-2026-09-11'],
 ['FY24 annual report','Reporting-system change, page 39',doc.sources.FY24.url],
 ['FY25 annual report','Delivery extent and history, pages 24–26',doc.sources.FY25.url],
 ['FY26 Q3 progress','January–March 2026, pages 6, 8–9, 15, 17',doc.sources.Q3.url],
 ['SHA MD193 project notice','28 October 2025, Georgia–US29',doc.sources.SHA193.url],
 ['SHA MD650 construction notice','15 July 2025, University–Powder Mill',doc.sources.SHA650.url],
 ['FHWA Road Safety Audit','Broader official guidance, FHWA-SA-21-048',doc.sources.FHWA.url]
];
sourceLinks.forEach(([label,detail,url],i)=>{const x=i<6?76:1004,y=402+(i%6)*98,w=840;const t=text(label,x,y,w,45,33,true);t.text.get(label).link={uri:url,isExternal:true};text(detail,x,y+44,w,40,24,false,C.muted);links.push({slide:p.slides.items.length,label,url,x,y,width:w,height:84});});

const rawCandidate=path.join(build,'candidate-raw.pptx'),candidate=path.join(build,'candidate.pptx'),final=path.join(root,'outputs/montgomery-crash-safety-2026-09-11.pptx');
await fs.mkdir(path.dirname(final),{recursive:true});
if(!process.argv.includes('--reuse-candidate')){
 await(await PresentationFile.exportPptx(p)).save(rawCandidate);
 const styled=await promisify(execFile)(RUNTIME_PYTHON,[path.join(root,'analysis/style_presentation_tables.py'),rawCandidate,candidate]);
 await fs.writeFile(path.join(build,'table-style-receipt.json'),styled.stdout);
}
await fs.writeFile(path.join(build,'slide-manifest.json'),JSON.stringify({release_id:summary.release_id,slides:manifest},null,2));
await fs.writeFile(path.join(build,'source-links.json'),JSON.stringify(links,null,2));
await fs.writeFile(path.join(root,'docs/capstone_claim_matrix.json'),JSON.stringify({release_id:summary.release_id,complete_years:[2020,2025],data_through:summary.data_through,analysis_summary_sha256:hash(await fs.readFile(path.join(data,'summary.json'))),documentary_sha256:hash(await fs.readFile(path.join(root,'docs/capstone_documentary_evidence.json'))),claims:manifest},null,2));
const charts=[...new Set(chartOwners)],tables=[...new Set(tableOwners)];
const result=await finalizePresentation({workspaceDir:path.dirname(root),candidatePath:candidate,finalPath:final,pythonExecutable:RUNTIME_PYTHON,integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','18288000,10287000','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:manifest.length,requiredNativeChartOwnerSlides:charts,requiredNativeTableOwnerSlides:tables,materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:[head,body]},verifyArtifactToolImport:true,receiptPath:path.join(build,'validation.json')});
console.log(JSON.stringify({finalPath:result.finalPath,sha256:result.finalSha256,slides:manifest.length,charts,tables}));
const exact=await PresentationFile.importPptx(await FileBlob.load(final));
for(let i=0;i<exact.slides.items.length;i++){const png=await exact.export({slide:exact.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(build,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));console.log(`Rendered slide ${i+1}`);}
