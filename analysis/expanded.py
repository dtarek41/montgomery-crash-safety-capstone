"""Reproduce the complete analysis from explicit, versioned local source roots.

This command never downloads, publishes, launches a visible app, substitutes a
sample, or rewrites the frozen prediction design. Raw sources stay outside the
public repository. Prediction metadata/panel must already be versioned in the
chosen output directory, following docs/prediction_protocol.md.
"""
import argparse
import json
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd

from .core import load_sources,build_crashes
from .rebuild import rebuild
from .road_context import load_esri_snapshot,build_study_units,match_crash_candidates
from .delivery_context import run_crosswalk
from .prediction import run_development,sha,write_json
from .evaluation_2025 import evaluate


def write_output_inventory(output_dir):
    """An allowlist prevents superseded draft filenames entering the release."""
    root=Path(output_dir)
    primary=json.loads((root/'primary_output_manifest.json').read_text(encoding='utf-8'))
    for name,fingerprint in primary['files'].items():
        if sha(root/name)!=fingerprint:raise ValueError('Primary artifact changed after rebuild: '+name)
    names=set(primary['files'])|{'primary_output_manifest.json','aadt_candidate_coverage.csv','aadt_study_universe.csv',
        'delivery_cases.csv','delivery_case_geometry.geojson','governance_evidence.csv','supplemental_source_manifest.json','supplemental_audit.json'}
    for name in ['contract.json','contract.sha256','input_manifest.json','execution_manifest.json',
                 'execution_manifest.v1-2026-09-09T084429Z.json','areas.geojson','development_panel.csv','development_coverage.csv',
                 'development_predictions.csv','development_metrics.csv','development_pooled.csv','spatial_slices.csv','spatial_transfer.csv',
                 'selection.json','2025_panel.csv','2025_coverage.csv','2025_gates.csv','2025_source_codes.csv','2025_predictions.csv',
                 '2025_metrics.csv','2025_result.json','2025_source_manifest.json','calibration.csv','coverage_sensitivity.csv']:
        names.add('prediction_'+name)
    result={'generated_at_utc':datetime.now(timezone.utc).isoformat(),
        'scope':'Current primary, supplemental and locked prediction artifacts only. Draft files outside this inventory are excluded.',
        'files':{name:sha(root/name) for name in sorted(names)}}
    write_json(root/'validated_output_inventory.json',result)
    return result


def verify_supplemental(root,name):
    folder=Path(root)/name
    manifest=json.loads((folder/'acquisition_manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['files']:
        filename=entry['file']
        if Path(filename).name!=filename:raise ValueError('Unexpected source receipt path.')
        if sha(folder/filename)!=entry['sha256']:raise ValueError('Supplemental source fingerprint changed: '+name)
    return manifest


def supplemental_outputs(source_root,supplemental_root,output_dir):
    supplemental_root,output_dir=Path(supplemental_root),Path(output_dir)
    receipts={}
    for group,name in [('mdot-v2','aadt_segments'),('mdot-v2','maintenance_responsibility'),
                       ('mdot-v2','roadway_routes'),('county','official_hin_2015_19')]:
        receipts[name]=verify_supplemental(supplemental_root/group,name)
    mdot=supplemental_root/'mdot-v2'
    aadt=load_esri_snapshot(mdot/'aadt_segments/county_features.esri.json',require_measures=True)
    maintenance=load_esri_snapshot(mdot/'maintenance_responsibility/county_features.esri.json',require_measures=True)
    routes=load_esri_snapshot(mdot/'roadway_routes/county_features.esri.json',require_measures=True)
    units=build_study_units(aadt,maintenance)
    tables,_=load_sources(Path(source_root));facts,_=build_crashes(tables)
    candidates=match_crash_candidates(facts,units)
    coverage=facts[['report_no','year','recorded_ksi']].merge(candidates,on='report_no',validate='one_to_one')
    coverage=coverage.groupby(['year','assignment_status']).agg(reports=('report_no','size'),ksi=('recorded_ksi','sum')).reset_index()
    coverage.to_csv(output_dir/'aadt_candidate_coverage.csv',index=False)
    pd.DataFrame(units.drop(columns='geometry')).to_csv(output_dir/'aadt_study_universe.csv',index=False)
    run_crosswalk(source_root,supplemental_root,output_dir)
    write_json(output_dir/'supplemental_source_manifest.json',receipts)
    write_json(output_dir/'supplemental_audit.json',{'aadt_features':len(aadt),'maintenance_features':len(maintenance),
        'measured_route_features':len(routes),'eligible_aadt_intervals':int(units.eligibility.sum()),
        'candidate_reports':int(candidates.assignment_status.eq('Road-name and location candidate').sum()),
        'ambiguous_reports':int(candidates.assignment_status.eq('Ambiguous interval candidates').sum()),
        'nearest_ineligible_reports':int(candidates.assignment_status.eq('Nearest same-name interval is ineligible').sum()),
        'limits':['Selected road/name coverage; no countywide exposure/risk metric.',
                  'Maintenance does not establish ownership, operations or design approval.',
                  'Roadway routes item/layer vintage discrepancy remains unresolved.',
                  'Official HIN is a separate 2015–19 plan-era population.']})


def run(source_root,supplemental_root,evaluation_root,output_dir):
    source_root,output_dir=Path(source_root),Path(output_dir)
    contract=json.loads((output_dir/'prediction_contract.json').read_text(encoding='utf-8'))
    _,manifest=load_sources(source_root)
    if manifest!=contract['original_sources']:raise ValueError('Primary sources differ from the frozen project sources.')
    summary,*_=rebuild(source_root,output_dir)
    supplemental_outputs(source_root,supplemental_root,output_dir)
    selection=run_development(output_dir)
    evaluation=evaluate(evaluation_root,output_dir,source_root/'final/raw_data/CEI/Community_Equity_Index_(CEI).geojson')
    write_output_inventory(output_dir)
    return {'primary_reports':summary['crash_qa']['crashes'],'primary_recorded_ksi':summary['crash_qa']['recorded_ksi_crashes'],
            'selected_count_model':selection['selected'],'later_evaluation_status':evaluation['status']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['source-root','supplemental-root','evaluation-root','output-dir']:p.add_argument('--'+arg,type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(run(args.source_root,args.supplemental_root,args.evaluation_root,args.output_dir),indent=2))
