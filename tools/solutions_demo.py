"""Run a disposable, signed-out Solutions exercise. Synthetic material and local mock GitHub."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch
import webbrowser

from desmou.sync import PublicCache, git_hash
from desmou.workflow import sandbox
from tools.browser_e2e import running_server
from tools.fake_github import FakeGitHub
from tools.pdftools_e2e import text_pdf
from tools.study_e2e import signal_png
from tools.synthetic_cache import _Context, offline_public_sources, seed_catalogue, pin_courses
from tools.workflow_e2e import REPO, FOLDER, seed_course


BODY = """# Θέμα 2 — Ενέργεια διακριτού σήματος
## Εκφώνηση
Δίνεται το σήμα x[n] = (1/2)ⁿ για n ≥ 0 και x[n] = 0 για n < 0. Υπολόγισε την ενέργειά του.
![Δείγματα](figures/signal.png)
## Λύση
### Βήμα 1 — Υπολόγισε το τετράγωνο
Κάθε δείγμα συνεισφέρει |x[n]|² = (1/4)ⁿ. Οι πρώτοι όροι είναι 1, 1/4 και 1/16.
### Βήμα 2 — Άθροισε τη γεωμετρική σειρά
Ο λόγος είναι 1/4. Επομένως E = 1/(1 − 1/4) = 4/3.
### Βήμα 3 — Έλεγξε το αποτέλεσμα
Το άθροισμα των πρώτων τριών όρων είναι 1,3125. Με τους υπόλοιπους θετικούς όρους πλησιάζουμε το 4/3 από κάτω.
"""

PENDING = """# Θέμα 3 — Συνέλιξη
## Εκφώνηση
Υπολόγισε τη συνέλιξη δύο μοναδιαίων βημάτων διακριτού χρόνου.
## Λύση
### Βήμα 1 — Γινόμενο
Για σταθερό n το γινόμενο u[k]u[n−k] είναι ένα όταν 0 ≤ k ≤ n και μηδέν αλλού.
### Βήμα 2 — Άθροισμα
Για n ≥ 0 υπάρχουν n+1 όροι. Για n < 0 το αποτέλεσμα είναι μηδέν.
"""


SECOND = '4ο_Εξάμηνο/Ηλεκτρικά_Κυκλώματα/2026/ΕΠΑΝ'
EARLIER = FOLDER.replace('2025', '2024').replace('/ΚΑΝ', '/ΕΠΑΝ')


def expand(root, fake):
    """Two courses, three exam folders and enough distinct rows to page."""
    cache = PublicCache(root)
    sid, manifest = cache.head()
    entries = manifest['mplas']['entries']
    known = {entry['path'] for entry in entries}
    for folder in (SECOND, EARLIER):
        for depth in range(1, 5):
            path = '/'.join(folder.split('/')[:depth])
            if path not in known:
                entries.append(dict(path=path, type='tree', mode='040000', sha='d' * 40, size=None))
                known.add(path)
    cache.publish(sid, manifest, _Context())
    fake.put_file(REPO, EARLIER + '/lysi_3/main.md', PENDING.encode(), 'Owner')
    for n in range(1, 16):
        # The last problem intentionally references a missing figure.
        figure = '![Κύκλωμα](figures/missing.png)' if n == 15 else ''
        body = f"""# Θέμα {n} — Νόμος του Ohm
