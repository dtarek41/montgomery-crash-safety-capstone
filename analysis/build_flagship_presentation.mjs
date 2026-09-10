import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';

const {SKILL_DIR,RUNTIME_PYTHON,RUNTIME_NODE_MODULES}=process.env;
if(!SKILL_DIR||!RUNTIME_PYTHON||!RUNTIME_NODE_MODULES)throw new Error('Set the bundled presentation skill and runtime paths.');
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(path.join(RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')));
const {resolvePresentationFont,applyPresentationChartFont,finalizePresentation}=await import(pathToFileURL(path.join(SKILL_DIR,'container_tools/artifact_tool_utils.mjs')));
const root=path.resolve(process.env.MONTGOMERY_REPO||process.cwd()),version=process.argv[2]||'v1';
if(!/^[a-z0-9-]+$/i.test(version))throw new Error('Use a simple new revision name.');
const build=path.join(root,'work','flagship-slides',version),output=path.join(root,'outputs');
await fs.mkdir(build,{recursive:true});await fs.mkdir(output,{recursive:true});
const d=JSON.parse(await fs.readFile(path.join(root,'assets/presentation/evidence.json'),'utf8'));
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
if(hash(await fs.readFile(path.join(root,'data/validated/validated_output_inventory.json')))!==d.source_inventory_sha256)throw new Error('Presentation evidence belongs to a different release inventory.');
for(const [name,fingerprint] of Object.entries(d.source_files))if(hash(await fs.readFile(path.join(root,'data/validated',name)))!==fingerprint)throw new Error('Presentation source changed: '+name);
const head=resolvePresentationFont({fontFamily:'Barlow Condensed'}),body=resolvePresentationFont({fontFamily:'Nunito Sans'});
const C={navy:'#112E3A',rust:'#B84A2B',green:'#23764F',slate:'#5C7580',pale:'#F3F6F7',white:'#FFFFFF'};
const p=Presentation.create({slideSize:{width:1920,height:1080}}),chartOwners=[],tableOwners=[],manifest=[];
const f=n=>Number(n).toLocaleString('en-US',{maximumFractionDigits:0}),pct=(n,k=1)=>(n*100).toFixed(k)+'%';
const source='Fixed county extracts named 20250802. Descriptive period 2020–2024. Linked driver/non-motorist outcomes.';
const srcUrl='https://catalog.data.gov/dataset/crash-reporting-incidents-data';
const fy26='https://assets.montgomerycountymd.gov/files/2026-05/vz-progress-fy26.pdf';
let s;
function text(value,x,y,w,h,size=29,bold=false,fill=C.navy,font=body){const t=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});t.text=String(value);t.text.style={typeface:font,fontSize:size,bold,color:fill,autoFit:'none'};return t;}
function slide(title,scope,foot=source,notes=''){
 s=p.slides.add();s.background.fill=C.white;const number=p.slides.items.length;
 text(title,72,56,1776,168,70,true,C.navy,head);
 if(scope)text(scope,76,244,1772,56,30,false,C.slate);
 if(foot)text(foot,76,1016,1680,50,21,false,C.slate);
 text(String(number),1788,1020,68,32,21,false,C.slate);
 s.speakerNotes.textFrame.setText(notes+'\n'+foot+'\nIndependent portfolio analysis by Abdulla Tarek, revised September 2026 with AI assistance.');
 manifest.push({slide:number,title,scope,foot,notes});return s;
}
function conclusion(value,y=906,size=34){text(value,76,y,1772,90,size,true,C.navy,head);}
function table(values,widths,{x=76,y=348,w=1772,h=472,size=29}={}){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values:values.map(row=>row.map(String))});
 t.borders.assign({fill:'none',width:0});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){const cell=t.getCell(r,c);cell.fill=r===0?C.pale:C.white;cell.text.style={typeface:body,fontSize:size,bold:r===0,color:C.navy};}
 tableOwners.push(p.slides.items.length);return t;
}
function bar(categories,values,{x=76,y=378,w=1772,h=448,max,color=C.rust,pointColors,horizontal=false,format='#,##0',labelSize=31,gap=120,name='Value'}={}){
 // Excel stores 15 significant digits; 12 keeps a portable snapshot without changing displayed values.
 values=values.map(v=>Number(Number(v).toPrecision(12)));
 if(horizontal){categories=[...categories].reverse();values=[...values].reverse();if(pointColors)pointColors=[...pointColors].reverse();}
 const c=s.charts.add('bar',{position:{left:x,top:y,width:w,height:h},categories,series:[{name,values,fill:color,points:pointColors?.map((fill,idx)=>({idx,fill})),valuesFormatCode:format,line:{fill:'none',width:0}}],barOptions:{direction:horizontal?'bar':'column',grouping:'clustered',gapWidth:gap},hasLegend:false,
 xAxis:{visible:true,textStyle:{typeface:body,fontSize:28,fill:C.navy},majorGridlines:null,line:{fill:'none',width:0}},
 yAxis:{visible:false,tickLabelPosition:'none',line:{fill:'none',width:0},min:0,max,majorGridlines:null,numberFormatCode:format},
 dataLabels:{showValue:true,position:'outEnd',numberFormatCode:format,textStyle:{typeface:body,fontSize:labelSize,bold:true,fill:C.navy}},chartFill:C.white,plotAreaFill:C.white,chartLine:{fill:'none'},plotAreaLine:{fill:'none'}});
 applyPresentationChartFont(c,{fontFamily:body});chartOwners.push(p.slides.items.length);return c;
}

