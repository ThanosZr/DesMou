"""T007 slice 2 (USER D105): local search index, greeklish normalization, and the Inbox ↔
documents connection (statement of a document, image into figures/, text file as a solution)."""
import http.client
import io
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from desmou.api.inbox import Inbox
from desmou.api.server import Server
from desmou.documents import MAX_TEXT, Documents
from desmou.library import Library, RevisionConflict
from desmou.search import index as search_index
from desmou.search import latin, latin_variants, normalize, stem
from desmou.search.index import LocalIndex, Query

ROOT = Path(__file__).resolve().parents[1]
TABLE = json.loads((ROOT / 'fixtures' / 'search_normalization.json').read_text(encoding='utf-8'))
COURSE = 'ntua-ece:course:3008'
PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64
PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


def request(**changes):
    return {'title': 'Σήματα — Θέμα 2', 'format': 'markdown', 'template': 'solution', 'course_id': COURSE, 'course_title': 'Σήματα και Συστήματα',
            'year': '2024', 'period': 'feb', 'exam_label': 'Φεβρουάριος 2024', 'problem': 'Θέμα 2', 'lang': 'el', **changes}


def put_text(docs, doc_id, text, path='main.md'):
    r = docs.read({'id': doc_id, 'path': path})
    return docs.write({'id': doc_id, 'path': path, 'content': text, 'base': r['sha256']})


class Normalization(unittest.TestCase):
    def test_shared_table(self):
        """The table web/navigator.js is checked against (tests/test_navigator_js.js)."""
        self.assertGreater(len(TABLE['rows']), 40)
        for row in TABLE['rows']:
            with self.subTest(text=row['text']):
                self.assertEqual(normalize(row['text']), row['norm'])
                self.assertEqual([{'word': w, 'latin': latin(w), 'variants': latin_variants(w), 'stem': stem(w)} for w in row['norm'].split()], row['words'])

    def test_greek_and_greeklish_meet(self):
        for greek, typed in [('γραμμική', 'grammiki'), ('γραμμική', 'grammikh'), ('κυκλώματα', 'kuklwmata'), ('Ηλεκτρομαγνητικά', 'hlektromagnhtika'),
                             ('πιθανοτήτων', 'pithanotiton'), ('Μηχανική', 'mhxanikh'), ('Μηχανική', 'michaniki'), ('συστήματα', 'systhmata'),
                             ('θερμοδυναμική', 'thermodynamikh'), ('εξετάσεις', 'eksetaseis'), ('εξετάσεις', 'e3etaseis'), ('αυτόματος', 'aftomatos'),
                             ('ευχαριστώ', 'eyxaristw'), ('μπαίνω', 'bainw'), ('Αγγλική', 'angliki'), ('Fourier', 'φουριερ')]:
            with self.subTest(greek=greek, typed=typed):
                g, t = normalize(greek), normalize(typed)
                self.assertIn(latin(g) if not t.isascii() else latin(g), latin_variants(t) if t.isascii() else [latin(t)])

    def test_query_terms(self):
        q = Query('Ψάξε τη συνέλιξη και το 2024 στα σήματα')
        self.assertEqual(q.words, ['ψαξε', 'συνελιξη', '2024', 'σηματα'])  # stop words removed
        self.assertTrue(q.greek)
        self.assertEqual([t['exact'] for t in q.terms], [False, False, True, False])
        self.assertEqual(Query('και το').words, ['και', 'το'])  # nothing else: kept
        self.assertEqual(len(Query(' '.join('λέξη%d' % i for i in range(20))).words), 8)
        for bad in [None, 3, 'x' * 501]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Query(bad)
        # Quotes and FTS5 operators are not syntax: every term is a normalized word in quotes.
        self.assertEqual(Query('"σήματα" OR NEAR(a b) *').words, ['σηματα', 'near', 'b'])  # 'or', 'a': stop words


