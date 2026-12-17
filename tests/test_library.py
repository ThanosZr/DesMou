import copy
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from desmou import portable
from desmou.library import Library, Change, RevisionConflict, SCHEMA_VERSION, MIGRATIONS, connect, migrate, new_file

SOURCE = {'kind':'synthetic','url':'https://example.invalid/source','revision':'v1','locator':'row:1','year':'2026'}
CID = 'ntua-ece:course:1234'


def task(title='Demo'):
    return {'course_id':CID,'title':title,'date':'2026-11-26','priority':2,'done':False}


def favorite():
    return {'item_kind':'problem','item_id':'problem-demo','sources':[SOURCE], 'pinned_revision':'v1','label':'Demo','collection_ids':['a','b'],'tag_ids':['t']}


def bundle():
    return {'schema_version':1,'bundle_type':'study_plan','bundle_id':str(uuid4()),'revision':str(uuid4()),'parent_revision':None,'exported_at':'2026-11-26T12:00:00Z','scope':{'included':['tasks'],'omitted':['courses','exams','notes','progress'],'course_ids':[CID],'date_from':None,'date_to':None},'payload':{'tasks':[dict(task(),id='demo-task')]}}


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'workspace'
        self.lib = Library(self.root)

    def test_offline_reopen_and_revision_chain(self):
        a = self.lib.save('task','t',task())
        self.assertEqual(self.lib.save('task','t',task(),a.revision),a)
        b = self.lib.save('task','t',task('Edited'),a.revision)
        with self.assertRaises(RevisionConflict): self.lib.save('task','t',task(),a.revision)
        c = self.lib.save('task','t',None,b.revision)
        self.assertEqual(self.lib.list('task'),[])
        d = self.lib.save('task','t',task(),c.revision)
        reopened = Library(self.root)
        self.assertEqual(reopened.get('task','t'),d)
        self.assertEqual([x.parent for x in reopened.history('task','t')],[None,a.revision,b.revision,c.revision])

    def test_batch_rollback_and_invalid_payload(self):
        a = self.lib.save('task','a',task())
        with self.assertRaises(RevisionConflict):
            self.lib.apply([Change('task','b',task()),Change('task','a',task('Changed'))])
        self.assertIsNone(self.lib.get('task','b'))
        self.assertEqual(self.lib.get('task','a'),a)
        with self.assertRaises(ValueError): self.lib.save('task','bad',dict(task(),extra='not allowed'))
        with self.assertRaises(ValueError): self.lib.save('community','bad',{})

    def test_concurrent_stale_writers(self):
        a = self.lib.save('task','a',task())
        def update(i):
            try: return self.lib.save('task','a',task(str(i)),a.revision).revision
            except RevisionConflict: return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(update,range(8)))
        self.assertEqual(sum(x is not None for x in results),1)
        self.assertEqual(len(self.lib.history('task','a')),2)

    def test_favorites_many_to_many_and_category_removal(self):
        result = self.lib.apply([Change('favorite','f',favorite()),Change('collection','a',{'name':'First'}),Change('collection','b',{'name':'Second'}),Change('tag','t',{'name':'Topic'})])
        f,a,b,t = result
        for key in ('a','b'): self.assertEqual(self.lib.favorites(collection=key),[f])
        self.assertEqual(self.lib.favorites(collection='a',tag='t'),[f])
        with self.assertRaises(ValueError): self.lib.save('collection','a',None,a.revision)
        self.assertEqual(self.lib.get('collection','a'),a)
        self.lib.apply([Change('favorite','f',dict(favorite(),collection_ids=['b']),f.revision),Change('collection','a',None,a.revision)])
        self.assertEqual(self.lib.favorites(collection='a'),[])
        self.assertEqual(len(Library(self.root).favorites(collection='b')),1)
        with self.assertRaises(ValueError): self.lib.save('favorite','invalid',dict(favorite(),collection_ids=['unknown']))
        self.assertIsNone(self.lib.get('favorite','invalid'))

    def test_private_planner_and_unresolved_identity(self):
        self.lib.save('course',CID,{'title':'Demo','selected':True,'identity_status':'canonical_reference','sources':[SOURCE]})
        u = 'unresolved:demo'
        self.lib.save('course',u,{'title':'Unknown','selected':False,'identity_status':'unresolved','sources':[SOURCE]})
        with self.assertRaises(ValueError): self.lib.save('course',u,{'title':'Unknown','selected':True,'identity_status':'canonical_reference','sources':[SOURCE]},self.lib.get('course',u).revision)
        self.lib.save('plan','p',{'title':'Study','date_from':'2026-11-01','date_to':'2026-12-01'})
        e = {'course_id':CID,'exam_id':'exam:demo','observation_id':'observation:demo','date':None,'time':None,'timezone':'Europe/Athens','sources':[SOURCE],'selected':True,'override_date':'2026-12-01','override_time':'08:30'}
        self.lib.save('exam',e['observation_id'],e)
        self.lib.save('progress','p',{'course_id':CID,'subject_kind':'problem','subject_id':'problem-demo','sources':[SOURCE],'percent':50,'topic_ids':['topic-demo']})
        self.lib.save('note','n',{'course_id':CID,'text':'Synthetic note'})
        self.lib.save('draft','d',{'title':'Demo','format':'latex','text':'Synthetic source','sources':[]})
        self.assertEqual(Library(self.root).get('exam',e['observation_id']).value,e)
        self.assertEqual(self.lib.get('progress','p').value['percent'],50)

    def test_layout_settings_and_reminders(self):
        v = {'id':'view-1','document_id':'doc-1','kind':'problem','group':'g','visible':True,'page':2,'zoom':125,'geometry':[0,0,640,480]}
        self.lib.save('layout','default',{'schema_version':1,'name':'Demo','views':[v,dict(v,id='view-2',document_id='doc-1',page=4)],'active_view':'view-2'})
        self.lib.save('preferences','main',{'schema_version':1,'language':'el','theme':'sky','reduced_motion':True,'ambient_motion':False,'recommendations_enabled':True,'use_ratings':True})
        self.lib.save('reminder','r',{'observation_id':'obs:demo','enabled':True,'offsets_minutes':[60,1440]})
        lib = Library(self.root)
        self.assertEqual(lib.get('layout','default').value['views'][1]['page'],4)
        self.assertTrue(lib.get('preferences','main').value['use_ratings'])
        self.assertEqual(lib.get('reminder','r').value['offsets_minutes'],[60,1440])
        with self.assertRaises(ValueError): self.lib.save('reminder','bad',{'observation_id':'obs:demo','enabled':True,'offsets_minutes':[60,60]})

    def test_portable_staging_and_conflicting_revisions(self):
        b = bundle(); raw = portable.dumps(b); key = b['bundle_id']
        self.assertEqual(self.lib.stage_portable(raw),'ready')
        self.assertEqual(self.lib.stage_portable(raw),'duplicate')
        self.assertIsNone(self.lib.portable_snapshot(key))
        self.lib.accept_portable(key,b['revision'])
        self.assertEqual(self.lib.portable_snapshot(key),raw)
        bad = copy.deepcopy(b); bad['payload']['tasks'][0]['title']='Different'
        with self.assertRaises(RevisionConflict): self.lib.stage_portable(portable.dumps(bad))
        child = dict(b,revision=str(uuid4()),parent_revision=b['revision'])
        sibling = dict(child,revision=str(uuid4()))
        self.assertEqual(self.lib.stage_portable(portable.dumps(child)),'ready')
        self.lib.accept_portable(key,child['revision'],b['revision'])
        self.assertEqual(self.lib.stage_portable(portable.dumps(sibling)),'conflict')
        with self.assertRaises(RevisionConflict): self.lib.accept_portable(key,sibling['revision'],child['revision'])
        self.assertEqual(self.lib.portable_snapshot(key),portable.dumps(child))
        self.assertEqual(self.lib.list('task'),[])
        with self.assertRaises(ValueError): self.lib.stage_portable(b'{}')

    def test_backup_restore_and_scope_isolation(self):
        a = self.lib.save('note','n',{'course_id':None,'text':'Synthetic private marker'})
        b = bundle(); self.lib.stage_portable(portable.dumps(b)); self.lib.accept_portable(b['bundle_id'],b['revision'])
        backup = self.lib.backup()
        self.lib.save('note','n',{'course_id':None,'text':'Later'},a.revision)
        restored = Library.restore(backup,Path(self.temp.name)/'recovered')
        self.assertEqual(restored.get('note','n'),a)
        self.assertEqual(restored.portable_snapshot(b['bundle_id']),portable.dumps(b))
        self.assertNotEqual(self.lib.get('note','n'),a)
        for p in (self.lib.paths.public_cache,self.lib.paths.portable,self.lib.paths.community): self.assertFalse(p.exists())
        with self.assertRaises(FileExistsError): Library.restore(backup,self.root)
        corrupt = Path(self.temp.name)/'corrupt.sqlite3'; corrupt.write_bytes(b'not sqlite')
        with self.assertRaises((ValueError,sqlite3.DatabaseError)): Library.restore(corrupt,Path(self.temp.name)/'bad')
        self.assertFalse((Path(self.temp.name)/'bad').exists())

    def test_migration_and_atomic_failure(self):
        path = Path(self.temp.name)/'old.sqlite3'; new_file(path)
        with closing(connect(path)) as db:
            migrate(db,1)
            with patch.dict(MIGRATIONS,{2:('CREATE TABLE should_rollback (x TEXT)','INVALID SQL')}):
                with self.assertRaises(sqlite3.DatabaseError): migrate(db)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='should_rollback'").fetchone())
            migrate(db)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],SCHEMA_VERSION)
            db.execute('PRAGMA user_version=99')
            with self.assertRaises(ValueError): migrate(db)

    def test_disk_full_rollback(self):
        a = self.lib.save('task','a',task())
        def capped(path, readonly=False):
            db = connect(path, readonly)
            pages = db.execute('PRAGMA page_count').fetchone()[0]
            db.execute(f'PRAGMA max_page_count={pages}')
            return db
        with patch('desmou.library.connect', side_effect=capped):
            with self.assertRaises(sqlite3.OperationalError):
                self.lib.apply([Change('task','a',task('Edited'),a.revision),Change('draft','huge',{'title':'Demo','format':'text','text':'x'*200000,'sources':[]})])
        self.assertEqual(self.lib.get('task','a'),a)
        self.assertIsNone(self.lib.get('draft','huge'))

    def test_snapshot_operator_and_digest_before_restore(self):
        from contextlib import redirect_stdout, redirect_stderr
        import io
        from tools.library_recovery import main
        marker = self.lib.save('note', 'n', {'course_id': None, 'text': 'synthetic-only'})
        out, errors = io.StringIO(), io.StringIO()
        folder = self.root.parent / 'new library'
        with redirect_stdout(out), redirect_stderr(errors):
            self.assertEqual(main(['backup', str(folder)]), 1)
            self.assertFalse(folder.exists())
            self.assertEqual(main(['backup', str(self.root)]), 0)
            path, digest = out.getvalue().splitlines()
            self.assertEqual(Path(path).parent, self.root / 'private' / 'backups')
            self.assertEqual(len(digest), 64)
            with closing(connect(Path(path), True)) as db:
                self.assertEqual(db.execute('PRAGMA journal_mode').fetchone()[0], 'delete')
            for invalid in ('not-a-digest', '0'*64):
                self.assertEqual(main(['restore', path, invalid, str(folder)]), 1)
                self.assertFalse(folder.exists())
            args = ['restore', path, digest, str(folder)]
            self.assertEqual(main(args), 0)
            self.assertEqual(main(args), 2)
            self.assertEqual(Library(folder).get('note', 'n'), marker)
            with Path(path).open('ab') as stream:
                stream.write(b'x')
            self.assertEqual(main(['restore', path, digest, str(folder / 'other')]), 1)
            self.assertFalse((folder / 'other').exists())
        self.assertNotIn('synthetic-only', out.getvalue() + errors.getvalue())

    def test_snapshot_rejects_rewound_heads_and_invalid_study_records(self):
        bookmark = self.lib.save('study_page', 'a'*64, {'page': 4, 'zoom': 90})
        self.lib.save('study_page', 'a'*64, None, bookmark.revision)
        self.lib.save('study_page', 'b'*64, {'page': 3, 'zoom': 90})
        for sql, args in [
                ("UPDATE heads SET revision=? WHERE entity_id=?", (bookmark.revision, 'a'*64)),
                ("UPDATE heads SET revision=? WHERE entity_id=?", (bookmark.revision, 'b'*64)),
                ("DELETE FROM heads WHERE entity_id=?", ('a'*64,)),
                ("UPDATE revisions SET data=? WHERE entity_id=?", ('{"page":0,"zoom":90}', 'b'*64))]:
            snapshot = self.lib.backup()
            with closing(connect(snapshot)) as db:
                db.execute(sql, args)
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            destination = self.root.parent / 'invalid'
            with self.assertRaises(ValueError):
                Library.restore(snapshot, destination)
            self.assertFalse(destination.exists())

    def test_failed_migration_and_late_destination_leave_no_partial_profile(self):
        snapshot = self.lib.backup()
        target = self.root.parent / 'restore'
        with patch('desmou.library.migrate', side_effect=sqlite3.OperationalError('full')):
            with self.assertRaises(sqlite3.OperationalError):
                Library.restore(snapshot, target)
        self.assertFalse(target.exists())

        def rival(db):
            migrate(db)
            target.mkdir()
            (target / 'keep').write_bytes(b'intact')

        with patch('desmou.library.migrate', side_effect=rival):
            with self.assertRaises(FileExistsError):
                Library.restore(snapshot, target)
        self.assertEqual((target / 'keep').read_bytes(), b'intact')
        self.assertFalse((target / 'private').exists())
        self.assertEqual(list(target.parent.glob('.desmou-restore-*')), [])

    def test_live_snapshot_includes_committed_wal_only(self):
        first = self.lib.save('note', 'n', {'course_id': None, 'text': 'first'})
        with closing(connect(self.lib.paths.database)) as writer:
            committed = self.lib.save('note', 'n', {'course_id': None, 'text': 'second'}, first.revision)
            writer.execute('BEGIN IMMEDIATE')
            writer.execute('UPDATE revisions SET data=NULL WHERE revision=?', (committed.revision,))
            snapshot = self.lib.backup()
            writer.rollback()
        recovered = Library.restore(snapshot, self.root.parent / 'new')
        self.assertEqual(recovered.get('note', 'n'), committed)

    def test_backup_rejects_unexpected_schema_objects(self):
        backup = self.lib.backup()
        with closing(connect(backup)) as db:
            db.execute('CREATE VIEW unexpected AS SELECT * FROM heads')
        with self.assertRaises(ValueError): Library.restore(backup,Path(self.temp.name)/'bad')
        self.assertFalse((Path(self.temp.name)/'bad').exists())

    def test_symlink_root_rejected_where_supported(self):
        target = Path(self.temp.name)/'linked'
        try: target.symlink_to(self.root,target_is_directory=True)
        except (OSError,NotImplementedError): self.skipTest('OS denies symlink creation')
        with self.assertRaises(ValueError): Library(target)