// 1. Minimal cover.
slide('Montgomery crash safety\nEvidence for the next site review','', '',srcUrl+'\nFull sources and methods are documented in the notebook, hypothesis register, delivery evidence and model card.');
text('Recorded harm, location applicability\nand a tested area-count benchmark',76,402,1660,150,48,false,C.navy);
text('Abdulla Tarek',76,772,1600,74,46,true,C.navy,head);
text('Data & BI Analyst / Analytics Educator\nIndependent portfolio analysis, September 2026',76,860,1680,100,30,false,C.slate);

// 2. Population and outcome grain.
slide('1,114 reports contain recorded fatal\nor serious driver/non-motorist injury','Crash reports and injured people are different units',source,srcUrl+'\nSource: summary.json. The KSI outcome is a report with any linked driver/non-motorist K/A injury. Passenger-person records are not available. The extracts contain 13 fatal incident classifications without a linked fatal driver/non-motorist record.');
table([['Observed unit','Count','Meaning'],['Crash reports',f(d.summary.crash_qa.crashes),'The report denominator for 2020–2024'],['Reports with recorded KSI',f(d.summary.crash_qa.recorded_ksi_crashes),'Each report counts once, even with several injured people'],['Recorded KSI people',f(d.summary.crash_qa.recorded_ksi_people),'Linked drivers and non-motorists only']],[550,260,962],{h:456});
conclusion('Passenger outcomes are unavailable. This is a partial recorded outcome,\nwith no denominator of trips or distance travelled.',876,38);

// 3. The reviewed prototype, with the material source-coverage warning visible.
slide('Recorded KSI rose in 2024\ndespite fewer crash reports','2023–2024 change in the same fixed-source report population',source,srcUrl+'\nSources: yearly.csv, yearly_decomposition.csv and coverage_by_year.csv. Symmetric accounting decomposition, not a causal attribution.');
text('2024 coverage break: 1,141 unknown driver injuries, or 6.14% of driver records',76,302,1772,42,26,false,C.rust);
text('All crash reports',76,352,816,62,40,true,C.navy,head);text('Reports with recorded KSI',1032,352,816,62,40,true,C.navy,head);
const annual=[2023,2024].map(y=>d.yearly.find(r=>r.year===y));
bar(['2023','2024'],annual.map(r=>r.crashes),{x:76,y:432,w:816,h:358,max:12500,color:C.slate,gap:180,name:'All crash reports'});
bar(['2023','2024'],annual.map(r=>r.recorded_ksi),{x:1032,y:432,w:816,h:358,max:300,gap:180,name:'Reports with recorded KSI'});
text('153 fewer reports',76,820,816,68,42,true,C.slate,head);text('18 more recorded KSI reports',1032,820,816,68,42,true,C.rust,head);
text('The arithmetic split is −3.45 from report volume and +21.45 from severity share.\nThese components describe the change. They do not identify its causes.',76,922,1772,86,29);