class Index(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.docs, self.inbox = Documents(self.root), Inbox(self.root)
        self.catalogue = {'snapshot': None}
        self.index = LocalIndex(self.docs, self.inbox, lambda: self.catalogue['snapshot'], lambda: self.catalogue)

    def tearDown(self):
        self.temp.cleanup()

    def titles(self, q, **kw):
        return [(r['kind'], r['title']) for r in self.index.search(q, **kw)['results']]

    def test_documents_inbox_attachments_and_planner(self):
        d1 = self.docs.create(request())
        put_text(self.docs, d1['id'], '# Σήματα\n\nΟ μετασχηματισμός Fourier του σήματος.\n\nΗ συνέλιξη στον χρόνο είναι γινόμενο στη συχνότητα.\n')
        d2 = self.docs.create(request(title='Κυκλώματα Ι', format='latex', course_id=None, course_title='', exam_label='', problem='', year='', period=''))
        self.inbox.import_stream('Ηλεκτρομαγνητικά Πεδία 2023.pdf', io.BytesIO(PDF), len(PDF))
        entry = self.inbox.import_stream('Θέμα 3 σήματα.pdf', io.BytesIO(PDF + b' '), len(PDF) + 1)
        self.inbox.attach({'name': entry['name'], 'sha256': entry['sha256'], 'course_id': COURSE, 'year': '2023', 'period': 'sep', 'problem': 'Θέμα 3'})
        lib = Library(self.root)
        lib.save('note', 'note:' + '1' * 32, {'course_id': COURSE, 'text': 'Laplace: πόλοι και μηδενικά, άσκηση 5'})
        lib.save('task', 'task:' + '2' * 32, {'course_id': COURSE, 'title': 'Επανάληψη Laplace', 'date': '2026-12-01', 'priority': 1, 'done': False})

        r = self.index.search('συνέλιξη')
        self.assertEqual([(x['kind'], x['ref']['id'], x['ref']['path'], x['line']) for x in r['results']], [('document', d1['id'], 'main.md', 5)])
        hit = r['results'][0]
        self.assertEqual(hit['scope'], 'private')
        self.assertEqual(hit['snippet'][hit['marks'][0][0]:hit['marks'][0][1]], 'συνέλιξη')
        self.assertEqual(self.titles('synelixi'), [('document', 'Σήματα — Θέμα 2')])  # greeklish
        self.assertEqual(self.titles('kuklwmata'), [('document', 'Κυκλώματα Ι')])
        self.assertEqual(self.titles('ilektromagnitika pedia'), [('inbox', 'Ηλεκτρομαγνητικά Πεδία 2023.pdf')])
        kinds = {k for k, _ in self.titles('θέμα 3')}
        self.assertEqual(kinds, {'inbox', 'attachment'})
        self.assertEqual(sorted(self.titles('laplace')), [('note', 'Laplace: πόλοι και μηδενικά, άσκηση 5'), ('task', 'Επανάληψη Laplace')])
        self.assertEqual(self.titles('laplace', kinds=['task']), [('task', 'Επανάληψη Laplace')])
        self.assertEqual(self.titles('συνέλιξη', scopes=['public']), [])
        # Every word first; then any word, and the result says which.
        r = self.index.search('συνέλιξη θερμοδυναμική')
        self.assertEqual((r['mode'], r['results'][0]['why']), ('or', ['συνελιξη']))
        # Spelling: the nearest indexed word, also across scripts.
        r = self.index.search('φουριε')
        self.assertTrue(r['results'])  # prefix of Fourier's skeleton (furier)
        r = self.index.search('συνελλιξη')
        self.assertTrue(r['results'] or r['suggestions'])
        r = self.index.search('μετασχιματισμος')  # ι for η: found by the loose (skeleton) pass
        self.assertEqual((r['loose'], r['results'][0]['line']), (True, 3))
        r = self.index.search('μετασχηματοσμος')
        self.assertEqual(r['results'], [])
        self.assertEqual(r['suggestions'][0]['to'], 'μετασχηματισμοσ')
        self.assertEqual(r['corrected'], 'μετασχηματισμοσ')
        # The exact pass first, the coarser skeleton only when it finds nothing.
        put_text(self.docs, d1['id'], 'Οι ιδιότητες του ιδιωτικού χώρου.\n')
        d3 = self.docs.create(request(title='Γραμμική', course_id=None, course_title='', exam_label='', problem='', year='', period=''))
        put_text(self.docs, d3['id'], 'Οι ιδιοτιμές του πίνακα.\n')
        self.assertEqual(self.titles('ιδιοτιμές'), [('document', 'Γραμμική')])
        r = self.index.search('ιδηοτιμές')  # η for ι
        self.assertEqual((r['loose'], [x['title'] for x in r['results']]), (True, ['Γραμμική']))
        # Words that look like FTS5 syntax are plain words.
        self.assertEqual(self.index.search('"σήματα" OR NEAR(a b) * AND')['mode'], 'or')

    def test_changes_are_followed(self):
        d = self.docs.create(request())
        self.assertEqual(self.titles('ιδιοτιμές'), [])
        put_text(self.docs, d['id'], 'Οι ιδιοτιμές του πίνακα A.\n')
        self.assertEqual(self.titles('ιδιοτιμές'), [('document', 'Σήματα — Θέμα 2')])
        self.assertEqual(self.index.search('ιδιοτιμές')['refreshed']['documents'], 0)  # unchanged: nothing re-read
        put_text(self.docs, d['id'], 'Τίποτα πια.\n')
        self.assertEqual(self.titles('ιδιοτιμές'), [])
        summary = self.docs.update({'id': d['id'], 'expected': d['revision'], 'title': 'Νέος τίτλος', 'problem': ''})
        self.assertEqual(self.titles('νέος τίτλος'), [('document', 'Νέος τίτλος')])
        self.docs.delete({'id': d['id'], 'expected': summary['revision']})
        self.assertEqual(self.titles('τίτλος'), [])
        e = self.inbox.import_stream('Λύσεις Fourier.pdf', io.BytesIO(PDF), len(PDF))
        self.assertEqual(self.titles('fourier'), [('inbox', 'Λύσεις Fourier.pdf')])
        self.inbox.discard(e['name'], e['sha256'])
        self.assertEqual(self.titles('fourier'), [])
        self.assertEqual(self.index.vocabulary['private'].get('fourier'), None)

    def test_public_catalogue_follows_the_snapshot(self):
        self.catalogue.update(snapshot='a' * 64, courses=[{'id': COURSE, 'title': 'Σήματα και Συστήματα', 'titles': ['Σήματα και Συστήματα', 'Signals and Systems'], 'semesters': [3]}],
                              exams=[{'course_id': COURSE, 'year': 2024, 'period': 'feb', 'raw_period': 'Φεβρουάριος', 'date': '2024-02-10', 'observation_id': 'o1'}],
                              artifacts=[{'course_id': COURSE, 'year': 2024, 'period': 'feb', 'raw_period': 'Φεβρουάριος', 'path': 'Σήματα/2024/Φεβ/θέματα.pdf', 'blob': 'b' * 40, 'artifact_id': 'a1'}])
        r = self.index.search('simata kai systhmata')
        self.assertEqual([(x['kind'], x['scope']) for x in r['results']][:1], [('course', 'public')])
        self.assertIn(('artifact', 'θέματα.pdf'), self.titles('σήματα 2024'))
        art = next(x for x in self.index.search('θέματα pdf')['results'] if x['kind'] == 'artifact')
        # Slice 6 (D131) added the artifact id, year and period (where the person placed it) to the reference.
        self.assertEqual(art['ref'], {'course_id': COURSE, 'path': 'Σήματα/2024/Φεβ/θέματα.pdf', 'blob': 'b' * 40, 'snapshot': 'a' * 64,
                                      'id': 'a1', 'year': 2024, 'period': 'feb'})
        self.assertEqual(self.titles('signals')[:1], [('course', 'Σήματα και Συστήματα')])  # an alias
        self.assertEqual(self.titles('σήματα', scopes=['private']), [])
        self.catalogue.update(snapshot='c' * 64, courses=[], exams=[], artifacts=[])
        self.assertEqual(self.titles('σήματα'), [])
        self.assertEqual(self.index.snapshot, 'c' * 64)

    def test_bounds_validation_and_memory_only(self):
        d = self.docs.create(request())
        before = sorted(str(p.relative_to(self.root)) for p in Path(self.root).rglob('*'))
        with patch.object(search_index, 'MAX_PRIVATE_TEXT', 100):
            index = LocalIndex(self.docs, self.inbox, lambda: None, lambda: None)
            put_text(self.docs, d['id'], 'μεγάλο κείμενο ' * 50)
            r = index.search('κείμενο')
            self.assertEqual((r['results'], r['truncated']), ([], 1))
            self.assertEqual(index.search('σήματα')['results'][0]['kind'], 'document')  # the title is still searchable
        after = sorted(str(p.relative_to(self.root)) for p in Path(self.root).rglob('*'))
        self.assertEqual(before, after, 'a search writes nothing to the data root')
        for kw in [{'scopes': []}, {'scopes': ['public', 'public']}, {'scopes': ['other']}, {'kinds': ['x']}, {'kinds': []}, {'limit': 0}, {'limit': 51}, {'limit': '5'}]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.index.search('x', **kw)

    def test_same_answers_without_fts5(self):
        d = self.docs.create(request())
        put_text(self.docs, d['id'], 'Η συνέλιξη στον χρόνο.\nΟ μετασχηματισμός Laplace.\n')
        self.inbox.import_stream('Laplace πίνακας.pdf', io.BytesIO(PDF), len(PDF))
        with patch.object(search_index, 'fts5_available', lambda: False):
            scan = LocalIndex(self.docs, self.inbox, lambda: None, lambda: None)
        self.assertFalse(scan.fts)
        for q in ['συνέλιξη', 'laplace', 'synelixi', 'πίνακας laplace', 'σήματα θέμα']:
            with self.subTest(q=q):
                a = {(x['kind'], x['title']) for x in self.index.search(q)['results']}
                b = {(x['kind'], x['title']) for x in scan.search(q)['results']}
                self.assertEqual(a, b)
        self.assertEqual(scan.search('συνέλιξη')['results'][0]['line'], 1)


class CatalogueFacts(unittest.TestCase):
    """D108: the course facts the Navigator lists by (flows, guide category, taught)."""

    def test_flow_categories_and_projection(self):
        from desmou.api.workspace import project
        from desmou.catalogue.adapters import flow_categories
        from desmou.catalogue.model import Source
        from desmou.catalogue.ntua import reconcile
        from tools.synthetic_cache import ATLAS
        flow = 'const RAW = `\n#Λ|Λογισμικό Η/Υ\n3.4.3186.8|Μεταγλωττιστές\n3.4.3254.8|Υπολογισιμότητα και Πολυπλοκότητα|‡\n#Κ|Κορμός 6ου–7ου εξαμήνου\n3.7.3035.7|Ηλεκτρολογικό Σχέδιο\n`;'
        self.assertEqual(flow_categories(flow), {'Λ': 'Λογισμικό Η/Υ', 'Κ': 'Κορμός 6ου–7ου εξαμήνου'})
        with self.assertRaises(ValueError):
            flow_categories('no catalogue here')
        src = lambda kind: Source(kind, 'https://github.com/x/y', 'a' * 40, 'path')
        cat, exams, folders, artifacts, _ = reconcile({'truncated': False, 'tree': []}, flow, ATLAS, src('mplas'), src('flow'), src('atlas'))
        courses = {c['title']: c for c in project(cat, exams, folders, artifacts)['courses']}
        self.assertEqual((courses['Μεταγλωττιστές']['flows'], courses['Μεταγλωττιστές']['taught'], courses['Μεταγλωττιστές']['semesters']), (['Λ'], True, [8]))
        self.assertEqual(courses['Υπολογισιμότητα και Πολυπλοκότητα']['taught'], False)
        self.assertEqual((courses['Ηλεκτρολογικό Σχέδιο']['flows'], courses['Ηλεκτρολογικό Σχέδιο']['category']), (['Κ'], 'required'))
        self.assertEqual((courses['Γραμμική Άλγεβρα']['category'], courses['Γραμμική Άλγεβρα']['flows']), ('required', []))
        self.assertEqual(courses['Αγγλική Γλώσσα']['category'], 'language')


class DocumentsInbox(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.docs, self.inbox = Documents(self.root), Inbox(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_statement_from_the_inbox_is_kept_and_released(self):
        from desmou.api.documents import statement
        server = type('S', (), {'documents': self.docs, 'inbox': self.inbox})()
        d = self.docs.create(request())
        self.assertIsNone(d['statement'])
        e = self.inbox.import_stream('Θέματα Φεβ 2024.pdf', io.BytesIO(PDF), len(PDF))
        with self.assertRaises(RevisionConflict):
            statement(server, {'id': d['id'], 'expected': None, 'source': {'inbox': {'name': e['name'], 'sha256': e['sha256']}}})
        self.assertFalse(self.inbox.stored(e['sha256']), 'no copy is left by a refused request')
        s = statement(server, {'id': d['id'], 'expected': d['revision'], 'source': {'inbox': {'name': e['name'], 'sha256': e['sha256']}}})
        self.assertEqual(s['statement'], {'sha256': e['sha256'], 'name': 'Θέματα Φεβ 2024.pdf'})
        self.assertTrue(self.inbox.stored(e['sha256']))
        self.inbox.discard(e['name'], e['sha256'])
        self.assertEqual(self.inbox.pdf(e['sha256']), PDF, 'the statement outlives the Inbox file')
        # An attachment of the same file, removed: the statement still needs the stored copy.
        e2 = self.inbox.import_stream('copy.pdf', io.BytesIO(PDF), len(PDF))
        att = self.inbox.attach({'name': e2['name'], 'sha256': e2['sha256'], 'course_id': COURSE, 'year': '', 'period': '', 'problem': ''})
        self.inbox.detach({'id': att['id'], 'expected': att['revision']})
        self.assertTrue(self.inbox.stored(e['sha256']))
        # A public file instead: the private copy goes.
        s = statement(server, {'id': d['id'], 'expected': s['revision'], 'source': {'public': {'path': 'Σήματα/2024/θέματα.pdf', 'blob': 'b' * 40}}})
        self.assertEqual(s['statement'], {'path': 'Σήματα/2024/θέματα.pdf', 'blob': 'b' * 40})
        self.assertFalse(self.inbox.stored(e['sha256']))
        for bad in [{'public': {'path': '../x.pdf', 'blob': 'b' * 40}}, {'public': {'path': 'x.pdf', 'blob': 'zz'}}, {'file': {'sha256': '0' * 64, 'name': 'x.pdf'}},
                    {'inbox': {'name': 'none.pdf', 'sha256': '0' * 64}}, {'other': {}}, 'x', {'file': {'sha256': '0' * 64}}]:
            with self.subTest(bad=bad), self.assertRaises((ValueError, KeyError)):
                statement(server, {'id': d['id'], 'expected': s['revision'], 'source': bad})
        text = self.inbox.import_stream('notes.txt', io.BytesIO(b'hello'), 5)
        with self.assertRaises(ValueError):
            statement(server, {'id': d['id'], 'expected': s['revision'], 'source': {'inbox': {'name': text['name'], 'sha256': text['sha256']}}})
        s = statement(server, {'id': d['id'], 'expected': s['revision'], 'source': None})
        self.assertIsNone(s['statement'])
        # Deleting a document releases its private statement.
        e3 = self.inbox.import_stream('Θέμα 4.pdf', io.BytesIO(PDF + b'4'), len(PDF) + 1)
        s = statement(server, {'id': d['id'], 'expected': s['revision'], 'source': {'inbox': {'name': e3['name'], 'sha256': e3['sha256']}}})
        out = self.docs.delete({'id': d['id'], 'expected': s['revision']})
        self.assertEqual(out['released'], e3['sha256'])
        self.inbox.release(out['released'])
        self.assertTrue(self.inbox.stored(e3['sha256']) is False)

    def test_record_saved_before_slice_2_reads_and_updates(self):
        """A document record of slice 1 (no `statement` field) reads as statement None and is
        upgraded by its next save."""
        import desmou.library as library_module
        doc_id = 'doc-' + 'a' * 32
        (self.docs.folder / doc_id).mkdir(parents=True)
        (self.docs.folder / doc_id / 'main.md').write_text('# x\n', encoding='utf-8')
        slice1 = {'title': 'Παλιό', 'format': 'markdown', 'template': 'solution', 'main': 'main.md', 'course_id': None, 'year': '', 'period': '', 'problem': ''}
        with patch.object(library_module, 'encode', lambda kind, eid, value: json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))):
            row = Library(self.root).save('document', doc_id, slice1)
        listed = self.docs.list()['documents']
        self.assertEqual((listed[0]['title'], listed[0]['statement']), ('Παλιό', None))
        updated = self.docs.update({'id': doc_id, 'expected': row.revision, 'title': 'Νέο', 'problem': ''})
        self.assertEqual((updated['title'], updated['statement']), ('Νέο', None))
        self.assertIn('statement', Library(self.root).get('document', doc_id).value)

    def test_image_into_figures_and_text_as_a_solution(self):
        tex = self.docs.create(request(format='latex'))
        md = self.docs.create(request())
        img = self.inbox.import_stream('σχήμα 1.png', io.BytesIO(PNG), len(PNG))
        name, data = self.inbox.read(img['name'], img['sha256'], 16 * 1024 * 1024)
        out = self.docs.import_bytes(tex['id'], name, data)
        self.assertTrue(out['path'].startswith('figures/') and out['path'].endswith('.png'))
        self.assertIn(out['path'], [f['path'] for f in self.docs.files(tex['id'])['files']])
        self.assertTrue(self.docs.import_bytes(md['id'], name, data)['path'].endswith('.png'))  # D395: a Markdown solution takes PNG and JPEG too
        pdf = self.inbox.import_stream('page.pdf', io.BytesIO(PDF), len(PDF))
        with self.assertRaises(ValueError):
            self.docs.import_bytes(md['id'], *self.inbox.read(pdf['name'], pdf['sha256'], 1 << 24))  # but not a PDF page
        fake = self.inbox.import_stream('fake.png', io.BytesIO(PDF), len(PDF))
        with self.assertRaises(ValueError):
            self.docs.import_bytes(tex['id'], *self.inbox.read(fake['name'], fake['sha256'], 1 << 24))
        with self.assertRaises(OverflowError):
            self.inbox.read(img['name'], img['sha256'], 10)
        with self.assertRaises(KeyError):
            self.inbox.read(img['name'], '0' * 64, 1 << 24)
        base = {k: v for k, v in request().items() if k not in ('format', 'template')}
        note = 'Λύση\n\n$$\\int_0^1 x\\,dx$$\n'.encode('utf-8')
        t = self.inbox.import_stream('Λύση Θέμα 1.md', io.BytesIO(note), len(note))
        doc = self.docs.create_from_text(dict(base, title=''), *self.inbox.read(t['name'], t['sha256'], MAX_TEXT))
        self.assertEqual((doc['title'], doc['format'], doc['template'], doc['course_id']), ('Λύση Θέμα 1', 'markdown', 'blank', COURSE))
        self.assertEqual(self.docs.read({'id': doc['id'], 'path': 'main.md'})['content'], note.decode('utf-8'))
        for name, data, error in [('x.tex', b'\\input{/etc/passwd}', ValueError), ('x.md', b'\xff\xfe', ValueError), ('x.md', b'a' * (MAX_TEXT + 1), OverflowError), ('x.pdf', PDF, ValueError)]:
            with self.subTest(name=name), self.assertRaises(error):
                self.docs.create_from_text(dict(base), name, data)


class HTTP(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = Server(self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.auth = {'X-DesMou-Session': self.server.secret}
        self.write = {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/json'}

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def req(self, path, body=None, headers=None, method='POST'):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            conn.request(method, path, body=body, headers=headers if headers is not None else self.write)
            response = conn.getresponse()
            raw = response.read()
            return response.status, (json.loads(raw) if response.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def test_routes(self):
        s = self.server
        d = s.documents.create(request(format='latex'))
        put_text(s.documents, d['id'], '\\section{Fourier}\nΗ συνέλιξη.\n', 'main.tex')
        e = s.inbox.import_stream('Θέματα.pdf', io.BytesIO(PDF), len(PDF))
        img = s.inbox.import_stream('plot.png', io.BytesIO(PNG), len(PNG))
        md = s.inbox.import_stream('σημειώσεις.md', io.BytesIO('# Σημειώσεις\n'.encode()), len('# Σημειώσεις\n'.encode()))
        self.assertEqual(self.req('/api/search', json.dumps({'q': 'fourier'}), {**self.auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
        self.assertEqual(self.req('/api/search', json.dumps({'q': 'fourier'}), {'Origin': s.origin, 'Content-Type': 'application/json'})[0], 403)  # no session
        for bad in ['{"q":"a","q":"b"}', '{"q":1.5}', '{"x":1}', '[]', '{"q":"a","limit":0}', '{"q":"a","scopes":["x"]}', '{"q":"%s"}' % ('a' * 501)]:
            with self.subTest(bad=bad):
                self.assertEqual(self.req('/api/search', bad)[0], 400)
        status, r = self.req('/api/search', json.dumps({'q': 'synelixi', 'kinds': ['document']}))
        self.assertEqual((status, [(x['ref']['id'], x['line']) for x in r['results']]), (200, [(d['id'], 2)]))
        with s.search_slot:
            self.assertEqual(self.req('/api/search', json.dumps({'q': 'x'}))[0], 429)
        status, row = self.req('/api/documents/statement', json.dumps({'id': d['id'], 'expected': d['revision'], 'source': {'inbox': {'name': e['name'], 'sha256': e['sha256']}}}))
        self.assertEqual((status, row['statement']['name']), (200, 'Θέματα.pdf'))
        self.assertEqual(self.req('/api/documents/statement', json.dumps({'id': d['id'], 'expected': d['revision'], 'source': None}))[0], 409)
        self.assertEqual(self.req('/api/documents/statement', json.dumps({'id': d['id'], 'expected': row['revision'], 'source': {'file': {'sha256': '0' * 64, 'name': 'x.pdf'}}}))[0], 404)
        status, out = self.req('/api/documents/import-inbox', json.dumps({'id': d['id'], 'name': img['name'], 'sha256': img['sha256']}))
        self.assertEqual((status, out['path']), (200, 'figures/plot.png'))
        self.assertEqual(self.req('/api/documents/import-inbox', json.dumps({'id': d['id'], 'name': e['name'], 'sha256': '0' * 64}))[0], 404)
        body = {'name': md['name'], 'sha256': md['sha256'], 'title': '', 'course_id': None, 'course_title': '', 'year': '', 'period': '', 'exam_label': '', 'problem': '', 'lang': 'el'}
        status, doc = self.req('/api/documents/from-inbox', json.dumps(body))
        self.assertEqual((status, doc['title'], doc['format']), (200, 'σημειώσεις', 'markdown'))
        self.assertEqual(self.req('/api/documents/from-inbox', json.dumps({**body, 'extra': 1}))[0], 400)
        self.assertEqual(self.req('/api/documents/from-inbox', json.dumps({**body, 'name': e['name'], 'sha256': e['sha256']}))[0], 400)  # a PDF
        # The statement survives the Inbox file and is served to the sandboxed viewer by hash.
        self.assertEqual(self.req('/api/inbox/discard', json.dumps({'name': e['name'], 'sha256': e['sha256']}))[0], 200)
        self.assertTrue(s.inbox.stored(e['sha256']))
        status, out = self.req('/api/documents/delete', json.dumps({'id': d['id'], 'expected': row['revision']}))
        self.assertEqual((status, out), (200, {'removed': d['id']}))
        self.assertFalse(s.inbox.stored(e['sha256']), 'deleting the document released its statement')


class FileViewers(unittest.TestCase):
    """D109: what /api/file-info tells about every kind of file; images by /api/file-bytes."""

    def test_describe(self):
        import zipfile
        from desmou.api.file_view import MAX_TEXT, decode_text, describe, zip_entries
        gif = b'GIF89a' + b'\x00' * 40
        self.assertEqual((describe('Στοχαστικά 2004.gif', gif)['kind'], describe('x.gif', gif)['mime']), ('image', 'image/gif'))
        self.assertEqual(describe('a.jpg', b'\xff\xd8\xff' + b'\x00' * 40)['mime'], 'image/jpeg')
        self.assertEqual(describe('a.webp', b'RIFF\x00\x00\x00\x00WEBPVP8 ' + b'\x00' * 20)['mime'], 'image/webp')
        self.assertEqual(describe('a.png', PDF)['kind'], 'pdf')  # the content decides
        utf8 = describe('Λύση.md', '# Λύση\n$x^2$\n'.encode('utf-8'))
        self.assertEqual((utf8['kind'], utf8['format'], utf8['encoding'], utf8['text']), ('text', 'markdown', 'UTF-8', '# Λύση\n$x^2$\n'))
        greek = describe('παλιό.txt', 'Θέμα 1: να βρεθεί η τάση.'.encode('cp1253'))
        self.assertEqual((greek['encoding'], greek['text']), ('Windows-1253', 'Θέμα 1: να βρεθεί η τάση.'))
        self.assertEqual(describe('a.tex', b'\\section{x}')['format'], 'latex')
        big, enc, cut = decode_text(('α' * (MAX_TEXT // 2 + 10)).encode('utf-8'))
        self.assertTrue(cut and enc == 'UTF-8' and len(big) == MAX_TEXT // 2)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('word/document.xml', '<w:document/>' * 1000)
            z.writestr('figures/', '')
        office = describe('Λύσεις.docx', buf.getvalue())
        self.assertEqual((office['kind'], office['office'], office['total'], office['entries'][0]['name']), ('archive', 'docx', 2, 'word/document.xml'))
        self.assertTrue(office['entries'][1]['folder'])
        self.assertEqual(describe('a.zip', buf.getvalue())['office'], None)
        self.assertIsNone(zip_entries(b'PK\x05\x06' + b'\x00' * 10))  # truncated record
        crowded = bytearray(buf.getvalue())
        at = crowded.rfind(b'PK\x05\x06')
        crowded[at + 10:at + 12] = (60000).to_bytes(2, 'little')
        self.assertEqual(zip_entries(bytes(crowded)), {'entries': [], 'total': 60000, 'listed': False})
        # D154: an end record that claims 1 entry over a central directory of 300 000 is not
        # handed to zipfile (it reads them all: 32 s and 485 MiB for 1.3 M); counted, bounded.
        import struct
        import time
        from desmou.api.file_view import MAX_CENTRAL
        record = struct.pack('<4s4B4HL2L5H2L', b'PK\x01\x02', 20, 0, 20, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0) + b'a'
        cd = record * 300000
        lying = b'PK\x03\x04' + cd + struct.pack('<4s4H2LH', b'PK\x05\x06', 0, 0, 1, 1, len(cd), 4, 0)
        t0 = time.monotonic()
        self.assertEqual(zip_entries(lying), {'entries': [], 'total': MAX_CENTRAL + 1, 'listed': False})
        self.assertLess(time.monotonic() - t0, 1.0)
        honest = b'PK\x03\x04' + record * 3 + struct.pack('<4s4H2LH', b'PK\x05\x06', 0, 0, 3, 3, len(record) * 3, 4, 0)
        self.assertEqual(zip_entries(honest)['total'], 3)
        broken = b'PK\x03\x04' + record * 2 + b'XXXX' + struct.pack('<4s4H2LH', b'PK\x05\x06', 0, 0, 2, 2, len(record) * 2 + 4, 4, 0)
        self.assertIsNone(zip_entries(broken))  # a record that is not one
        other = describe('setup.exe', b'MZ\x90\x00' + b'\x00' * 40)
        self.assertEqual((other['kind'], other['warning']), ('other', 'runnable'))
        self.assertEqual(describe('a.bin', bytes(range(256)))['kind'], 'other')

    def test_routes(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        server = Server(temp.name)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), thread.join(), server.server_close(), server.scheduler.close()))
        write = {'X-DesMou-Session': server.secret, 'Origin': server.origin, 'Content-Type': 'application/json'}

        def req(path, body, headers=write):
            conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            try:
                conn.request('POST', path, body=json.dumps(body) if not isinstance(body, str) else body, headers=headers)
                r = conn.getresponse()
                return r.status, r.getheader('Content-Type'), r.read()
            finally:
                conn.close()
        gif = b'GIF89a' + b'\x01' * 40
        e = server.inbox.import_stream('Στοχαστικά 2004.gif', io.BytesIO(gif), len(gif))
        t = server.inbox.import_stream('notes.txt', io.BytesIO(b'hello'), 5)
        ref = {'file': e['sha256'], 'name': e['name']}
        status, mime, raw = req('/api/file-info', {'ref': ref})
        self.assertEqual((status, json.loads(raw)['kind']), (200, 'image'))
        self.assertEqual(req('/api/file-bytes', {'ref': ref})[:3], (200, 'image/gif', gif))
        self.assertEqual(req('/api/file-bytes', {'ref': {'file': t['sha256'], 'name': 'notes.txt'}})[0], 415)
        self.assertEqual(json.loads(req('/api/file-info', {'ref': {'file': t['sha256'], 'name': 'notes.txt'}})[2])['text'], 'hello')
        self.assertEqual(req('/api/file-info', {'ref': {'file': '0' * 64, 'name': 'x.gif'}})[0], 404)
        self.assertEqual(req('/api/file-info', {'ref': {'file': e['sha256'], 'name': '../x'}})[0], 400)
        self.assertEqual(req('/api/file-info', {'ref': ref, 'x': 1})[0], 400)
        self.assertEqual(req('/api/file-info', {'ref': {'snapshot': 'a' * 64, 'path': 'x/y.jpg', 'blob': 'b' * 40}})[0], 404)  # no such snapshot
        self.assertEqual(req('/api/file-info', {'ref': ref}, {'Origin': server.origin, 'Content-Type': 'application/json'})[0], 403)
        # An attached copy outlives the Inbox file and is still shown.
        server.inbox.attach({'name': e['name'], 'sha256': e['sha256'], 'course_id': COURSE, 'year': '', 'period': '', 'problem': ''})
        server.inbox.discard(e['name'], e['sha256'])
        self.assertEqual(req('/api/file-bytes', {'ref': ref})[2], gif)


class Performance(unittest.TestCase):
    def test_bounded_time_on_a_large_private_workspace(self):
        """200 documents of ~20 KiB and 2000 public files: refresh and queries stay interactive."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        docs, inbox = Documents(temp.name), Inbox(temp.name)
        words = 'σήμα συνέλιξη μετασχηματισμός Fourier Laplace πόλος μηδενικό ευστάθεια απόκριση συχνότητα κύκλωμα τάση ρεύμα αντίσταση'.split()
        for i in range(200):
            d = docs.create(request(title='Λύση %d' % i))
            put_text(docs, d['id'], '\n'.join(' '.join(words[(i + k + j) % len(words)] for j in range(12)) + ' άσκηση %d' % k for k in range(150)))
        catalogue = {'snapshot': 'a' * 64, 'courses': [{'id': 'c%d' % i, 'title': 'Μάθημα %d Ανάλυση' % i, 'titles': [], 'semesters': [1]} for i in range(200)], 'exams': [],
                     'artifacts': [{'course_id': 'c%d' % (i % 200), 'year': 2020 + i % 6, 'path': 'm%d/%d/θέματα %d.pdf' % (i % 200, 2020 + i % 6, i), 'blob': '%040x' % i, 'artifact_id': 'a%d' % i} for i in range(2000)]}
        index = LocalIndex(docs, inbox, lambda: 'a' * 64, lambda: catalogue)
        t0 = time.perf_counter()
        index.refresh()
        build = time.perf_counter() - t0
        times = []
        for q in ['συνέλιξη', 'synelixi laplace', 'ευστάθεια απόκριση', 'θέματα 2024', 'ασκηση 77', 'furier', 'μαθημα 150']:
            t0 = time.perf_counter()
            index.search(q)
            times.append(time.perf_counter() - t0)
        print(json.dumps({'search_index_build_s': round(build, 2), 'docs': 200, 'private_mib': round(index.private_bytes / 1048576, 1),
                          'query_ms_max': round(max(times) * 1000, 1), 'query_ms': [round(t * 1000, 1) for t in times]}))
        self.assertLess(build, 30)
        self.assertLess(max(times), 3)


if __name__ == '__main__':
    unittest.main()
