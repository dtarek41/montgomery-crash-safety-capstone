import pytest
from analysis.validate_dashboard_publication import allowed_paths, check_paths

RELEASE='official-2020-2026-20260911T080834'


def test_weekly_publication_accepts_only_the_nine_public_outputs():
    paths=allowed_paths(RELEASE)
    assert len(paths)==9
    assert check_paths(paths,RELEASE)==paths
    assert check_paths([],RELEASE)==set()


@pytest.mark.parametrize('path',['data/raw/incidents.csv','powerbi-redesign/Montgomery.pbip',
    '.github/workflows/dashboard-refresh.yml','README.md',
    f'data/dashboard/{RELEASE}/drivers.csv',
    f'data/dashboard/{RELEASE}/../private.csv',
    'data/dashboard/official-2020-2025-20250910T140701/patterns.csv'])
def test_weekly_publication_rejects_private_unrelated_and_older_release_changes(path):
    with pytest.raises(ValueError,match='allowlist'):
        check_paths([path],RELEASE)


@pytest.mark.parametrize('value',['../private','official-2020-2026-20260910T140701/../raw','latest',''])
def test_weekly_publication_rejects_unsafe_release_identifiers(value):
    with pytest.raises(ValueError,match='identifier'):
        allowed_paths(value)


def test_viewer_fingerprint_survives_windows_and_linux_template_endings(tmp_path, monkeypatch):
    from analysis import build_explorer
    root=tmp_path/'source'
    (root/'dashboard').mkdir(parents=True)
    template=root/'dashboard/explorer.template.html'
    monkeypatch.setattr(build_explorer,'ROOT',root)
    monkeypatch.setattr(build_explorer,'public_release',lambda _: (
        {'meta':{'release_id':'historical-2020-2024'}, **{k: [] for k in build_explorer.SCHEMAS}}, {'public':'geometry'}))
    output=tmp_path/'viewer.html'
    results=[]
    for ending in [b'\r\n',b'\n']:
        template.write_bytes(ending.join([b'<style>/*__STYLE__*/</style><script>',b'const data=/*__DATA__*/null;',b'/*__APP__*/',b'</script>']))
        (root/'dashboard/explorer.js').write_bytes(ending.join([b'/*__HELPERS__*/',b'const app=true;']))
        (root/'dashboard/explorer-helpers.js').write_bytes(ending.join([b'const helper=true;',b'const next=true;']))
        (root/'dashboard/explorer.css').write_bytes(ending.join([b'body {',b' margin:0;',b'}']))
        results.append(build_explorer.build([tmp_path/'release'],output)['sha256'])
        assert b'\r\n' not in output.read_bytes()
    assert results[0] == results[1]


def test_compact_viewer_preserves_every_value_and_input_record():
    from analysis.build_explorer import compact_release, SCHEMAS
    raw = {name: [] for name in SCHEMAS}
    raw['meta'] = {'release_id': 'test'}
    raw['segment_counts'] = [
        dict(year=2025, user_group=0, segment_id='0007', reports=2, recorded_ksi=0),
        dict(year=2026, user_group=3, segment_id='UNASSIGNED', reports=1, recorded_ksi=1),
    ]
    compact = compact_release(raw)
    assert compact['meta'] == raw['meta']
    for table in SCHEMAS:
        columns, rows = compact[table]['columns'], compact[table]['rows']
        assert [dict(zip(columns, row, strict=True)) for row in rows] == raw[table]
    assert raw['segment_counts'][0]['segment_id'] == '0007'


def test_compact_viewer_rejects_a_shifted_column():
    from analysis.build_explorer import compact_release, SCHEMAS
    raw = {name: [] for name in SCHEMAS}
    raw['segment_counts'] = [
        dict(year=2025, user_group=0, segment_id='0007', recorded_ksi=0, reports=2),
    ]
    with pytest.raises(ValueError, match='column order'):
        compact_release(raw)
