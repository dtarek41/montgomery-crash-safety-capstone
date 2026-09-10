"""Dated official delivery evidence and auditable geometric crosswalks.

The qualitative register is deliberately hand-curated from cited primary
documents; it is not inferred from crash counts or scraped project statuses.
"""
from pathlib import Path
import json
import geopandas as gpd
import pandas as pd

from .road_context import load_esri_snapshot,normalized_road_name
from .core import METRIC_CRS

FY25='https://assets.montgomerycountymd.gov/files/2026-04/FY25_Vision_Zero_Annual_Report.pdf'
Q3='https://assets.montgomerycountymd.gov/files/2026-05/vz-progress-fy26.pdf'
ASSESSMENT='https://assets.montgomerycountymd.gov/files/2026-04/MoCo_VZ_Assessment_Final_Report_PUBLIC.pdf'

# Evidence-specific dates and pages prevent a later case summary from shifting
# the date or scope of an earlier fact. Text is a paraphrase, not a quotation.
EVIDENCE=[
    ('G01','bel_pre','Documented milestone','2026-01-01 to 2026-03-31','6',Q3,
     'Flex-post and marking design underway between Plaza del Mercado and Argyle Middle School; outreach planned.',
     'MCDOT / County HIN reporting','Active design sublimits need comparison with the candidate; no named delay.'),
    ('G02','bel_pre','Documented milestone','2026-01-01 to 2026-03-31','8',Q3,
     'A traffic signal at Bel Pre Road and Rippling Brook is listed under construction.',
     'County protected-crossings reporting','Construction status does not establish completion, effectiveness, or every operating/approval role.'),
    ('G03','randolph','Documented completion','2024-07-01 to 2025-06-30','25',FY25,
     'Short-term signs and markings are reported completed on Randolph between Connecticut and Georgia.',
     'MCDOT / County HIN reporting','Nearby project context only: the project candidate is outside this reference corridor.'),
    ('G04','randolph','Documented milestone','2026-01-01 to 2026-03-31','6',Q3,
     'County finalizing medium-term design after June 2025 public input for Connecticut–Georgia.',
     'County design/delivery role','Design activity is not a named delay and does not apply automatically to the outside candidate.'),
    ('G05','randolph','Documented dependency','2026-01-01 to 2026-03-31','9',Q3,
     'Signal-treatment installations along Connecticut–Georgia remain pending additional changes or planned construction.',
     'MCDOT signal-timing action reporting','The dependency belongs to the cited corridor, not the separately located candidate.'),
    ('G06','cherry_hill','Documented milestone','2024-07-01 to 2025-06-30','24',FY25,
     'Bikeway project at 35% design; MCDOT preparing the Planning Board mandatory-referral submission.',
     'MCDOT preparation / Planning Board review path','Project extent is Old Columbia Pike–County Line; match the full extent before assigning the candidate.'),
    ('G07','cherry_hill','Explicit documented delay','2026-01-01 to 2026-03-31','6',Q3,
     'Advancement from 35% to 70% design delayed while management reviews scope and funding needs.',
     'Project management scope/funding decision','A delivery constraint, not a proven cause of crashes or an estimate of preventable harm.'),
    ('G08','cherry_hill','Documented dependency','2026-01-01 to 2026-03-31','6',Q3,
     'Stormwater-management plan submitted for approval.',
     'Project submission; approving role needs project-record verification','Submission is not approval; do not treat every permit dependency as an actual delay.'),
    ('G09','county','Assessment recommendation','Assessment dated December 2025','25',ASSESSMENT,
     'Assessment recommends clearer shared workflows, responsibility and coordination across agencies, including SHA.',
     'Independent assessment recommendations to County/State partners','A recommended improvement, not an implemented commitment or case-specific causal explanation.'),
    ('G10','county','Adopted institutional concern','2023-10-10','24',
     'https://apps.montgomerycountymd.gov/ccllims/DownloadFilePage?FileName=11991_1_25294_Resolution_20-300_Adopted_20231010.pdf',
     'Adopted pedestrian-plan resolution identifies differing standards and uncertain SHA access-permit review timelines as potential obstacles.',
     'County Council adopted policy context','Potential obstacles do not establish a specific project delay or political motive.'),
    ('G11','county','Documented collaboration','Notice dated 2025-07-15','Press release',
     'https://roads.maryland.gov/mdotsha/pages/pressreleasedetails.aspx?PageId=0&newsId=5408',
     'SHA announced MD650 safety construction following coordination and County sidewalk/ramp work in 2024.',
     'SHA construction / County preceding related work','Later delivery example; no effect claim about the project’s 2020–24 baseline.'),
    ('G12','county','Program-reported delivery','2024-07-01 to 2025-06-30','3',FY25,
     'The County reports completing 91% of planned Vision Zero work for FY25.',
     'County annual program reporting','This work-plan metric is not the share of construction projects complete or a causal safety-effect estimate.')]


