"""What versions before the renames left: R1 (D311), a source folder's installed parts moved once;
D330, data under the earlier name read and moved, IDs and keys unchanged, no file or text left
with the earlier name (it exists only as bytes in desmou/legacy.py)."""
from pathlib import Path
import io
import tempfile
import unittest
from unittest import mock

from desmou import legacy


class LegacyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.new = self.root / 'desmou'
        self.old = self.root / legacy.LOW
        (self.new / 'api').mkdir(parents=True)
        (self.old / 'api').mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def fill_old(self):
        (self.old / 'api' / 'pdf-runtime' / 'pypdfium2').mkdir(parents=True)
        (self.old / 'api' / 'pdf-runtime' / 'pypdfium2' / '__init__.py').write_text('x', encoding='utf-8')
        (self.old / 'api' / 'pdfium.wasm').write_bytes(b'\0asm')
        (self.old / 'api' / 'pdfium-notices').mkdir()
        (self.old / 'api' / 'pdfium-notices' / 'LICENSE.md').write_text('l', encoding='utf-8')
        (self.old / 'model-runtime').mkdir()
        (self.old / 'model-runtime' / 'onnx.txt').write_text('m', encoding='utf-8')

    def test_moves_every_item_once(self):
        self.fill_old()
        done = legacy.migrate(self.new, self.old)
        self.assertEqual(done, [(item, 'moved') for item in legacy.ITEMS])
        self.assertEqual((self.new / 'api' / 'pdf-runtime' / 'pypdfium2' / '__init__.py').read_text(encoding='utf-8'), 'x')
        self.assertEqual((self.new / 'api' / 'pdfium.wasm').read_bytes(), b'\0asm')
        self.assertTrue((self.new / 'api' / 'pdfium-notices' / 'LICENSE.md').is_file())
        self.assertTrue((self.new / 'model-runtime' / 'onnx.txt').is_file())
        for item in legacy.ITEMS:
            self.assertFalse((self.old / item).exists(), item)
        self.assertEqual(legacy.migrate(self.new, self.old), [])  # nothing left: a second start does nothing

    def test_never_overwrites_a_new_one(self):
        self.fill_old()
        (self.new / 'api' / 'pdfium.wasm').write_bytes(b'new')
        done = dict(legacy.migrate(self.new, self.old))
        self.assertEqual(done['api/pdfium.wasm'], 'kept')
        self.assertEqual((self.new / 'api' / 'pdfium.wasm').read_bytes(), b'new')
        self.assertEqual((self.old / 'api' / 'pdfium.wasm').read_bytes(), b'\0asm')  # left as it was
        self.assertEqual(done['model-runtime'], 'moved')

    def test_nothing_without_an_old_folder(self):
        self.assertEqual(legacy.migrate(self.new, self.root / 'absent'), [])
        self.assertEqual(legacy.migrate(self.new, self.new), [])  # the same folder is never "old"
        self.assertEqual(legacy.migrate(self.new, self.old), [])  # an old folder with none of the items

    def test_a_failure_is_reported_not_raised(self):
        self.fill_old()

        def refuse(source, target):
            raise PermissionError('denied')
        done = dict(legacy.migrate(self.new, self.old, replace=refuse))
        self.assertTrue(done['api/pdfium.wasm'].startswith('PermissionError'))
        self.assertTrue((self.old / 'api' / 'pdfium.wasm').is_file())
        out = io.StringIO()
        legacy.report(list(done.items()), out)
        self.assertIn('could not move api/pdfium.wasm', out.getvalue())
        self.assertIn('install it again', out.getvalue())

    def test_a_link_is_not_followed(self):
        target = self.root / 'elsewhere'
        target.mkdir()
        try:
            (self.old / 'model-runtime').symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('no symbolic links here')
        self.assertEqual(legacy.migrate(self.new, self.old), [])
        self.assertFalse((self.new / 'model-runtime').exists())

    def test_a_package_is_left_alone(self):
        self.fill_old()
        with mock.patch('desmou.legacy.packaged', return_value=True):
            self.assertEqual(legacy.migrate(self.new, self.old), [])
        self.assertTrue((self.old / 'api' / 'pdfium.wasm').is_file())

    def test_report_is_quiet_when_nothing_moved(self):
        out = io.StringIO()
        legacy.report([('api/pdfium.wasm', 'kept')], out)
        self.assertEqual(out.getvalue(), '')
        legacy.report([('model-runtime', 'moved')], out)
        self.assertIn('moved model-runtime from the old package folder to desmou/', out.getvalue())

    def test_items_match_the_code_that_installs_them(self):
        from desmou import model_runtime
        from desmou.api import pdf_runtime, pdf_wasm_install
        pkg = legacy.PACKAGE
        self.assertEqual(pdf_runtime.BASE, pkg / 'api' / 'pdf-runtime')
        self.assertEqual(model_runtime.BASE, pkg / 'model-runtime')
        self.assertEqual(pdf_wasm_install.TARGET, pkg / 'api')
        ignored = (Path(__file__).resolve().parents[1] / '.gitignore').read_text(encoding='utf-8')
        for line in ('desmou/api/pdf-runtime/', 'desmou/model-runtime/', 'desmou/api/pdfium-notices/',
                     'desmou/api/pdf-runtime/', 'desmou/model-runtime/', 'desmou/api/pdfium-notices/', '*.wasm'):
            self.assertIn(line + '\n', ignored)

    def test_main_moves_before_the_launch(self):
        from desmou import __main__ as entry
        calls = []
        with mock.patch('desmou.legacy.migrate', side_effect=lambda: calls.append('migrate') or []), \
                mock.patch('desmou.api.launcher.launch', side_effect=lambda *a, **k: calls.append('launch') or 0):
            self.assertEqual(entry.main(['--browser']), 0)
        self.assertEqual(calls, ['migrate', 'launch'])


