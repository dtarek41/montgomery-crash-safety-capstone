"""Decision-focused analysis of one validated, dated Montgomery release.

Raw records stay private. Public outputs are aggregate tables, public road
reference geometry and explicit reproducibility/claim contracts.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from .core import build_crashes, assign_crashes, METRIC_CRS
from .dashboard_data import aggregate_facts, observed_screen
from .dashboard_detail import aggregate_details, DIMENSIONS
from .diagnostics import road_user_context, count_change_decomposition
from .refresh_dashboard import load_private, reference_geometry, validate_release
from .prediction import sha, write_json

ROOT = Path(__file__).resolve().parents[1]
OBJECTIVES = [
    ('O1', 'Comparable annual burden', 'Describe complete-year recorded harm and test the consequences of the post-2023 injury-coding break.'),
    ('O2', 'Timing and the provisional year', 'Identify reported time patterns and compare the latest two years over common complete calendar months.'),
    ('O3', 'Road-user burden', 'Compare mutually exclusive involvement groups using both report and person denominators.'),
    ('O4', 'Reported circumstances', 'Assess substance, distraction and intersection signals alongside unknown classification and coverage sensitivity.'),
    ('O5', 'First impact and vehicle damage', 'Describe impact and damage at driver-vehicle grain and distinguish overlapping report selections.'),
    ('O6', 'Lighting and environment', 'Test whether descriptive darkness contrasts persist within year and road-user strata and known-injury populations.'),
    ('O7', 'Observed road concentration', 'Build a transparent KSI screening set and test assignment-distance, threshold and cutoff-tie sensitivity.'),
    ('O8', 'Historical HIN and review candidates', 'Compare project reference pieces with the plan-era HIN geometrically and check selected corridor applicability.'),
    ('O9', 'Decision authority and feasible follow-up', 'Code official documentary evidence to connect findings to responsible review actions, delivery constraints and evaluation.')
]


def rate_table(facts, keys):
    out = facts.groupby(keys, dropna=False, observed=True).agg(
        reports=('report_no', 'size'), recorded_ksi=('recorded_ksi', 'sum')).reset_index()
    out['ksi_share'] = out.recorded_ksi / out.reports
    return out


def common_months(facts, latest_date):
    cutoff = pd.Timestamp(latest_date)
    months = cutoff.month - 1
    if months < 1:
        return pd.DataFrame(columns=['year', 'reports', 'recorded_ksi', 'ksi_share', 'complete_months'])
    selected = facts.loc[facts.year.isin([cutoff.year - 1, cutoff.year]) & facts.month.le(months)]
    out = rate_table(selected, 'year')
    out['complete_months'] = months
    return out


def standardized_light(facts, minimum_cell=20):
    """Direct descriptive standardization over jointly supported strata.

    This estimates within-report proportions, not travel risk or a causal
    effect. It neither imputes absent cells nor fixes unknown injury labels.
    """
    rows = []
    known = facts.unknown_value_people.eq(0) & facts.drivers_person_count.gt(0)
    populations = [('2020-2025 all reports', facts),
                   ('2020-2023 before coding break', facts.loc[facts.year.lt(2024)]),
                   ('2024-2025 after coding break', facts.loc[facts.year.ge(2024)]),
                   ('2020-2025 known linked injury', facts.loc[known])]
    for label, population in populations:
        for comparison in ['Dark - Lighted', 'Dark - Unlighted']:
            pair = population.loc[population.light.isin(['Daylight', comparison])]
            groups = rate_table(pair, ['year', 'road_user', 'light'])
            n = groups.pivot(index=['year', 'road_user'], columns='light', values='reports')
            k = groups.pivot(index=['year', 'road_user'], columns='light', values='recorded_ksi')
            if not {'Daylight', comparison} <= set(n.columns):
                continue
            pair_n = n[['Daylight', comparison]]
            # Nullable integer comparisons yield NA for absent cells. Pandas
            # all(skipna=True) would otherwise admit one-sided strata.
            eligible = pair_n.notna().all(axis=1) & pair_n.ge(minimum_cell).fillna(False).all(axis=1)
            nn, kk = pair_n.loc[eligible].astype(float), k.loc[eligible, ['Daylight', comparison]].astype(float)
            if nn.empty:
                continue
            weights = nn.sum(axis=1) / nn.to_numpy().sum()
            day = float((weights * kk.Daylight / nn.Daylight).sum())
            dark = float((weights * kk[comparison] / nn[comparison]).sum())
            rows.append({'population': label, 'comparison': comparison, 'input_reports': len(population),
                         'pair_reports': len(pair), 'supported_reports': int(nn.to_numpy().sum()),
                         'excluded_pair_reports': len(pair) - int(nn.to_numpy().sum()),
                         'supported_strata': int(eligible.sum()), 'minimum_reports_per_cell': minimum_cell,
                         'daylight_standardized_share': day, 'dark_standardized_share': dark,
                         'difference_pp': 100 * (dark - day),
                         'interpretation': 'Year/road-user distribution of jointly supported daylight-plus-comparison reports; descriptive, no exposure or causal adjustment.'})
    return pd.DataFrame(rows)


def period_label(frame, label):
    out = frame.copy()
    out.insert(0, 'population', label)
    return out


def run(raw_root, release_dir, output_dir):
    raw_root, release_dir, output_dir = map(Path, [raw_root, release_dir, output_dir])
    release = validate_release(release_dir)
    tables, source = load_private(raw_root)
    if source != release['source']:
        raise ValueError('Private raw snapshot and accepted release have different provenance.')
    facts, qa = build_crashes(tables, start=release['population']['start_inclusive'],
                             end=release['population']['end_exclusive'])
    if qa != release['integrity']:
        raise ValueError('Reproduced population differs from accepted release.')
    facts['road_user'] = road_user_context(facts)
    roads, official, _ = reference_geometry(ROOT / 'data/dashboard/historical-2020-2024')
    assignment = assign_crashes(facts, roads, 150.)
    reproduced = aggregate_facts(facts, assignment)
    reproduced.update(aggregate_details(facts, tables))
    reconciliation = []
    for name, frame in reproduced.items():
        expected = pd.read_csv(release_dir / (name + '.csv'), dtype={'segment_id': str})
        cols = list(frame.columns)
        # Aggregation row order is not a semantic difference.
        actual = frame.sort_values(cols).reset_index(drop=True)
        expected = expected[cols].sort_values(cols).reset_index(drop=True)
        pd.testing.assert_frame_equal(actual, expected, check_dtype=False)
        reconciliation.append({'table': name, 'rows': len(frame), 'status': 'Exact semantic match',
                               'accepted_sha256': sha(release_dir / (name + '.csv'))})

    latest_date = release['population']['latest_recorded_date']
    partial_year = source['as_of_year']
    if partial_year != 2026 or release['population']['start_inclusive'][:10] != '2020-01-01':
        raise ValueError('This dated capstone interpretation requires a 2020-start, 2026-as-of release; revise narrative before rolling forward.')
    complete = facts.loc[facts.year.lt(partial_year)].copy()
    scopes = [('Complete 2020-2025', complete), ('All release years, 2026 partial', facts)]
    results = {'objectives': pd.DataFrame(OBJECTIVES, columns=['objective_id', 'title', 'question']),
               'aggregate_reconciliation': pd.DataFrame(reconciliation),
               'annual': rate_table(facts, 'year'),
               'matched_months': common_months(facts, latest_date)}
    results['annual']['partial'] = results['annual'].year.eq(partial_year)
    results['annual_decomposition'] = count_change_decomposition(
        rate_table(complete, 'year').rename(columns={'reports': 'crashes'}))
    coverage = []
    for year, group in facts.groupby('year'):
        unresolved = group.unknown_value_people.gt(0) | group.drivers_person_count.eq(0)
        coverage.append({'year': int(year), 'reports': len(group), 'recorded_ksi': int(group.recorded_ksi.sum()),
                         'driver_records': int(group.drivers_person_count.sum()),
                         'unknown_driver_injuries': int(group.drivers_unknown_value_people.sum()),
                         'unknown_driver_injury_share': float(group.drivers_unknown_value_people.sum() / group.drivers_person_count.sum()),
                         'reports_without_driver': int(group.drivers_person_count.eq(0).sum()),
                         'reports_with_any_unknown_linked_injury': int(group.unknown_value_people.gt(0).sum()),
                         'unresolved_negative_reports': int((~group.recorded_ksi & unresolved).sum()),
                         'known_linked_reports': int((~unresolved).sum()),
                         'known_linked_ksi': int((group.recorded_ksi & ~unresolved).sum())})
    results['injury_coverage'] = pd.DataFrame(coverage)
    for name, keys in [('road_users', 'road_user'), ('month', 'month'), ('weekday', 'day_of_week'), ('hour', 'hour')]:
        results[name] = pd.concat([period_label(rate_table(frame, keys), label) for label, frame in scopes], ignore_index=True)
    results['road_users']['report_share'] = results['road_users'].reports / results['road_users'].groupby('population').reports.transform('sum')
    results['road_users']['ksi_burden_share'] = results['road_users'].recorded_ksi / results['road_users'].groupby('population').recorded_ksi.transform('sum')
    contexts = []
    for label, frame in scopes + [('2020-2023 before coding break', complete.loc[complete.year.lt(2024)]),
                                 ('2024-2025 after coding break', complete.loc[complete.year.ge(2024)]),
                                 ('Known linked injury, 2020-2025', complete.loc[complete.unknown_value_people.eq(0) & complete.drivers_person_count.gt(0)])]:
        for dimension in DIMENSIONS:
            out = period_label(rate_table(frame, dimension).rename(columns={dimension: 'category'}), label)
            out['dimension'] = dimension
            out['report_share'] = out.reports / len(frame)
            out['ksi_burden_share'] = out.recorded_ksi / frame.recorded_ksi.sum()
            contexts.append(out)
    results['contexts'] = pd.concat(contexts, ignore_index=True)
    results['lighting_standardization'] = standardized_light(complete)
    for name in ['vehicle_impact_counts', 'vehicle_damage', 'people_counts']:
        data = reproduced[name]
        values = [c for c in data if c in ['reports', 'recorded_ksi', 'vehicles', 'mappable_vehicles', 'people']]
        group = [c for c in data if c not in ['year', 'user_group', *values]]
        results[name] = pd.concat([period_label(part.groupby(group, dropna=False)[values].sum().reset_index(), label)
                                  for label, part in [('Complete 2020-2025', data.loc[data.year.lt(partial_year)]),
                                                      ('All release years, 2026 partial', data)]], ignore_index=True)
    people = results['people_counts']
    results['people_severity'] = people.groupby(['population', 'person_type', 'severity']).people.sum().reset_index()

    screens, rankings = [], []
    for label, frame in scopes:
        counts = reproduced['segment_counts']
        if label.startswith('Complete'):
            counts = counts.loc[counts.year.lt(partial_year)]
        for threshold in [.4, .5, .6]:
            ranked, summary = observed_screen(counts, roads, threshold)
            screens.append({'population': label, 'maximum_assignment_metres': 150, **summary})
            if threshold == .5:
                ranked = ranked.merge(roads[['segment_id', 'road_name']], on='segment_id', validate='one_to_one')
                rankings.append(period_label(ranked, label))
    results['screen_thresholds'] = pd.DataFrame(screens)
    results['screen_ranking'] = pd.concat(rankings, ignore_index=True)
    distances, robustness, selected_sets = [], [], {label: [] for label, _ in scopes}
    for radius in [50, 100, 150]:
        reduced = assignment.copy()
        reduced.loc[reduced.distance_m.gt(radius), 'segment_id'] = pd.NA
        for label, frame in scopes:
            linked = frame.merge(reduced[['report_no', 'segment_id']], on='report_no', validate='one_to_one')
            counts = linked.assign(segment_id=linked.segment_id.fillna('UNASSIGNED')).groupby('segment_id').agg(
                reports=('report_no', 'size'), recorded_ksi=('recorded_ksi', 'sum')).reset_index()
            for threshold in [.4, .5, .6]:
                ranked, summary = observed_screen(counts, roads, threshold)
                row = {'population': label, 'maximum_assignment_metres': radius,
                       'assigned_reports': int(linked.segment_id.notna().sum()),
                       'total_reports': len(frame), 'total_ksi': int(frame.recorded_ksi.sum()), **summary}
                robustness.append(row)
                selected_sets[label].append(set(ranked.loc[ranked.in_screen, 'segment_id']))
                if threshold == .5:
                    distances.append(row)
    results['assignment_sensitivity'] = pd.DataFrame(distances)
    results['screen_robustness_grid'] = pd.DataFrame(robustness)
    stability = []
    for label, sets in selected_sets.items():
        for piece in sorted(set.union(*sets)):
            stability.append({'population': label, 'segment_id': piece,
                              'selected_in_scenarios': sum(piece in selected for selected in sets),
                              'tested_scenarios': len(sets),
                              'meaning': 'Membership under 3 assignment radii x 3 target fractions, with stable-ID tie ordering; not stability under all tied orderings.'})
    results['screen_stability'] = pd.DataFrame(stability).merge(
        roads[['segment_id', 'road_name']], on='segment_id', validate='many_to_one')

    # Geometric overlap is a reference-proximity classification, not HIN membership
    # or evidence that a treatment covered a report's actual location.
    hin_union = official.geometry.union_all()
    overlap = roads[['segment_id', 'road_name', 'length_mi']].copy()
    for radius in [20, 50]:
        buffer = hin_union.buffer(radius)
        # Spatial index avoids intersecting every county road with the large
        # union while retaining exact intersections for all possible matches.
        candidate_indices = roads.sindex.query(buffer, predicate='intersects')
        shares = pd.Series(0., index=roads.index)
        candidates = roads.iloc[candidate_indices]
        shares.loc[candidates.index] = candidates.geometry.intersection(buffer).length / candidates.geometry.length
        overlap[f'length_share_near_{radius}m'] = shares
    overlap_rows = []
    for label, ranked in zip([x[0] for x in scopes], rankings):
        joined = ranked.merge(overlap.drop(columns=['road_name', 'length_mi']), on='segment_id', validate='one_to_one')
        for radius in [20, 50]:
            for in_screen in [False, True]:
                subset = joined.loc[joined.in_screen] if in_screen else joined
                near = subset[f'length_share_near_{radius}m'].ge(.9)
                overlap_rows.append({'population': label, 'selection': '50% screen' if in_screen else 'All reference pieces',
                                     'buffer_metres': radius, 'length_fraction_threshold': .9,
                                     'pieces': len(subset), 'pieces_near_hin': int(near.sum()),
                                     'assigned_ksi_on_pieces_near_hin': int(subset.loc[near, 'recorded_ksi'].sum()),
                                     'assigned_ksi_all_selected_pieces': int(subset.recorded_ksi.sum()),
                                     'meaning': 'KSI assigned to reference pieces with >=90% length within the stated buffer of 2015-2019 HIN geometry; not official HIN outcomes.'})
    results['legacy_hin_proximity'] = pd.DataFrame(overlap_rows)
    cases = pd.read_csv(ROOT / 'data/validated/delivery_cases.csv', dtype={'segment_id': str})
    case_rows = []
    for label, ranked in zip([x[0] for x in scopes], rankings):
        for case in cases.itertuples():
            match = ranked.loc[ranked.segment_id.eq(case.segment_id)].iloc[0]
            case_rows.append({'population': label, 'case_id': case.case_id, 'road_name': case.road_name,
                              'case_selection_basis': case.case_selection_basis,
                              'candidate_2020_24_reports': int(case.candidate_2020_24_reports),
                              'candidate_2020_24_recorded_ksi': int(case.candidate_2020_24_recorded_ksi),
                              'reports': int(match.reports), 'recorded_ksi': int(match.recorded_ksi),
                              'in_screen': bool(match.in_screen),
                              'selected_in_nine_screen_scenarios': sum(case.segment_id in selected for selected in selected_sets[label]),
                              'official_corridor': case.official_limits,
                              'candidate_within_20m_hin_length_share': case.candidate_length_within_20m_official_hin_share,
                              'applicability': case.status_applies_to_candidate,
                              'documentary_period_end': case.latest_context_period_end,
                              'next_review': case.next_decision})
    results['review_cases'] = pd.DataFrame(case_rows)

    population_flow = [{'stage': 'Raw incidents in scoped snapshot', 'rows': len(tables['incidents']), 'unit': 'report'},
                       {'stage': 'Prepared reports, all release years', 'rows': len(facts), 'unit': 'report'},
                       {'stage': 'Complete calendar years 2020-2025', 'rows': len(complete), 'unit': 'report'},
                       {'stage': 'Partial 2026 retained separately', 'rows': len(facts) - len(complete), 'unit': 'report'}]
    results['population_flow'] = pd.DataFrame(population_flow)
    output_dir.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, frame in results.items():
        destination = output_dir / (name + '.csv')
        frame.to_csv(destination, index=False)
        files[destination.name] = {'sha256': sha(destination), 'rows': len(frame), 'columns': list(frame.columns)}
    summary = {'release_id': release['release_id'], 'source_acquired_utc': source['completed_at_utc'],
               'source_modified_unix': max(s['rows_updated_at'] for s in source['sources'].values()),
               'data_through': latest_date, 'raw_source_sha256': {k: v['data_sha256'] for k, v in source['sources'].items()},
               'complete_years': [2020, 2025], 'partial_year': partial_year,
               'all_reports': len(facts), 'all_ksi_reports': int(facts.recorded_ksi.sum()),
               'complete_reports': len(complete), 'complete_ksi_reports': int(complete.recorded_ksi.sum()),
               'complete_ksi_people': int(complete.ksi_people.sum()), 'all_ksi_people': int(facts.ksi_people.sum()),
               'population_qa': qa, 'accepted_release_sha256': sha(release_dir / 'release.json'),
               'code_sha256': sha(Path(__file__)), 'files': files,
               'limits': ['Recorded KSI includes linked drivers/non-motorists only; passengers absent.',
                          'Year completeness does not imply injury-code comparability. Unknown injury rises after 2023.',
                          'Known linked injury is a selected subset, not recovered truth or absence of passengers.',
                          'No travel exposure denominator, causal treatment effect or validated future-risk claim.',
                          'Official HIN is separate 2015-2019 reference geometry; proximity is not membership.',
                          'Vehicle-region report counts overlap; vehicle counts partition regions.',
                          'Existing 2025 prediction comparability failure remains in force; no gate was relaxed.']}
    write_json(output_dir / 'summary.json', summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-root', type=Path, required=True)
    parser.add_argument('--release-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    receipt = run(**vars(args))
    print(json.dumps({k: receipt[k] for k in ['release_id', 'all_reports', 'all_ksi_reports', 'complete_reports', 'complete_ksi_reports']}))
