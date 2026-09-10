// Revise the original 27-slide deck while retaining its canvas, theme and masters.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const {SKILL_DIR,RUNTIME_PYTHON,RUNTIME_NODE_MODULES,MONTGOMERY_TEMPLATE,MONTGOMERY_SLIDE_BUILD}=process.env;
if(![SKILL_DIR,RUNTIME_PYTHON,RUNTIME_NODE_MODULES,MONTGOMERY_TEMPLATE,MONTGOMERY_SLIDE_BUILD].every(Boolean))throw Error('Set template, private build and bundled runtime paths.');
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(path.join(RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')));
const {applyPresentationChartFont,finalizePresentation}=await import(pathToFileURL(path.join(SKILL_DIR,'container_tools/artifact_tool_utils.mjs')));
const root=process.cwd(),build=path.resolve(MONTGOMERY_SLIDE_BUILD),revision=process.argv[2]||'v1';
if(!/^[a-z0-9-]+$/i.test(revision))throw Error('Invalid revision.');
await fs.mkdir(build,{recursive:true});await fs.mkdir(path.join(build,'output'),{recursive:true});
const source=await fs.readFile(MONTGOMERY_TEMPLATE),hash=x=>createHash('sha256').update(x).digest('hex');
const templateHash='73ee659f92ec6e8186ede85308fec93376a6bbc70767687602874bd62ed1218b';
if(hash(source)!==templateHash)throw Error('This revision requires the original GitHub main 27-slide template.');
const imported=await PresentationFile.importPptx(await FileBlob.load(MONTGOMERY_TEMPLATE));
const before=await imported.inspect({kind:'slide,textbox,shape,image,layout',maxChars:200000});
await fs.writeFile(path.join(build,'source-inspection.ndjson'),before.ndjson);
const proto=imported.toProto();if(proto.slides.length!==27)throw Error('Expected 27 source slides.');
// Replace superseded analytical content. Reuse original slide objects, masters,
// layouts, theme and cover logo. SmartArt contains obsolete raster-era claims.
for(let i=0;i<27;i++)if(i!==1)proto.slides[i].elements= i===0 ? proto.slides[i].elements.filter(e=>e.type===7) : [];
const p=Presentation.load(proto), C={paper:'#F5F2EE',brown:'#3F3533',red:'#EB0E3D',muted:'#615956'};
const serif='Vidaloka',body='Arial', tables=[],charts=[],manifest=[];
const d=JSON.parse(await fs.readFile(path.join(root,'assets/presentation/evidence.json'),'utf8'));
for(const [name,expected]of Object.entries(d.source_files))if(hash(await fs.readFile(path.join(root,'data/validated',name)))!==expected)throw Error('Changed presentation evidence: '+name);
function csv(text){const rows=[];let row=[],v='',q=false;for(let i=0;i<text.length;i++){const c=text[i];if(c==='"'){if(q&&text[i+1]==='"'){v+='"';i++;}else q=!q;}else if(c===','&&!q){row.push(v);v='';}else if(c==='\n'&&!q){row.push(v.replace(/\r$/,''));rows.push(row);row=[];v='';}else v+=c;}if(v||row.length){row.push(v);rows.push(row);}const h=rows.shift();return rows.filter(r=>r.length===h.length).map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]])));}
const extra={};for(const name of ['shortlist_conditions','light','drivers_substance_status','aadt_candidate_coverage'])extra[name]=csv(await fs.readFile(path.join(root,'data/validated',name+'.csv'),'utf8'));
const fmt=x=>Number(x).toLocaleString('en-US',{maximumFractionDigits:0}),pct=x=>(Number(x)*100).toFixed(2)+'%';
const urls={data:'https://catalog.data.gov/dataset/crash-reporting-incidents-data',delivery:'https://assets.montgomerycountymd.gov/files/2026-05/vz-progress-fy26.pdf',repo:'https://github.com/dtarek41/montgomery-crash-safety-capstone'};
let s,number;
function text(value,x,y,w,h,size=24,{font=serif,color=C.brown,bold=false,align='left'}={}){
 const t=s.shapes.add({name:'revised-text-'+s.shapes.items.length,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 t.text=value;t.text.style={typeface:font,fontSize:size,color,bold,alignment:align,autoFit:'none',verticalAlignment:'middle'};return t;
}
function slide(n,title,{dark=false,foot='2020–2024 recorded crash reports. Linked driver and non-motorist outcomes only.',sourceFiles=[],notes=''}={}){
 number=n;s=p.slides.items[n-1];s.background.fill=dark?C.brown:C.paper;
 if(title)text(title,75,48,810,78,36,{color:dark?C.paper:C.brown});
 if(!dark&&n!==1&&n!==2)text(foot,75,491,780,20,11,{font:body,color:C.muted});
 s.speakerNotes.textFrame.setText(notes+'\nSource files: '+sourceFiles.join(', ')+'\n'+urls.data+'\n'+urls.repo+'\n'+foot+'\nIndependent portfolio revision by Abdulla Tarek with AI assistance. September 2026.');
 manifest.push({slide:n,title,dark,sourceFiles,foot,notes});return s;
}
function pause(n,value,notes=''){slide(n,'',{dark:true,notes});text(value,75,185,810,180,38,{color:C.paper,align:'center'});manifest.at(-1).title=value;}
function table(values,widths,{x=75,y=164,w=810,h=250,size=21}={}){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values:values.map(r=>r.map(String))});t.borders.assign({fill:'none',width:0});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){const cell=t.getCell(r,c);cell.fill=r===0?C.brown:C.paper;cell.text.style={typeface:body,fontSize:size,bold:r===0,color:r===0?C.paper:C.brown};}
 tables.push(number);return t;
}
function bar(categories,values,{x=75,y=170,w=810,h=270,horizontal=false,format='#,##0',name='Recorded KSI',max,color=C.red,size=18}={}){
 values=values.map(v=>Number(Number(v).toPrecision(12)));if(horizontal){categories=[...categories].reverse();values=[...values].reverse();}
 const c=s.charts.add('bar',{position:{left:x,top:y,width:w,height:h},categories,series:[{name,values,valuesFormatCode:format,fill:color,line:{fill:'none',width:0}}],barOptions:{direction:horizontal?'bar':'column',grouping:'clustered',gapWidth:130},hasLegend:false,
 xAxis:{visible:true,textStyle:{typeface:body,fontSize:size,fill:C.brown},majorGridlines:null,line:{fill:'none',width:0}},
 yAxis:{visible:false,tickLabelPosition:'none',min:0,max,majorGridlines:null,line:{fill:'none',width:0},numberFormatCode:format},
 dataLabels:{showValue:true,position:'outEnd',numberFormatCode:format,textStyle:{typeface:body,fontSize:size,bold:true,fill:C.brown}},chartFill:C.paper,plotAreaFill:C.paper,chartLine:{fill:'none'},plotAreaLine:{fill:'none'}});
 applyPresentationChartFont(c,{fontFamily:body});charts.push(number);return c;
}