## Εκφώνηση
Σε ιδανικό αντιστάτη {n} kΩ εφαρμόζονται {2*n} V συνεχούς τάσης. Βρες το ρεύμα.
{figure}
## Λύση
### Βήμα 1 — Ρεύμα
I = V/R = {2*n} V / {n} kΩ = 2 mA.
### Βήμα 2 — Έλεγχος
R I = {n} kΩ × 2 mA = {2*n} V.
"""
        fake.put_file(REPO, SECOND + f'/lysi_{n}/main.md', body.encode(), 'Owner')


def prepare(root, fake, *, pdf=True, expanded=False):
    seed_catalogue(root)
    pin_courses(root)
    seed_course(root)
    statement = text_pdf([[(54, 735, 18, 'Demo: Signals and Systems'),
                           (54, 690, 12, '2. Compute the energy of x[n] = 2^(-n) u[n].'),
                           (54, 655, 12, '3. Compute the convolution of u[n] with itself.')]])
    solution = text_pdf([[(54, 735, 18, 'Problem 2: Signal energy'),
                          (54, 690, 12, 'Sum 1 + 1/4 + 1/16 + ... = 1 / (1 - 1/4) = 4/3.')]])
    if pdf:
        cache = PublicCache(root)
        sid, manifest = cache.head()
        blob = git_hash(statement)
        cache.put(blob, statement, _Context())
        path = FOLDER + '/thema.pdf'
        manifest['mplas']['entries'].append(dict(path=path, sha=blob, type='blob', mode='100644', size=len(statement)))
        cache.publish(sid, manifest, _Context())

    repo = fake.add_repo(REPO, 'Owner')
    for login in ('Solver', 'RevA', 'RevB', 'Coord'):
        repo.permissions[login.lower()] = 'write'
    repo.code_owners = {'coord'}
    roles = sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])
    fake.put_file(REPO, '.desmou/roles.json', json.dumps(roles).encode(), 'Owner')
    if pdf:
        fake.put_file(REPO, path, statement, 'Owner')
    files = {FOLDER + '/lysi_2/main.md': BODY.encode(),
             FOLDER + '/lysi_2/figures/signal.png': signal_png()}
    if pdf:
        files[FOLDER + '/lysi_2.pdf'] = solution
    pull = fake.open_pull(REPO, 'Solver', files, 'Σήματα και Συστήματα')['number']
    for login, comment in [('RevA', 'Έλεγξα τον λόγο της γεωμετρικής σειράς.'),
                           ('RevB', 'Επιβεβαίωσα το άθροισμα των πρώτων τριών όρων.'), ('Coord', '')]:
        fake.add_review(REPO, pull, login, 'APPROVED', comment)
    fake.merge_pull(REPO, pull, 'Coord')
    if expanded:
        expand(root, fake)
    waiting = fake.open_pull(REPO, 'Solver', {FOLDER + '/lysi_3/main.md': PENDING.encode()},
                             'Θέμα 3 — Συνέλιξη')['number']
    fake.add_review(REPO, waiting, 'RevA', 'CHANGES_REQUESTED',
                    'Στο δεύτερο βήμα χρειάζεται να φαίνονται και τα όρια του αθροίσματος.')


@contextmanager
def exercise(*, pdf=True, focused=False, expanded=False):
    """Always use a fresh profile and a throwaway credential store."""
    fake = FakeGitHub().start()
    try:
        with tempfile.TemporaryDirectory() as temp, offline_public_sources(), patch.dict(
                os.environ, DESMOU_GITHUB_TEST_BASE=fake.base, DESMOU_INFRA_URL=''):
            root = Path(temp).resolve()
            prepare(root, fake, pdf=pdf, expanded=expanded)
            with running_server(root, solutions=focused) as app:
                app.solutions_reader(demo=True)
                app.workflow.set_config({'value': {'repo': REPO, 'client_id': '', 'app': '',
                                                   'window': 'browser', 'keep_signin': False}, 'expected': None})
                app.workflow.board_state({'refresh': True})
                yield app
    finally:
        fake.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', choices=('el', 'en'), default='el')
    parser.add_argument('--focused', action='store_true', help='use the separate solutions reader')
    parser.add_argument('--expanded', action='store_true', help='two courses, three exam folders and one missing image')
    parser.add_argument('--no-pdf', action='store_true', help='omit both PDFs from the example')
    args = parser.parse_args()
    print('DEMO: simulated GitHub. No sign-in. Use sample text only. Local work disappears on exit.')
    with exercise(pdf=not args.no_pdf, focused=args.focused, expanded=args.expanded) as app:
        page = '/solutions.html' if args.focused else '/'
        url = app.origin + page + '#boot:' + app.issue_launch_ticket() + ':' + args.lang
        if not webbrowser.open(url):
            raise SystemExit('No browser available.')
        if not args.focused:
            print('Courses > Signals and Systems (semester 3) > Solutions.')
        input('Close the tab and press Enter to finish. ')


if __name__ == '__main__':
    main()
