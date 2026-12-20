"""Versioned public detail cubes. No event identifiers or event geometry leave here.

Context is report grain, people is unique linked-person grain, and vehicle
regions select reports by ANY linked driver vehicle. Region report totals
overlap and must never be added. Detail dimensions cannot filter road rows.
"""
from __future__ import annotations
import json
from itertools import combinations
import re
from pathlib import Path
import numpy as np
import pandas as pd
from .core import clean_text, prepare_people
from .diagnostics import USER_GROUPS, road_user_context
from .prediction import sha

VERSION = 2
DIMENSIONS = ('light', 'weather', 'surface_condition', 'traffic_control',
              'intersection_type', 'route_type', 'drivers_substance_status',
              'drivers_distraction_status')
REGIONS = ('all', 'front', 'front-right', 'right', 'rear-right', 'rear',
           'rear-left', 'left', 'front-left', 'unknown')
KEYS = ['year', 'user_group']
SCHEMAS = {
    'context_counts': KEYS + ['dimension', 'category', 'reports', 'recorded_ksi'],
    'vehicle_impact_counts': KEYS + ['impact_region', 'reports', 'recorded_ksi', 'vehicles', 'mappable_vehicles'],
    'vehicle_damage': KEYS + ['impact_region', 'damage_category', 'vehicles'],
    'people_counts': KEYS + ['person_type', 'severity', 'light', 'people'],
}
TEXT = {'dimension', 'category', 'impact_region', 'damage_category', 'person_type', 'severity', 'light'}
GRAINS = {k: [c for c in v if c not in {'reports', 'recorded_ksi', 'vehicles', 'mappable_vehicles', 'people'}] for k, v in SCHEMAS.items()}
WORDS = ('TWELVE', 'ONE', 'TWO', 'THREE', 'FOUR', 'FIVE', 'SIX', 'SEVEN', 'EIGHT', 'NINE', 'TEN', 'ELEVEN')
CLOCK_REGIONS = ('front', 'front-right', 'front-right', 'right', 'rear-right', 'rear-right', 'rear', 'rear-left', 'rear-left', 'left', 'front-left', 'front-left')
IMPACT_CODES = {w + 'OCLOCK': r for w, r in zip(WORDS, CLOCK_REGIONS)}
SPECIAL_CODES = {'', 'UNKNOWN', 'CARGOLOSS', 'NONCOLLISION', 'ROOFTOP', 'TOP', 'UNDERSIDE', 'VEHICLENOTATSCENE'}
DAMAGE_CODES = {'Destroyed', 'Disabling', 'Functional', 'N/A', 'No Damage', 'Other', 'Superficial', 'Unknown', 'Vehicle Not At Scene'}
CATEGORY_FILE = Path(__file__).resolve().parents[1] / 'assets/dashboard/detail_categories.json'


def reviewed_categories():
    """Accept complete source labels only. Some control names contain commas."""
    policy = json.loads(CATEGORY_FILE.read_text(encoding='utf-8'))
    categories = {key: set(values) for key, values in policy['categories'].items()}
    controls = sorted(set(policy['traffic_control_components']))
    if 'Unknown' in controls or '' in controls:
        raise ValueError('Missing traffic controls must stand alone.')
    # Generate the finite vocabulary from the reviewed file, never from source
    # records. Keep one combination as one category, so each report counts once.
    for size in (2, 3):
        for group in combinations(controls, size):
            label = ', '.join(group)
            if len(label) <= 120:
                categories['traffic_control'].add(label)
    return categories


CATEGORIES = reviewed_categories()


def impact_region(value):
    code = re.sub(r'[^A-Z0-9]', '', str(value).upper()) if pd.notna(value) else ''
    if code not in IMPACT_CODES and code not in SPECIAL_CODES:
        raise ValueError('Unreviewed first-impact category requires review.')
    return IMPACT_CODES.get(code, 'unknown')