slide(1,'',{foot:'',sourceFiles:['summary.json']});
text('Montgomery County Crash Safety\nRecorded Harm and Road Review',95,257,770,92,39,{align:'center',color:'#000000'});
text('Presented by Abdulla Tarek',110,366,740,35,20,{font:body,color:'#000000',align:'center'});
text('Historical analysis 2020–2024',110,410,740,24,16,{font:body,align:'center'});

slide(2,'',{foot:''});
const agenda={'Vision Zero':'Scope','Problem':'Recorded harm','Objectives':'Questions','Factors':'Associations','Findings':'Road screen','HIN & Exposure':'Exposure limits','Recommendations':'Site review'};
for(const rec of before.ndjson.split('\n').map(x=>JSON.parse(x)).filter(x=>x.slide===2&&x.kind==='textbox'&&agenda[x.text]))p.resolve(rec.id).text=agenda[rec.text];
manifest.at(-1).title='Agenda';

slide(3,'What can the crash records tell us?',{sourceFiles:['summary.json']});
text('Where is severe harm recorded?\n\nWhich locations need a closer review?',90,184,780,192,38);
text('The evidence begins with a clearly defined population.',90,418,780,40,23,{font:body});

slide(4,'The recorded population',{sourceFiles:['summary.json','coverage_by_year.csv']});
text('48,878 crash reports',95,163,770,54,34,{color:C.red});
text('1,114 reports with recorded fatal or serious injury\n1,185 recorded people killed or seriously injured',95,237,770,105,27);
text('People link to one incident before counting reports.\nPassenger outcomes are unavailable, so recorded harm is incomplete.',95,376,770,85,23,{font:body});

