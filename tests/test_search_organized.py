"""T007 slice 6 (USER D129, design D131): the local search index with the person's own names
and places of the exam files (the private organization record of D122), and their comments
on PDF pages (D127) as a private kind of the index."""
import json
import tempfile
import unittest
from pathlib import Path

from desmou.api.inbox import Inbox
from desmou.documents import Documents
from desmou.library import Library
from desmou.search.index import LocalIndex, organized

SIG = 'ntua-ece:course:3008'
LIN = 'ntua-ece:course:1001'
BLOB_A, BLOB_B = 'a' * 40, 'b' * 40


def catalogue(snapshot='5' * 64):
    return {'snapshot': snapshot,
            'courses': [{'id': SIG, 'title': 'Σήματα και Συστήματα', 'titles': ['Σήματα και Συστήματα'], 'semesters': [3]},
                        {'id': LIN, 'title': 'Γραμμική Άλγεβρα', 'titles': ['Γραμμική Άλγεβρα'], 'semesters': [1]}],
            'exams': [],
            'artifacts': [{'course_id': SIG, 'year': 2024, 'period': 'regular-unspecified', 'raw_period': 'ΚΑΝ', 'artifact_id': 'art-a',
                           'path': '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2024/ΚΑΝ/scan_0042.pdf', 'blob': BLOB_A},
                          {'course_id': SIG, 'year': 2023, 'period': 'resit', 'raw_period': 'ΕΠΑΝ', 'artifact_id': 'art-b',
                           'path': '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2023/ΕΠΑΝ/themata.pdf', 'blob': BLOB_B}]}


def item(path='3ο_Εξάμηνο/Σήματα_και_Συστήματα/2024/ΚΑΝ/scan_0042.pdf', blob=BLOB_A, **changes):
    return {'path': path, 'blob': blob, 'name': None, 'course_id': None, 'year': None, 'period': None, **changes}