if __name__ == '__main__':
    unittest.main()


class EarlierName(unittest.TestCase):
    """D330: what older versions wrote under the earlier name is found, read and moved once."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_name_is_only_bytes(self):
        self.assertEqual(legacy.LOW.lower(), legacy.TITLE.lower())
        self.assertEqual(len(legacy.LOW), 5)
        self.assertNotIn(legacy.LOW, Path(legacy.__file__).read_text(encoding='utf-8').lower())

    def test_moved_once_never_over_a_new_one(self):
        old, new = self.root / 'old', self.root / 'new'
        (old / 'x').mkdir(parents=True)
        self.assertEqual(legacy.moved(new, old), new)
        self.assertTrue((new / 'x').is_dir())
        self.assertFalse(old.exists())
        old.mkdir()
        self.assertEqual(legacy.moved(new, old), new)  # both: the new one, the old one left alone
        self.assertTrue(old.is_dir())
        self.assertEqual(legacy.moved(self.root / 'none', self.root / 'absent'), self.root / 'none')

    def test_a_refused_move_reads_the_old_place(self):
        old = self.root / 'old'
        old.mkdir()

        def refuse(source, target):
            raise PermissionError('in use')
        self.assertEqual(legacy.moved(self.root / 'new', old, replace=refuse), old)

    def test_a_documents_hidden_folder(self):
        (self.root / legacy.HIDDEN).mkdir()
        (self.root / legacy.HIDDEN / 'last.pdf').write_bytes(b'%PDF-x')
        keep = legacy.hidden(self.root)
        self.assertEqual(keep, self.root / '.desmou')
        self.assertEqual((keep / 'last.pdf').read_bytes(), b'%PDF-x')

    def test_a_documents_hidden_folder_moves_from_the_name_before_desmou_too(self):
        (self.root / legacy.PREV_HIDDEN).mkdir()
        (self.root / legacy.PREV_HIDDEN / 'last.pdf').write_bytes(b'%PDF-y')
        keep = legacy.hidden(self.root)
        self.assertEqual((keep, (keep / 'last.pdf').read_bytes()), (self.root / '.desmou', b'%PDF-y'))
        self.assertFalse((self.root / legacy.PREV_HIDDEN).exists())
        self.assertEqual(legacy.hidden(self.root), self.root / '.desmou')  # again: nothing to move

    def test_the_data_folder_moves_on_first_use(self):
        base = self.root.resolve()
        env = {'LOCALAPPDATA': str(base), 'HOME': str(base), 'USERPROFILE': str(base), 'XDG_DATA_HOME': str(base)}
        with mock.patch.dict('os.environ', env):
            from desmou.library import default_root
            parent = default_root().parent
            (parent / legacy.DATA_FOLDER / 'private').mkdir(parents=True)
            (parent / legacy.DATA_FOLDER / 'private' / 'a.txt').write_text('mine', encoding='utf-8')
            root = default_root()
        self.assertEqual(root.name, 'DesMou')
        self.assertEqual((root / 'private' / 'a.txt').read_text(encoding='utf-8'), 'mine')
        self.assertFalse((parent / legacy.DATA_FOLDER).exists())

    def test_ids_and_keys_do_not_change(self):
        from desmou.catalogue.model import stable_id
        # Pinned before the rename: every catalogue, library and portable ID stays the same.
        self.assertEqual(stable_id('exam', 'ntua-ece:course:3132', 2024, 'ΚΑΝ'), 'exam:8e95776a-3b3e-53dc-86b8-96325bd6db4a')
        from desmou.workflow import key as keys
        # Pinned before the rename (tests/test_workflow.py KEY_VECTOR): keys posted in the Forum still check.
        self.assertEqual(keys.compute('ThanosZr/desmou-solutions-sandbox', 1, '0' * 40, '0' * 64, 'Coord'), 'MVK1-6096-W6ZV-D695-D3J4')

    def test_the_credential_moves_once(self):
        from desmou.workflow.auth import MemoryStore, Migrating
        new, old = MemoryStore(), MemoryStore()
        old.save('{"login":"me"}')
        store = Migrating(new, old)
        self.assertEqual(store.load(), '{"login":"me"}')
        self.assertEqual((new.load(), old.load()), ('{"login":"me"}', None))
        old.save('{"login":"other"}')
        self.assertEqual(store.load(), '{"login":"me"}')  # the new entry wins
        store.delete()
        self.assertEqual((new.load(), old.load()), (None, None))  # signing out removes both

    def test_roles_and_manifest_formats(self):
        from desmou.workflow import model, sandbox
        roles = sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])
        self.assertEqual(roles['schema'], 'desmou-roles-v1')
        for earlier in (legacy.PREV_ROLES_SCHEMA, legacy.ROLES_SCHEMA):
            self.assertEqual(model.validate_roles(dict(roles, schema=earlier))['schema'], earlier)
        with self.assertRaises(ValueError):
            model.validate_roles(dict(roles, schema='other-roles-v1'))
        files = sandbox.kit('Org/Sandbox', 'Owner', ['Coord'], ['RevA', 'RevB'])
        self.assertIn('.desmou/roles.json', files)
        for path, text in files.items():
            for earlier in (legacy.LOW, legacy.PREV_LOW):
                self.assertNotIn(earlier, (path + text).lower())

    def test_the_folders_manifest_moves(self):
        from desmou.api.organize import MANIFEST
        self.assertEqual(MANIFEST, '.desmou-folders.json')
        for earlier in (legacy.PREV_FOLDERS_MANIFEST, legacy.FOLDERS_MANIFEST):
            with tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                (base / earlier).write_text('{"files": {}}', encoding='utf-8')
                self.assertEqual(legacy.folders_manifest(base), base / MANIFEST)
                self.assertEqual((base / MANIFEST).read_text(encoding='utf-8'), '{"files": {}}')
                self.assertFalse((base / earlier).exists())


class RolesUnderEitherName(unittest.TestCase):
    """D330, D380: a sandbox made before keeps its roles file under an earlier name; one file is read,
    two are refused (a pull request adding another name must never stand in for the maintainer's)."""

    def setUp(self):
        import json
        import os
        from tools.fake_github import FakeGitHub
        from desmou.workflow import sandbox
        self.fake = FakeGitHub().start()
        self.env = mock.patch.dict(os.environ, {'DESMOU_GITHUB_TEST_BASE': self.fake.base})
        self.env.start()
        self.fake.add_repo('Org/Sandbox', 'Owner')
        self.data = json.dumps(sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])).encode()

    def tearDown(self):
        self.env.stop()
        self.fake.stop()

    def roles(self):
        from desmou.workflow.github import Client
        return Client('ghu_' + 'x' * 36).roles('Org/Sandbox', 'main')

    def roles_of(self, repo):
        from desmou.workflow.github import Client
        return Client('ghu_' + 'x' * 36).roles(repo, 'main')

    def test_each_earlier_name_only(self):
        for n, path in enumerate((legacy.ROLES_PATH, legacy.PREV_ROLES_PATH)):
            repo = 'Org/Earlier%d' % n
            self.fake.add_repo(repo, 'Owner')
            self.fake.put_file(repo, path, self.data, 'Owner')
            self.assertEqual(self.roles_of(repo)['coordinators'], ['Coord'])

    def test_new_name_only(self):
        self.fake.put_file('Org/Sandbox', '.desmou/roles.json', self.data, 'Owner')
        self.assertEqual(self.roles()['reviewers'], ['RevA', 'RevB'])

    def test_any_two_are_refused(self):
        paths = ('.desmou/roles.json', legacy.PREV_ROLES_PATH, legacy.ROLES_PATH)
        pairs = [(a, b) for i, a in enumerate(paths) for b in paths[i + 1:]]
        self.assertEqual(len(pairs), 3)
        for n, (first, second) in enumerate(pairs):
            repo = 'Org/Two%d' % n
            self.fake.add_repo(repo, 'Owner')
            self.fake.put_file(repo, first, self.data, 'Owner')
            self.fake.put_file(repo, second, self.data, 'Owner')
            with self.assertRaisesRegex(ValueError, 'two roles files'):
                self.roles_of(repo)

    def test_none(self):
        with self.assertRaisesRegex(ValueError, 'no .desmou/roles.json'):
            self.roles()