// 4. Road-user burden and within-report severity.
const users=d.user_types,shortUser={'Pedestrian involved':'Pedestrian involved','Other non-motorist only':'Other non-motorist','Cyclist, no pedestrian':'Cyclist, no pedestrian','No non-motorist record':'No non-motorist record'};
const ordered=[...users].sort((a,b)=>b.ksi_share-a.ksi_share);
slide('4% of reports involve pedestrians\nThey account for 27% of recorded KSI reports','Road-user groups are mutually exclusive, with pedestrians assigned first',source,srcUrl+'\nSource: user_types.csv. Pedestrian: 1,970 reports / 301 KSI. Cyclist: 646 / 63. Other: 264 / 34. No non-motorist: 45,998 / 716. One report with both pedestrian and cyclist is assigned to pedestrian. Missing non-motorist records do not prove absence.');
text('Recorded KSI share within each group',76,336,1000,60,40,true,C.navy,head);
bar(ordered.map(r=>shortUser[r.group]),ordered.map(r=>r.ksi_share),{x:76,y:414,w:1040,h:442,max:.18,horizontal:true,format:'0.0%',name:'Recorded KSI share'});
table([['Road-user context','KSI / reports'],...ordered.map(r=>[shortUser[r.group],`${f(r.recorded_ksi)} / ${f(r.crashes)}`])],[420,280],{x:1148,y:414,w:700,h:442,size:27});
conclusion('These shares describe recorded crashes. Crossing movements, narratives\nand site geometry still need review before selecting a treatment.',894,36);

// 5. Coding and linkage cover different limitations.
const cov23=d.coverage_by_year.find(r=>r.year===2023),cov24=d.coverage_by_year.find(r=>r.year===2024);
slide('The 2024 coding break limits\nseverity comparisons','Unknown injury and missing linkage cannot be treated as observed safety',source,srcUrl+'\nSource: coverage_by_year.csv. County FY24 annual report documents the January 2024 ACRS change. https://assets.montgomerycountymd.gov/files/FY24_Vision_Zero_Annual_Report.pdf p. 39. Non-KSI incomplete linkage is a report count; unknown driver injury is a person-record count.');
table([['Coverage indicator','2023','2024'],['Unknown driver injury records',`${f(cov23.unknown_driver_injury_people)} / ${f(cov23.recorded_driver_people)}`,`${f(cov24.unknown_driver_injury_people)} / ${f(cov24.recorded_driver_people)}`],['Reports without a driver record',f(cov23.reports_without_driver_record),f(cov24.reports_without_driver_record)],['Non-KSI reports with incomplete linked outcomes',f(cov23.no_recorded_ksi_with_incomplete_linked_coverage),f(cov24.no_recorded_ksi_with_incomplete_linked_coverage)]],[992,390,390],{h:462,size:31});
conclusion('Compare the full period with pre-2024 and known-outcome sensitivities.\nNeither sensitivity recovers missing passenger outcomes.',878,38);

// 6. Adjusted conditional associations with intervals.
const scenarios=['2020–24 all reports with unique tract','2020–23 before coding break','2020–24 known linked injury outcomes'];
const scenarioValues=[...new Set(d.conditional_odds.map(r=>r.scenario))];
const scenarioLabels=['Full 2020–2024','Before 2024 coding change','Known linked outcomes'];
const odds=(scenario,term)=>d.conditional_odds.find(r=>r.scenario===scenario&&r.term===term);
const interval=r=>`${r.odds_ratio.toFixed(2)} (${r.ci_low.toFixed(2)}–${r.ci_high.toFixed(2)})`;
slide('Pedestrian associations persist\nacross the sensitivity populations','Conditional odds ratios with 95% tract-clustered intervals',source,srcUrl+'\nSource: conditional_odds.csv and summary.json conditional_diagnostic_models. Fixed logistic models adjust year, road user, lighting and route class. 232 tract clusters. References: no non-motorist record, daylight, County and 2020. These are conditional associations among recorded reports, with residual confounding and measurement/selection bias.');
table([['Fixed model population','Pedestrian versus no\nnon-motorist record','Dark-unlighted\nversus daylight'],...scenarioValues.map((scenario,i)=>[scenarioLabels[i],interval(odds(scenario,'road_user_Pedestrian involved')),interval(odds(scenario,'lighting_Dark - Unlighted'))])],[670,580,522],{h:484,size:31});
conclusion('The full-population pedestrian odds ratio is 13.05.\nThis does not measure a causal effect or per-trip risk.',884,38);

