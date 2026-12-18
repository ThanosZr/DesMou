"""Private notes are pinned to verified source bytes, survive restart and never publish."""
import copy
import os
import tempfile
import unittest
from pathlib import Path

from desmou.api.community import CommunityFiles
from desmou.api.workflow import WorkflowAPI, Problem
from desmou.documents import Documents
from desmou.library import Library, RevisionConflict
from desmou.workflow.auth import Credentials, MemoryStore
from desmou.workflow import study
from tools.fake_github import FakeGitHub, blob_id

REPO = 'Org/Sandbox'
PATH = '3ο_Εξάμηνο/Σήματα/2025/ΕΠΑΝ/lysi_2/main.md'
BODY = '# Θέμα 2\n\n## Εκφώνηση\nΥπολόγισε την ενέργεια.\n\n## Λύση\n### Βήμα 1\nΤετράγωνο.\n### Βήμα 2\nΆθροισμα.\n'


class Study(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        self.fake.add_repo(REPO, 'Owner')
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.api = WorkflowAPI(self.root, Documents(self.root), credentials=Credentials(MemoryStore()))
        self.api.community = CommunityFiles(self.root)
        self.api.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': '',
                                     'window': 'browser', 'keep_signin': False}, 'expected': None})

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        self.fake.stop()
        self.tmp.cleanup()

    def open(self, body=BODY):
        data = body.encode()
        self.fake.put_file(REPO, PATH, data, 'Owner')
        self.api.published()
        return self.api.published_open({'path': PATH, 'sha': blob_id(data)})

    def note(self, row, text='Έλεγξε το άθροισμα', line=7):
        return self.api.study_note({'id': row['id'], 'expected': row['revision'], 'line': line, 'text': text})

    def test_resume_from_board_after_restart_repairs_only_matching_published_source(self):
        self.open()
        self.api.board_state({'refresh': True})
        request = dict(path=PATH, sha=blob_id(BODY.encode()))
        pinned = self.api.published_open(request, study_source=True)
        record = pinned['study']
        self.api.study_attempt(dict(id=record['id'], expected=record['revision'], text='only-in-private-store'))
        cache = self.root / 'community' / 'sources' / request['sha']
        self.assertEqual(cache.read_bytes()[32:], BODY.encode())
        restarted = WorkflowAPI(self.root, Documents(self.root), credentials=Credentials(MemoryStore()))
        restarted.community = CommunityFiles(self.root)
        before = len(self.fake.calls)
        reopened = restarted.published_open(request, study_source=True)
        self.assertEqual(reopened['study']['value']['attempt'], 'only-in-private-store')
        self.assertEqual(reopened['text'], BODY)
        self.assertEqual(len(self.fake.calls), before)
        with self.assertRaises(ValueError):
            restarted.published_open(dict(path=PATH), study_source=True)
        with self.assertRaises(Problem):
            restarted.published_open(dict(request, sha='f'*40), study_source=True)
        cache.write_bytes(cache.read_bytes()[:-1] + b'!')
        self.assertEqual(restarted.published_open(request, study_source=True)['text'], BODY)
        self.assertEqual(cache.read_bytes()[32:], BODY.encode())
        self.assertGreater(len(self.fake.calls), before)
        before = len(self.fake.calls)
        restarted.published_open(request)  # direct reader and P10 still fetch
        self.assertGreater(len(self.fake.calls), before)

    def test_figure_only_change_never_rebinds_original_even_on_cache_hit(self):
        from tools.study_e2e import ILLUSTRATED, FIGURE, signal_png
        from tools.library_recovery import backup, restore, compare, audit, verify
        from unittest.mock import patch
        figure = PATH.rsplit('/', 1)[0] + '/' + FIGURE
        image = signal_png()
        self.fake.put_file(REPO, figure, image, 'Owner')
        ref = self.open(ILLUSTRATED)
        row = ref['study']
        ident = row['id']
        slot = study.figure_slot(ident, FIGURE)
        self.assertEqual(ref['studyFigures'], {FIGURE: blob_id(image)})
        self.assertEqual(self.api.published_open(dict(path=PATH, figure=FIGURE, sha=blob_id(image))),
                         ('image/png', image))
        saved = self.note(row)
        request = dict(id=ident, expected=saved['revision'], sha=ref['sha'], mode='file')
        self.assertEqual(self.api.study_reconnect(request)['figurePins'], {slot: blob_id(image)})
        pins = self.api.library.get('study_figures', ident)
        self.assertEqual(pins.value, {'items': {slot: blob_id(image)}})
        self.assertNotIn(FIGURE, str(pins.value))
        self.assertNotIn('figurePins', str(self.api.library.recent_studies()))
        updated = signal_png(current=True)
        self.fake.put_file(REPO, figure, updated, 'Owner')
        self.api.published()
        current = self.api.published_open(dict(path=PATH, sha=ref['sha']), study_source=True)
        self.assertEqual(current['figures'], {FIGURE: blob_id(updated)})
        self.assertEqual(current['studyFigures'], {})
        self.assertTrue(current['imagesChanged'])
        self.assertEqual(current['study']['revision'], saved['revision'])
        with patch.object(self.api, 'client', side_effect=AssertionError('network')):
            cached = self.api.study_reconnect(dict(request, mode='cache'))
            self.assertEqual(cached['figurePins'], pins.value['items'])
            self.assertEqual(cached['figures'], {})
            with self.assertRaises(RevisionConflict):
                self.api.study_reconnect(dict(request, expected=row['revision']))
        new = self.open(ILLUSTRATED + '\n')['study']
        self.assertNotEqual(new['id'], ident)
        self.assertEqual(self.api.library.get('study_figures', new['id']).value['items'],
                         {study.figure_slot(new['id'], FIGURE): blob_id(updated)})
        self.assertEqual(self.api.library.get('study_figures', ident), pins)
        snapshot, digest = backup(self.root)
        self.assertEqual(verify(snapshot, digest)['figure_slots'], 2)
        dest = self.root / 'recovered'
        restored = restore(snapshot, digest, dest)
        self.assertTrue(compare(snapshot, digest, dest))
        api = WorkflowAPI(dest, credentials=Credentials(MemoryStore()))
        self.assertEqual(api.study_reconnect(request)['figurePins'], {slot: blob_id(image)})
        self.assertFalse((dest / 'community').exists())
        restored.save('study_figures', ident, None, pins.revision)
        self.assertEqual(api.study_reconnect(request)['figurePins'], {})
        changes = audit(snapshot, digest, dest)
        self.assertEqual(changes['study_figures']['cleared'], 1)
        self.assertEqual(sum(sum(row.values()) for row in changes.values()), 1)

    def test_unpinned_study_remains_unpinned_after_restore_and_new_listing(self):
        from tools.study_e2e import ILLUSTRATED, FIGURE, signal_png
        original = self.open(ILLUSTRATED)
        row = original['study']
        self.fake.put_file(REPO, PATH.rsplit('/', 1)[0] + '/' + FIGURE, signal_png(), 'Owner')
        restored = Library.restore(self.api.library.backup(), self.root / 'legacy')
        self.api = WorkflowAPI(restored.paths.root, credentials=Credentials(MemoryStore()))
        again = self.open(ILLUSTRATED)
        self.assertEqual(again['study'], row)
        request = dict(path=PATH, sha=original['sha'])
        opened = self.api.published_open(request, study_source=True)
        self.assertEqual(opened['imageEvidence'], dict(slots=[], complete=True, valid=True))
        self.assertEqual(opened['studyFigures'], {})
        self.assertIn(FIGURE, again['figures'])
        self.assertIsNone(self.api.library.get('study_figures', row['id']))
        req = dict(id=row['id'], expected=row['revision'], sha=original['sha'], mode='file')
        self.assertEqual(self.api.study_reconnect(req)['figurePins'], {})
        with self.assertRaises(ValueError):
            self.api.study_reconnect(dict(req, figurePins={FIGURE: blob_id(signal_png())}))

    def test_figure_manifest_bounds_and_atomic_private_creation(self):
        from tools.study_e2e import FIGURE
        from desmou.workflow.package import MAX_FILES
        ident = study.key(REPO, PATH, 'a'*40)
        blob = 'b'*40
        manifest = lambda files: study.figure_manifest(ident, files)
        files = [('figures/%d.jpeg' % i, blob) for i in range(MAX_FILES)]
        self.assertEqual(len(manifest(files)), MAX_FILES)
        for bad in (files+[(FIGURE, blob)], [(FIGURE, blob), (FIGURE, 'e'*40)],
                    [('figures/../a.png', blob)], [('a.png', blob)], [('figures/x.svg', blob)],
                    [(FIGURE, blob.upper())], [('figures/a.png/other.jpg', blob)]):
            self.assertEqual(manifest(bad), {})
        db = self.api.library
        for items in ({}, {'../x': blob}, {'a'*64: 'x'*40}, {'a'*64: None},
                      {f'{i:064x}': blob for i in range(MAX_FILES+1)}):
            with self.assertRaises(ValueError):
                db.save('study_figures', ident, dict(items=items))
        db.save('study_figures', ident, dict(items=manifest([(FIGURE, blob)])))
        with self.assertRaises(RevisionConflict):
            study.snapshot(db, REPO, PATH, 'a'*40, 'Title', 'x', 1, figures=[(FIGURE, blob)])
        self.assertIsNone(db.get('study', ident))

    def test_same_markdown_independent_image_studies_and_recovery(self):
        from tools.study_e2e import ILLUSTRATED, FIGURE, signal_png
        from tools.library_recovery import backup, restore, verify, compare
        from unittest.mock import patch
        path = PATH.rsplit('/', 1)[0] + '/' + FIGURE
        self.fake.put_file(REPO, path, signal_png(), 'Owner')
        ref = self.open(ILLUSTRATED)
        root = self.note(ref['study'])
        root = self.api.study_note(dict(id=root['id'], expected=root['revision'], line=7, done=True))
        root = self.api.study_attempt(dict(id=root['id'], expected=root['revision'], text='original draft'))
        digest = '2'*64
        mark = self.api.study_page(dict(id=root['id'], file=digest, expected=None, value=dict(page=2, zoom=115)))
        request = dict(path=PATH, sha=ref['sha'])
        self.fake.put_file(REPO, path, signal_png(current=True), 'Owner')
        self.api.board_state({'refresh': True})
        opened = self.api.published_open(request, study_source=True)
        self.assertFalse(opened['variant']['exists'])
        self.assertEqual(opened['studyFigures'], {})
        self.assertEqual(len(self.api.library.list('study')), 1)
        select = dict(id=root['id'], expected=root['revision'], fingerprint=opened['variant']['fingerprint'])
        # Restart from the kept, complete published board. No client, sign-in or image download.
        api = WorkflowAPI(self.root, credentials=Credentials(MemoryStore()))
        with patch.object(api, 'client', side_effect=AssertionError('unexpected network')):
            new = api.study_variant(select)
            self.assertNotEqual(new['id'], root['id'])
            self.assertEqual(new['value']['sha'], ref['sha'])
            self.assertEqual(new['value']['notes'], [])
            self.assertTrue({'attempt', 'done'}.isdisjoint(new['value']))
            self.assertIsNone(api.study_page(dict(id=new['id'], file=digest))['value'])
            new = api.study_attempt(dict(id=new['id'], expected=new['revision'], text='new draft'))
            new = self.note(new, 'separate text')
            self.assertEqual(api.study_variant(select), new)
            self.assertEqual(api.study_page(dict(id=root['id'], file=digest)), mark)
            self.assertEqual(api.study_read(dict(id=root['id']))['value'], root['value'])
        self.assertTrue(self.api.published_open(request, study_source=True)['variant']['exists'])
        snapshot, sha = backup(self.root)
        self.assertEqual(verify(snapshot, sha), dict(studies=2, notes=2, completed_steps=1, drafts=2,
                                                     bookmarks=1, figure_slots=2))
        dest = self.root / 'recovered'
        restored = restore(snapshot, sha, dest)
        api = WorkflowAPI(dest, credentials=Credentials(MemoryStore()))
        history = api.study_history(dict(id=root['id'], before=None))
        with patch('desmou.library._has_json', return_value=False):
            self.assertEqual(api.study_history(dict(id=root['id'], before=None)), history)
            self.assertEqual(api.study_recent(dict(before=None))['items'][0]['figure_set'], select['fingerprint'])
        self.assertEqual(api.study_drafts(dict(before=None))['items'][0]['figure_set'], select['fingerprint'])
        self.assertEqual(api.study_search(dict(query='separate text', before=None))['items'][0]['id'], new['id'])
        for record, current in ((root, False), (new, True)):
            answer = api.study_reconnect(dict(id=record['id'], expected=record['revision'], sha=ref['sha'], mode='file'))
            self.assertEqual(answer['study'], record)
            self.assertEqual(answer['figurePins'], {study.figure_slot(answer['figureBase'], FIGURE):
                                                    blob_id(signal_png(current=current))})
        self.assertTrue(compare(snapshot, sha, dest))
        # Removed or inconsistent fingerprints cannot be silently reattached.
        pins = restored.get('study_figures', new['id'])
        restored.save('study_figures', new['id'], restored.get('study_figures', root['id']).value, pins.revision)
        self.assertEqual(api.study_reconnect(dict(id=new['id'], expected=new['revision'],
                                                  sha=ref['sha'], mode='file'))['figurePins'], {})
        with self.assertRaises(RevisionConflict):
            study.variant(restored, root['value'], pins.value['items'], 7)
        with self.assertRaises(ValueError):
            restored.save('study', new['id'], dict(new['value'], figure_set='1'*64), new['revision'])

    def test_statement_matches_keep_all_sets_and_disclose_only_the_selected_study(self):
        from tools.study_e2e import ILLUSTRATED, FIGURE, signal_png
        from tools.library_recovery import backup, compare, restore
        from unittest.mock import patch
        folder = PATH.rsplit('/', 1)[0] + '/'
        other, answer = 'figures/second.png', 'figures/answer.png'
        for name in (FIGURE, other, answer):
            self.fake.put_file(REPO, folder + name, signal_png(), 'Owner')
        body = ILLUSTRATED.replace('## Λύση', f'![q]({other})\n\n## Λύση') + f'\n![a]({answer})'
        root = self.note(self.open(body)['study'])
        original = root['id']
        question = signal_png(current=True)
        self.fake.put_file(REPO, folder + FIGURE, question, 'Owner')
        self.fake.put_file(REPO, folder + answer, question, 'Owner')
        self.api.board_state({'refresh': True})
        opened = self.api.published_open(dict(path=PATH, sha=root['value']['sha']), study_source=True)
        select = dict(id=original, expected=root['revision'], fingerprint=opened['variant']['fingerprint'])
        slot = lambda name: study.figure_slot(original, name)
        query = dict(select, slots=[slot(FIGURE), slot(other)])
        items = {slot(k): v for k, v in opened['figures'].items()}
        create = lambda pins: study.variant(self.api.library, root['value'], pins, 1)
        current = self.api.study_variant(select)
        missing = create({slot(FIGURE): items[slot(FIGURE)]})
        different = create(dict(items, **{slot(other): 'e'*40}))
        # Even a complete set for another source cannot qualify.
        alternate = dict(root['value'], sha='a'*40)
        study.variant(self.api.library, alternate, items, 1)
        variants = [create(dict(items, **{slot(answer): f'{i:040x}'})) for i in range(8)]
        selected = self.note(variants[0], 'Only in this study')
        selected = self.api.study_note(dict(id=selected['id'], expected=selected['revision'], line=7, done=True))
        selected = self.api.study_attempt(dict(id=selected['id'], expected=selected['revision'], text='Private draft'))
        mark = self.api.study_page(dict(id=selected['id'], file='1'*64, expected=None, value=dict(page=3, zoom=90)))
        snapshot, sha = backup(self.root)
        with patch.object(self.api, 'client', side_effect=AssertionError('unexpected network')):
            first = self.api.study_matches(dict(query, before=None))
            self.assertEqual(len(first['items']), 6)
            refresh = dict(id=original, slots=query['slots'], fingerprint=select['fingerprint'], refresh=True)
            self.assertEqual(self.api.study_matches(refresh),
                             dict(first, expected=root['revision'], current=current['revision']))
            self.assertEqual(self.api.study_matches(dict(query, original=True))['study']['value'], root['value'])
            self.assertEqual(self.api.study_variant(dict(select, revision=current['revision'])), current)
            for stale in (None, 'old'):
                with self.assertRaises(RevisionConflict):
                    self.api.study_variant(dict(select, revision=stale))
            for bad in (dict(refresh, refresh=1), dict(refresh, before=None), dict(refresh, expected='old'),
                        dict(refresh, match='a'*64), dict(refresh, slots=[]), dict(query, original=1)):
                with self.assertRaises(ValueError):
                    self.api.study_matches(bad)
            for bad in (dict(refresh, slots=['0'*64]), dict(refresh, fingerprint='0'*64),
                        dict(refresh, id=selected['id'])):
                with self.assertRaises(RevisionConflict):
                    self.api.study_matches(bad)
            second = self.api.study_matches(dict(query, before=first['next']))
            self.assertIsNone(second['next'])
            summaries = first['items'] + second['items']
            self.assertEqual([i['fingerprint'] for i in summaries],
                             [v['value']['figure_set'] for v in [selected, *reversed(variants[1:])]])
            self.assertTrue(all(set(i) == {'revision', 'updated', 'fingerprint'} for i in summaries))
            match = dict(query, revision=selected['revision'], match=selected['value']['figure_set'])
            progress = dict(query, revision=selected['revision'], progress=selected['value']['figure_set'])
            self.assertEqual(self.api.study_matches(progress), {'revision': selected['revision'], 'completed': 1})
            empty = dict(query, revision=variants[1]['revision'], progress=variants[1]['value']['figure_set'])
            self.assertEqual(self.api.study_matches(empty), {'revision': variants[1]['revision'], 'completed': 0})
            for bad in (dict(progress, before=None), dict(progress, progress=True),
                        dict(progress, match=progress['progress']), dict(progress, field='attempt')):
                with self.assertRaises(ValueError):
                    self.api.study_matches(bad)
            result = self.api.study_matches(match)
            self.assertEqual(result['study'], selected)
            self.assertEqual(result['studyFigures'], {FIGURE: blob_id(question), other: blob_id(signal_png())})
            self.assertEqual(self.api.study_page(dict(id=selected['id'], file='1'*64)), mark)
            self.assertIsNone(self.api.study_page(dict(id=current['id'], file='1'*64))['value'])
            for row in (missing, different, current):
                with self.assertRaises(RevisionConflict):
                    self.api.study_matches(dict(query, revision=row['revision'], match=row['value']['figure_set']))
            for change in (dict(before=True), dict(slots=[]), dict(slots=['bad']), dict(slots=[slot(other)]*2),
                           dict(slots=[f'{i:064x}' for i in range(61)]), dict(number=7), dict(expected=None)):
                with self.assertRaises(ValueError):
                    self.api.study_matches({**query, 'before': None, **change})
            for bad in (dict(match, slots=['e'*64]), dict(match, revision='stale'),
                        dict(match, expected='stale'), dict(match, fingerprint='0'*64)):
                with self.assertRaises(RevisionConflict):
                    self.api.study_matches(bad)
                preview = dict(bad)
                preview['progress'] = preview.pop('match')
                with self.assertRaises(RevisionConflict):
                    self.api.study_matches(preview)
        self.assertTrue(compare(snapshot, sha, self.root))
        destination = self.root / 'reopened'
        restored = restore(snapshot, sha, destination)
        self.assertEqual(study.statement_matches(restored, original,
                         {k: items[k] for k in query['slots']}, select['fingerprint'], None), first)
        self.assertTrue(compare(snapshot, sha, destination))
        # Stored pins with a missing answer also break the full-set digest.
        pins = self.api.library.get('study_figures', selected['id'])
        incomplete = {k: v for k, v in pins.value['items'].items() if k != slot(answer)}
        self.api.library.save('study_figures', selected['id'], {'items': incomplete}, pins.revision)
        self.assertNotIn(summaries[0], self.api.study_matches(dict(query, before=None))['items'])
        self.assertNotIn(summaries[0], self.api.study_matches(refresh)['items'])
        with self.assertRaises(RevisionConflict):
            self.api.study_matches(match)
        with self.assertRaises(RevisionConflict):
            self.api.study_matches(progress)
        self.api._published['truncated'] = True
        with self.assertRaises(RevisionConflict):
            self.api.study_matches(empty)
        with self.assertRaises(RevisionConflict):
            self.api.study_matches(dict(query, before=None))
        with self.assertRaises(RevisionConflict):
            self.api.study_matches(refresh)
        self.api._published['truncated'] = False
        file = self.api._published['files'][PATH]
        with patch.dict(file, sha='f'*40), self.assertRaises(RevisionConflict):
            self.api.study_matches(refresh)
        with patch.dict(file, figures=[]), self.assertRaises(RevisionConflict):
            self.api.study_matches(refresh)
        self.assertEqual(self.api.study_read({'id': original})['value'], root['value'])
        edited = self.api.study_attempt(dict(id=original, expected=root['revision'], text='New private attempt'))
        with self.assertRaises(RevisionConflict):
            self.api.study_matches(dict(query, original=True))
        result = self.api.study_matches(refresh)
        self.assertEqual(result['expected'], edited['revision'])
        self.assertNotIn('private', str(result).lower())
        updated = dict(query, expected=result['expected'])
        self.assertEqual(self.api.study_matches(dict(updated, original=True))['study'], edited)

    def test_progress_after_s007_restore_edit_and_offline_restart(self):
        from tools.study_rehearsal import prepare
        from tools.study_e2e import PATH as path, FIGURE
        from tools.library_recovery import restore, compare, audit

        kit, dest = self.root / 'kit', self.root / 'trial'
        digest = prepare(kit, statement=True, variants=True)
        db = kit / 'exercise.sqlite3'
        restore(db, digest, dest)

        def start():
            api = WorkflowAPI(dest, Documents(dest), credentials=Credentials(MemoryStore()))
            api.community = CommunityFiles(dest)
            return api

        api = start()
        api.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': '',
                                  'window': 'browser', 'keep_signin': False}, 'expected': None})
        folder = path.rsplit('/', 1)[0] + '/'
        data = (kit / 'current.md').read_bytes()
        self.fake.put_file(REPO, path, data, 'Owner')
        self.fake.put_file(REPO, folder + FIGURE, (kit / 'original.png').read_bytes(), 'Owner')
        self.fake.put_file(REPO, folder + 'figures/extra.png', (kit / 'signal.png').read_bytes(), 'Owner')
        api.board_state({'refresh': True})
        opened = api.published_open(dict(path=path, sha=blob_id(data)), study_source=True)
        root = opened['study']
        query = dict(id=root['id'], expected=root['revision'], fingerprint=opened['variant']['fingerprint'],
                     slots=[study.figure_slot(root['id'], FIGURE)])
        calls = len(self.fake.calls)
        choices = api.study_matches(dict(query, before=None))['items']
        self.assertEqual(len(choices), 1)
        item = choices[0]
        preview = dict(query, progress=item['fingerprint'], revision=item['revision'])
        self.assertEqual(api.study_matches(preview), {'revision': item['revision'], 'completed': 0})
        self.assertTrue(compare(db, digest, dest))
        ident = study.variant_key(root['id'], item['fingerprint'])
        line = data.decode().splitlines().index('### Βήμα 1 · Ορισμός της ενέργειας') + 1
        updated = api.study_note(dict(id=ident, expected=item['revision'], line=line, done=True))
        again = start()
        with self.assertRaises(RevisionConflict):
            again.study_matches(preview)
        with self.assertRaises(RevisionConflict):
            again.study_matches(dict(query, match=item['fingerprint'], revision=item['revision']))
        refresh = {k: v for k, v in query.items() if k != 'expected'}
        refreshed = again.study_matches(dict(refresh, refresh=True))
        self.assertEqual(refreshed, dict(again.study_matches(dict(query, before=None)),
                                         expected=root['revision'], current=None))
        after = refreshed['items'][0]
        self.assertEqual(after['revision'], updated['revision'])
        self.assertEqual(again.study_matches(dict(preview, revision=after['revision'])),
                         {'revision': updated['revision'], 'completed': 1})
        self.assertEqual(len(self.fake.calls), calls)
        changes = audit(db, digest, dest)
        self.assertEqual(changes['study']['changed'], 1)
        self.assertEqual(sum(sum(row.values()) for row in changes.values()), 1)

    def test_image_choice_rechecks_listing_revision_and_original_without_backfill(self):
        from tools.study_e2e import FIGURE, ILLUSTRATED, signal_png
        original = self.open(ILLUSTRATED)
        root = original['study']
        path = PATH.rsplit('/', 1)[0] + '/' + FIGURE
        self.fake.put_file(REPO, path, signal_png(), 'Owner')
        self.api.published()
        request = dict(path=PATH, sha=original['sha'])
        current = self.api.published_open(request, study_source=True)
        self.assertEqual(current['studyFigures'], {})
        select = dict(id=root['id'], expected=root['revision'], fingerprint=current['variant']['fingerprint'])
        for bad in [dict(select, fingerprint='x'*64), dict(select, figures=current['figures']), dict(select, id=None)]:
            with self.assertRaises(ValueError):
                self.api.study_variant(bad)
        self.api._published['truncated'] = True
        self.assertNotIn('variant', self.api.published_open(request, study_source=True))
        with self.assertRaises(RevisionConflict):
            self.api.study_variant(select)
        self.fake.put_file(REPO, path, signal_png(current=True), 'Owner')
        self.api.published()
        with self.assertRaises(RevisionConflict):
            self.api.study_variant(select)
        self.fake.put_file(REPO, path, signal_png(), 'Owner')
        self.api.published()
        saved = self.note(root)
        with self.assertRaises(RevisionConflict):
            self.api.study_variant(select)
        self.assertEqual(len(self.api.library.list('study')), 1)
        new = self.api.study_variant(dict(select, expected=saved['revision']))
        self.assertNotEqual(new['id'], root['id'])
        self.assertIsNone(self.api.library.get('study_figures', root['id']))
        self.assertEqual(self.api.published_open(request, study_source=True)['studyFigures'], {})

    def test_statement_evidence_distinguishes_omissions_without_revealing_old_blobs(self):
        from tools.study_e2e import ILLUSTRATED, FIGURE, signal_png
        folder = PATH.rsplit('/', 1)[0] + '/'
        other = 'figures/answer.png'
        for name in (FIGURE, other):
            self.fake.put_file(REPO, folder + name, signal_png(), 'Owner')
        ref = self.open(ILLUSTRATED + f'\n![answer]({other})')
        original = self.note(ref['study'])
        pins = self.api.library.get('study_figures', original['id'])
        slots = sorted(study.figure_slot(original['id'], name) for name in (FIGURE, other))
        request = dict(path=PATH, sha=ref['sha'])
        self.fake.put_file(REPO, folder + other, signal_png(current=True), 'Owner')
        solution = self.api.published()['exams'][0]['solutions'][0]
        self.assertNotIn('imageEvidence', self.api.published_open(request))
        current = self.api.published_open(request, study_source=True)
        self.assertEqual(current['imageEvidence'], dict(slots=slots, complete=True, valid=True))
        self.assertEqual(current['studyFigures'], {FIGURE: blob_id(signal_png())})
        self.assertNotIn(blob_id(signal_png()), str(current['imageEvidence']))
        for files in ([], solution['figures'][:1], solution['figures'][1:]):
            partial = dict(solution, figures=files)
            self.api._board = dict(repo=REPO, pulls=[dict(number=7, markdowns=[partial], pdfs=[])])
            opened = self.api.board_open(dict(request, number=7))
            self.assertEqual(opened['imageEvidence'], dict(slots=slots, complete=False, valid=True))
            self.assertNotIn('variant', opened)
            self.assertEqual(opened['study'], original)
        item = self.api._published['files'][PATH]
        item['figures'] = [solution['figures'][0]] * 2
        bad = self.api.published_open(request, study_source=True)
        self.assertFalse(bad['imageEvidence']['valid'])
        self.assertNotIn('variant', bad)
        self.assertEqual(bad['studyFigures'], {})
        item['figures'] = []
        removed = self.api.published_open(request, study_source=True)
        self.assertEqual(removed['imageEvidence'], dict(slots=slots, complete=True, valid=True))
        self.assertNotIn('variant', removed)
        self.assertEqual(self.api.library.get('study_figures', original['id']), pins)
        self.assertEqual(len(self.api.library.list('study')), 1)

    def test_partial_submission_never_merges_pins_into_a_published_set(self):
        from tools.study_e2e import FIGURE, ILLUSTRATED, signal_png
        folder = PATH.rsplit('/', 1)[0] + '/'
        other = 'figures/other.png'
        for mask in range(4):
            with self.subTest(mask=mask):
                for i, name in enumerate((FIGURE, other)):
                    self.fake.put_file(REPO, folder + name, signal_png(current=bool(i)), 'Owner')
                body = (ILLUSTRATED + f'\n{mask}\n![figure]({other})').encode()
                self.fake.put_file(REPO, PATH, body, 'Owner')
                solution = self.api.published()['exams'][0]['solutions'][0]
                partial = dict(solution, figures=[f for f in solution['figures']
                                                  if mask & (1 if f['path'] == folder+FIGURE else 2)])
                self.api._board = dict(repo=REPO, pulls=[dict(number=7, markdowns=[partial], pdfs=[])])
                request = dict(path=PATH, sha=blob_id(body))
                first = self.api.board_open(dict(request, number=7))
                original = self.note(first['study'])
                self.assertNotIn('variant', first)
                current = self.api.published_open(request, study_source=True)
                self.assertEqual(len(current['studyFigures']), mask.bit_count())
                self.assertEqual('variant' in current, mask != 3)
                if mask != 3:
                    fresh = self.api.study_variant(dict(id=original['id'], expected=original['revision'],
                                                        fingerprint=current['variant']['fingerprint']))
                    self.assertEqual(fresh['value']['notes'], [])
                    self.assertEqual(len(self.api.library.get('study_figures', fresh['id']).value['items']), 2)
                again = self.api.board_open(dict(request, number=7))
                self.assertNotIn('variant', again)
                self.assertEqual(again['study'], original)
                pins = self.api.library.get('study_figures', original['id'])
                self.assertEqual(len(pins.value['items']) if pins else 0, mask.bit_count())

    def test_explicit_source_read_requires_current_identity_and_never_fetches(self):
        from unittest.mock import patch
        row = self.open()
        meta = row['study']
        req = dict(id=meta['id'], expected=meta['revision'], sha=row['sha'], mode='file')
        read = self.api.study_reconnect
        with patch.object(self.api, 'client', side_effect=AssertionError('network')):
            for bad in (dict(req, path=PATH), dict(req, mode='fetch'), dict(req, sha=None),
                        dict(req, expected=3), dict(req, id='other'), dict(req, text='test')):
                with self.assertRaises(ValueError):
                    read(bad)
            with self.assertRaises(RevisionConflict):
                read(dict(req, sha='c'*40))
            offline = read(req)
            self.assertEqual(offline['study'], meta)
            self.assertIsNone(offline['text'])
            self.assertEqual(offline['figures'], {})
            with self.assertRaises(Problem) as missing:
                read(dict(req, mode='cache'))
            self.assertEqual(missing.exception.status, 422)
            saved = self.note(meta)
            with self.assertRaises(RevisionConflict):
                read(req)
            self.api.library.save('study', meta['id'], None, saved['revision'])
            with self.assertRaises(KeyError):
                read(req)
            self.assertIsNone(self.api.library.get('study', meta['id']).value)

    def test_reconnect_cache_checks_listing_bytes_and_concurrent_save(self):
        from unittest.mock import patch
        row = self.open()
        data = BODY.encode()
        req = dict(id=row['study']['id'], expected=row['study']['revision'], sha=row['sha'], mode='cache')
        store = self.api.community
        store.keep_source(row['sha'], data)
        read = self.api.study_reconnect
        before = len(self.fake.calls)
        self.assertEqual(read(req)['text'], BODY)
        with patch.object(self.api, '_last_listing', return_value=None):
            with self.assertRaises(Problem):
                read(req)
        with patch.object(self.api, 'config', return_value=({'repo': 'Other/Test'}, None)):
            with self.assertRaises(Problem):
                read(req)
        path = self.root / 'community' / 'sources' / row['sha']
        path.write_bytes(path.read_bytes()[:-1]+b'!')
        with self.assertRaises(Problem):
            read(req)
        self.assertTrue(path.read_bytes().endswith(b'!'))

        def changed(*args):
            self.note(row['study'])
            return data

        with patch.object(store, 'listed_source', side_effect=changed):
            with self.assertRaises(RevisionConflict):
                read(req)
        self.assertEqual(len(self.fake.calls), before)

    def test_conflict_reader_only_returns_selected_current_field(self):
        from unittest.mock import patch
        row = self.note(self.open()['study'], 'local note')
        row = self.note(row, 'different private note', 9)
        row = self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text='  **private**'))
        key = dict(id=row['id'])
        rev = row['revision']
        before = len(self.fake.calls)
        with patch.object(study, 'history', side_effect=AssertionError('unexpected history scan')):
            read = self.api.study_read
            self.assertEqual(read(dict(key, field=7)), dict(revision=rev, text='local note'))
            self.assertEqual(read(dict(key, field=1)), dict(revision=rev, text=''))
            self.assertEqual(read(dict(key, field='attempt', expected=rev)), dict(revision=rev, text='  **private**'))
            self.assertEqual(read(dict(key, field='done')), dict(revision=rev, done=[]))
            row = self.api.study_note(dict(key, expected=rev, line=7, done=True))
            self.assertEqual(read(dict(key, field='done')), dict(revision=row['revision'], done=[7]))
            for field in (7, 'attempt', 'done'):
                with self.assertRaises(RevisionConflict):
                    read(dict(key, field=field, expected=rev))
            row = self.note(row, '')
            self.assertEqual(read(dict(key, field=7)), dict(revision=row['revision'], text=''))
            row = self.api.study_attempt(dict(key, expected=row['revision'], text=''))
            self.assertEqual(read(dict(key, field='attempt')), dict(revision=row['revision'], text=''))
            for field in (None, True, 0, -1, 999, 1.0, '7', 'notes', {}, []):
                with self.assertRaises(ValueError):
                    read(dict(key, field=field))
            for bad in (dict(key, expected=rev), dict(key, field=7, expected=None), dict(key, field=7, extra=1)):
                with self.assertRaises(ValueError):
                    read(bad)
            self.api.library.save('study', key['id'], None, row['revision'])
            with self.assertRaises(KeyError):
                read(dict(key, field=7))
        self.assertEqual(len(self.fake.calls), before)

    def test_continue_in_restored_library_returns_only_the_saved_field(self):
        from tools.library_recovery import backup, restore
        saved = self.note(self.open()['study'], 'first note')
        saved = self.note(saved, 'second note', 9)
        ident = saved['id']
        saved = self.api.study_attempt(dict(id=ident, expected=saved['revision'], text='original draft'))
        saved = self.api.study_note(dict(id=ident, expected=saved['revision'], done=True, line=7))
        path, digest = backup(self.root)
        dest = self.root / 'new workspace'
        restore(path, digest, dest)
        api = WorkflowAPI(dest, credentials=Credentials(MemoryStore()))
        calls = len(self.fake.calls)
        request = dict(id=ident, field=7, expected=saved['revision'], text='  edited note  ')
        result = api.study_edit(request)
        self.assertEqual(set(result), {'revision', 'text'})
        self.assertEqual(result['text'], 'edited note')
        with self.assertRaises(RevisionConflict):
            api.study_edit(dict(request, field='attempt'))
        retry = dict(request, field='attempt', expected=result['revision'], text='    my code')
        updated = api.study_edit(retry)
        self.assertEqual(set(updated), {'revision', 'text'})
        self.assertEqual(updated['text'], '    my code')
        self.assertEqual(api.study_edit(dict(retry, expected=updated['revision'])), updated)
        current = api.library.get('study', ident).value
        self.assertEqual([n['text'] for n in current['notes']], ['edited note', 'second note'])
        self.assertEqual(current['done'], [7])
        self.assertEqual(current['attempt'], '    my code')
        self.assertEqual(self.api.library.get('study', ident).value, saved['value'])
        self.assertEqual(len(self.fake.calls), calls)

    def test_continue_refuses_empty_missing_removed_or_unrelated_fields(self):
        saved = self.note(self.open()['study'])
        req = dict(id=saved['id'], expected=saved['revision'], field=7, text='new')
        for change in (dict(id='other'), dict(expected=None), dict(field=False), dict(field='done'),
                       dict(field=[]), dict(text='  '), dict(text='x'*4001), dict(extra=True),
                       dict(field='attempt', text='x'*12001), dict(text='bad\0text')):
            with self.subTest(key=list(change)), self.assertRaises(ValueError):
                self.api.study_edit(dict(req, **change))
        for field in ('attempt', 2, 0):
            with self.assertRaises(KeyError):
                self.api.study_edit(dict(req, field=field))
        removed = self.note(saved, '')
        with self.assertRaises(RevisionConflict):
            self.api.study_edit(req)
        with self.assertRaises(KeyError):
            self.api.study_edit(dict(req, expected=removed['revision']))
        self.api.library.save('study', saved['id'], None, removed['revision'])
        with self.assertRaises(KeyError):
            self.api.study_edit(req)

    def test_streamed_history_stable_ties_limit_and_exact_path(self):
        from unittest.mock import patch
        library = self.api.library
        for i in range(28):
            row = study.snapshot(library, REPO.swapcase() if i % 2 else REPO, PATH, f'{i:040x}', 'Page', 'x', i//7)
            saved = self.note(row, 'sensitive', 1)
        library.save('study', row['id'], None, saved['revision'])
        study.snapshot(library, REPO, PATH.upper()[:-2]+'md', 'f'*40, 'Other', 'x', 500)
        study.snapshot(library, 'Other/Repo', PATH, 'e'*40, 'Other', 'x', 501)
        target = {'repo': REPO, 'path': PATH}
        rows = [r for r in library.list('study') if r.value['repo'].lower() == REPO.lower() and r.value['path'] == PATH]
        ordered = sorted(rows, key=lambda r: r.value['seen'], reverse=True)
        with patch.object(library, 'list', side_effect=AssertionError('unbounded list')):
            result = study.history(library, target)
            self.assertTrue(result['more'])
            self.assertEqual([x['id'] for x in result['versions']], [r.entity_id for r in ordered[:24]])
            self.assertNotIn('sensitive', str(result))
            for r in ordered[24:]:
                library.save('study', r.entity_id, None, r.revision)
            self.assertEqual(study.history(library, target), dict(result, more=False))

    def test_history_projection_and_sqlite_fallback_match_under_concurrent_edits(self):
        from unittest.mock import patch
        db = self.api.library
        anchor = self.note(self.open()['study'])
        req = dict(id=anchor['id'], before=None)
        baseline = self.api.study_history(req)
        with patch('desmou.library._has_json', return_value=False):
            self.assertEqual(self.api.study_history(req), baseline)
        with db.study_summaries(anchor['id']) as (source, rows):
            self.assertEqual(source['path'], PATH)
            self.api.study_attempt(dict(id=anchor['id'], expected=anchor['revision'], text='other window'))
            page = [dict(r) for r in rows]
            self.assertFalse(page[0]['draft'])
            self.assertNotIn('text', page[0])
        with patch.object(db, 'get', side_effect=AssertionError('full head read')):
            updated = self.api.study_history(req)
        self.assertTrue(updated['versions'][0]['draft'])
        with patch('desmou.library._has_json', return_value=False):
            self.assertEqual(self.api.study_history(req), updated)
            with self.assertRaises(KeyError):
                self.api.study_history(dict(req, id='study-'+'0'*64))

    def test_history_pages_ties_deleted_boundary_and_separate_disclosure(self):
        library = self.api.library
        rows = []
        for i in range(52):
            row = study.snapshot(library, REPO.swapcase() if i % 2 else REPO, PATH, f'{i:040x}', 'Page', 'x', i//35)
            saved = self.note(row, 'private-note', 1)
            rows.append(self.api.study_attempt(dict(id=row['id'], expected=saved['revision'], text='private-answer')))
        study.snapshot(library, REPO, 'other.md', '0'*40, 'Elsewhere', 'x', 500)
        study.snapshot(library, 'Other/Repo', PATH, '0'*40, 'Elsewhere', 'x', 501)
        ordered = sorted(rows, key=lambda x: (-x['value']['seen'], x['id']))
        anchor = ordered[0]['id']
        calls = len(self.fake.calls)

        def page(before):
            result = self.api.study_history(dict(id=anchor, before=before))
            self.assertNotIn('private-', repr(result))
            for item in result['versions']:
                self.assertEqual(set(item), {'id', 'revision', 'sha', 'seen', 'notes', 'draft', 'done'})
                self.assertEqual((item['notes'], item['draft'], item['done']), (1, True, 0))
            return result

        first = page(None)
        boundary = ordered[23]
        library.save('study', boundary['id'], None, boundary['revision'])
        study.snapshot(library, REPO, PATH, 'f'*40, 'Newer', 'x', 999)
        second = page(first['next'])
        last = page(second['next'])
        pages = [first, second, last]
        self.assertEqual([len(p['versions']) for p in pages], [24, 24, 4])
        self.assertIsNone(last['next'])
        self.assertEqual([v['id'] for p in pages for v in p['versions']], [r['id'] for r in ordered])
        item = last['versions'][-1]
        req = dict(id=item['id'], expected=item['revision'])
        self.assertNotIn('private-answer', repr(self.api.study_notes(req)))
        self.assertEqual(self.api.study_draft(req), {'text': 'private-answer'})
        self.note(ordered[-1], 'changed', 1)
        for read in (self.api.study_notes, self.api.study_draft):
            with self.assertRaises(RevisionConflict):
                read(req)
        self.assertEqual(len(self.fake.calls), calls)

    def test_history_rejects_bad_cursors_and_unknown_heads(self):
        row = self.open()['study']
        ident = row['id']
        for before in (False, 1, [], {}, dict(id='bad', seen=3), dict(id=ident, seen=False),
                       dict(id=ident, seen=-1), dict(id=ident, seen=2**40), dict(id=ident, seen=0, text='x')):
            with self.assertRaises(ValueError):
                self.api.study_history(dict(id=ident, before=before))
        for request in (None, {}, dict(id=ident), dict(id=[], before=None), dict(id=ident, before=None, path=PATH)):
            with self.assertRaises(ValueError):
                self.api.study_history(request)
        with self.assertRaises(ValueError):
            self.api.study_notes(dict(id=ident, expected=None))
        self.api.library.save('study', ident, None, row['revision'])
        with self.assertRaises(KeyError):
            self.api.study_history(dict(id=ident, before=None))

    def test_compare_after_restore_catches_equal_counts_and_never_opens_a_new_workspace(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        from tools.library_recovery import backup, main, restore
        row = self.note(self.open()['study'], 'sensitive-marker')
        self.api.study_page(dict(id=row['id'], file='b'*64, expected=None, value=dict(page=768, zoom=115)))
        path, digest = backup(self.root)
        target = self.root / 'recovered'
        args = ['compare', str(path), digest, str(target)]
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(main(args), 1)
            self.assertFalse(target.exists())
            installed = restore(path, digest, target)
            self.assertEqual(main(args), 0)
            self.assertEqual(main(['compare', str(path), '0'*64, str(target)]), 1)
            installed.save('note', 'private', dict(text='unrelated', course_id=None))
            self.assertEqual(main(args), 0)
            self.note(row, 'same number of notes')
            self.assertEqual(main(args[:-1] + [str(self.root)]), 3)
            slot = installed.list('study_page')[0]
            updated = installed.save('study_page', slot.entity_id, dict(page=1, zoom=115), slot.revision)
            self.assertEqual(main(args), 3)
            self.assertEqual(installed.get('study_page', slot.entity_id), updated)
        for word in ('sensitive-marker', 'unrelated', 'same number', row['id'], PATH, digest):
            self.assertNotIn(word, output.getvalue())

    def test_revision_audit_distinguishes_revivals_and_missing_records(self):
        import io
        import json
        from contextlib import redirect_stdout
        from tools.library_recovery import backup, main, restore, differences
        db = self.api.library
        row = self.note(self.open()['study'], 'private-marker')
        live = db.save('study_page', 'a'*64, dict(page=8, zoom=105))
        removed = db.save('study_page', live.entity_id, None, live.revision)
        path, digest = backup(self.root)
        target = self.root / 'fresh'
        other = restore(path, digest, target)
        other.save('study_page', live.entity_id, live.value, removed.revision)
        other.save('study_page', 'b'*64, live.value)
        other.save('study', row['id'], None, row['revision'])
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(['compare', str(path), digest, str(target), '--counts']), 3)
        counts = json.loads(out.getvalue())
        self.assertEqual(counts, dict(study=dict(missing=0, extra=0, changed=0, cleared=1, revived=0),
                                      study_page=dict(missing=0, extra=1, changed=0, cleared=0, revived=1)))
        a = [('study', 'a', 1), ('study', 'b', 2), ('study_page', 'a', None)]
        b = [('study', 'b', 3), ('study', 'c', 1)]
        diff = differences(iter(a), iter(b))
        self.assertEqual(diff['study'], dict(missing=1, extra=1, changed=1, cleared=0, revived=0))
        self.assertEqual(diff['study_page']['missing'], 1)

    def test_rehearsal_private_counts_after_clear_and_no_install(self):
        import io
        import json
        from contextlib import redirect_stdout, redirect_stderr
        from tools.library_recovery import backup, main
        row = self.note(self.open()['study'], 'sensitive-note')
        row = self.api.study_note(dict(id=row['id'], expected=row['revision'], line=7, done=True))
        saved = self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text='sensitive-answer'))
        self.api.study_page(dict(id=row['id'], file='b'*64, expected=None, value=dict(page=768, zoom=115)))
        first, sha = backup(self.root)
        current = self.api.study_attempt(dict(id=row['id'], expected=saved['revision'], text=''))
        second, sha2 = backup(self.root)
        before = set(self.root.rglob('*'))
        for source, digest, drafts in ((first, sha, 1), (second, sha2, 0), (second, sha, None)):
            output, error = io.StringIO(), io.StringIO()
            with redirect_stdout(output), redirect_stderr(error):
                rc = main(['verify', str(source), digest])
            if drafts is None:
                self.assertEqual(rc, 1)
                self.assertEqual(output.getvalue(), '')
                self.assertNotIn('sensitive', error.getvalue())
            else:
                self.assertEqual(rc, 0)
                self.assertEqual(json.loads(output.getvalue()), dict(studies=1, drafts=drafts, notes=1,
                                                                    completed_steps=1, bookmarks=1))
        self.assertEqual(set(self.root.rglob('*')), before)
        self.assertEqual(self.api.library.get('study', row['id']).revision, current['revision'])

    def test_recent_after_restore_bounded_metadata_only_and_deleted_boundary(self):
        from unittest.mock import patch
        row = self.note(self.open()['study'], 'hidden-note')
        saved = self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text='hidden-answer'))
        for i in range(32):
            study.snapshot(self.api.library, REPO, PATH, f'{i:040x}', 'Example', BODY, i)
        db = Library.restore(self.api.library.backup(), self.root / 'recovered')
        api = WorkflowAPI(db.paths.root)
        results = []
        calls = len(self.fake.calls)
        for before in (False, 0, '5', -1, 2**63):
            with self.assertRaises(ValueError):
                api.study_recent(dict(before=before))
        for bad in (None, {}, dict(before=None, query='hidden'), dict(id=row['id'])):
            with self.assertRaises(ValueError):
                api.study_recent(bad)
        before = None
        for size in (16, 16, 1):
            req = dict(before=before)
            page = api.study_recent(req)
            with patch('desmou.library._has_json', return_value=False):
                self.assertEqual(api.study_recent(req), page)
            self.assertEqual(len(page['items']), size)
            self.assertNotIn('hidden-', str(page))
            results.extend(page['items'])
            before = page['next']
            if size == 16:
                last = results[-1]
                db.save('study', last['id'], None, last['revision'])
                self.assertIsInstance(before, int)
        self.assertIsNone(before)
        self.assertEqual(len({v['id'] for v in results}), 33)
        self.assertEqual([v['sha'] for v in results[:-1]], [f'{i:040x}' for i in reversed(range(32))])
        item = results[-1]
        self.assertEqual(set(item), {'id', 'revision', 'updated', 'repo', 'path', 'sha', 'title', 'notes', 'draft', 'done'})
        self.assertEqual((item['id'], item['draft'], item['notes'], item['done']), (saved['id'], True, 1, 0))
        self.assertEqual(len(self.fake.calls), calls)

    def test_private_draft_pages_and_stale_or_cleared_rows(self):
        row = self.open()['study']
        calls = len(self.fake.calls)

        def save(row, text):
            return self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text=text))

        text = '   <script>private-answer</script>'
        saved = save(row, text)
        for i in range(16):
            study.snapshot(self.api.library, REPO, f'course/{i}.md', f'{i:040x}', 'Page', 'x', i)
        from unittest.mock import patch
        first = self.api.study_drafts({'before': None})
        self.assertEqual(first['items'], [])
        self.assertIsInstance(first['next'], int)
        last = self.api.study_drafts({'before': first['next']})
        with patch('desmou.library._has_json', return_value=False):
            self.assertEqual(self.api.study_drafts({'before': None}), first)
            self.assertEqual(self.api.study_drafts({'before': first['next']}), last)
        self.assertIsNone(last['next'])
        item, = last['items']
        self.assertEqual(set(item), {'id', 'revision', 'repo', 'path', 'title', 'sha', 'updated'})
        self.assertEqual(item['id'], saved['id'])
        self.assertNotIn(text, str(last))
        for query in ('', 'private-answer'):
            self.assertEqual(self.api.study_search({'query': query, 'before': None})['items'], [])
        self.assertNotIn(text, str(self.api.study_notes({'id': saved['id']})))
        req = dict(id=item['id'], expected=item['revision'])
        self.assertEqual(self.api.study_draft(req), {'text': text})
        update = save(saved, 'changed')
        with self.assertRaises(RevisionConflict):
            self.api.study_draft(req)
        save(update, '')
        with self.assertRaises(KeyError):
            self.api.study_draft(dict(req, expected=update['revision']))
        self.assertEqual(self.api.study_drafts({'before': None})['items'], [])
        for bad in [{}, {'before': False}, {'before': -1}, {'before': 2**63}, {'before': None, 'query': ''}]:
            with self.assertRaises(ValueError):
                self.api.study_drafts(bad)
        for bad in [dict(req, id='../x'), dict(req, expected=True), dict(req, path=PATH), {'id': req['id']}]:
            with self.assertRaises(ValueError):
                self.api.study_draft(bad)
        self.assertEqual(len(self.fake.calls), calls)

    def test_restored_study_with_replaced_deleted_then_returning_source(self):
        from tools.library_recovery import backup, restore
        self.open()
        self.api.board_state({'refresh': True})
        pin = dict(path=PATH, sha=blob_id(BODY.encode()))

        def opening(api, request=pin):
            return api.published_open(request, study_source=True)

        old = self.note(opening(self.api)['study'])
        old = self.api.study_note(dict(id=old['id'], expected=old['revision'], line=7, done=True))
        req = dict(id=old['id'], expected=old['revision'])
        saved = self.api.study_attempt(dict(req, text='private marker'))
        page = dict(id=old['id'], file='b'*64)
        mark = self.api.study_page(dict(page, expected=None, value=dict(page=768, zoom=115)))
        snapshot, sha = backup(self.root)
        current = self.api.study_attempt(dict(req, text='later', expected=saved['revision']))
        destination = self.root / 'recovered'
        restored = restore(snapshot, sha, destination)
        self.assertEqual(restored.history('study', old['id'])[-1].revision, saved['revision'])
        self.assertEqual(self.api.library.get('study', old['id']).revision, current['revision'])
        api = WorkflowAPI(destination, Documents(destination), credentials=Credentials(MemoryStore()))
        api.community = CommunityFiles(destination)
        calls = len(self.fake.calls)
        self.assertIsNone(api._last_listing(REPO))
        self.assertEqual(api.study_read({'id': old['id']})['value'], saved['value'])
        self.assertEqual(api.study_draft(dict(req, expected=saved['revision'])), {'text': 'private marker'})
        self.assertEqual(api.study_page(page), mark)
        self.assertIsNone(api.study_page(dict(page, file='c'*64))['value'])
        self.assertFalse(restored.paths.public_cache.exists())
        self.assertFalse(restored.paths.community.exists())
        self.assertEqual(len(self.fake.calls), calls)
        with self.assertRaises(RevisionConflict):
            api.study_attempt(dict(req, text='overwritten'))
        # Even a same-size replacement at the same path has a separate identity.
        new = BODY.replace('Άθροισμα', 'Γινόμενο').encode()
        self.assertEqual(len(new), len(BODY.encode()))
        self.fake.put_file(REPO, PATH, new, 'Owner')
        api.board_state({'refresh': True})
        with self.assertRaises(Problem) as changed:
            opening(api)
        self.assertEqual(changed.exception.status, 409)
        other = opening(api, dict(pin, sha=blob_id(new)))['study']
        self.assertNotEqual(other['id'], saved['id'])
        self.assertFalse(other['value'].get('attempt') or other['value']['notes'] or other['value'].get('done'))
        self.assertIsNone(api.study_page(dict(page, id=other['id']))['value'])
        self.assertEqual(opening(self.api)['study']['revision'], current['revision'])
        repo = self.fake.repos[REPO.lower()]
        repo.refs['main'] = repo.put_commit(repo.put_tree({}), [repo.refs['main']], 'remove', 'Owner')
        for client in (api, self.api):
            client.board_state({'refresh': True})
            with self.assertRaises(Problem) as missing:
                opening(client)
            self.assertEqual(missing.exception.status, 404)
        self.assertEqual(api.study_draft(dict(req, expected=saved['revision']))['text'], 'private marker')
        self.fake.put_file(REPO, PATH, BODY.encode(), 'Owner')
        api.board_state({'refresh': True})
        self.assertEqual(opening(api)['study'], saved)
        self.assertEqual(api.study_page(page), mark)
        self.assertTrue(all(call[0] == 'GET' for call in self.fake.calls))

    def test_cache_loss_and_wrong_listing_size_do_not_replace_a_draft(self):
        from unittest.mock import patch
        self.open()
        request = dict(path=PATH, sha=blob_id(BODY.encode()))

        def open_study():
            return self.api.published_open(request, study_source=True)

        row = open_study()['study']
        saved = self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text='on device'))
        source = self.root / 'community' / 'sources' / request['sha']
        source.unlink()
        with patch.object(self.api, '_read_blob', side_effect=Problem(502, 'offline')):
            with self.assertRaises(Problem):
                open_study()
        item = self.api._published['files'][PATH]
        with patch.dict(item, size=item['size'] + 1):
            with self.assertRaises(Problem) as mismatch:
                open_study()
            self.assertEqual(mismatch.exception.status, 409)
        self.assertFalse(source.exists())
        self.assertEqual(self.api.study_draft(dict(id=row['id'], expected=saved['revision'])), {'text': 'on device'})
        self.assertEqual(open_study()['study'], saved)

    def test_board_keeps_the_listing_its_own_refresh_read(self):
        from unittest.mock import patch
        self.open()
        initial = self.api.published()
        self.fake.put_file(REPO, PATH, (BODY + 'second').encode(), 'Owner')
        self.api.published()
        with patch.object(self.api, 'published', return_value=initial):
            self.api.board_state({'refresh': True})
        cached = self.api._board_load(REPO)
        self.assertEqual(cached['tree'], initial['tree'])
        self.assertEqual(cached['exams'], initial['exams'])

    def test_statement_transport_rejects_bad_framing_before_registration(self):
        from email.message import Message
        from io import BytesIO
        from types import SimpleNamespace
        from unittest.mock import Mock
        from desmou.api.workflow import _statement_file
        api = Mock()
        for length, mime, transfer in [('0', 'application/pdf', False), ('-1', 'application/pdf', False),
                                       ('10485761', 'application/pdf', False), ('2', 'text/plain', False),
                                       ('1', 'application/pdf', True), ('22', 'application/pdf', False)]:
            headers = Message()
            headers['Content-Length'] = length
            headers['Content-Type'] = mime
            if transfer:
                headers['Transfer-Encoding'] = 'chunked'
            handler = SimpleNamespace(headers=headers, one=headers.get, rfile=BytesIO(b'x'))
            with self.assertRaises(ValueError):
                _statement_file(handler, api)
        api.study_statement.assert_not_called()

    def test_local_statement_requires_current_study_digest_and_bookmark(self):
        import hashlib
        from types import SimpleNamespace
        from desmou.api.pdf_http import pdf_bytes
        from tests.test_pdf_preview import fixture
        data = fixture()
        digest = hashlib.sha256(data).hexdigest()
        row = self.open()['study']
        req = dict(id=row['id'], expected=row['revision'])
        action = self.api.study_statement
        page = dict(id=row['id'], file=digest)
        with self.assertRaises(RevisionConflict):
            action(req, data, 'absent')
        mark = self.api.study_page(dict(page, expected=None, value=dict(page=2, zoom=115)))
        other = self.open(BODY+'!')['study']
        before = len(self.fake.calls)
        for bad in (dict(req, path='statement.pdf'), dict(req, expected=5), dict(req, id='other')):
            with self.assertRaises(ValueError):
                action(bad)
        for bad in (b'', b'not PDF', b'%PDF-1.4'+b' '*(10*1024*1024)):
            with self.assertRaises(ValueError):
                action(req, bad, mark['revision'])
        for wrong in (dict(req, expected='old'), dict(id=other['id'], expected=other['revision'])):
            with self.assertRaises(RevisionConflict):
                action(wrong, data, mark['revision'])
        with self.assertRaises(RevisionConflict):
            action(req, data+b' ', mark['revision'])
        self.assertFalse(self.api._statements)
        first = action(req, data, mark['revision'])
        second = action(req, data, mark['revision'])
        self.assertEqual(first['mark'], mark)
        self.assertNotEqual(first['lease'], second['lease'])
        ref = dict(file=digest, name='statement.pdf')
        self.assertEqual(pdf_bytes(SimpleNamespace(workflow=self.api), ref, main_session=True), data)
        self.api.study_release({'lease': first['lease']})
        self.assertEqual(self.api.statement_bytes(digest), data)
        self.api.study_release({'lease': second['lease']})
        self.assertIsNone(self.api.statement_bytes(digest))
        self.assertFalse(self.api.community.folder.exists())
        for _ in range(6):
            action(req, data, mark['revision'])
        self.assertEqual(len(self.api._statements), 4)
        self.api.study_page(dict(page, expected=mark['revision'], value=None))
        with self.assertRaises(RevisionConflict):
            action(req, data, mark['revision'])
        self.assertEqual(len(self.fake.calls), before)
        self.assertEqual(self.api.library.get('study', row['id']).revision, row['revision'])

    def test_cached_statement_unique_verified_and_rechecked_after_io(self):
        from unittest.mock import patch
        from tests.test_pdf_preview import fixture
        data = fixture()
        store, action = self.api.community, self.api.study_statement
        row = self.open()['study']
        req = dict(id=row['id'], expected=row['revision'])
        before = len(self.fake.calls)
        digest = store.keep(data)
        key = dict(id=row['id'], file=digest)

        def missing():
            with self.assertRaises(Problem) as e:
                action(req)
            self.assertEqual(e.exception.status, 422)

        missing()
        place = dict(page=2, zoom=90)
        mark = self.api.study_page(dict(key, expected=None, value=place))
        self.assertEqual(action(req), dict(file=digest, name='statement.pdf', mark=mark))
        bad = store.folder / digest
        bad.write_bytes(data+b' ')
        missing()
        self.assertEqual(bad.read_bytes(), data+b' ')
        bad.write_bytes(data)
        second = dict(key, file=store.keep(data+b' '))
        another = self.api.study_page(dict(second, expected=None, value=place))
        missing()
        self.api.study_page(dict(second, expected=another['revision'], value=None))
        original = store.pdf

        def intervening_save(sha):
            self.api.study_page(dict(key, expected=mark['revision'], value=None))
            return original(sha)

        with patch.object(store, 'pdf', side_effect=intervening_save), self.assertRaises(RevisionConflict):
            action(req)
        missing()
        self.api.library.save('study', row['id'], None, row['revision'])
        with self.assertRaises(KeyError):
            action(req)
        self.assertEqual(len(self.fake.calls), before)

    def test_bookmark_scoped_to_pdf_and_source_with_independent_conflicts(self):
        row = self.open()['study']
        key = dict(id=row['id'], file='b'*64)
        read = self.api.study_page
        empty = dict(revision=None, value=None)
        self.assertEqual(read(key), empty)
        change = dict(key, expected=None, value=dict(page=768, zoom=135))
        first = read(change)
        self.assertEqual(first['value'], change['value'])
        self.assertEqual(read(dict(key, file='a'*64)), empty)
        self.assertEqual(self.api.study_read({'id': row['id']})['revision'], row['revision'])
        self.note(row)
        self.assertEqual(read(key), first)
        other = self.open(BODY + 'changed')['study']
        self.assertEqual(read(dict(key, id=other['id'])), empty)
        with self.assertRaises(RevisionConflict):
            read(dict(change, value=None))
        for value in (True, {}, dict(page=1, zoom=True), dict(page=-2, zoom=90), dict(page=1, zoom=1001),
                      dict(page=100001, zoom=100), dict(page=2, zoom=80, text='excluded')):
            with self.assertRaises(ValueError):
                read(dict(change, expected=first['revision'], value=value))
        for bad in (dict(key, file='../file'), dict(key, id=False), dict(key, value=None)):
            with self.assertRaises(ValueError):
                read(bad)
        cleared = read(dict(key, expected=first['revision'], value=None))
        self.assertIsNone(cleared['value'])
        self.assertEqual(read(key), cleared)
        with self.assertRaises(RevisionConflict):
            read(change)

    def test_large_scan_cache_and_limit(self):
        from tools.pdf_scan_fixture import long_scan
        from desmou.workflow.published import MAX_PDF
        from desmou.workflow.key import git_blob_sha
        data = long_scan()
        self.assertTrue(9 * 1024**2 < len(data) < MAX_PDF)
        cache = self.api.community
        digest = cache.keep(data)
        blob = git_blob_sha(data)
        self.assertEqual(cache.listed_pdf(blob, len(data), MAX_PDF), digest)
        self.assertIsNone(cache.listed_pdf(blob, len(data), len(data)-1))
        self.assertIsNone(cache.listed_pdf('a'*40, len(data), MAX_PDF))
        with (cache.folder / digest).open('r+b') as out:
            out.seek(-1, 2)
            out.write(b'X')
        self.assertIsNone(cache.listed_pdf(blob, len(data), MAX_PDF))
        self.assertEqual(cache.keep(data), digest)
        self.assertEqual(cache.pdf(digest), data)

    def test_source_cache_is_bounded_and_checks_both_digests(self):
        from desmou.api.community import MAX_SOURCES
        from hashlib import sha256
        cache = self.api.community
        for i in range(MAX_SOURCES + 2):
            data = str(i).encode()
            blob = blob_id(data)
            cache.keep_source(blob, data)
        folder = self.root / 'community' / 'sources'
        self.assertEqual(len(list(folder.iterdir())), MAX_SOURCES)
        self.assertEqual(cache.listed_source(blob, len(data)), data)
        self.assertIsNone(cache.listed_source(blob, 0))
        other = b'x'*len(data)
        (folder / blob).write_bytes(sha256(other).digest() + other)
        self.assertIsNone(cache.listed_source(blob, len(data)))
        (folder / blob).write_bytes(sha256(other).digest() + data)
        self.assertIsNone(cache.listed_source(blob, len(data)))
        with self.assertRaises(ValueError):
            cache.keep_source(blob, other)

    def test_progress_preserves_notes_and_revision_guards(self):
        old = self.note(self.open()['study'])

        def mark(row, line, done):
            return self.api.study_note(dict(id=row['id'], expected=row['revision'], line=line, done=done))

        first = mark(old, 9, True)
        with self.assertRaises(RevisionConflict):
            mark(old, 7, True)
        with self.assertRaises(RevisionConflict):
            self.note(old)
        second = mark(first, 7, True)
        self.assertEqual(second['value']['done'], [7, 9])
        self.assertEqual(self.open()['study']['value']['done'], [7, 9])
        last = mark(second, 9, False)
        self.assertEqual(last['value']['notes'], old['value']['notes'])
        self.assertEqual(last['value']['done'], [7])
        for line, done in [(True, True), (999, True), (0, False), (7, 1)]:
            with self.assertRaises(ValueError):
                mark(last, line, done)
        for invalid in [[True], [9, 7], [7, 7], [0], [999], None]:
            with self.assertRaises(ValueError):
                study.validate(last['id'], dict(last['value'], done=invalid))
        self.assertFalse(self.open(BODY + 'changed')['study']['value'].get('done'))

    def test_private_attempt_is_revision_guarded_and_isolated_from_step_writes(self):
        def save(row, text):
            return self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text=text))

        first = self.open()['study']
        before = len(self.fake.calls)
        draft = '    1 + x  \n\n**Έλεγχος**'
        written = save(first, draft)
        noted = self.note(written)
        with self.assertRaises(RevisionConflict):
            save(written, 'stale')
        for bad in ['x' * 12001, 'x\x00', 42, False]:
            with self.assertRaises(ValueError):
                save(noted, bad)
        self.assertEqual(Library(self.root).get('study', first['id']).value['attempt'], draft)
        self.assertEqual(self.fake.calls[before:], [])
        newer = self.open(BODY + 'changed')['study']
        self.assertNotIn('attempt', newer['value'])
        self.assertEqual(self.api.study_read({'id': first['id']})['value']['attempt'], draft)
        cleared = save(noted, '  ')
        self.assertNotIn('attempt', cleared['value'])
        self.assertEqual(noted['value']['notes'], cleared['value']['notes'])
        self.assertFalse((self.root / 'community' / 'outbox').exists())

    def test_exact_blob_notes_history_restart_and_no_network_writes(self):
        old = self.open()['study']
        before = len(self.fake.calls)
        old = self.note(old)
        read = self.api.study_read({'id': old['id']})
        self.assertEqual(read['value']['notes'][0]['line'], 7)
        self.assertEqual(self.fake.calls[before:], [])  # local work has no GitHub request, even a GET
        self.assertEqual(Library(self.root).get('study', old['id']).value, read['value'])
        new = self.open(BODY.replace('Άθροισμα.', 'Άθροισμα γεωμετρικής σειράς.'))['study']
        self.assertNotEqual(new['id'], old['id'])
        self.assertEqual(new['value']['notes'], [])
        history = self.api.study_read({'id': new['id']})['versions']
        self.assertEqual({v['sha'] for v in history}, {old['value']['sha'], new['value']['sha']})
        self.assertEqual(self.api.study_read({'id': old['id']})['value']['notes'][0]['text'], 'Έλεγξε το άθροισμα')
        self.assertFalse((self.root / 'community' / 'outbox').exists())

    def test_two_windows_cannot_overwrite_and_empty_text_removes_only_its_step(self):
        row = self.open()['study']
        first = self.note(row)
        with self.assertRaises(RevisionConflict):
            self.note(row, 'stale overwrite')
        second = self.note(first, 'Δεύτερη σημείωση', 9)
        removed = self.note(second, '', 7)
        self.assertEqual([(n['line'], n['text']) for n in removed['value']['notes']], [(9, 'Δεύτερη σημείωση')])
        self.assertEqual(len(Library(self.root).history('study', row['id'])), 4)
        self.api.library.save('study', row['id'], None, removed['revision'])
        with self.assertRaises(KeyError):
            self.api.study_read({'id': row['id']})
        with self.assertRaises(KeyError):
            self.note(removed, 'stale after deletion')
        self.assertEqual(self.open()['study']['value']['notes'], [])

    def test_stale_blob_does_not_create_notes_and_line_endings_match_the_renderer(self):
        row = self.open(BODY.replace('\n', '\r'))['study']
        self.assertEqual(row['value']['lines'], BODY.count('\n') + 1)
        before = len(self.api.library.list('study'))
        with self.assertRaises(Problem):
            self.api.published_open({'path': PATH, 'sha': '0' * 40})
        self.assertEqual(len(self.api.library.list('study')), before)
        for line in (0, row['value']['lines'] + 1, True, '7'):
            with self.assertRaises(ValueError):
                self.note(row, 'invalid anchor', line)

    def test_import_cannot_change_identity_or_forge_a_review(self):
        row = self.open()['study']
        for key, value in [('sha', 'f' * 40), ('path', '../private.md'), ('repo', 'Other/Repo'),
                           ('notes', [{'line': 1, 'text': 'x', 'updated': 1, 'approved': True}])]:
            bad = copy.deepcopy(row['value']);bad[key] = value
            with self.assertRaises(ValueError):
                study.validate(row['id'], bad)
        for text in ('x' * 4001, 'x\x00y', '\ud800'):
            with self.assertRaises(ValueError):
                self.note(row, text)

    def test_local_search_crosses_revisions_and_does_not_fetch_source(self):
        old = self.note(self.open()['study'], 'Έλεγξε το μέτρο. <script>private</script>')
        newer = self.note(self.open(BODY + 'New revision')['study'], 'Δεύτερη μέθοδος')
        before = len(self.fake.calls)
        result = self.api.study_search({'query': 'μετρο', 'before': None})
        self.assertEqual([x['id'] for x in result['items']], [old['id']])
        self.assertEqual(result['items'][0]['snippets'][0]['text'], old['value']['notes'][0]['text'])
        self.assertIsNone(result['next'])
        rows = self.api.study_search({'query': 'σηματα', 'before': None})['items']
        self.assertEqual([x['id'] for x in rows], [newer['id'], old['id']])
        self.assertEqual(self.fake.calls[before:], [])
        for request in [{'query': 'x'*161, 'before': None}, {'query': '', 'before': True},
                        {'query': '', 'before': -1}, {'query': '', 'before': 2**63},
                        {'query': '', 'before': None, 'repo': 'evil'}]:
            with self.assertRaises(ValueError):
                self.api.study_search(request)

    def test_search_pages_empty_matches_tombstones_and_bounded_snippets(self):
        library = self.api.library
        for i in range(90):
            row = study.snapshot(library, REPO, f'course/{i}.md', f'{i:040x}', 'Page', 'x', i)
            self.note(row, ('unique needle' if i == 0 else 'private '+str(i))+'x'*700, 1)
        # A page may contain no match; the continuation must still advance.
        a = self.api.study_search({'query': 'needle', 'before': None})
        self.assertEqual(a['items'], [])
        self.assertIsInstance(a['next'], int)
        b = self.api.study_search({'query': 'needle', 'before': a['next']})
        self.assertEqual(len(b['items']), 1)
        self.assertIsNone(b['next'])
        self.assertEqual(len(b['items'][0]['snippets'][0]['text']), 240)
        self.assertTrue(b['items'][0]['snippets'][0]['truncated'])
        seen, cursor = [], None
        while True:
            page = self.api.study_search({'query': '', 'before': cursor})
            self.assertLessEqual(len(page['items']), 25)
            seen += [x['id'] for x in page['items']]
            cursor = page['next']
            if cursor is None:
                break
        self.assertEqual(len(seen), 90)
        self.assertEqual(len(set(seen)), 90)
        deleted = library.get('study', seen[0])
        library.save('study', deleted.entity_id, None, deleted.revision)
        self.assertNotIn(deleted.entity_id, [x['id'] for x in self.api.study_search({'query': '', 'before': None})['items']])

    def test_notes_index_and_document_do_not_publish_or_copy_the_saved_attempt(self):
        row = self.note(self.open()['study'], 'saved note')
        before = len(self.fake.calls)
        version = {'id': row['id'], 'expected': row['revision']}
        written = self.api.study_attempt(dict(version, text='attempt-only-needle'))
        with self.assertRaises(RevisionConflict):
            self.api.study_document(dict(version, lang='en'))
        version['expected'] = written['revision']
        with self.assertRaises(RevisionConflict):
            self.api.study_document(dict(version, expected=True, lang='en'))
        self.assertEqual(self.api.study_search({'query': 'attempt-only-needle', 'before': None})['items'], [])
        matches = self.api.study_search({'query': 'saved note', 'before': None})['items']
        self.assertEqual([item['id'] for item in matches], [row['id']])
        self.assertNotIn('attempt-only-needle', repr(matches))
        saved = self.api.study_document(dict(version, lang='en'))
        content = (self.root / 'private' / 'documents' / saved['id'] / 'main.md').read_text('utf-8')
        self.assertIn('saved note', content)
        self.assertNotIn('attempt-only-needle', content)
        self.assertEqual(self.fake.calls[before:], [])
        self.assertFalse((self.root / 'community' / 'outbox').exists())

    def test_notes_reader_and_concurrent_windows(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        saved = self.note(self.open()['study'])
        req = {'id': saved['id'], 'expected': saved['revision']}
        barrier = Barrier(2)

        def write(text):
            barrier.wait(timeout=5)
            try:
                return self.api.study_attempt(dict(req, text=text))
            except RevisionConflict:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            winners = [r for r in pool.map(write, ('private A', 'private B')) if r]
        self.assertEqual(len(winners), 1)
        notes = self.api.study_notes({'id': saved['id']})
        self.assertEqual(notes, dict(id=saved['id'], revision=winners[0]['revision'], notes=saved['value']['notes']))
        with self.assertRaises(RevisionConflict):
            self.api.study_document(dict(req, lang='el'))
        with self.assertRaises(RevisionConflict):
            self.api.study_note(dict(req, expected=True, text='bad', line=1))
        with self.assertRaises(ValueError):
            self.api.study_notes({'id': saved['id'], 'attempt': True})

    def test_copy_to_documents_is_private_literal_and_revision_guarded(self):
        old = self.note(self.open()['study'], '```\n<script>private</script>\n```\nΣημείωση')
        before = len(self.fake.calls)
        request = {'id': old['id'], 'expected': old['revision'], 'lang': 'el'}
        saved = self.api.study_document(request)
        path = self.root / 'private' / 'documents' / saved['id'] / 'main.md'
        text = path.read_text('utf-8')
        self.assertIn(old['value']['sha'], text)
        self.assertIn('````text\n```\n<script>private</script>', text)
        self.assertNotIn('Υπολόγισε την ενέργεια', text)
        self.assertNotIn('Άθροισμα.', text)
        self.assertEqual(self.fake.calls[before:], [])
        self.assertFalse((self.root / 'community' / 'outbox').exists())
        self.note(old, 'changed')
        with self.assertRaises(RevisionConflict):
            self.api.study_document(request)
        self.assertEqual(len(self.api.documents.list()['documents']), 1)


class SolutionsExercise(unittest.TestCase):
    def test_focused_launcher_uses_a_separate_document_and_ignores_saved_login(self):
        from unittest.mock import patch
        from desmou import __main__ as entry
        from tools.browser_e2e import running_server
        with patch('desmou.legacy.migrate', return_value=[]), patch(
                'desmou.api.launcher.launch', return_value=0) as launch:
            self.assertEqual(entry.main(['--solutions', '--lang', 'el']), 0)
            launch.assert_called_once_with(lang='el', solutions=True)
        with tempfile.TemporaryDirectory() as root, running_server(root) as server:
            self.assertNotIn('/solutions.html', server.assets)
            original = server.assets['/']
            saved = Credentials(MemoryStore())
            server.workflow.credentials = saved
            with patch.object(saved, 'token', side_effect=AssertionError('saved account used')):
                server.solutions_reader()
                self.assertIsNot(server.workflow.credentials, saved)
                self.assertIsNone(server.workflow.credentials.token(None))
            self.assertEqual(server.assets['/'], original)
            html = server.assets['/solutions.html'][0]
            self.assertIn(b'/study.js', html)
            self.assertNotIn(b'data-demo', html)
            self.assertNotIn(b'/app.js', html)

    def test_reader_only_server_does_not_resume_lan_or_offer_other_apis(self):
        import http.client
        from unittest.mock import patch
        from tools.browser_e2e import running_server
        with tempfile.TemporaryDirectory() as root, patch('desmou.api.chat.ChatAPI.lan_resume') as resume, \
                running_server(root, solutions=True) as server:
            resume.assert_not_called()
            self.assertIn('/solutions.html', server.assets)
            self.assertNotIn('/', server.assets)
            self.assertNotIn('/app.js', server.assets)
            headers = {'Origin': server.origin, 'X-DesMou-Session': server.secret, 'Content-Type': 'application/json'}
            for method, path in [('GET', '/'), ('GET', '/api/documents'), ('POST', '/api/github/status'),
                                 ('POST', '/api/workflow/submit'), ('POST', '/api/workflow/study/document')]:
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    conn.request(method, path, body=b'{}' if method == 'POST' else None, headers=headers)
                    self.assertEqual(conn.getresponse().status, 403, path)
                finally:
                    conn.close()

    def test_signed_out_without_pdf_offline_after_restart_and_corrupt_figure(self):
        from unittest.mock import patch
        from tools.solutions_demo import exercise, BODY
        with exercise(pdf=False) as app:
            api = app.workflow
            exam, = api.board_state({'refresh': False})['items']
            self.assertFalse(exam['statement'])
            row, = exam['solutions']
            self.assertEqual(row['format'], 'markdown')
            source = dict(path=row['path'], sha=row['sha'])
            ref = api.published_open(source, study_source=True)
            api.study_attempt(dict(id=ref['study']['id'], expected=ref['study']['revision'], text='Private'))
            name, blob = next(iter(ref['figures'].items()))
            query = dict(path=row['path'], sha=blob, figure=name)
            mime, image = api.published_open(query)
            self.assertEqual(mime, 'image/png')
            fresh = WorkflowAPI(app.workspace_root, credentials=Credentials(MemoryStore()))
            fresh.community = CommunityFiles(app.workspace_root)
            with patch.object(fresh, 'client', side_effect=AssertionError('network')) as network:
                self.assertEqual(fresh.board_state({'refresh': False})['items'], [exam])
                reopened = fresh.published_open(source, study_source=True)
                self.assertEqual(reopened['text'], BODY)
                self.assertEqual(reopened['study']['value']['attempt'], 'Private')
                self.assertEqual(fresh.published_open(query), (mime, image))
                with self.assertRaises(Problem):
                    fresh.published_open(dict(query, sha='0'*40))
                network.assert_not_called()
            cache = fresh.community
            self.assertIsNone(cache.listed_source(blob, len(image)))
            self.assertIsNone(cache.listed_figure(blob, len(image)+1))
            (app.workspace_root / 'community' / 'figures' / blob).write_bytes(b'x'*(32+len(image)))
            self.assertIsNone(cache.listed_figure(blob, len(image)))
            self.assertEqual(api.published_open(query), (mime, image))
            self.assertEqual(cache.listed_figure(blob, len(image)), image)

    def test_signed_out_course_has_both_review_states_and_disposable_notes(self):
        from tools.solutions_demo import exercise, BODY
        with exercise() as app:
            folder = app.workspace_root
            api = app.workflow
            self.assertFalse(api.credentials.public()['signed_in'])
            board = api.board_state({'refresh': False})
            exam, = board['items']
            self.assertTrue(exam['course_id'])
            self.assertEqual([s['stage'] for s in exam['submissions']], ['changes'])
            row, = exam['solutions']
            self.assertEqual(row['stage'], 'stamped')
            self.assertEqual(len(row['stamp']['reviewers']), 2)
            item = api.published()['exams'][0]['solutions'][0]['markdown']
            ref = api.published_open(dict(path=item['path'], sha=item['sha']), study_source=True)
            self.assertEqual(ref['text'], BODY)
            self.assertEqual(list(ref['figures']), ['figures/signal.png'])
            api.study_attempt(dict(id=ref['study']['id'], expected=ref['study']['revision'], text='Example'))
        self.assertFalse(folder.exists())


if __name__ == '__main__':
    unittest.main()
