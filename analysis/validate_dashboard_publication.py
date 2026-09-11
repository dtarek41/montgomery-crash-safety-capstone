"""Reject any weekly publication outside the validated public dashboard payload."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from .build_explorer import build as build_explorer, public_release
from .refresh_dashboard import validate_release
from .prediction import sha
from .dashboard_detail import SCHEMAS as DETAIL_SCHEMAS

RELEASE_FILES = frozenset({'patterns.csv', 'segment_counts.csv', 'coverage.csv',
    'geometry.json', 'project_map_geometry.csv', 'official_map_geometry.csv', 'release.json'})


def release_files(version=1):
    if version not in (1, 2): raise ValueError('Unsupported public schema version.')
    return RELEASE_FILES | ({name + '.csv' for name in DETAIL_SCHEMAS} if version == 2 else set())


def allowed_paths(release_id, version=1):
    if not re.fullmatch(r'official-2020-\d{4}-\d{8}T\d{6}', release_id):
        raise ValueError('Invalid public release identifier.')
    return {'dashboard/montgomery-crash-explorer.html', 'data/dashboard/latest.json'} | {
        f'data/dashboard/{release_id}/{name}' for name in release_files(version)}


def check_paths(paths, release_id, version=1):
    paths = set(paths)
    if not paths <= allowed_paths(release_id, version):
        raise ValueError('Publication contains files outside the dashboard allowlist.')
    return paths


def validate(root, check_git=False):
    root = Path(root).resolve()
    data = root / 'data/dashboard'
    pointer = json.loads((data/'latest.json').read_text(encoding='utf-8'))
    release_id = pointer['release_id']
    release = data/release_id
    if not re.fullmatch(r'official-2020-\d{4}-\d{8}T\d{6}', release_id): raise ValueError('Invalid public release identifier.')
    version = json.loads((release/'release.json').read_text(encoding='utf-8')).get('public_schema_version', 1)
    allowed = allowed_paths(release_id, version)
    if {p.name for p in release.iterdir()} != release_files(version):
        raise ValueError('Unexpected release file inventory.')
    for rel in allowed:
        path = root/rel
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError('Public output must be an ordinary file inside the repository.')
    if sha(release/'release.json') != pointer['release_sha256']:
        raise ValueError('Latest pointer fingerprint differs from the release.')
    meta = validate_release(release)
    if pointer['source_completed_at_utc'] != meta['source']['completed_at_utc']:
        raise ValueError('Latest pointer acquisition time differs from the release.')
    public_release(release)  # Enforce the aggregate schemas and public geometry contract.
    with tempfile.TemporaryDirectory(prefix='montgomery-publication-') as tmp:
        expected = Path(tmp)/'explorer.html'
        build_explorer([data/'historical-2020-2024', release], expected)
        if sha(expected) != sha(root/'dashboard/montgomery-crash-explorer.html'):
            raise ValueError('Viewer bytes do not match the validated release and template.')
    paths = set()
    if check_git:
        for args in [['diff','--name-only','HEAD','-z'], ['ls-files','--others','--exclude-standard','-z']]:
            paths.update(p for p in subprocess.check_output(['git',*args],cwd=root).decode('utf-8').split('\0') if p)
        check_paths(paths, release_id, version)
    return {'status':'validated','release_id':release_id,'allowed_files':len(allowed),
            'changed_files':len(paths),'reports':meta['integrity']['crashes'],
            'recorded_ksi':meta['integrity']['recorded_ksi_crashes']}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--check-git',action='store_true')
    args=p.parse_args()
    print(json.dumps(validate(args.root,args.check_git),indent=2))