def governance_evidence():
    return pd.DataFrame(EVIDENCE,columns=['evidence_id','case_id','evidence_class','source_period','source_pages','source_url',
                                        'documented_fact','responsible_role_scope','interpretation_limit'])

CASES=[
    {'case_id':'bel_pre','road_name':'BEL PRE RD','segment_id':'4adc8d70c8dba43f4a9ae863','official_fid':22,
     'official_limits':'Georgia Avenue to Layhill Road','endpoint_road_a':'GEORGIA AVE','endpoint_road_b':'LAYHILL RD',
     'stage':'Design underway; separate Rippling Brook signal under construction',
     'delivery_gate':'Design/outreach milestone; no case-specific delay documented',
     'next_decision':'Check whether candidate conditions are already covered by the active design and signal packages.',
     'monitor':'Verified sublimits, approved scope, outreach outcome and construction status'},
    {'case_id':'randolph','road_name':'RANDOLPH RD','segment_id':'e3c5bf6c7da4464f3b1d9181','official_fid':26,
     'official_limits':'Connecticut Avenue to Georgia Avenue','endpoint_road_a':'CONNECTICUT AVE','endpoint_road_b':'GEORGIA AVE',
     'stage':'Medium-term design being finalized; short-term signs/markings reported complete in FY25',
     'delivery_gate':'Signal installations pending additional changes or planned construction; not labelled a delay',
     'next_decision':'Reconcile the candidate with the current design and signal-phasing scope before proposing extra work.',
     'monitor':'Final design scope, pending installation dependency and documented approval decision'},
    {'case_id':'cherry_hill','road_name':'CHERRY HILL RD','segment_id':'07f4261530937bd265fe2ac9','official_fid':39,
     'official_limits':'Old Columbia Pike to County Line (project extent; HIN feature is only a candidate match)',
     'endpoint_road_a':'OLD COLUMBIA PIKE','endpoint_road_b':None,
     'stage':'35% design; advancement to 70% explicitly delayed',
     'delivery_gate':'Management review of scope and funding; stormwater approval and mandatory-referral path',
     'next_decision':'Resolve project extent and the County/State responsibility split, then review scope/funding alternatives.',
     'monitor':'Scope/funding decision, stormwater approval, mandatory referral and 70% design milestone'}]