class StudyExercise(unittest.TestCase):
    def test_same_markdown_exercise_opens_distinct_studies(self):
        from tools.study_rehearsal import prepare, exercise, sources, REPO, PATH
        from tools.library_recovery import restore, verify, compare
        from desmou.workflow import study
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            kit = root / 'kit'
            sha = prepare(kit, statement=True, variants=True)
            file = kit / 'exercise.sqlite3'
            self.assertEqual(verify(file, sha), dict(studies=27, notes=2, drafts=2,
                                                     completed_steps=2, bookmarks=1, figure_slots=3))
            db = restore(file, sha, root / 'new')
            blob = list(sources(True))[-1][2]
            original = study.key(REPO, PATH, blob)
            pair = [r for r in db.recent_studies()['items'] if r['sha'] == blob]
            self.assertEqual(len(pair), 2)
            self.assertFalse(pair[0]['draft'])
            self.assertEqual(pair[0]['id'], study.variant_key(original, pair[0]['figure_set']))
            self.assertEqual(pair[1]['id'], original)
            self.assertTrue(pair[1]['draft'])
            with exercise(root / 'new', 'en') as url:
                self.assertTrue(url.endswith(':en'))
            self.assertTrue(compare(file, sha, root / 'new'))

    def test_image_exercise_uses_one_path_and_distinct_blobs(self):
        from tools.study_rehearsal import prepare, exercise, sources, REPO, PATH, FIGURE
        from tools.library_recovery import restore, verify, compare
        from desmou.workflow import study
        from desmou.workflow.key import git_blob_sha
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            kit, dest = root / 'kit', root / 'new'
            sha = prepare(kit, statement=True, images=True)
            file = kit / 'exercise.sqlite3'
            self.assertEqual(verify(file, sha), dict(studies=26, notes=2, drafts=2,
                                                     completed_steps=2, bookmarks=1, figure_slots=2))
            db = restore(file, sha, dest)
            images = {1: git_blob_sha((kit / 'original.png').read_bytes()),
                      26: git_blob_sha((kit / 'signal.png').read_bytes())}
            self.assertNotEqual(images[1], images[26])
            for n, text, blob in sources(True):
                ident = study.key(REPO, PATH, blob)
                manifest = db.get('study_figures', ident)
                if n in images:
                    self.assertIn(FIGURE, text)
                    self.assertEqual(manifest.value['items'], {study.figure_slot(ident, FIGURE): images[n]})
                else:
                    self.assertIsNone(manifest)
            with exercise(dest, 'el') as url:
                self.assertTrue(url.endswith(':el'))
            self.assertTrue(compare(file, sha, dest))

    def test_statement_exercise_matches_only_first_version(self):
        import hashlib
        from tools.study_rehearsal import prepare, sources, REPO, PATH
        from tools.library_recovery import restore, verify
        from desmou.workflow import study
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            kit = root / 'kit'
            sha = prepare(kit, statement=True)
            file = kit / 'exercise.sqlite3'
            self.assertEqual(verify(file, sha)['bookmarks'], 1)
            db = restore(file, sha, root / 'new')
            digest = hashlib.sha256((kit / 'statement.pdf').read_bytes()).hexdigest()
            for n, _, blob in sources():
                mark = db.get('study_page', study.bookmark_key(study.key(REPO, PATH, blob), digest))
                if n == 1:
                    self.assertEqual(mark.value, dict(page=2, zoom=115))
                else:
                    self.assertIsNone(mark)

    def test_operator_and_student_can_use_the_same_two_revisions(self):
        from tools.study_rehearsal import prepare, exercise, sources
        from tools.library_recovery import restore, compare, verify
        from desmou.workflow import study
        from desmou.workflow.key import git_blob_sha
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            kit, dest = root / 'exercise', root / 'student'
            sha = prepare(kit)
            with self.assertRaises(FileExistsError):
                prepare(kit)
            file = kit / 'exercise.sqlite3'
            self.assertEqual(verify(file, sha), dict(studies=26, notes=2, drafts=2, completed_steps=2, bookmarks=0))
            restored = restore(file, sha, dest)
            self.assertTrue(compare(file, sha, dest))
            latest = restored.recent_studies()['items'][0]
            self.assertEqual(latest['sha'], git_blob_sha((kit / 'current.md').read_bytes()))
            page = study.history(restored, latest['id'], details=True)
            older = study.history(restored, latest['id'], details=True, before=page['next'])
            self.assertEqual(len(older['versions']), 2)
            self.assertEqual(older['versions'][-1]['sha'], git_blob_sha((kit / 'first.md').read_bytes()))
            with exercise(dest, 'en') as url:
                self.assertTrue(url.endswith(':en') and '#boot:' in url)
            self.assertTrue(compare(file, sha, dest))
            other = Library(root / 'unrelated')
            with self.assertRaises(ValueError), exercise(other.paths.root, 'el'):
                self.fail('unexpected profile')


if __name__ == '__main__': unittest.main()