class NoEarlierName(unittest.TestCase):
    """D330, USER: the earlier name is gone from every file and file name of the repository."""

    def test_no_file_or_text_carries_it(self):
        import subprocess
        root = Path(__file__).resolve().parents[1]
        try:
            names = subprocess.run(['git', 'ls-files', '-z'], cwd=root, capture_output=True, check=True, timeout=60).stdout.split(b'\0')
        except (OSError, subprocess.SubprocessError):
            self.skipTest('no Git here')
        needle = legacy.LOW.encode('ascii')
        found = []
        for raw in filter(None, names):
            path = root / raw.decode('utf-8')
            if needle in raw.lower():
                found.append(raw.decode('utf-8'))
            elif path.is_file() and needle in path.read_bytes().lower():
                found.append(raw.decode('utf-8'))
        self.assertEqual(found, [])


class SecondEarlierNameTests(unittest.TestCase):
    """D378: the name before DesMou is read, moved once, and written nowhere new."""

    def test_it_is_only_bytes_in_the_package(self):
        self.assertEqual(legacy.PREV_LOW.title(), legacy.PREV_TITLE)
        self.assertEqual(len(legacy.PREV_LOW), 7)
        self.assertNotIn(legacy.PREV_LOW, Path(legacy.__file__).read_text(encoding='utf-8').lower())

    def test_the_data_folder_moves_once_from_each_earlier_name(self):
        for earlier in (legacy.PREV_TITLE, legacy.DATA_FOLDER):
            with tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                (base / earlier).mkdir()
                (base / earlier / 'a.txt').write_text('x', encoding='utf-8')
                self.assertEqual(legacy.data_folder(base), base / 'DesMou')
                self.assertTrue((base / 'DesMou' / 'a.txt').is_file())
                self.assertFalse((base / earlier).exists())
                self.assertEqual(legacy.data_folder(base), base / 'DesMou')  # again: nothing to move

    def test_the_new_folder_is_never_overwritten_and_nothing_is_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertEqual(legacy.data_folder(base), base / 'DesMou')
            self.assertFalse((base / 'DesMou').exists())
            (base / 'DesMou').mkdir()
            (base / legacy.PREV_TITLE).mkdir()
            self.assertEqual(legacy.data_folder(base), base / 'DesMou')
            self.assertTrue((base / legacy.PREV_TITLE).is_dir())

    def test_a_refused_move_reads_the_old_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / legacy.PREV_TITLE).mkdir()
            with mock.patch.object(legacy.os, 'replace', side_effect=PermissionError):
                self.assertEqual(legacy.moved(base / 'DesMou', base / legacy.PREV_TITLE, replace=legacy.os.replace), base / legacy.PREV_TITLE)

    def test_the_variables_of_the_earlier_prefix_are_read_under_the_new_one(self):
        import desmou
        environ = {legacy.PREV_ENV + 'BROWSER': '/x/browser', legacy.PREV_ENV + 'PY': '/old/py', 'DESMOU_PY': '/new/py', 'OTHER': '1'}
        desmou._read_earlier_environment(environ)
        self.assertEqual(environ['DESMOU_BROWSER'], '/x/browser')
        self.assertEqual(environ['DESMOU_PY'], '/new/py')  # the new one wins
        self.assertNotIn('DESMOU_OTHER', environ)

    def test_both_earlier_package_folders_are_moved_from(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / 'desmou'
            (package / 'api').mkdir(parents=True)
            for name, item in ((legacy.PREV_LOW, 'api/pdfium.wasm'), (legacy.LOW, 'model-runtime')):
                (root / name / Path(item).parent).mkdir(parents=True, exist_ok=True)
                target = root / name / item
                target.mkdir() if item == 'model-runtime' else target.write_bytes(b'w')
            with mock.patch.object(legacy, 'packaged', return_value=False):
                done = legacy.migrate(package)
            self.assertEqual(sorted(done), [('api/pdfium.wasm', 'moved'), ('model-runtime', 'moved')])
            self.assertTrue((package / 'api' / 'pdfium.wasm').is_file() and (package / 'model-runtime').is_dir())


class FormatsUnderEitherNameTests(unittest.TestCase):
    """D380 (the owner's yes to the list): what the name before DesMou left in links, services and the credential store is
    read under both names, and only the new one is written. The private chat's labels never change."""

    def test_the_private_chat_labels_never_change(self):
        from desmou.community import pm, pm_group
        # pinned as bytes: a different value would make every existing identity, key, mailbox and group unreadable
        self.assertEqual(pm.SALT.hex(), '6b796b6c6f6d612d706d2d7631')
        self.assertEqual(pm.DOMAIN.hex(), '6b796b6c6f6d612d706d2d763100')
        self.assertEqual(legacy.PM_SAFETY.hex(), '6b796b6c6f6d612d7361666574792d7631')
        self.assertEqual(pm_group.SALT.hex(), '6b796b6c6f6d612d70672d7631')
        self.assertEqual(pm_group.DOMAIN.hex(), '6b796b6c6f6d612d70672d763100')
        # the mailbox of the answer to an invitation: derived with the first versions' label, so a link already sent still gets its answer
        self.assertEqual(pm.invite_mailbox(b'\0' * 32), '62153d6dfb37ac9adb37c23d83599a18')

    def test_grade_files_and_the_infrastructure_read_both_formats(self):
        from desmou.core import gradestats, infra
        exam = {'year': 2025, 'period': 'regular', 'month': 2, 'scale': {'max': 10, 'pass': 5, 'step': 0.5},
                'histogram': [[0, 2], [3, 3], [4.5, 2], [5, 4], [6.5, 3], [8, 2], [10, 1]],
                'source': {'kind': 'official', 'url': 'https://www.ece.ntua.gr/stats/2025-02.csv', 'date': '2025-03-10', 'licence': 'CC-BY-4.0'}}
        for fmt in (gradestats.FORMAT, legacy.PREV_GRADESTATS_FORMAT):
            gradestats.validate({'format': fmt, 'course': '3173', 'exams': [exam]})
        with self.assertRaises(ValueError):
            gradestats.validate({'format': 'other-gradestats-v1', 'course': '3173', 'exams': [exam]})
        self.assertEqual((gradestats.FORMAT, infra.FORMAT, infra.WELL_KNOWN), ('desmou-gradestats-v1', 'desmou-infra-v1', '/.well-known/desmou-infra.json'))
        for fmt, service in ((infra.FORMAT, gradestats.FORMAT), (legacy.PREV_INFRA_FORMAT, legacy.PREV_GRADESTATS_FORMAT)):
            info = infra.parse_well_known({'format': fmt, 'name': 'School', 'version': '1', 'services': {'grades': {'path': '/grades/v1/', 'format': service}}})
            self.assertEqual(info['services']['grades']['path'], '/grades/v1/')

    def test_an_infrastructure_that_still_has_the_earlier_address_is_found(self):
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from desmou.core import infra

        class Earlier(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_GET(self):
                if self.path != legacy.PREV_WELL_KNOWN:
                    self.send_response(404)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                body = json.dumps({'format': legacy.PREV_INFRA_FORMAT, 'name': 'School', 'version': '1', 'services': {}}).encode()
                self.send_response(200)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), Earlier)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as root:
                status = infra.Infra(lambda: 'http://127.0.0.1:%d' % httpd.server_address[1], root, env={}).status()
            self.assertEqual((status['state'], status['name']), ('found', 'School'))
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_the_credential_moves_from_the_newest_earlier_name_first(self):
        from desmou.workflow.auth import MemoryStore, Migrating
        new, before, first = MemoryStore(), MemoryStore(), MemoryStore()
        first.save('{"login":"oldest"}')
        before.save('{"login":"before"}')
        store = Migrating(new, before, first)
        self.assertEqual(store.load(), '{"login":"before"}')
        self.assertEqual((new.load(), before.load(), first.load()), ('{"login":"before"}', None, '{"login":"oldest"}'))
        store.delete()
        self.assertEqual((new.load(), before.load(), first.load()), (None, None, None))  # signing out removes every copy
        first.save('{"login":"oldest"}')
        self.assertEqual(Migrating(MemoryStore(), MemoryStore(), first).load(), '{"login":"oldest"}')  # only the oldest left

    def test_the_credential_names_written_are_desmous(self):
        from desmou.workflow import auth
        self.assertEqual((auth.SERVICE, auth.SECRET_SERVICE, auth.TARGET), ('DesMou', 'desmou', 'DesMou/github'))
        self.assertEqual((legacy.PREV_KEYCHAIN_SERVICE, legacy.PREV_SECRET_SERVICE, legacy.PREV_WINDOWS_TARGET),
                         (legacy.PREV_TITLE, legacy.PREV_LOW, legacy.PREV_TITLE + '/github'))