slide(5,'Questions for the analysis',{sourceFiles:['hypothesis_register.md']});
['How did recorded reports and severe harm change?','Which recorded contexts are associated with KSI?','Where does assigned severe harm concentrate?','Can traffic references support an exposure comparison?','Which candidates persist when policy weights change?','What needs verification before a treatment decision?'].forEach((t,i)=>text((i+1)+'.  '+t,75,148+i*52,830,43,23));

slide(6,'Recorded KSI rose from 193 to 250',{sourceFiles:['yearly.csv','yearly_decomposition.csv'],notes:'From 2023 to 2024, total reports fell by 153 while recorded KSI reports rose by 18. This is a descriptive decomposition, not a causal effect.'});
bar(d.yearly.map(r=>String(r.year)),d.yearly.map(r=>r.recorded_ksi),{h:240,max:290});
text('2020: 8,070 reports, 2.39% recorded KSI\n2024: 10,623 reports, 2.35% recorded KSI',100,427,770,53,20,{font:body});

slide(7,'One incident, linked recorded outcomes',{sourceFiles:['summary.json','preparation_audit.csv']});
table([['Source','Counting rule'],['Incident reports','One row for each report'],['Driver / non-motorist records','Aggregate people before joining incidents'],['Recorded KSI report','At least one linked fatal or serious injury'],['Unknown injury / passengers','Retain unknowns; passenger outcomes unavailable']],[285,525],{h:275,size:21});

pause(8,'Which recorded contexts are associated\nwith severe harm?');

slide(9,'Pedestrian reports have a higher KSI share',{sourceFiles:['user_types.csv','conditional_odds.csv'],notes:'Conditional pedestrian odds ratio 13.05, 95% interval 11.33–15.04, relative to no non-motorist record. The fixed unique-tract model includes lighting, route and year, with tract-clustered uncertainty. Odds are not probabilities or per-trip risk.'});
bar(['Pedestrian involved','Cyclist, no pedestrian','Other non-motorist only','No non-motorist record'],d.user_types.map(r=>r.ksi_share),{horizontal:true,format:'0.0%',max:.19,y:161,h:266,size:18,name:'Recorded KSI report share'});
text('301 / 1,970 pedestrian reports contain recorded KSI.\nConditional odds ratio: 13.05 (95% interval 11.33–15.04).',90,432,780,50,19,{font:body});

pause(10,'Associations guide review questions.\nThey do not establish causes.');

slide(11,'Unlighted-dark reports show a higher KSI share',{sourceFiles:['light.csv','conditional_odds.csv']});
bar(['Daylight','Dark, unlighted'],[617/31280,67/1844],{x:75,w:470,h:257,max:.045,format:'0.00%',name:'Recorded KSI report share'});
text('67 of 1,844\nUnlighted-dark reports\n\n617 of 31,280\nDaylight reports',595,184,285,211,24);
text('Conditional odds ratio 1.79 (95% interval 1.39–2.32).\nThe pre-2024 sensitivity estimate is 1.94.',90,432,780,50,19,{font:body});

slide(12,'Officer-recorded substance involvement',{sourceFiles:['drivers_substance_status.csv'],notes:'The source records involvement status; this is not a legal DUI determination or a causal contrast. Unknown substance status occurs in 14,487 reports.'});
bar(['None recorded','Recorded involvement','Unknown'],extra.drivers_substance_status.map(r=>r.ksi_share),{y:168,h:250,max:.06,format:'0.00%',name:'Recorded KSI report share'});
text('142 / 3,005 reports with recorded involvement contain KSI.\n14,487 reports have unknown substance status.',90,431,780,51,21,{font:body});

pause(13,'Resources are limited.\nThe screening rule needs to be visible.');