def build_crosswalk(priority,official_hin,roads):
    priority=priority.to_crs(METRIC_CRS);official_hin=official_hin.to_crs(METRIC_CRS)
    roads=roads.to_crs(METRIC_CRS).copy()
    roads['name_key']=roads.FULLNAME.map(normalized_road_name)
    rows=[];geometries=[]
    for case in CASES:
        selected=priority.loc[priority.segment_id.eq(case['segment_id'])]
        official=official_hin.loc[official_hin.FID.eq(case['official_fid'])]
        if len(selected)!=1 or len(official)!=1:raise ValueError('Expected one candidate and one explicit official HIN feature.')
        segment=selected.iloc[0];hin=official.iloc[0]
        if normalized_road_name(hin.ROAD_NAME)!=case['road_name'] or segment.road_name!=case['road_name']:
            raise ValueError('Geometric candidate and official feature road names disagree.')
        parts=list(hin.geometry.geoms) if hin.geometry.geom_type=='MultiLineString' else [hin.geometry]
        # Endpoint distances are supporting evidence, not silent geocoding.
        from shapely.geometry import Point
        ends=[Point(part.coords[0]) for part in parts]+[Point(part.coords[-1]) for part in parts]
        result={**case,'official_hin_vintage':'2015–19 plan-era network; last layer edit January 2023',
                'official_owner_attribute':hin.OWN_NAME,'official_hin_label':hin.HIN_P,
                'candidate_2020_24_reports':int(segment.crashes),'candidate_2020_24_recorded_ksi':int(segment.ksi_count),
                'candidate_base_rank':int(segment.rank_base),'candidate_to_official_hin_minimum_metres':float(segment.geometry.distance(hin.geometry)),
                'official_historic_ksi':int(hin.KSI_201520),'official_historic_measure_miles':float(hin.Seg_Ln_Mi),
                'latest_context_period_end':'2026-03-31','latest_context_period':'FY26 Q3: January–March 2026',
                'supporting_evidence':json.dumps(governance_evidence().loc[lambda x:x.case_id.eq(case['case_id']),
                    ['evidence_id','source_period','source_pages','source_url']].to_dict('records'),ensure_ascii=False),
                'responsible_delivery_role':'MCDOT / County HIN delivery reporting',
                'operations_role':'Asset-specific operating authority not established by these extracts',
                'approval_role':'Named final approval authority not established; verify project record',
                'case_selection_basis':'Stable candidate in four tested weighting scenarios' if case['case_id']!='cherry_hill' else 'Documented delay contrast; not a base top-10 candidate'}
        for radius in [20.,50.]:
            result[f'candidate_length_within_{int(radius)}m_official_hin_share']=float(segment.geometry.intersection(hin.geometry.buffer(radius)).length/segment.geometry.length)
        for suffix in ['a','b']:
            name=case['endpoint_road_'+suffix]
            candidates=roads.loc[roads.name_key.eq(name)] if name else roads.iloc[:0]
            result['official_endpoint_to_'+suffix+'_metres']=min((point.distance(line) for point in ends for line in candidates.geometry),default=None)
        # Report the two independent checks without asserting that the reference
        # line proves today's ownership, approved design boundary or crash location.
        result['geometric_crosswalk_status']='Candidate lies substantially along official HIN feature' if result['candidate_length_within_20m_official_hin_share']>=.9 else 'Candidate is outside the cited official reference corridor'
        result['status_applies_to_candidate']='Source status is corridor context; active design sublimits still need verification'
        if case['case_id']=='randolph':
            result['status_applies_to_candidate']='No: candidate is outside the cited corridor; this is nearby project context only'
            result['next_decision']='Verify the candidate coordinates and identify its actual project/agency scope; do not attach Connecticut–Georgia status to it.'
        if case['case_id']=='cherry_hill':result['approval_role']='Stormwater plan submitted for approval; Planning Board mandatory-referral path documented'
        rows.append(result)
        geometries.append({'case_id':case['case_id'],'layer':'project_candidate','geometry':segment.geometry})
        geometries.append({'case_id':case['case_id'],'layer':'official_plan_era_hin','geometry':hin.geometry})
    return pd.DataFrame(rows),gpd.GeoDataFrame(geometries,crs=METRIC_CRS).to_crs(4326)


def run_crosswalk(source_root,supplemental_dir,data_dir):
    source_root,supplemental_dir,data_dir=map(Path,[source_root,supplemental_dir,data_dir])
    priority=gpd.read_file(data_dir/'segments_priority.geojson')
    official=load_esri_snapshot(supplemental_dir/'county/official_hin_2015_19/county_features.esri.json')
    roads=gpd.read_file(source_root/'final/raw_data/shapefile of county/tl_2024_24031_roads.shp')
    crosswalk,geometry=build_crosswalk(priority,official,roads)
    crosswalk.to_csv(data_dir/'delivery_cases.csv',index=False)
    governance_evidence().to_csv(data_dir/'governance_evidence.csv',index=False)
    geometry.to_file(data_dir/'delivery_case_geometry.geojson',driver='GeoJSON')
    return crosswalk
