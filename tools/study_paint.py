"""Run from the repo root with python -m tools.study_paint, Node Playwright and local Chrome.

The authenticated local test origin is passed to the child on stdin only. There are
no saved profiles or real documents. Print only aggregate timings on success.
"""
import json
from pathlib import Path
import subprocess
import tempfile

from desmou.documents import Documents
from desmou.library import Library
from desmou.workflow import study
from tests.test_search import put_text, request
from tools.browser_e2e import running_server
from tools.scene_p1_e2e import choose
from tools.synthetic_cache import seed, offline_public_sources


def populate(root):
    lib = Library(root)
    docs = Documents(root)
    for i in range(512):
        row = study.snapshot(lib, 'Org/Sandbox', f'course/{i // 4}.md',
                             f'{i + 1:040x}', 'Γραμμικά συστήματα', 'x', i)
        val = row['value']
        note = ('Συνέλιξη ' if i % 4 == 0 else '') + f'σημείωση {i} ' + 'συνάρτηση δείγματος. ' * 30
        val['attempt'] = f'omittedattemptword {i}'
        val['notes'] = [dict(line=1, text=note, updated=i + 1)]
        study.validate(row['id'], val)
        lib.save('study', row['id'], val, row['revision'])
    for i in range(64):
        doc = docs.create(request(title=f'Παράδειγμα {i}'))
        kind = 'Συνέλιξη' if i % 4 == 0 else 'Μετατόπιση'
        put_text(docs, doc['id'], f'# Κεφάλαιο\n\n{kind} και σήμα {i}\n')


def run():
    with tempfile.TemporaryDirectory() as tmp, offline_public_sources():
        root = Path(tmp)
        seed(root)
        populate(root)
        with running_server(root) as server:
            choose(server, intro=False)
            entry = Path(__file__).with_suffix('.js')
            subprocess.run(['node', str(entry)], check=True, timeout=150, text=True,
                           input=json.dumps(dict(origin=server.origin, secret=server.secret)))


if __name__ == '__main__':
    run()