def aggregate_details(facts, tables):
    facts = facts.copy()
    if not facts.report_no.is_unique:
        raise ValueError('Detail cubes require one row per crash report.')
    facts['user_group'] = road_user_context(facts).map({v: i for i, v in enumerate(USER_GROUPS)})
    if facts.user_group.isna().any():
        raise ValueError('Unknown road-user group.')
    contexts = []
    for dim in DIMENSIONS:
        f = facts.copy(); f['category'] = clean_text(f[dim]); f['dimension'] = dim
        contexts.append(f.groupby(KEYS + ['dimension', 'category'], observed=True).agg(
            reports=('report_no', 'size'), recorded_ksi=('recorded_ksi', 'sum')).reset_index())
    drivers = tables['drivers'].copy()
    if not drivers.report_no.isin(facts.report_no).all():
        raise ValueError('Vehicle has no matching report in the declared population.')
    ids = drivers['Vehicle ID'].astype('string').str.strip()
    if ids.isna().any() or ids.eq('').any() or not ids.is_unique:
        raise ValueError('Vehicle identifiers must be present and unique.')
    drivers['impact_region'] = drivers['Vehicle First Impact Location'].map(impact_region)
    drivers['damage_category'] = clean_text(drivers['Vehicle Damage Extent']).str.title().replace({'N/A': 'N/A'})
    if set(drivers.damage_category) - DAMAGE_CODES:
        raise ValueError('Unreviewed vehicle damage category requires review.')
    drivers = drivers.merge(facts[['report_no', *KEYS, 'recorded_ksi']], on='report_no', validate='many_to_one')
    counts, damage = [], []
    for region in REGIONS:
        v = drivers if region == 'all' else drivers.loc[drivers.impact_region.eq(region)]
        reports = facts if region == 'all' else facts.loc[facts.report_no.isin(v.report_no)]
        f = reports.groupby(KEYS, observed=True).agg(reports=('report_no', 'size'), recorded_ksi=('recorded_ksi', 'sum')).reset_index()
        n = v.groupby(KEYS, observed=True).agg(vehicles=('Vehicle ID', 'size'), mappable_vehicles=('impact_region', lambda s: s.ne('unknown').sum())).reset_index()
        f = f.merge(n, on=KEYS, how='left', validate='one_to_one').fillna(0)
        f['impact_region'] = region; counts.append(f)
        d = v.groupby(KEYS + ['damage_category'], observed=True).size().reset_index(name='vehicles')
        d['impact_region'] = region; damage.append(d)
    people = []
    for kind in ('drivers', 'non_motorists'):
        p, _ = prepare_people(tables[kind], kind)
        p = p.merge(facts[['report_no', *KEYS, 'light']], on='report_no', validate='many_to_one')
        if kind == 'drivers':
            p['person_type'] = 'Driver'
        else:
            p['person_type'] = np.select([p.pedestrian, p.cyclist], ['Pedestrian', 'Cyclist'], default='Other non-motorist')
        people.append(p.groupby(KEYS + ['person_type', 'severity', 'light'], observed=True).size().reset_index(name='people'))
    result = {'context_counts': pd.concat(contexts, ignore_index=True),
              'vehicle_impact_counts': pd.concat(counts, ignore_index=True),
              'vehicle_damage': pd.concat(damage, ignore_index=True),
              'people_counts': pd.concat(people, ignore_index=True)}
    for name, frame in result.items():
        frame = frame.reindex(columns=SCHEMAS[name])
        for col in set(frame) - TEXT: frame[col] = frame[col].astype(int)
        result[name] = frame.sort_values(GRAINS[name]).reset_index(drop=True)
    return result