// 7. Full source reference networks, with identical projection and bounds.
slide('The official HIN and project core\nrepresent different screening populations','Rust shows each selected source network. Gray is the common TIGER road reference.',
 'Official HIN: 2015–2019 outcomes. Project core: 2020–2024 recorded KSI. Geometry alone does not establish road risk.',
 'Sources: public County HIN layer and hash-verified Power BI Network Vertices/Network Segments exports. https://services.arcgis.com/hdlG36cOubTzNDBb/arcgis/rest/services/High_Injury_Network/FeatureServer/0 . The analytical map preserves 6,647 ordered vertices and uses the same EPSG:6487 bounds in both panels. The two panels show separate historical source populations.');
text('Official historic HIN',76,324,860,54,40,true,C.navy,head);text('Project core screen',1012,324,836,54,40,true,C.navy,head);
text('88 source features / 42 road names',76,388,860,44,29,false,C.slate);text('464 pieces / 554 recorded KSI reports',1012,388,836,44,29,false,C.slate);
s.images.add({blob:new Uint8Array(await fs.readFile(path.join(root,'assets/presentation/network_sources.png'))),contentType:'image/png',alt:'Official 2015–19 HIN reference lines on the left, separate 2020–24 project core on the right, with identical projected bounds and 10 km scale bars.',fit:'contain',position:{left:76,top:436,width:1772,height:530}});

// 8. Tie sensitivity rather than a false-precision mileage headline.
const tied=[d.hin_sensitivity.find(r=>r.scenario==='Equal-KSI ties shortest first'),d.hin_sensitivity.find(r=>r.scenario==='Assignment within 150m'),d.hin_sensitivity.find(r=>r.scenario==='Equal-KSI ties longest first')];
slide('Equal-count ties change the core\nfrom 28.1 to 88.5 geometric miles','Each ordering includes 554 of the 1,107 KSI reports assigned to the project network',source,
 srcUrl+'\nSource: hin_sensitivity.csv. Segment lengths vary up to 500 metres. Rank first by KSI count, then shortest length, stable segment ID, or longest length. These are in-sample outcome-defined selections.');
bar(['Shortest tied pieces first','Stable segment ID order','Longest tied pieces first'],tied.map(r=>r.miles),{max:105,format:'0.0',name:'Geometric miles'});
conclusion('The deterministic core is 57.6 miles. Its exact membership is a screening choice,\nwith small counts and regression to the mean still relevant.',890,37);

// 9. Supplemental road exposure audit.
slide('740 road intervals pass the audit\nSelected coverage still limits exposure claims','Official annual AADT and maintenance intervals refine the study scope',
 'Official MDOT snapshots retrieved 9 September 2026. Source URLs and hashes are retained in the supplemental manifest.',
 'Sources: supplemental_audit.json, aadt_study_universe.csv and aadt_candidate_coverage.csv. All same-name spatial competitors are considered before eligibility, including nearest ineligible intervals. Maintenance is distinct from ownership, operation and approval. Roadway-routes item/layer vintage discrepancy remains unresolved.');
table([['Audit step','Observed result'],['Measured road study intervals','1,131'],['Eligible mainline intervals with complete annual coverage','740'],['Road-name and location candidate reports','28,060'],['Ambiguous candidates / nearest interval ineligible','1,005 / 352']],[1232,540],{h:464,size:31});
conclusion('A road-name match is a candidate for verification.\nThe primary shortlist retains count burden and excludes AADT risk.',889,38);

// 10. Spatial correspondence establishes whether a status can apply.
const cases=Object.fromEntries(d.delivery_cases.map(r=>[r.case_id,r]));
slide('The Randolph candidate lies outside\nthe cited historic HIN interval','A shared road name does not establish the same project or treatment coverage',
 'Candidate reports: 2020–2024. Official HIN: 2015–2019. Delivery context: FY25 and FY26 Q3.',
 'Sources: delivery_cases.csv, delivery_evidence.md, County HIN reference geometry. '+fy26+' pp. 6, 8–9. FY25 annual report pp. 24–25: https://assets.montgomerycountymd.gov/files/2026-04/FY25_Vision_Zero_Annual_Report.pdf . Geometric proximity does not establish active design sublimits.');