slide(14,'The project observed-burden screen',{sourceFiles:['hin_sensitivity.csv','network_segments.geojson'],notes:'This project screen differs from the official HIN. TIGER reference geometry produces unequal pieces up to 500m. Select the smallest deterministic prefix capturing at least 50% of assigned KSI. Sort by descending recorded KSI and then piece ID.'});
text('43,019 public reference road pieces, each up to 500 m',80,149,810,52,27,{color:C.red});
['1. Assign reports to the nearest road piece within 150 m.','2. Count recorded KSI reports on each piece.','3. Sort by KSI count, then piece ID to resolve ties.','4. Select the smallest prefix capturing at least half.'].forEach((t,i)=>text(t,90,222+i*52,790,44,24));
text('A transparent shortlist for review; no forecast of future road risk.',90,438,790,38,20,{font:body});

slide(15,'Public road geography and recorded burden',{sourceFiles:['network_segments.geojson','hin_sensitivity.csv'],notes:'Only public reference geometry appears in this map. Individual crash coordinates are excluded.'});
s.images.add({blob:await fs.readFile(path.join(root,'assets/validated/network.png')),contentType:'image/png',position:{left:74,top:134,width:812,height:326},fit:'contain',alt:'Public road network and observed severe-harm screen'});
text('1,107 KSI reports assigned within 150 m; 7 unassigned.',90,465,780,25,18,{font:body});

slide(16,'Half the assigned KSI in 57.6 road miles',{sourceFiles:['hin_sensitivity.csv'],notes:'Default ID tie-break: 554/1107=50.05% assigned KSI, 464 road pieces, 57.59738088143341 miles (1.46194% of 3939.78574 reference miles). Equal-count tie alternatives achieve the same burden with 28.0637–88.5421 miles.'});
text('554 of 1,107\nassigned KSI reports',75,178,375,110,34,{color:C.red});
text('464 road pieces\n1.46% of reference miles',75,332,375,94,27);
bar(['Shortest ties','ID tie-break','Longest ties'],[28.0637146455,57.5973808814,88.5420924808],{x:468,y:172,w:420,h:243,max:105,format:'0.0',name:'Geometric miles',size:16});
text('Equal-count ties change the selected mileage.',470,431,415,45,20,{font:body});

slide(17,'Small counts require local evidence',{sourceFiles:['shortlist_conditions.csv'],notes:'These are the ten base-policy review candidates, shown by assigned recorded KSI. Repeated road names identify different reference pieces. All candidates require narrative, ownership and site-condition checks.'});
const top=[...extra.shortlist_conditions].sort((a,b)=>Number(b.recorded_ksi)-Number(a.recorded_ksi));
bar(top.map((r,i)=>r.road_name+(r.road_name==='GEORGIA AVE'?' ('+r.segment_id.slice(0,4)+')':'')),top.map(r=>r.recorded_ksi),{horizontal:true,y:147,h:319,max:4.8,size:15});
text('The ten policy candidates have only 2–4 assigned KSI reports per piece.',90,464,795,26,18,{font:body});

pause(18,'Can traffic references support\na countywide road-risk comparison?');

slide(19,'The exposure evidence is insufficient',{sourceFiles:['aadt_candidate_coverage.csv','aadt_study_universe.csv'],notes:'AADT references vary in date, eligibility and location applicability. Candidate matching is not validated exposure. The analysis withholds countywide per-distance or per-trip risk rankings.'});
table([['Reference check','Result'],['AADT intervals passing eligibility','740 of 1,131'],['Reports with candidate interval assignment','28,060'],['Reports with ambiguous candidates','1,005'],['Nearest same-name interval is ineligible','352']],[575,235],{h:257,size:21});
text('Coverage and matching gaps prevent a defensible countywide risk ranking.',80,442,805,40,23,{color:C.red});

pause(20,'Recorded burden and traffic references\nanswer different questions.\n\nA per-trip ranking remains unsupported.');
pause(21,'Which review candidates persist\nwhen policy priorities change?');

slide(22,'The policy score uses explicit choices',{sourceFiles:['priority_sensitivity.csv','priority_candidate_stability.csv'],notes:'Score = (normalized KSI count + 0.5 normalized pedestrian/cyclist KSI count + 0.25 normalized disadvantaged-tract KSI count) / 1.75. Each component is divided by its maximum segment count. Overlapping subsets deliberately express policy priorities. These are not fitted statistical effects, and the score is not divided by road length.'});
text('Score = (',90,139,790,45,27);
text('1.00 × normalized KSI',105,187,790,47,29,{color:C.red});
text('+ 0.50 × normalized pedestrian / cyclist KSI',105,240,790,47,27);
text('+ 0.25 × normalized disadvantaged-tract KSI',105,293,790,47,27);
text(') / 1.75',90,346,790,45,27);
text('Each component is scaled by its maximum road-piece count.\nThe weights express priorities; sensitivity checks compare choices.',90,427,790,53,20,{font:body});

