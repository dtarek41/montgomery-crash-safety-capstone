"""Read-only source diagnostics and a separate rerun of the frozen 2025 model.

No severity imputation, gate revision, model selection or original-output writes.
Only aggregates, public source metadata summaries and fingerprints are exported.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

import pandas as pd

from .core import SEVERITIES, build_crashes, clean_text, prepare_people
from .evaluation_2025 import FIELDS, SOURCES, evaluate, load_snapshot, verify_lock
from .prediction import sha, write_json


def row_multiset(rows):
    """Compare records independently of API ordering, including multiplicity."""
    return Counter(json.dumps(row, sort_keys=True, separators=(',', ':')) for row in rows)


def compare_rows(old, new):
    before, after = row_multiset(old), row_multiset(new)
    return {'old_rows': len(old), 'new_rows': len(new),
            'removed_or_revised_rows': sum((before-after).values()),
            'added_or_revised_rows': sum((after-before).values()),
            'same_record_multiset': before == after}


def label_counts(frame, kind):
    """Independently reconcile raw missingness and unique linked-person counts."""
    raw = frame['Injury Severity'].astype('string')
    normalized = clean_text(raw).str.upper()
    unsupported = ~normalized.isin(set(SEVERITIES) | {'UNKNOWN'})
    if unsupported.any():
        raise ValueError('Unrecognized severity code; no diagnostic recoding allowed.')
    people, qa = prepare_people(frame, kind)
    unknown = people.severity.eq('Unknown')
    return {'raw_rows': len(frame), 'raw_null_injury_rows': int(raw.isna().sum()),
            'raw_blank_injury_rows': int(raw.str.strip().eq('').fillna(False).sum()),
            'raw_nonempty_unknown_token_rows': int((normalized.eq('UNKNOWN') & raw.notna()
                                                   & raw.str.strip().ne('')).sum()),
            'unique_person_rows': len(people), 'duplicate_rows_removed': qa['duplicate_person_rows_removed'],
            'unknown_person_rows': int(unknown.sum()),
            'unknown_person_rate': float(unknown.mean()) if len(people) else None,
            'known_ksi_people': int(people.severity.isin(['K', 'A']).sum()),
            'normalized_source_labels': {str(k): int(v) for k, v in normalized.value_counts().items()}}


def linkage_counts(incidents, people):
    parent_dates = pd.to_datetime(incidents['Crash Date/Time'], format='mixed', errors='raise')
    child_dates = pd.to_datetime(people['Crash Date/Time'], format='mixed', errors='raise')
    if incidents.report_no.duplicated().any():
        raise ValueError('Duplicate parent reports prevent linkage diagnostics.')
    dates = pd.Series(parent_dates.to_numpy(), index=incidents.report_no)
    linked_dates = people.report_no.map(dates)
    return {'orphan_child_rows': int(linked_dates.isna().sum()),
            'linked_child_datetime_mismatches': int((linked_dates.notna() & linked_dates.ne(child_dates)).sum())}


def snapshot_diagnostics(private_dir):
    tables, manifest, _ = load_snapshot(private_dir)
    facts, qa = build_crashes(tables, start='2025-01-01', end='2026-01-01')
    people = {kind: {**label_counts(tables[kind], kind),
                     **linkage_counts(tables['incidents'], tables[kind])}
              for kind in ['drivers', 'non_motorists']}
    for kind in people:
        # Independent severity classification must agree with the frozen report aggregates.
        if people[kind]['unknown_person_rows'] != int(facts[kind+'_unknown_value_people'].sum()):
            raise ValueError('Severity numerator differs from report-level aggregation.')
        if people[kind]['unique_person_rows'] != int(facts[kind+'_person_count'].sum()):
            raise ValueError('Person denominator differs from report-level aggregation.')
    return {'retrieved_at_utc': manifest['retrieved_at_utc'], 'people': people,
            'report_integrity': qa, 'missingness_by_month': [
                {'month': int(month), 'driver_rows': int(group.drivers_person_count.sum()),
                 'unknown_driver_rows': int(group.drivers_unknown_value_people.sum())}
                for month, group in facts.groupby('month')]}


def driver_context_diagnostics(context_dir, snapshot_dir):
    """Flags describe missing records; they never remove them from the gate."""
    context_dir, snapshot_dir = Path(context_dir), Path(snapshot_dir)
    receipt = json.loads((context_dir/'receipt.json').read_text(encoding='utf-8'))
    if sha(context_dir/'drivers_context.json') != receipt['data_sha256']:
        raise ValueError('Driver-context fingerprint changed.')
    if sha(context_dir/'metadata.json') != receipt['metadata_sha256']:
        raise ValueError('Driver-context metadata fingerprint changed.')
    extended = json.loads((context_dir/'drivers_context.json').read_text(encoding='utf-8'))
    base = json.loads((snapshot_dir/'drivers.json').read_text(encoding='utf-8'))
    projected = [{k: row[k] for k in FIELDS['drivers'] if k in row} for row in extended]
    if row_multiset(projected) != row_multiset(base):
        raise ValueError('Driver-context source does not match the dated evaluation records.')
    frame = pd.DataFrame(extended)
    frame['injury_missing'] = clean_text(frame['injury_severity']).str.upper().eq('UNKNOWN')
    flags = frame[['injury_missing', 'driverless_vehicle', 'parked_vehicle']].fillna('<MISSING>')
    grouped = flags.groupby(list(flags.columns), dropna=False).size().reset_index(name='rows')
    missing = frame.loc[frame.injury_missing]
    return {'receipt': receipt, 'projection_matches_evaluation': True,
            'cross_tab': grouped.to_dict('records'),
            'missing_injury_rows': len(missing),
            'missing_injury_driverless_yes': int(missing.driverless_vehicle.str.upper().eq('YES').sum()),
            'missing_injury_parked_yes': int(missing.parked_vehicle.str.upper().eq('YES').sum()),
            'missing_injury_neither_flag': int((missing.driverless_vehicle.str.upper().eq('NO')
                                               & missing.parked_vehicle.str.upper().eq('NO')).sum()),
            'interpretation': 'Neither a parked flag nor a missing field establishes no injury. No rows excluded.'}


def prioritization_review(predictions, selected='poisson', baseline='shrinkage', slots=20):
    """Fixed annual review budgets; report variability without holdout tuning."""
    pair = predictions.loc[predictions.model.isin([selected, baseline])].copy()
    if pair.duplicated(['model', 'year', 'area_id']).any():
        raise ValueError('Duplicate prediction keys would inflate review capacity.')
    rows = []
    for year, group in pair.groupby('year'):
        left = group.loc[group.model.eq(selected)].set_index('area_id').sort_index()
        right = group.loc[group.model.eq(baseline)].set_index('area_id').sort_index()
        if left.empty or not left.index.equals(right.index) or not left.ksi.equals(right.ksi):
            raise ValueError('Models must use identical area outcomes and populations.')
        if len(left) < slots:
            raise ValueError('Review budget exceeds the area universe.')
        picked = []
        for frame in [left, right]:
            picked.append(frame.reset_index().sort_values(['predicted', 'area_id'],
                          ascending=[False, True]).head(slots).set_index('area_id'))
        observed = int(left.ksi.sum())
        captures = [int(frame.ksi.sum()) for frame in picked]
        rows.append({'year': int(year), 'areas': len(left), 'observed_ksi': observed,
                     'review_slots': slots, 'selected_captured_ksi': captures[0],
                     'baseline_captured_ksi': captures[1], 'additional_captured_ksi': captures[0]-captures[1],
                     'capture_difference_pp': 100*(captures[0]-captures[1])/observed if observed else None,
                     'same_selected_areas': len(set(picked[0].index) & set(picked[1].index)),
                     'zero_event_areas': int(left.ksi.eq(0).sum()),
                     'selected_predicted_total': float(left.predicted.sum()),
                     'baseline_predicted_total': float(right.predicted.sum())})
    if len(rows) < 2:
        raise ValueError('Annual variability requires at least two evaluation years.')
    annual = pd.DataFrame(rows)
    omitted = []
    for year in annual.year:
        remaining = annual.loc[annual.year.ne(year)]
        omitted.append({'omitted_year': int(year), 'capture_difference_pp':
                        float(100*remaining.additional_captured_ksi.sum()/remaining.observed_ksi.sum())})
    return {'selected_model': selected, 'baseline': baseline, 'annual': rows,
            'pooled_additional_captured_ksi': int(annual.additional_captured_ksi.sum()),
            'pooled_capture_difference_pp': float(100*annual.additional_captured_ksi.sum()/annual.observed_ksi.sum()),
            'pooled_year_omission_sensitivity': omitted,
            'uncertainty_note': 'Four retrospective years with overlapping training histories; omitting a scored year only recomputes pooled capture, with no refit or reselection. These ranges are not independent prospective evidence or confidence intervals.'}


def run_review(old_dir, new_dir, context_dir, data_dir, cei_path, output_dir):
    """Output must be a new sibling review directory, never the frozen release."""
    old_dir, new_dir, data_dir = map(Path, [old_dir, new_dir, data_dir])
    output_dir = Path(output_dir).resolve()
    for protected in [old_dir, new_dir, Path(context_dir), data_dir]:
        if output_dir == protected.resolve() or protected.resolve() in output_dir.parents:
            raise ValueError('Review output must remain separate from frozen data and private inputs.')
    contract, selection = verify_lock(data_dir)
    # Validate all sensitive inputs before creating outputs.
    before, after = snapshot_diagnostics(old_dir), snapshot_diagnostics(new_dir)
    context = driver_context_diagnostics(context_dir, new_dir)
    source_changes = {}
    fresh_manifest = json.loads((new_dir/'evaluation_acquisition_manifest.json').read_text(encoding='utf-8'))
    for kind in SOURCES:
        old_rows = json.loads((old_dir/(kind+'.json')).read_text(encoding='utf-8'))
        new_rows = json.loads((new_dir/(kind+'.json')).read_text(encoding='utf-8'))
        old_meta = json.loads((old_dir/(kind+'_metadata.json')).read_text(encoding='utf-8'))
        new_meta = json.loads((new_dir/(kind+'_metadata.json')).read_text(encoding='utf-8'))
        def schema(meta):
            return {c['fieldName']: (c['name'], c['dataTypeName'], c.get('description'))
                    for c in meta['columns'] if c['fieldName'] in FIELDS[kind]}
        source_changes[kind] = {**compare_rows(old_rows, new_rows),
            'same_data_file_sha256': sha(old_dir/(kind+'.json')) == sha(new_dir/(kind+'.json')),
            'same_selected_schema': schema(old_meta) == schema(new_meta),
            'rows_updated_at_utc': datetime.fromtimestamp(new_meta['rowsUpdatedAt'], timezone.utc).isoformat(),
            'weekly_updates_declared': 'Weekly' in new_meta.get('description', ''),
            'preliminary_records_declared': 'preliminary' in new_meta.get('description', '').lower()}
    utility = prioritization_review(pd.read_csv(data_dir/'prediction_development_predictions.csv',
                                                dtype={'area_id': 'string'}), selection['selected'],
                                    selection['best_historical_baseline'])
    output_dir.mkdir(parents=True, exist_ok=False)
    frozen = output_dir/'frozen_model_rerun'
    frozen.mkdir()
    seed = ['prediction_contract.json', 'prediction_contract.sha256', 'prediction_input_manifest.json',
            'prediction_execution_manifest.json', 'prediction_selection.json', 'prediction_development_panel.csv',
            'prediction_development_coverage.csv', 'prediction_areas.geojson', 'prediction_development_predictions.csv']
    for name in seed:
        shutil.copyfile(data_dir/name, frozen/name)
    result = evaluate(new_dir, frozen, cei_path)
    unchanged = {path.name: sha(path) == sha(data_dir/path.name) for path in frozen.iterdir()
                 if (data_dir/path.name).is_file() and path.name not in seed}
    report = {'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'purpose': 'New dated source review and evaluation, not a replacement of the frozen 9 September snapshot.',
        'original': before, 'fresh': after, 'source_changes': source_changes,
        'driver_context': context, 'frozen_model_rerun': result, 'rerun_files_equal_to_original': unchanged,
        'development_decision_utility': utility, 'source_manifest': fresh_manifest,
        'no_gate_change': True, 'no_reselection': True, 'no_2025_training_targets': True,
        'frozen_contract_sha256': sha(data_dir/'prediction_contract.json'),
        'original_gate_limit': contract['comparability_thresholds']['drivers_unknown_severity_rate']}
    write_json(output_dir/'review.json', report)
    write_json(output_dir/'receipt.json', {'created_at_utc': report['reviewed_at_utc'],
        'review_code_sha256': sha(Path(__file__)),
        'files': {str(path.relative_to(output_dir)).replace('\\', '/'): sha(path)
                  for path in sorted(output_dir.rglob('*')) if path.is_file()},
        'status': 'Decision checkpoint evidence; not integrated into featured portfolio artifacts.'})
    return {'status': result['status'], 'source_records_unchanged': all(
        row['same_record_multiset'] for row in source_changes.values()),
        'unknown_driver_rows': after['people']['drivers']['unknown_person_rows'],
        'driver_rows': after['people']['drivers']['unique_person_rows'],
        'comparability_passed': result['comparability_passed']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['old-dir', 'new-dir', 'context-dir', 'data-dir', 'cei-path', 'output-dir']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run_review(**vars(args)), indent=2))