def validate_details(frames, coverage, integrity):
    totals = coverage.groupby(KEYS)[['reports', 'recorded_ksi']].sum().sort_index()
    for name, frame in frames.items():
        if list(frame) != SCHEMAS[name] or frame.isna().any().any() or frame.duplicated(GRAINS[name]).any():
            raise ValueError('Detail schema, missing value or grain violation: ' + name)
        for col in set(frame) - TEXT:
            values = pd.to_numeric(frame[col], errors='coerce')
            if values.isna().any() or (~np.isfinite(values)).any() or values.lt(0).any() or values.mod(1).ne(0).any():
                raise ValueError('Detail counts must be nonnegative integers: ' + name)
        if not frame.user_group.isin(range(4)).all() or not frame.year.isin(coverage.year.unique()).all():
            raise ValueError('Detail scope is outside the release.')
        for col in set(frame) & TEXT:
            if not frame[col].map(lambda v: isinstance(v, str) and 0 < len(v) <= 120).all():
                raise ValueError('Invalid public category label.')
    ctx = frames['context_counts']
    if set(ctx.dimension) != set(DIMENSIONS): raise ValueError('Missing or unsupported context dimension.')
    for _, frame in ctx.groupby('dimension'):
        dimension = frame.dimension.iloc[0]
        if not set(frame.category) <= CATEGORIES[dimension]:
            raise ValueError('Unreviewed context category requires review: ' + dimension)
        actual = frame.groupby(KEYS)[['reports', 'recorded_ksi']].sum().sort_index()
        pd.testing.assert_frame_equal(totals, actual, check_dtype=False)
        if frame.recorded_ksi.gt(frame.reports).any(): raise ValueError('Context KSI exceeds reports.')
    v = frames['vehicle_impact_counts']; d = frames['vehicle_damage']
    if not set(v.impact_region) <= set(REGIONS) or not set(d.impact_region) <= set(REGIONS):
        raise ValueError('Unsupported impact region.')
    all_rows = v.loc[v.impact_region.eq('all')].set_index(KEYS).sort_index()
    pd.testing.assert_frame_equal(totals, all_rows[['reports', 'recorded_ksi']], check_dtype=False)
    if v.recorded_ksi.gt(v.reports).any() or v.mappable_vehicles.gt(v.vehicles).any(): raise ValueError('Invalid vehicle counts.')
    sums = v.loc[v.impact_region.ne('all')].groupby(KEYS)[['vehicles', 'mappable_vehicles']].sum().reindex(all_rows.index, fill_value=0)
    pd.testing.assert_frame_equal(sums, all_rows[['vehicles', 'mappable_vehicles']], check_dtype=False)
    for _, frame in v.groupby('impact_region'):
        f = frame.set_index(KEYS)[['reports', 'recorded_ksi', 'vehicles']].reindex(all_rows.index, fill_value=0)
        if (f[['reports', 'recorded_ksi', 'vehicles']] > all_rows[['reports', 'recorded_ksi', 'vehicles']]).any().any():
            raise ValueError('Region counts exceed the all-locations scope.')
    for region in REGIONS:
        expected = v.loc[v.impact_region.eq(region)].groupby(KEYS).vehicles.sum()
        actual = d.loc[d.impact_region.eq(region)].groupby(KEYS).vehicles.sum().reindex(expected.index, fill_value=0)
        pd.testing.assert_series_equal(expected, actual, check_dtype=False)
    if int(all_rows.vehicles.sum()) != integrity['drivers']['unique_people']:
        raise ValueError('Vehicle population differs from the unique driver records.')
    p = frames['people_counts']
    if not set(p.light) <= CATEGORIES['light']:
        raise ValueError('Unreviewed person-context lighting category requires review.')
    if not set(p.person_type) <= {'Driver', 'Pedestrian', 'Cyclist', 'Other non-motorist'} or not set(p.severity) <= {'K', 'A', 'B', 'C', 'O', 'U', 'Unknown'}:
        raise ValueError('Unsupported person type or severity.')
    for driver, kind in ((True, 'drivers'), (False, 'non_motorists')):
        if int(p.loc[p.person_type.eq('Driver') == driver].people.sum()) != integrity[kind]['unique_people']:
            raise ValueError('Person cube differs from deduplicated source population.')
    if int(p.loc[p.severity.isin(['K', 'A'])].people.sum()) != integrity['recorded_ksi_people']:
        raise ValueError('KSI person total differs from source evidence.')


def load_details(path, metadata, coverage):
    version = metadata.get('public_schema_version', 1)
    if version not in (1, VERSION): raise ValueError('Unsupported public aggregate schema version.')
    if version == 1: return None
    result = {}
    for name, columns in SCHEMAS.items():
        file = Path(path) / (name + '.csv'); spec = metadata['files'].get(file.name, {})
        if not file.is_file() or sha(file) != spec.get('sha256'):
            raise ValueError('Detail aggregate missing or fingerprint changed: ' + name)
        frame = pd.read_csv(file, dtype={c: str for c in TEXT}, keep_default_na=False)
        if list(frame) != columns or spec.get('columns') != columns or len(frame) != spec.get('rows'):
            raise ValueError('Detail aggregate schema or row count mismatch: ' + name)
        result[name] = frame
    validate_details(result, coverage, metadata['integrity'])
    return result