slide(23,'The shortlist changes with policy weights',{sourceFiles:['priority_sensitivity.csv','priority_candidate_stability.csv']});
bar(['Burden only','Pedestrian / cyclist emphasis','Equity emphasis'],[4,9,8],{y:169,h:248,max:11,name:'Top-ten overlap with base',size:17});
text('Overlap with the base top ten.\nBel Pre and Randolph remain in all four policy scenarios.',85,432,800,53,22,{font:body});

pause(24,'Which candidates deserve\na site review first?');

slide(25,'Candidate geography comes before treatment',{sourceFiles:['delivery_cases.csv','governance_evidence.csv'],foot:'Crash evidence 2020–24. Delivery context FY26 Q3, January–March 2026.',notes:urls.delivery+'\nBel Pre aligns with the cited historic HIN, but the active design sublimits remain unverified. The Randolph candidate is at least 252.06m outside the cited historic HIN interval. Do not transfer named-road project status to an unmatched candidate.'});
text('Bel Pre Road',75,166,380,46,29,{color:C.red});
text('Historic HIN alignment supports review.\n\nVerify whether active design and signal packages cover the candidate piece.',75,229,380,205,24);
text('Randolph Road',520,166,365,46,29,{color:C.red});
text('Candidate lies outside the cited historic HIN interval.\n\nConfirm exact extent, ownership and project applicability.',520,229,365,205,24);

slide(26,'Monitoring needs outcome and coverage measures',{sourceFiles:['coverage_by_year.csv'],notes:'Unknown driver injury increases from 1/18,929 in 2023 to 1,141/18,592 in 2024. The coding break changes what can be compared. Keep recorded outcomes and completeness together.'});
table([['Driver injury completeness','2023','2024'],['Linked driver records','18,929','18,592'],['Unknown injury','1','1,141'],['Unknown share','0.005%','6.14%']],[440,185,185],{y:154,h:220,size:21});
text('Track recorded KSI, missing outcomes and assignment coverage.\nRecheck cutoff ties, policy choices and candidate applicability.',80,402,805,75,24);

slide(27,'',{dark:true,foot:'',sourceFiles:['summary.json','hypothesis_register.md','data_sources_and_reproduction.md']});
text('Thank you',90,151,780,100,74,{color:C.paper,align:'center'});
text('Recorded outcomes 2020–2024\nOfficial historic HIN 2015–2019\nSources and reproducible evidence in the repository',90,297,780,103,23,{font:body,color:C.paper,align:'center'});
text('No causal treatment claims or validated future road-risk ranking.',90,433,780,37,19,{font:body,color:C.paper,align:'center'});

await fs.writeFile(path.join(build,'slide-manifest-'+revision+'.json'),JSON.stringify(manifest,null,2));
const candidate=path.join(build,'candidate-'+revision+'.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
execFileSync(RUNTIME_PYTHON,[path.join(root,'analysis/restore_presentation_fonts.py'),MONTGOMERY_TEMPLATE,candidate],{stdio:'inherit'});
const finalPath=path.join(build,'output','montgomery-crash-safety-'+revision+'.pptx');
const result=await finalizePresentation({workspaceDir:build,candidatePath:candidate,finalPath,pythonExecutable:RUNTIME_PYTHON,
 integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','9144000,5143500','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:27,
 requiredNativeTableOwnerSlides:tables,requiredNativeChartOwnerSlides:charts,materializeLiteralChartWorkbooks:true,
 fontPolicy:{basis:'reference',families:[serif,body],referencePath:MONTGOMERY_TEMPLATE,referenceSha256:templateHash},verifyArtifactToolImport:true,
 receiptPath:path.join(build,'validation-'+revision+'.json')});
console.log(JSON.stringify({finalPath,slides:27,charts,tables,result},null,2));