table([['Candidate','Observed burden','Geographic correspondence','Next review'],['Bel Pre Road',`${cases.bel_pre.candidate_2020_24_reports} reports / ${cases.bel_pre.candidate_2020_24_recorded_ksi} KSI`,'Entire piece within 20 m of the historic HIN line','Check the actual design and signal sublimits'],['Randolph Road',`${cases.randolph.candidate_2020_24_reports} reports / ${cases.randolph.candidate_2020_24_recorded_ksi} KSI`,`${cases.randolph.candidate_to_official_hin_minimum_metres.toFixed(1)} m from the cited HIN interval`,'Identify the candidate’s actual project and agency scope']],[350,360,512,550],{h:414,size:31});
text('Bel Pre’s recorded Rippling Brook project is a traffic signal.\nThe source does not call it a pedestrian hybrid beacon or a delay.',76,834,1772,124,34,false,C.navy);

// 11. A documented delay must retain its stated reason.
slide('Cherry Hill has a documented\nscope and funding review delay','A contrast case, with 6 reports and 2 recorded KSI reports in the project segment',
 'FY26 Q3, January–March 2026, p. 6. FY25 annual report, p. 24. These are dated records, not verified current status.',
 fy26+' p. 6 explicitly attributes delay advancing 35% to 70% design to management review of scope and funding. Stormwater approval and mandatory referral are separate documented dependencies. https://assets.montgomerycountymd.gov/files/2026-04/FY25_Vision_Zero_Annual_Report.pdf p. 24. No causal crash impact or completed approval is established.');
table([['Recorded stage or issue','Decision still to establish'],['35% design, with advancement toward 70% delayed','Management review of scope and funding'],['Project extends beyond the reviewed County HIN feature','Exact project extent and County/State responsibility split'],['Stormwater and mandatory-referral dependencies','Approval record and subsequent design milestone']],[890,882],{h:450,size:32});
conclusion('A useful follow-up records the scope decision, responsible role and milestone.\nThe evidence does not show that the delay caused a crash.',890,37);

// 12. Current institutional context prevents a blanket inactivity narrative.
slide('Documented constraints coexist\nwith funded Vision Zero programs','Current institutional context, read 9 September 2026',
 'FY27 approved Vision Zero chapter, pp.81-1–81-2. Official open solicitation RFP 1195158.',
 'https://assets.montgomerycountymd.gov/files/2026-07/FY27-APPR-PSP-81_VisionZero.pdf reports 171.0 million dollars across supporting programs, with 80.8 million operating and 90.2 million capital, including 10 million federal grants. It is an approved expenditure plan, not actual spending or the coordinator office budget. https://apps.montgomerycountymd.gov/prosolicitation/SolicitationsAndBidsDetails.aspx?id=16496&type=Formal closes 5 October 2026 and is not an awarded contract.');
text('$171.0 million',76,352,1690,136,100,true,C.navy,head);
text('FY27 approved support across County programs\n$80.8m operating and $90.2m capital',76,522,1690,118,43,false,C.navy);
text('The next Vision Zero Action Plan procurement is open,\nwith a listed closing date of 5 October 2026.',76,704,1690,114,39,false,C.navy);
conclusion('These records support specific questions about delivery and coordination.\nThey do not establish actual spending or a completed intervention.',890,37);

// 13. Frozen predictive design and information availability.
slide('Past reports support a tract-year\ncount benchmark for review planning','232 fixed tracts, including areas with zero recorded KSI',
 'Frozen prediction protocol and source fingerprints. Retrospective development folds: 2021–2024.',
 'Sources: prediction_contract.json and docs/prediction_protocol.md. First fitted target 2018. Expanding folds train target years 2018–2020 then evaluate 2021, adding one year for each later fold. Predictors: three lagged KSI counts, three lagged total-report counts, log area and compactness. Count features use log1p. No demographics/equity predictors or 2025 outcomes select the model.');
table([['Design choice','Declared before later evaluation'],['Outcome and unit','Recorded KSI-report count per fixed tract-year'],['Available information','Previous three years of KSI and report counts, plus tract geometry'],['Historical baselines','Global/trailing means and fixed one-year pseudo-history shrinkage'],['Model candidates','Fixed Poisson regression and a small boosting challenger'],['Selection evidence','Four annual backtests, calibration, MAE and deviance']],[530,1242],{h:490,size:30});
conclusion('This is an area-level research benchmark.\nIt does not forecast treatment effects or select a road intervention.',901,37);