class Organized(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.docs, self.inbox = Documents(self.root), Inbox(self.root)
        self.cat = catalogue()
        self.reads = 0
        self.record = {'value': {'schema_version': 1, 'items': []}, 'revision': None}

        def read():
            self.reads += 1
            return self.cat

        self.index = LocalIndex(self.docs, self.inbox, lambda: self.cat['snapshot'], read, organize=lambda: self.record)

    def tearDown(self):
        self.temp.cleanup()

    def organize(self, *items, revision='0' * 31 + '1'):
        self.record = {'value': {'schema_version': 1, 'items': list(items)}, 'revision': revision}

    def files(self, q, **kw):
        return [r for r in self.index.search(q, kinds=['artifact'], **kw)['results']]

    def test_the_pure_rule_is_the_interface_rule(self):
        a = self.cat['artifacts'][0]
        known = {SIG, LIN}.__contains__
        self.assertEqual(organized(a, None, known)['changed'], [])
        own = organized(a, item(name='Σήματα Φεβ 2024.pdf', course_id=LIN, year=2025, period='ΕΠΑΝ'), known)
        self.assertEqual((own['name'], own['course_id'], own['year'], own['raw_period'], own['period'], own['changed'], own['stale']),
                         ('Σήματα Φεβ 2024.pdf', LIN, 2025, 'ΕΠΑΝ', 'resit', ['name', 'course_id', 'year', 'period'], False))
        # A value equal to the repository's changes nothing; an unknown course is not applied.
        own = organized(a, item(name='scan_0042.pdf', course_id='ntua-ece:course:9999', year=2024, period='ΚΑΝ'), known)
        self.assertEqual((own['changed'], own['course_id']), ([], SIG))
        # The repository's 'KΑΝ' (Latin K) counts as ΚΑΝ; a changed file is flagged, still applied.
        own = organized({**a, 'raw_period': 'KΑΝ'}, item(blob='c' * 40, period='ΚΑΝ', name='x.pdf'), known)
        self.assertEqual((own['changed'], own['stale']), (['name'], True))

    def test_renamed_file_is_found_by_both_names_under_the_persons_name(self):
        self.assertEqual([r['title'] for r in self.files('scan 0042')], ['scan_0042.pdf'])
        self.organize(item(name='Σήματα Φεβρουάριος 2024 λυμένα.pdf'))
        hits = self.files('φεβρουαριος λυμενα')
        self.assertEqual([r['title'] for r in hits], ['Σήματα Φεβρουάριος 2024 λυμένα.pdf'])
        self.assertEqual(hits[0]['scope'], 'public')
        self.assertEqual(hits[0]['ref']['org'], {'changed': ['name'], 'stale': False, 'from': {
            'name': 'scan_0042.pdf', 'course_id': SIG, 'year': 2024, 'period': 'ΚΑΝ'}})
        # The repository name still finds it (no line or snippet for a file name), greeklish too.
        old = self.files('scan_0042')
        self.assertEqual([r['title'] for r in old], ['Σήματα Φεβρουάριος 2024 λυμένα.pdf'])
        self.assertNotIn('line', old[0])
        self.assertEqual([r['title'] for r in self.files('fevrouarios lymena')], ['Σήματα Φεβρουάριος 2024 λυμένα.pdf'])
        # Unchanged files keep the repository folder in their detail.
        other = self.files('themata')[0]
        self.assertEqual(other['detail'], 'Σήματα και Συστήματα · ΕΠΑΝ · 2023 · 3ο_Εξάμηνο/Σήματα_και_Συστήματα/2023/ΕΠΑΝ')
        self.assertNotIn('org', other['ref'])

    def test_moved_file_is_listed_at_its_new_place(self):
        self.organize(item(course_id=LIN, year=2025, period='ΕΠΑΝ'))
        hit = self.files('scan')[0]
        self.assertEqual(hit['detail'], 'Γραμμική Άλγεβρα · ΕΠΑΝ · 2025')  # not the old repository folder
        self.assertEqual((hit['ref']['course_id'], hit['ref']['year'], hit['ref']['period'], hit['ref']['id']), (LIN, 2025, 'resit', 'art-a'))
        self.assertEqual(hit['ref']['org']['changed'], ['course_id', 'year', 'period'])
        # The course words find it at its new course, no longer at the old one.
        self.assertEqual([r['title'] for r in self.files('γραμμικη αλγεβρα scan')], ['scan_0042.pdf'])
        self.assertNotIn('art-a', [r['ref']['id'] for r in self.files('σήματα συστήματα 2024')])
        self.assertEqual([r['ref']['id'] for r in self.files('γραμμικη 2025')], ['art-a'])

    def test_changes_are_followed_without_reading_the_catalogue_again(self):
        self.index.search('scan')
        reads = self.reads
        self.organize(item(name='Πρώτο.pdf'))
        r = self.index.search('πρωτο', kinds=['artifact'])
        self.assertEqual([x['title'] for x in r['results']], ['Πρώτο.pdf'])
        self.assertEqual(r['refreshed']['catalogue'], 1)  # only the file whose item changed
        self.assertEqual(self.reads, reads, 'the projection is kept, not read again')
        self.assertEqual(self.index.search('πρωτο')['refreshed']['catalogue'], 0)
        self.organize(revision='0' * 31 + '2')  # the person removed every change
        self.assertEqual([x['title'] for x in self.files('scan')], ['scan_0042.pdf'])
        self.assertEqual(self.files('πρωτο'), [])
        # A new snapshot is read again and the organization applied to it.
        self.organize(item(name='Δεύτερο.pdf'), revision='0' * 31 + '3')
        self.cat = catalogue('6' * 64)
        self.assertEqual([x['title'] for x in self.files('δευτερο')], ['Δεύτερο.pdf'])
        self.assertEqual(self.reads, reads + 1)

    def test_invalid_or_unreadable_record_shows_the_repository_names(self):
        self.organize(item(name='Καλό.pdf'))
        self.assertEqual([x['title'] for x in self.files('καλο')], ['Καλό.pdf'])
        self.record = {'value': {'schema_version': 1, 'items': [item(name='../x')]}, 'revision': '0' * 31 + '9'}
        self.assertEqual([x['title'] for x in self.files('scan')], ['scan_0042.pdf'])

        def broken():
            raise OSError('locked')

        self.index.organize = broken
        self.assertEqual([x['title'] for x in self.files('scan')], ['scan_0042.pdf'])
        # Without an organization reader (the slice 2 contract) the names are the repository's.
        plain = LocalIndex(self.docs, self.inbox, lambda: self.cat['snapshot'], lambda: self.cat)
        self.assertEqual([x['title'] for x in plain.search('scan', kinds=['artifact'])['results']], ['scan_0042.pdf'])


class Comments(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.docs, self.inbox = Documents(self.root), Inbox(self.root)
        self.cat = catalogue()
        self.record = {'value': {'schema_version': 1, 'items': []}, 'revision': None}
        self.lib = Library(self.root)
        self.index = LocalIndex(self.docs, self.inbox, lambda: self.cat['snapshot'], lambda: self.cat, organize=lambda: self.record)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def note(i, page, text, x=None, y=None):
        return {'id': '%016x' % i, 'page': page, 'x': x, 'y': y, 'text': text, 'created': 100 + i, 'updated': 100 + i}

    def test_comments_are_private_items_with_their_page(self):
        exam = {'snapshot': '5' * 64, 'path': self.cat['artifacts'][0]['path'], 'blob': BLOB_A}
        self.lib.save('annotation', 'pdf:' + BLOB_A, {'ref': exam, 'name': 'scan_0042.pdf', 'course_id': SIG, 'notes': [
            self.note(1, 2, 'Εδώ η συνέλιξη θέλει προσοχή στα όρια', 2500, 4000), self.note(2, 3, 'Fourier: έλεγξε το πρόσημο')]})
        mine = {'file': 'f' * 64, 'name': 'σημειώσεις.pdf'}
        self.lib.save('annotation', 'pdf:' + 'f' * 64, {'ref': mine, 'name': 'σημειώσεις.pdf', 'course_id': None, 'notes': [
            self.note(3, 1, 'Ιδιοτιμές: παράδειγμα 4')]})
        r = self.index.search('συνελιξη ορια')
        self.assertEqual([(x['kind'], x['scope'], x['title'], x['detail']) for x in r['results']],
                         [('comment', 'private', 'scan_0042.pdf', 'Σήματα και Συστήματα')])
        hit = r['results'][0]
        self.assertEqual(hit['ref'], {'key': 'pdf:' + BLOB_A, 'note': '%016x' % 1, 'page': 2, 'pdf': exam, 'media': 'pdf', 'name': 'scan_0042.pdf', 'course_id': SIG})
        self.assertEqual(hit['snippet'][hit['marks'][0][0]:hit['marks'][0][1]], 'συνέλιξη')
        self.assertEqual([x['title'] for x in self.index.search('idiotimes', kinds=['comment'])['results']], ['σημειώσεις.pdf'])
        self.assertEqual(self.index.search('fourier προσημο', scopes=['public'])['results'], [])
        # An exam file's comments take the person's name and course of the file (D122).
        self.record = {'value': {'schema_version': 1, 'items': [item(name='Σήματα 2024.pdf', course_id=LIN)]}, 'revision': '0' * 31 + '1'}
        hit = self.index.search('fourier προσημο', kinds=['comment'])['results'][0]
        self.assertEqual((hit['title'], hit['detail'], hit['ref']['course_id']), ('Σήματα 2024.pdf', 'Γραμμική Άλγεβρα', LIN))
        # Edits and deletes are followed; the private text leaves the index.
        self.lib.save('annotation', 'pdf:' + BLOB_A, None, self.lib.get('annotation', 'pdf:' + BLOB_A).revision)
        self.assertEqual(self.index.search('fourier', kinds=['comment'])['results'], [])
        self.assertIsNone(self.index.vocabulary['private'].get('προσημο'))

    def test_comments_on_images(self):
        """T007 slice 7 (D133): a comment on a scanned exam image is a private item with media
        'image', under the person's name and course of the file like a PDF's."""
        scan = {'course_id': SIG, 'year': 2004, 'period': 'regular-unspecified', 'raw_period': 'ΚΑΝ', 'artifact_id': 'art-g',
                'path': '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2004/ΚΑΝ/Stoxastika_2004_Feb.gif', 'blob': 'c' * 40}
        self.cat['artifacts'].append(scan)
        exam = {'snapshot': '5' * 64, 'path': scan['path'], 'blob': scan['blob']}
        self.lib.save('annotation', 'img:' + 'c' * 40, {'ref': exam, 'name': 'Stoxastika_2004_Feb.gif', 'course_id': SIG, 'notes': [
            self.note(1, 1, 'Το θέμα 3 είναι δυσανάγνωστο: Markov αλυσίδα', 4000, 6000)]})
        hit = self.index.search('markov αλυσιδα')['results'][0]
        self.assertEqual((hit['kind'], hit['scope'], hit['title'], hit['detail']), ('comment', 'private', 'Stoxastika_2004_Feb.gif', 'Σήματα και Συστήματα'))
        self.assertEqual(hit['ref'], {'key': 'img:' + 'c' * 40, 'note': '%016x' % 1, 'page': 1, 'pdf': exam, 'media': 'image',
                                      'name': 'Stoxastika_2004_Feb.gif', 'course_id': SIG})
        self.record = {'value': {'schema_version': 1, 'items': [item(path=scan['path'], blob=scan['blob'], name='Στοχαστικά Φεβ 2004.gif', course_id=LIN)]},
                       'revision': '0' * 31 + '2'}
        hit = self.index.search('markov', kinds=['comment'])['results'][0]
        self.assertEqual((hit['title'], hit['detail'], hit['ref']['media']), ('Στοχαστικά Φεβ 2004.gif', 'Γραμμική Άλγεβρα', 'image'))

    def test_invalid_records_are_skipped(self):
        db = self.lib
        exam = {'snapshot': '5' * 64, 'path': self.cat['artifacts'][0]['path'], 'blob': BLOB_A}
        db.save('annotation', 'pdf:' + BLOB_A, {'ref': exam, 'name': 'scan.pdf', 'course_id': SIG, 'notes': [self.note(1, 1, 'καλό σχόλιο')]})
        from unittest.mock import patch
        with patch('desmou.core.annotations.validate', side_effect=ValueError('bad')):
            self.assertEqual(self.index.search('σχολιο', kinds=['comment'])['results'], [])
        self.assertEqual(len(self.index.search('σχολιο', kinds=['comment'])['results']), 1)


class Performance(unittest.TestCase):
    def test_an_organization_change_reindexes_only_its_files(self):
        """2000 public files, 500 organized: the first refresh, then one changed item (D131,
        OPT-037 in DESMOU_OPTIMIZATION.md). Prints the measured times."""
        import time
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        docs, inbox = Documents(temp.name), Inbox(temp.name)
        cat = {'snapshot': 'a' * 64, 'courses': [{'id': 'c%d' % i, 'title': 'Μάθημα %d Ανάλυση' % i, 'titles': [], 'semesters': [1]} for i in range(200)], 'exams': [],
               'artifacts': [{'course_id': 'c%d' % (i % 200), 'year': 2020 + i % 6, 'period': 'regular-unspecified', 'raw_period': 'ΚΑΝ',
                              'path': 'm%d/%d/ΚΑΝ/θέματα %d.pdf' % (i % 200, 2020 + i % 6, i), 'blob': '%040x' % i, 'artifact_id': 'a%d' % i} for i in range(2000)]}
        items = [item(path=a['path'], blob=a['blob'], name='Δικό μου %d.pdf' % k, course_id='c%d' % ((k + 7) % 200)) for k, a in enumerate(cat['artifacts'][:500])]
        record = {'value': {'schema_version': 1, 'items': items}, 'revision': '0' * 31 + '1'}
        reads = []
        index = LocalIndex(docs, inbox, lambda: 'a' * 64, lambda: reads.append(1) or cat, organize=lambda: record)
        t0 = time.perf_counter()
        first = index.refresh()['catalogue']
        build = time.perf_counter() - t0
        items[3] = {**items[3], 'name': 'Άλλο όνομα.pdf'}
        record = {'value': {'schema_version': 1, 'items': items}, 'revision': '0' * 31 + '2'}
        t0 = time.perf_counter()
        changed = index.refresh()['catalogue']
        one = time.perf_counter() - t0
        t0 = time.perf_counter()
        hits = index.search('αλλο ονομα', kinds=['artifact'])['results']
        query = time.perf_counter() - t0
        print(json.dumps({'organized_files': 500, 'public_files': 2000, 'first_refresh_ms': round(build * 1000, 1), 'catalogue_items': first,
                          'one_change_ms': round(one * 1000, 1), 'items_reindexed': changed, 'catalogue_reads': len(reads), 'query_ms': round(query * 1000, 1)}))
        self.assertEqual((changed, len(reads), [h['title'] for h in hits]), (1, 1, ['Άλλο όνομα.pdf']))
        self.assertLess(one, 2)


class Server(unittest.TestCase):
    """The server's index reads the person's organization record (desmou/api/search.py)."""

    def test_server_index_uses_the_organization(self):
        from desmou.api.server import Server as DesMouServer
        from tools.synthetic_cache import seed
        with tempfile.TemporaryDirectory() as root:
            refs = seed(root)
            server = DesMouServer(root)
            try:
                before = [r['title'] for r in server.search.search(Path(refs[0]['path']).stem, kinds=['artifact'])['results']]
                self.assertIn(refs[0]['path'].split('/')[-1], before)
                server.organize.write({'expected': None, 'value': {'schema_version': 1, 'items': [
                    {'path': refs[0]['path'], 'blob': refs[0]['blob'], 'name': 'Θέμα Μαρτίου.pdf', 'course_id': None, 'year': 2021, 'period': None}]}})
                hits = server.search.search('θεμα μαρτιου', kinds=['artifact'])['results']
                self.assertEqual([(h['title'], h['ref']['year'], h['ref']['org']['changed']) for h in hits], [('Θέμα Μαρτίου.pdf', 2021, ['name', 'year'])])
                self.assertEqual(json.loads(json.dumps(hits))[0]['ref']['snapshot'], refs[0]['snapshot'])
            finally:
                server.server_close()
                server.scheduler.close()


if __name__ == '__main__':
    unittest.main()