class PendingRenamesTests(unittest.TestCase):
    """D380 ledger: where the name before DesMou is still written, and why. Everything else is gone (the formats, the links, the hidden
    folders, the credential store: read under both names, written under the new one). What is left waits for the owner's own actions:
    the Workers' names (category 1: he deploys) and the GitHub repositories and the package id that follows their name (category 8)."""
    PENDING = [
        r'relay/\w+-(?:chat|submit)', r'\w+-(?:chat|submit|ntua)(?![-\w])',                  # category 1
        r'ThanosZr/\w+[\w-]*', r'\w+-(?:solutions-|submissions-)?sandbox', r'io\.github\.thanoszr\.\w+',  # category 8
    ]

    def test_nothing_else_carries_it(self):
        import re
        import subprocess
        root = Path(__file__).resolve().parents[1]
        try:
            names = subprocess.run(['git', 'ls-files', '-z'], cwd=root, capture_output=True, check=True, timeout=60).stdout.split(b'\0')
        except (OSError, subprocess.SubprocessError):
            self.skipTest('no Git here')
        earlier = legacy.PREV_LOW
        allowed = [re.compile(p.replace(r'\w+', earlier, 1), re.I) for p in self.PENDING]
        found = []
        for raw in filter(None, names):
            rel = raw.decode('utf-8')
            if rel.startswith('relay/'):  # the Workers: the owner deploys them (category 1)
                continue
            path = root / rel
            text = (rel + '\n' + (path.read_text(encoding='utf-8', errors='replace') if path.is_file() else '')).lower()
            for pattern in allowed:
                text = pattern.sub('', text)
            if earlier in text:
                found.append(rel)
        self.assertEqual(found, [])