// 14. Pooled performance and practical review capacity.
const pooled=Object.fromEntries(d.prediction_development_pooled.map(r=>[r.model,r])),modelOrder=['global_mean','shrinkage','poisson','boosting'];
slide('Poisson lowers mean deviance by 13.5%\nagainst the shrinkage baseline','Development selection uses only the 2021–2024 backtests',
 '928 area-years / 919 assigned recorded KSI reports. Lower deviance is better. Zero and trailing-mean diagnostics remain in the data.',
 'Source: prediction_development_pooled.csv and prediction_selection.json. Poisson deviance 1.182256 versus shrinkage 1.367147, improvement 13.5238%, four annual wins. Poisson predicted 817.3437 versus 919 observed, so aggregate calibration ratio 0.8894. Top 20 each year is a declared review-capacity scenario, not agency policy.');
text('Mean Poisson deviance',76,334,1020,56,40,true,C.navy,head);
bar(['Global historical mean','Shrinkage','Poisson','Boosting'],modelOrder.map(k=>pooled[k].poisson_deviance),{x:76,y:414,w:980,h:432,max:1.8,horizontal:true,color:C.slate,pointColors:[C.slate,C.slate,C.green,C.slate],format:'0.000',name:'Mean Poisson deviance'});
table([['Pooled diagnostic','Shrinkage','Poisson'],['MAE',pooled.shrinkage.mae.toFixed(3),pooled.poisson.mae.toFixed(3)],['Top-20 capture',pct(pooled.shrinkage.top20_per_year_capture),pct(pooled.poisson.top20_per_year_capture)],['Predicted / observed',pooled.shrinkage.total_calibration_ratio.toFixed(3),pooled.poisson.total_calibration_ratio.toFixed(3)]],[410,180,180],{x:1078,y:414,w:770,h:432,size:27});
text('Count accuracy improves, while top-20 capture rises only 1.3 percentage points.',76,890,1772,56,37,true,C.green,head);
text('Poisson still underpredicts the pooled total by 11.1%.',76,936,1772,56,37,true,C.rust,head);

// 15. The failed later-period gate controls the interpretation.
const gate=d.prediction_2025_gates.find(r=>r.check==='drivers_unknown_severity_rate');
slide('2025 fails the label-coverage gate\nIts scores remain a stress result','Driver records with unknown injury severity, as a share of all driver records',
 'Separate official 2025 snapshot acquired 9 September 2026. Non-comparable later-period stress result.',
 'Sources: prediction_2025_gates.csv, prediction_2025_metrics.csv and prediction_2025_result.json. Unknown driver injuries 1,350 of 17,965 = 7.5146%, above 7.1370%. 237 recorded KSI reports. Poisson 2025 deviance 1.0728 versus shrinkage 1.2219 is reported as a stress result. No model reselection and no 2026 forecast.');
bar(['Frozen maximum','Observed 2025'],[gate.limit,gate.value],{x:76,y:370,w:1000,h:448,max:.09,pointColors:[C.slate,C.rust],format:'0.00%',name:'Unknown driver injury share'});
text('7.5146% exceeds 7.1370%',1180,390,660,124,52,true,C.rust,head);
text('The model remains the\ndevelopment-selected Poisson.\n\nThe later score cannot establish\ncomparable forward validation.',1180,570,660,250,34);
conclusion('The failed gate is part of the result.\nA new evaluation needs comparable labels and a fresh documented protocol.',890,38);

// 16. The bounded decision follows the evidence.
slide('The next decision is a verified\nsite-review scope','Location review should connect the observed pattern to the correct delivery record',
 'Portfolio recommendations derived from the bounded quantitative analysis and dated official evidence.',
 'Sources: shortlist_conditions.csv, delivery_cases.csv, governance_evidence.csv and docs/delivery_evidence.md. These are proposed review actions, not agency commitments or treatment recommendations.');
