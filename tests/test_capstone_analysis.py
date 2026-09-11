"""Decision-sensitive tests on synthetic report populations only."""
import pandas as pd
import pytest

from analysis.capstone_analysis import common_months, standardized_light


def reports(year, user, light, n, k):
    return pd.DataFrame({'report_no': range(n), 'year': year, 'road_user': user,
                         'light': light, 'recorded_ksi': [i < k for i in range(n)],
                         'unknown_value_people': 0, 'drivers_person_count': 1})


def test_standardization_excludes_absent_and_sparse_comparison_cells():
    frame = pd.concat([reports(2020, 'A', 'Daylight', 40, 4),
                       reports(2020, 'A', 'Dark - Lighted', 20, 4),
                       reports(2020, 'B', 'Daylight', 30, 15),
                       reports(2020, 'C', 'Daylight', 20, 0),
                       reports(2020, 'C', 'Dark - Lighted', 19, 0)], ignore_index=True)
    # Match the production nullable grouping keys that previously admitted NA cells.
    frame['year'] = frame.year.astype('Int64')
    result = standardized_light(frame)
    row = result.query("population == '2020-2025 all reports'").iloc[0]
    assert row.supported_strata == 1
    assert row.supported_reports == 60
    assert row.excluded_pair_reports == 69
    assert row.daylight_standardized_share == pytest.approx(.1)
    assert row.dark_standardized_share == pytest.approx(.2)
    assert row.difference_pp == pytest.approx(10)


def test_standardization_uses_combined_pair_weights_not_each_lighting_mix():
    frame = pd.concat([reports(2020, 'A', 'Daylight', 80, 8),
                       reports(2020, 'A', 'Dark - Lighted', 20, 4),
                       reports(2021, 'B', 'Daylight', 20, 10),
                       reports(2021, 'B', 'Dark - Lighted', 80, 48)], ignore_index=True)
    row = standardized_light(frame).query("population == '2020-2025 all reports'").iloc[0]
    assert row.supported_reports == 200
    assert row.daylight_standardized_share == pytest.approx(.3)
    assert row.dark_standardized_share == pytest.approx(.4)
    assert row.difference_pp == pytest.approx(10)


def test_common_months_excludes_partial_and_future_months_from_both_years():
    frame = pd.DataFrame({'report_no': range(9), 'year': [2024, 2025, 2025, 2025, 2025, 2026, 2026, 2026, 2026],
                          'month': [1, 1, 8, 9, 12, 1, 8, 9, 12],
                          'recorded_ksi': [True, False, True, True, True, True, True, True, True]})
    result = common_months(frame, '2026-09-09').set_index('year')
    assert result.index.tolist() == [2025, 2026]
    assert result.reports.tolist() == [2, 2]
    assert result.recorded_ksi.tolist() == [1, 2]
    assert result.complete_months.tolist() == [8, 8]
    assert common_months(frame, '2026-01-09').empty
