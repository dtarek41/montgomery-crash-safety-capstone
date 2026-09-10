import pandas as pd
import pytest

from analysis.comparability_review import (compare_rows, driver_context_diagnostics,
    label_counts, linkage_counts, prioritization_review, run_review)
from analysis.evaluation_2025 import comparability_gates
from analysis.prediction import sha, write_json


def test_record_comparison_ignores_order_but_detects_lost_duplicate():
    old = [{'severity': None}, {'severity': 'A'}, {'severity': 'A'}]
    assert compare_rows(old, old[::-1])['same_record_multiset']
    difference = compare_rows(old, old[:2])
    assert difference['removed_or_revised_rows'] == 1
    assert not difference['same_record_multiset']


def test_raw_missingness_reconciles_after_person_dedup_without_negative_imputation():
    frame = pd.DataFrame({'Report Number': ['one']*5, 'Person ID': ['a', 'a', 'b', 'c', 'd'],
        'Injury Severity': [None, None, 'UNKNOWN', ' NO INJURY ', 'INCAPACITATING INJURY'],
        'Driver Substance Abuse': [None]*5, 'Driver Distracted By': [None]*5})
    result = label_counts(frame, 'drivers')
    assert result['raw_null_injury_rows'] == 2
    assert result['raw_nonempty_unknown_token_rows'] == 1
    assert result['unique_person_rows'] == 4
    assert result['duplicate_rows_removed'] == 1
    assert result['unknown_person_rows'] == 2
    assert result['unknown_person_rate'] == .5
    assert result['known_ksi_people'] == 1
    frame.loc[4, 'Injury Severity'] = 'NEW INJURY CODE'
    with pytest.raises(ValueError, match='Unrecognized'):
        label_counts(frame, 'drivers')


def test_linkage_diagnoses_parent_child_date_disagreement_and_orphans():
    incidents = pd.DataFrame({'report_no': ['one', 'two'],
        'Crash Date/Time': ['2025-01-01', '2025-06-01']})
    people = pd.DataFrame({'report_no': ['one', 'two', 'absent'],
        'Crash Date/Time': ['2025-01-01', '2025-06-02', '2025-07-01']})
    assert linkage_counts(incidents, people) == {'orphan_child_rows': 1,
                                               'linked_child_datetime_mismatches': 1}


def test_context_is_source_bound_and_never_drops_parked_missing_injury(tmp_path):
    context, snapshot = tmp_path/'context', tmp_path/'snapshot'
    context.mkdir(); snapshot.mkdir()
    base = [{'report_number': 'one', 'person_id': 'a'},
            {'report_number': 'one', 'person_id': 'b', 'injury_severity': 'No Apparent Injury'}]
    extension = [dict(row, driverless_vehicle='No', parked_vehicle='Yes') for row in base]
    write_json(snapshot/'drivers.json', base)
    write_json(context/'drivers_context.json', extension)
    write_json(context/'metadata.json', {})
    def receipt():
        write_json(context/'receipt.json', {'data_sha256': sha(context/'drivers_context.json'),
                                            'metadata_sha256': sha(context/'metadata.json')})
    receipt()
    result = driver_context_diagnostics(context, snapshot)
    assert result['missing_injury_rows'] == 1
    assert result['missing_injury_parked_yes'] == 1
    assert sum(row['rows'] for row in result['cross_tab']) == 2
    extension[0]['injury_severity'] = 'No Apparent Injury'
    write_json(context/'drivers_context.json', extension); receipt()
    with pytest.raises(ValueError, match='does not match'):
        driver_context_diagnostics(context, snapshot)


def prediction_fixture():
    rows = []
    for year, outcomes in [(2021, [4, 1, 0]), (2022, [0, 2, 3])]:
        for model, scores in [('poisson', [3., 2., 1.]), ('shrinkage', [2., 3., 1.])]:
            rows.extend({'area_id': area, 'year': year, 'model': model, 'ksi': outcome,
                         'predicted': score} for area, outcome, score in zip(['a', 'b', 'c'], outcomes, scores))
    return pd.DataFrame(rows)


def test_prioritization_keeps_annual_budget_and_exposes_a_losing_year():
    frame = prediction_fixture()
    result = prioritization_review(frame, slots=1)
    assert [row['additional_captured_ksi'] for row in result['annual']] == [3, -2]
    assert result['pooled_additional_captured_ksi'] == 1
    assert result['pooled_capture_difference_pp'] == 10
    assert [row['capture_difference_pp'] for row in result['pooled_year_omission_sensitivity']] == [-40, 60]
    frame.loc[0, 'ksi'] = 99
    with pytest.raises(ValueError, match='identical area outcomes'):
        prioritization_review(frame, slots=1)


def test_gate_uses_inclusive_frozen_limit_and_does_not_round_a_failure_away():
    limit = 1141/18592 + .01
    at_limit = pd.DataFrame([{'year': 2025, 'drivers_unknown_severity_rate': limit}])
    assert comparability_gates(at_limit, {'drivers_unknown_severity_rate': limit}).passed.all()
    actual = at_limit.assign(drivers_unknown_severity_rate=1350/17965)
    assert not comparability_gates(actual, {'drivers_unknown_severity_rate': limit}).passed.any()


def test_review_refuses_frozen_output_target_before_any_write(tmp_path):
    old, new, context, data = [tmp_path/name for name in ['old', 'new', 'context', 'data']]
    for protected in [old, new, context, data]:
        for output in [protected, protected/'nested']:
            with pytest.raises(ValueError, match='separate from frozen'):
                run_review(old, new, context, data, tmp_path/'geometry', output)