table([['Review need','Concrete output'],['Verify the location','Reconciled report narratives, road identity and candidate coordinates'],['Establish project applicability','Actual design sublimits and asset-specific responsible roles'],['Check the safety mechanism','Movements, crossing conditions, speed and comparable exposure'],['Record the decision','Scope choice, approval dependency and next dated milestone']],[550,1222],{h:504,size:32});
conclusion('The shortlist directs attention. Field evidence and the responsible agencies\nare still needed before choosing or evaluating a treatment.',911,36);

// 17. Assumptions that materially change interpretation.
slide('The analysis keeps its limits\nattached to each result','Method and decision boundaries',
 'See the hypothesis register, prediction protocol, model card and source guide for complete definitions.',
 'Source: project methodology and validated outputs. Policy score is normalized KSI plus 0.5 pedestrian/cyclist and 0.25 disadvantaged-tract emphasis, divided by 1.75. Overlap is deliberate. Historical KABCO valuation appendix uses constant 2020 USD and does not estimate investment return.');
table([['Evidence type','Boundary'],['Descriptive report share','No trip or vehicle-distance denominator, missing passengers'],['Conditional odds ratio','Association among recorded reports, residual confounding and coverage bias'],['Geographic count screen','Unequal pieces, nearest-road errors, ties and regression to the mean'],['Predictive backtest','Fixed area units, modest review gain, failed 2025 comparability'],['Delivery record','Dated milestones and dependencies, no causal treatment-effect estimate']],[580,1192],{h:540,size:29});
conclusion('No treatment benefit, countywide loss estimate or investment return is claimed.',928,36);

// 18. Public review trail and honest authorship.
slide('Sources and authorship','Independent portfolio work by Abdulla Tarek',
 'Original capstone and revision used substantial AI assistance. Reviewable methods do not establish mastery of every technique.',
 srcUrl+'\nhttps://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html\nhttps://montgomeryplanning.org/planning/equity-agenda-for-planning/community-equity-index-analysis/\n'+fy26+'\nhttps://assets.montgomerycountymd.gov/files/2026-07/FY27-APPR-PSP-81_VisionZero.pdf\nPublic project: https://github.com/dtarek41/montgomery-crash-safety-capstone . Complete source hashes, dated claims, code, notebook and model documentation accompany the release.');
text('Observed crash and road evidence',76,356,1772,60,43,true,C.navy,head);
text('County crash-reporting extracts, Census TIGER roads, County CEI,\nofficial historic HIN, and measured MDOT AADT/maintenance snapshots',76,432,1772,116,33);
text('Dated delivery context',76,592,1772,60,43,true,C.navy,head);
text('FY25 and FY26 Q3 progress records, the implementation assessment,\nFY27 approved budget chapter and the open action-plan solicitation',76,670,1772,110,33);
text('Review the notebook and native report alongside the source and model notes.\nThe original and revised work disclose AI assistance and analytical limits.',76,862,1772,116,34);

// Build a new revision, validate native evidence and render the exact finalized file.
const rawCandidate=path.join(build,'candidate-raw.pptx'),candidate=path.join(build,'candidate.pptx'),final=path.join(output,`montgomery-safety-evidence-${version}.pptx`);
await(await PresentationFile.exportPptx(p)).save(rawCandidate);
const tableStyle=await promisify(execFile)(RUNTIME_PYTHON,[path.join(root,'analysis/style_presentation_tables.py'),rawCandidate,candidate]);
await fs.writeFile(path.join(build,'table-style-receipt.json'),tableStyle.stdout);
await fs.writeFile(path.join(build,'slide-manifest.json'),JSON.stringify({source_inventory_sha256:d.source_inventory_sha256,chart_snapshot_precision_significant_digits:12,slides:manifest},null,2));
const charts=[...new Set(chartOwners)],tables=[...new Set(tableOwners)];
const result=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:RUNTIME_PYTHON,integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','18288000,10287000','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:18,requiredNativeChartOwnerSlides:charts,requiredNativeTableOwnerSlides:tables,materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:[head,body]},verifyArtifactToolImport:true,receiptPath:path.join(build,'validation.json')});
console.log(JSON.stringify({finalPath:result.finalPath,finalSha256:result.finalSha256,charts,tables}));
const exact=await PresentationFile.importPptx(await FileBlob.load(final));
for(let i=0;i<exact.slides.items.length;i++){const png=await exact.export({slide:exact.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(build,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));console.log(`Rendered slide ${i+1}`);}
