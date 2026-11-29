"""Explicit read-only replay of T003 pinned public sources; no data persisted."""
import hashlib
import json
import subprocess
from tempfile import TemporaryDirectory
from collections import Counter
from urllib.request import Request, urlopen

from desmou.catalogue.adapters import flow_map, mplas, exam_atlas
from desmou.catalogue.model import Source, title_key
from desmou.catalogue.ntua import reconcile

MPLAS = 'ece-ntua-exam-solutions/Problems-Solutions'
FLOW = 'ThanosZr/semmy-flow-map'
ATLAS = 'ThanosZr/ece-ntua-exam-atlas'
MPLAS_COMMIT = '9bea57bf6ed1a4a4772afa76c979449bb9ca0575'
MPLAS_TREE = 'b54c6cd21ef9eb394a46ce46821d03a51914fc48'
FLOW_COMMIT = '5b4e3de233a2b0c30397832efd525bf411c1ca9d'
ATLAS_COMMIT = '40ef600bbb699b793d2338d157d435c69bab8cbd'
FLOW_BLOB = '8ede7d644b263ffa1576f9c9a467a01b42a2e2fe'
ATLAS_BLOB = 'a57582d1f291cff324d151ca9b13d717aa38bf59'


def require(condition, label):
    if not condition:
        raise RuntimeError('Replay invariant failed: ' + label)


def read(url):
    with urlopen(Request(url, headers={'User-Agent': 'DesMou-source-replay'}), timeout=30) as response:
        data = response.read(2_000_001)
    require(len(data) <= 2_000_000, 'source byte limit')
    return data


def raw(repo, commit, path, expected):
    data = read(f'https://raw.githubusercontent.com/{repo}/{commit}/{path}')
    sha = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
    require(sha == expected, 'pinned blob SHA')
    return data.decode('utf-8')


def replay(tree, flow, atlas):
    require(tree.get('sha') == MPLAS_TREE and tree.get('truncated') is False, 'pinned complete tree')
    m = Source('mplas', 'https://github.com/' + MPLAS, MPLAS_COMMIT, 'tree')
    f = Source('flow', 'https://github.com/' + FLOW, FLOW_COMMIT, 'src/data/catalog.ts')
    a = Source('atlas', 'https://github.com/' + ATLAS, ATLAS_COMMIT, 'data.csv')
    mc, mf, ma, mw = mplas(tree, m)
    fc = flow_map(flow, f)
    ac, ae = exam_atlas(atlas, a)
    require((len(mc), len(mf), len(ma)) == (39, 156, 0), 'mplas adapter counts')
    require(sum(x['path'].endswith('/.gitkeep') for x in tree['tree']) == 157, 'placeholders')
    require((len({x.code.split('.')[-2] for x in fc}), len({x.category for x in fc}), sum(x.taught is False for x in fc)) == (177, 15, 13), 'flow adapter counts')
    require((len(ae), len({x.course_key for x in ae}), sum(x.date is None or x.time is None for x in ae), len({(x.year, x.period) for x in ae})) == (1815, 217, 175, 17), 'atlas adapter counts')
    require(len({x.observation_id for x in ae}) == len(ae), 'distinct exam observations')
    cat, exams, folders, artifacts, warnings = reconcile(tree, flow, atlas, m, f, a)
    require((exams, folders, artifacts, warnings) == (ae, mf, ma, mw), 'union preserves source data')
    require(all(x.identity(cat) for x in exams), 'exam identity exists')
    require(all(cat.resolve('mplas', x.key) for x in mc), 'material course resolves')
    require(all(cat.resolve('flow', x.key) for x in fc), 'flow course resolves')
    require(all(cat.resolve('atlas', x.key) for x in ac), 'atlas course resolves')
    require(all(cat.resolve('guide', x).startswith('unresolved:') for x in ('3.1.3340.4', '3.1.3340.5', '3.1.3342.4', '3.1.3342.5')), 'historical reuse quarantined')
    matched = len({title_key(x.title) for x in fc} & {title_key(x.title) for x in ac})
    print(json.dumps({'mplas_courses': len(mc), 'period_folders': len(mf), 'flow_rows': len(fc), 'atlas_exams': len(ae), 'exact_title_overlap': matched, 'catalogue_ids': len(cat.courses), 'unresolved_ids': sum(k.startswith('unresolved:') for k in cat.courses), 'conflict_counts': dict(Counter(x.kind for x in cat.conflicts))}, sort_keys=True))


def sources():
    """The three pinned public sources (tree, flow text, atlas text), checked by SHA."""
    # Developer-only CI transport. A partial fetch avoids API rate limits and
    # does not check out or execute upstream files. No Git runtime dependency.
    with TemporaryDirectory() as directory:
        def git(*args):
            return subprocess.check_output(['git', '-C', directory, *args], timeout=60)
        git('init', '-q')
        git('fetch', '--quiet', '--depth=1', '--filter=blob:none', '--no-tags',
            'https://github.com/' + MPLAS + '.git', MPLAS_COMMIT)
        sha = git('rev-parse', 'FETCH_HEAD^{tree}').decode('ascii').strip()
        require(sha == MPLAS_TREE, 'upstream commit tree SHA')
        entries = []
        for row in git('ls-tree', '-r', '-t', '-z', 'FETCH_HEAD').split(b'\0'):
            if row:
                meta, path = row.split(b'\t', 1)
                mode, kind, blob = meta.decode('ascii').split()
                entries.append({'path': path.decode('utf-8'), 'type': kind, 'sha': blob, 'mode': mode})
        tree = {'sha': sha, 'truncated': False, 'tree': entries}
    flow = raw(FLOW, FLOW_COMMIT, 'src/data/catalog.ts', FLOW_BLOB)
    atlas = raw(ATLAS, ATLAS_COMMIT, 'data.csv', ATLAS_BLOB)
    return tree, flow, atlas


def main():
    replay(*sources())


if __name__ == '__main__':
    main()
