"""R56 downloads Inbox, private files, attachments and the Forum window (iteration 11)."""
import http.client
import importlib.util
import io
import json
import os
import stat
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from desmou.api import inbox as inbox_module
from desmou.api.forum_window import ForumWindow, command, write_preferences
from desmou.api.inbox import Inbox, clean_name, listable, sniff
from desmou.api.server import Server
from desmou.core.settings import default_settings, upgrade, validate
from desmou.library import Library, RevisionConflict
from tests.test_pdf_preview import fixture

COURSE = 'ntua-ece:course:3008'


def old(path, seconds=60):
    """Back-date a file so the Inbox sees it as settled."""
    stamp = time.time() - seconds
    os.utime(path, (stamp, stamp))


def sha(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


class Names(unittest.TestCase):
    def test_import_names_are_cleaned(self):
        self.assertEqual(clean_name('Θέματα 2024.pdf'), 'Θέματα 2024.pdf')
        self.assertEqual(clean_name('../../etc/passwd'), 'passwd')
        self.assertEqual(clean_name('C:\\Users\\x\\a.pdf'), 'a.pdf')
        self.assertEqual(clean_name('.bashrc'), 'bashrc')
        self.assertEqual(clean_name('a<b>:c|d?.pdf'), 'a_b__c_d_.pdf')
        self.assertEqual(clean_name('x\x00\x1f\u202e.pdf'), 'x.pdf')  # control and bidi override removed
        self.assertEqual(clean_name('CON.txt'), '_CON.txt')
        self.assertEqual(clean_name('...'), 'file')
        self.assertEqual(clean_name('a.pdf.crdownload'), 'a.pdf.crdownload.file')
        long = clean_name('α' * 300 + '.pdf')
        self.assertTrue(long.endswith('.pdf') and len(long) == 120)
        with self.assertRaises(ValueError):
            clean_name(None)

    def test_listable_names(self):
        for name in ('a.pdf', 'Θέμα 1.pdf', 'x:y.txt'):
            self.assertTrue(listable(name), name)
        for name in ('.hidden', 'a.crdownload', 'b.PART', 'sub/a.pdf', 'a\\b', 'bad\udcff.pdf', 'ctl\x07', '', 'x' * 256):
            self.assertFalse(listable(name), name)

    def test_sniff(self):
        self.assertEqual(sniff(b'%PDF-1.7\n', 'a.pdf'), ('pdf', None))
        self.assertEqual(sniff(b'%PDF-1.7\n', 'a.txt'), ('pdf', 'mismatch'))
        self.assertEqual(sniff(b'<html>', 'a.pdf'), ('text', 'mismatch'))
        self.assertEqual(sniff(b'\x89PNG\r\n\x1a\n....', 'a.png'), ('image', None))
        self.assertEqual(sniff(b'PK\x03\x04', 'a.docx'), ('document', None))
        self.assertEqual(sniff(b'PK\x03\x04', 'a.zip'), ('archive', None))
        self.assertEqual(sniff(b'MZ\x90\x00', 'setup.exe'), ('program', 'runnable'))
        self.assertEqual(sniff(b'\x7fELF', 'tool'), ('program', 'runnable'))
        self.assertEqual(sniff(b'#!/bin/sh\n', 'x'), ('program', 'runnable'))
        self.assertEqual(sniff(b'echo hi', 'run.bat'), ('text', 'runnable'))  # the name alone is enough
        self.assertEqual(sniff('Λύση'.encode('utf-8')[:-1], 'a.txt'), ('text', None))  # cut multi-byte character
        self.assertEqual(sniff(b'\x00\x01\x02', 'a.dat'), ('other', None))


class Listing(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.inbox = Inbox(self.temp.name)
        self.folder = self.inbox._folder()

    def tearDown(self):
        self.temp.cleanup()

    def put(self, name, data, settled=True):
        path = self.folder / name
        path.write_bytes(data)
        if settled:
            old(path)
        return path

    def test_only_settled_regular_files_of_the_folder(self):
        pdf = fixture()
        self.put('exam.pdf', pdf)
        self.put('notes.txt', 'Σημειώσεις'.encode('utf-8'))
        self.put('half.pdf.crdownload', b'%PDF-1.4')
        self.put('.hidden', b'x')
        self.put('empty.pdf', b'')
        self.put('fresh.pdf', b'%PDF-1.4', settled=False)
        (self.folder / 'sub').mkdir()
        (self.folder / 'sub' / 'inner.pdf').write_bytes(pdf)
        if hasattr(os, 'symlink') and sys.platform != 'win32':
            os.symlink(self.folder / 'exam.pdf', self.folder / 'link.pdf')
            os.symlink(Path(self.temp.name), self.folder / 'dirlink')
        if sys.platform == 'linux':
            fd = os.open(os.fsencode(str(self.folder)) + b'/bad\xff.pdf', os.O_CREAT | os.O_WRONLY, 0o600)
            os.write(fd, b'%PDF-1.4'); os.close(fd)
        listing = self.inbox.list()
        by = {e['name']: e for e in listing['entries']}
        self.assertEqual(set(by), {'exam.pdf', 'notes.txt', 'empty.pdf', 'fresh.pdf'})
        self.assertEqual(listing['skipped'], 1 if sys.platform == 'linux' else 0)
        self.assertEqual((by['exam.pdf']['sha256'], by['exam.pdf']['media'], by['exam.pdf']['state']), (sha(pdf), 'pdf', 'ready'))
        self.assertEqual(by['notes.txt']['media'], 'text')
        self.assertEqual(by['empty.pdf']['state'], 'empty')
        self.assertEqual((by['fresh.pdf']['state'], by['fresh.pdf']['sha256']), ('settling', None))
        self.assertEqual(listing['folder'], str(self.folder))
        old(self.folder / 'fresh.pdf')
        self.assertEqual({e['name']: e['state'] for e in self.inbox.list()['entries']}['fresh.pdf'], 'ready')

    def test_large_files_are_listed_but_not_hashed(self):
        path = self.folder / 'big.zip'
        with open(path, 'wb') as out:
            out.write(b'PK\x03\x04')
            out.truncate(inbox_module.MAX_FILE + 1)  # sparse
        old(path)
        entry = self.inbox.list()['entries'][0]
        self.assertEqual((entry['state'], entry['media'], entry['sha256']), ('too_large', 'archive', None))

    def test_hashing_is_bounded_per_listing(self):
        for i in range(3):
            self.put('f%d.txt' % i, b'x' * 1000)
        budget = inbox_module.HASH_BUDGET
        inbox_module.HASH_BUDGET = 1500
        try:
            states = sorted(e['state'] for e in self.inbox.list()['entries'])
            self.assertEqual(states, ['pending', 'pending', 'ready'])
            states = sorted(e['state'] for e in self.inbox.list()['entries'])
            self.assertEqual(states, ['pending', 'ready', 'ready'])  # the known hash costs nothing
        finally:
            inbox_module.HASH_BUDGET = budget

    def test_at_most_max_entries_newest_first(self):
        limit = inbox_module.MAX_ENTRIES
        inbox_module.MAX_ENTRIES = 3
        try:
            for i in range(5):
                path = self.put('n%d.txt' % i, b'x')
                os.utime(path, (time.time() - 100 + i, time.time() - 100 + i))
            listing = self.inbox.list()
            self.assertEqual([e['name'] for e in listing['entries']], ['n4.txt', 'n3.txt', 'n2.txt'])
            self.assertEqual(listing['skipped'], 2)
        finally:
            inbox_module.MAX_ENTRIES = limit

    @unittest.skipUnless(hasattr(os, 'setxattr'), 'no user xattrs on this platform')
    def test_source_host_from_the_browser_xattr(self):
        path = self.put('a.pdf', fixture())
        try:
            os.setxattr(path, 'user.xdg.origin.url', b'https://forum.example.org/download/file.php?id=7&sid=secret')
        except OSError:
            self.skipTest('file system without user xattrs')
        entry = self.inbox.list()['entries'][0]
        self.assertEqual(entry['source'], 'forum.example.org')  # host only, never the session id

    def test_find_and_discard_need_the_exact_listed_file(self):
        data = b'hello'
        self.put('a.txt', data)
        self.inbox.list()
        for name in ('../a.txt', 'sub/a.txt', '.a.txt', 'a.txt:stream'):
            with self.assertRaises((ValueError, KeyError)):
                self.inbox.find(name, sha(data))
        with self.assertRaises(KeyError):
            self.inbox.discard('a.txt', sha(b'other'))
        self.put('a.txt', b'changed')
        with self.assertRaises(KeyError):
            self.inbox.discard('a.txt', sha(data))  # changed since listed
        self.assertEqual(self.inbox.discard('a.txt', sha(b'changed')), {'discarded': 'a.txt'})
        self.assertFalse((self.folder / 'a.txt').exists())

    def test_import_is_atomic_unique_and_bounded(self):
        data = fixture()
        entry = self.inbox.import_stream('../Θέμα 1.pdf', io.BytesIO(data), len(data))
        self.assertEqual((entry['name'], entry['sha256'], entry['media'], entry['state']), ('Θέμα 1.pdf', sha(data), 'pdf', 'ready'))
        self.assertEqual(self.inbox.import_stream('Θέμα 1.pdf', io.BytesIO(data), len(data))['name'], 'Θέμα 1 (2).pdf')
        self.assertEqual(self.inbox.import_stream('README', io.BytesIO(b'x'), 1)['name'], 'README')
        self.assertEqual(self.inbox.import_stream('README', io.BytesIO(b'x'), 1)['name'], 'README (2)')
        if sys.platform != 'win32':
            self.assertEqual(stat.S_IMODE((self.folder / 'Θέμα 1.pdf').stat().st_mode), 0o600)
        with self.assertRaises(ValueError):
            self.inbox.import_stream('short.pdf', io.BytesIO(b'abc'), 10)  # the body ended early
        with self.assertRaises(ValueError):
            self.inbox.import_stream('huge.pdf', io.BytesIO(b''), inbox_module.MAX_FILE + 1)
        names = sorted(p.name for p in self.folder.iterdir())
        self.assertEqual(names, ['README', 'README (2)', 'Θέμα 1 (2).pdf', 'Θέμα 1.pdf'])  # no leftover part file
        self.assertEqual(len(self.inbox.list()['entries']), 4)  # listed at once, already hashed


class Attachments(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.inbox = Inbox(self.temp.name)
        self.data = fixture()
        path = self.inbox._folder() / 'exam.pdf'
        path.write_bytes(self.data)
        old(path)
        self.inbox.list()

    def tearDown(self):
        self.temp.cleanup()

    def request(self, **changes):
        return {'name': 'exam.pdf', 'sha256': sha(self.data), 'course_id': COURSE, 'year': '2024', 'period': 'Φεβρουάριος',
                'problem': 'Θέμα 3', **changes}

    def test_attach_copies_records_and_detaches(self):
        row = self.inbox.attach(self.request(), 'forum.example.org')
        self.assertEqual((row['course_id'], row['media'], row['size'], row['source'], row['forum']), (COURSE, 'pdf', len(self.data), '', False))
        stored = Path(self.temp.name) / 'private' / 'files' / sha(self.data)
        self.assertEqual(stored.read_bytes(), self.data)
        if sys.platform != 'win32':
            self.assertEqual(stat.S_IMODE(stored.stat().st_mode), 0o600)
        self.assertTrue(self.inbox.attach(self.request(), None)['duplicate'])  # same file, same target
        other = self.inbox.attach(self.request(problem=''), None)
        listed = self.inbox.attachments()
        self.assertEqual(len(listed['attachments']), 2)
        self.assertEqual(listed['stored'], [sha(self.data)])
        # The Inbox copy can go; the private copy stays and still previews.
        self.inbox.discard('exam.pdf', sha(self.data))
        self.assertEqual(self.inbox.pdf(sha(self.data)), self.data)
        self.inbox.detach({'id': row['id'], 'expected': row['revision']})
        self.assertTrue(stored.is_file())  # still used by the other record
        with self.assertRaises(RevisionConflict):
            self.inbox.detach({'id': other['id'], 'expected': row['revision']})
        self.inbox.detach({'id': other['id'], 'expected': other['revision']})
        self.assertFalse(stored.exists())
        with self.assertRaises(KeyError):
            self.inbox.detach({'id': other['id'], 'expected': other['revision']})
        with self.assertRaises(KeyError):
            self.inbox.pdf(sha(self.data))

    def test_invalid_attach_requests_copy_nothing(self):
        for bad in (self.request(course_id='bad id'), self.request(year='24'), self.request(period='x' * 81),
                    self.request(problem='a\nb'), {**self.request(), 'extra': 1}):
            with self.assertRaises(ValueError, msg=repr(bad)[:80]):
                self.inbox.attach(bad, None)
        with self.assertRaises(KeyError):
            self.inbox.attach(self.request(sha256='0' * 64), None)
        self.assertFalse((Path(self.temp.name) / 'private' / 'files').exists())
        self.assertEqual(self.inbox.attachments()['attachments'], [])

    def test_test_dump_makes_one_random_pdf_per_course_and_removes_only_them(self):
        """D394: «test dump to be deleted», one valid and different PDF per course, removable all at once."""
        from desmou import testdump
        keep = self.inbox.attach(self.request(), None)  # a real attachment of the owner's must survive the removal
        courses = [COURSE, 'ntua-ece:course:1', 'ntua-ece:course:2']
        self.assertEqual(self.inbox.test_dump({'courses': courses}), {'created': 3, 'existing': 0})
        self.assertEqual(self.inbox.test_dump({'courses': courses + ['ntua-ece:course:3', COURSE]}), {'created': 1, 'existing': 3})  # idempotent
        listed = self.inbox.attachments()
        dumps = [a for a in listed['attachments'] if a['name'] == testdump.NAME]
        self.assertEqual(sorted(a['course_id'] for a in dumps), sorted(courses + ['ntua-ece:course:3']))
        self.assertEqual({(a['media'], a['problem'], a['source'], a['forum']) for a in dumps}, {('pdf', testdump.PROBLEM, '', False)})
        self.assertEqual(len({a['sha256'] for a in dumps}), 4)  # random: every course has its own file
        for a in dumps:
            data = self.inbox.pdf(a['sha256'])
            self.assertTrue(data.startswith(b'%PDF-1.4') and data.rstrip().endswith(b'%%EOF'))
            self.assertEqual((len(data), sha(data)), (a['size'], a['sha256']))
            self.assertIn(b'test dump to be deleted', data)
            self.assertIn(a['course_id'].encode(), data)
        if importlib.util.find_spec('pypdfium2'):
            import pypdfium2
            doc = pypdfium2.PdfDocument(self.inbox.pdf(dumps[0]['sha256']))
            self.assertEqual(len(doc), 1)
            self.assertIn('test dump to be deleted', doc[0].get_textpage().get_text_range())
            doc.close()
        self.assertEqual(self.inbox.test_dump_remove(), {'removed': 4})
        left = self.inbox.attachments()
        self.assertEqual([a['id'] for a in left['attachments']], [keep['id']])
        self.assertEqual(left['stored'], [sha(self.data)])  # their stored files went, the owner's stayed
        self.assertEqual(self.inbox.test_dump_remove(), {'removed': 0})
        for bad in ({}, {'courses': 'x'}, {'courses': ['bad id']}, {'courses': [], 'x': 1}, [], {'courses': [COURSE] * 501}):
            with self.assertRaises(ValueError, msg=repr(bad)[:60]):
                self.inbox.test_dump(bad)
        # Only the exact name and marker go: the owner's own file of any other name or problem stays.
        self.inbox.test_dump({'courses': [COURSE]})
        library = Library(self.temp.name)
        value = {'course_id': COURSE, 'sha256': sha(self.data), 'name': 'test dump to be deleted.pdf', 'size': 10, 'media': 'pdf',
                 'year': '', 'period': '', 'problem': 'Θέμα 1', 'source': '', 'forum': False}
        library.save('attachment', 'attachment:keep-me', value)
        self.assertEqual(self.inbox.test_dump_remove(), {'removed': 1})
        self.assertEqual(sorted(a['id'] for a in self.inbox.attachments()['attachments']), sorted([keep['id'], 'attachment:keep-me']))

    def test_test_dump_pdf_survives_awkward_course_ids(self):
        from desmou import testdump
        data = testdump.pdf('a(b)c\\d\u03b1')
        self.assertIn(b'(course: a_b_c_d_) Tj', data)  # no character that could end the PDF string
        self.assertEqual(data.count(b' 0 obj\n'), 6)
        self.assertEqual(len({testdump.pdf(COURSE) for _ in range(5)}), 5)

    def test_attachment_records_are_private_and_validated(self):
        library = Library(self.temp.name)
        value = {'course_id': COURSE, 'sha256': sha(self.data), 'name': 'exam.pdf', 'size': 10, 'media': 'pdf', 'year': '',
                 'period': '', 'problem': '', 'source': 'forum.example.org', 'forum': True}
        library.save('attachment', 'attachment:1', value)
        for bad in ({'name': 'a/b.pdf'}, {'name': '.x'}, {'media': 'exe'}, {'size': 0}, {'forum': True, 'source': ''},
                    {'source': 'bad host!'}, {'sha256': 'x' * 64}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                library.save('attachment', 'attachment:2', {**value, **bad})

    def test_preview_bytes_from_the_inbox_by_hash(self):
        self.assertEqual(self.inbox.pdf(sha(self.data)), self.data)
        self.assertEqual(Inbox(self.temp.name).pdf(sha(self.data)), self.data)  # a fresh session lists first
        text = self.inbox.import_stream('a.txt', io.BytesIO(b'plain'), 5)
        with self.assertRaises(ValueError):
            self.inbox.pdf(text['sha256'])  # not a PDF
        for bad in ('x', 'A' * 64, None):
            with self.assertRaises(ValueError):
                self.inbox.pdf(bad)


class FakeProcess:
    def __init__(self, args):
        self.args, self.code, self.done = args, None, threading.Event()

    def poll(self):
        return self.code

    def wait(self, timeout=None):
        self.done.wait(timeout)
        return self.code

    def terminate(self):
        self.exit()

    def kill(self):
        self.exit()

    def exit(self, code=0):
        self.code = code
        self.done.set()


class ForumWindowProfile(unittest.TestCase):
    def test_command_has_no_offline_or_weakening_switches(self):
        args = command('/usr/bin/chromium', 'https://forum.example.org/', '/p')
        self.assertEqual(args[:3], ['/usr/bin/chromium', '--app=https://forum.example.org/', '--user-data-dir=/p'])
        for switch in ('--no-proxy-server', '--disable-web-security', '--remote-debugging-port', '--disable-background-networking',
                       '--no-sandbox', '--load-extension'):
            self.assertFalse(any(a.startswith(switch) for a in args), switch)

    def test_download_preferences(self):
        with tempfile.TemporaryDirectory() as profile:
            inbox = Path(profile) / 'inbox'
            path = write_preferences(profile, inbox)
            prefs = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(prefs['download'], {'default_directory': str(inbox), 'prompt_for_download': False,
                                                 'directory_upgrade': True, 'extensions_to_open': ''})
            self.assertEqual(prefs['savefile'], {'default_directory': str(inbox)})
            self.assertTrue(prefs['plugins']['always_open_pdf_externally'])
            # A kept profile keeps Chromium's other preferences; DesMou's keys are reapplied.
            prefs['browser'] = {'window_placement': {'left': 10}}
            prefs['download']['prompt_for_download'] = True
            prefs['download']['extensions_to_open'] = 'pdf'
            path.write_text(json.dumps(prefs), encoding='utf-8')
            prefs = json.loads(write_preferences(profile, inbox).read_text(encoding='utf-8'))
            self.assertEqual(prefs['browser'], {'window_placement': {'left': 10}})
            self.assertEqual((prefs['download']['prompt_for_download'], prefs['download']['extensions_to_open']), (False, ''))
            path.write_text('{broken', encoding='utf-8')
            self.assertFalse(json.loads(write_preferences(profile, inbox).read_text(encoding='utf-8'))['download']['prompt_for_download'])

    @staticmethod
    def settled(window, seconds=5):
        """The folder is gone before the window's own list says so: the list is cleared after the
        removal, under the lock (CI 47708863667, Linux 3.11: the list was read in between). Wait for
        the list, not for the disk."""
        stop = time.monotonic() + seconds
        while time.monotonic() < stop:
            with window.lock:
                if not window.leftovers:
                    return
            time.sleep(0.01)

    def test_a_failed_profile_removal_is_retried_not_forgotten(self):
        """CI 46251333426: the temporary profile (the Forum sign-in of that window) stayed on the
        disk after the window closed. A removal that fails, e.g. while a helper process of the
        browser still writes into the profile, is retried and never dropped silently."""
        from desmou.api import forum_window as fw
        real = fw.shutil.rmtree
        with tempfile.TemporaryDirectory() as root:
            window = ForumWindow(root)
            started = []
            window.spawn = lambda args: started.append(FakeProcess(args)) or started[-1]
            fails = {'left': 3}

            def flaky(path, *a, **kw):
                if fails['left'] > 0:
                    fails['left'] -= 1
                    raise OSError(39, 'Directory not empty')
                return real(path, *a, **kw)
            with mock.patch.object(fw.shutil, 'rmtree', flaky):
                window.open('chromium', 'https://forum.example.org/a', keep=False)
                profile = window.temporary_profile
                self.assertTrue(profile.is_dir())
                started[0].exit()
                for _ in range(300):
                    if not profile.exists():
                        break
                    time.sleep(0.01)
            self.assertFalse(profile.exists())
            self.settled(window)
            self.assertEqual((window.leftovers, window.cleanup_error), ([], 'OSError errno 39'))
            self.assertGreaterEqual(window.cleanup_retries, 2)
            self.assertIsNone(window.temporary_profile)

            # A helper that keeps writing into the profile for a while after the browser exited.
            window.open('chromium', 'https://forum.example.org/b', keep=False)
            profile, stop = window.temporary_profile, time.monotonic() + 0.5

            def helper():
                n = 0
                while time.monotonic() < stop:
                    try:
                        (profile / 'Crashpad').mkdir(exist_ok=True)  # never the profile itself again
                        (profile / 'Crashpad' / ('f%d' % n)).write_bytes(b'x' * 4096)
                    except OSError:
                        pass
                    n += 1
            writer = threading.Thread(target=helper)
            writer.start()
            started[1].exit()
            writer.join()
            for _ in range(300):
                if not profile.exists():
                    break
                time.sleep(0.01)
            self.assertFalse(profile.exists())

            # D182 (CI 46270936227): a helper re-creates the profile just after a successful removal
            # (the network service's state and the cache index); it is removed again.
            window.open('chromium', 'https://forum.example.org/b2', keep=False)
            profile = window.temporary_profile
            removed = threading.Event()

            def recreate():
                while profile.exists():
                    time.sleep(0.005)
                removed.set()
                time.sleep(0.3)
                (profile / 'Default' / 'Cache').mkdir(parents=True)
                (profile / 'Default' / 'Network Persistent State').write_text('{}')
            writer = threading.Thread(target=recreate)
            writer.start()
            before = window.recreated
            started[-1].exit()
            self.assertTrue(removed.wait(3))
            writer.join()
            for _ in range(400):
                if not profile.exists() and window.recreated > before:
                    break
                time.sleep(0.01)
            self.assertFalse(profile.exists(), 'a re-created profile is removed again')
            self.assertEqual(window.recreated, before + 1)
            self.settled(window)
            self.assertEqual(window.leftovers, [])

            # Removal impossible for longer than the sweep: kept, retried on the next status read.
            with mock.patch.object(fw, 'SWEEP_SECONDS', 0.3), mock.patch.object(fw.shutil, 'rmtree', side_effect=OSError(16, 'busy')):
                window.open('chromium', 'https://forum.example.org/c', keep=False)
                profile = window.temporary_profile
                window.shutdown()  # waits for the exit, then sweeps for half of SWEEP_SECONDS
                self.assertTrue(profile.exists())
                self.assertEqual(window.leftovers, [str(profile)])
                time.sleep(0.5)  # the watcher's sweep gives up too
                self.assertEqual(window.leftovers, [str(profile)])
            self.assertFalse(window.status(True)['running'])
            self.assertFalse(profile.exists())
            self.assertEqual(window.leftovers, [])

    def test_temporary_and_kept_profiles(self):
        with tempfile.TemporaryDirectory() as root:
            window = ForumWindow(root)
            started = []
            window.spawn = lambda args: started.append(FakeProcess(args)) or started[-1]
            self.assertEqual(window.open('chromium', 'https://forum.example.org/a', keep=False), 'started')
            profile = Path(started[0].args[2].split('=', 1)[1])
            self.assertTrue((profile / 'Default' / 'Preferences').is_file())
            self.assertNotEqual(profile, window.kept_profile)
            self.assertEqual(window.status(True), {'available': True, 'running': True, 'profile': 'temporary', 'kept_signin_stored': False})
            self.assertEqual(window.open('chromium', 'https://forum.example.org/b', keep=True), 'handed')  # same instance
            self.assertEqual(started[1].args[1:3], ['--app=https://forum.example.org/b', '--user-data-dir=' + str(profile)])
            started[1].exit()
            started[0].exit()
            for _ in range(100):
                if not profile.exists():
                    break
                time.sleep(0.01)
            self.assertFalse(profile.exists())  # removed when the window closed
            self.assertFalse(window.running())
            self.assertEqual(window.open('chromium', 'https://forum.example.org/c', keep=True), 'started')
            self.assertEqual(started[2].args[2], '--user-data-dir=' + str(window.kept_profile))
            with self.assertRaises(RuntimeError):
                window.forget()  # in use
            window.shutdown()
            self.assertTrue(window.kept_profile.is_dir())
            self.assertTrue(window.status(True)['kept_signin_stored'])
            self.assertEqual(window.forget(), {'forgotten': True})
            self.assertFalse(window.kept_profile.exists())


class SettingsUpgrade(unittest.TestCase):
    def test_saved_iteration_10_value_gets_the_new_defaults(self):
        value = default_settings()
        del value['forum']['window'], value['forum']['keep_signin']
        with self.assertRaises(ValueError):
            validate(value)
        upgraded = upgrade(value)
        self.assertEqual(validate(upgraded)['forum'], default_settings()['forum'])
        self.assertNotIn('window', value['forum'])  # a copy
        validate({**default_settings(), 'forum': {**default_settings()['forum'], 'window': 'app', 'keep_signin': True}})
        for bad in ({'window': 'tab'}, {'keep_signin': 1}):
            with self.assertRaises(ValueError):
                validate({**default_settings(), 'forum': {**default_settings()['forum'], **bad}})
        self.assertEqual(upgrade({'schema_version': 2}), {'schema_version': 2})  # a newer schema stays unsupported

    def test_stored_old_value_reads_as_saved(self):
        from desmou.api.settings import SettingsAPI
        with tempfile.TemporaryDirectory() as root:
            library = Library(root)
            value = default_settings()
            value['course_list']['group'] = 'semester'
            del value['forum']['window'], value['forum']['keep_signin']
            from desmou.library import transaction, connect
            from contextlib import closing
            with closing(connect(library.paths.database)) as db, transaction(db):  # as iteration 10 stored it
                db.execute("INSERT INTO revisions(kind,entity_id,revision,parent,data,created_at) VALUES ('settings','current','11111111-1111-4111-8111-111111111111',NULL,?,'2026-11-28T08:00:00+00:00')",
                           (json.dumps(value),))
                db.execute("INSERT INTO heads VALUES ('settings','current','11111111-1111-4111-8111-111111111111')")
            read = SettingsAPI(root).read()
            # USER D249: a value saved before D249 (no `workspace`) reads with the Forum window,
            # the new default, and the workspace's defaults.
            self.assertEqual((read['status'], read['value']['course_list']['group'], read['value']['forum']['window']), ('saved', 'semester', 'app'))
            self.assertEqual(read['value']['workspace'], {'grouping': 'course', 'collapse_others': True, 'font': 'system', 'menu': [], 'menu_hidden': [], 'menu_only': False, 'theme': 'system', 'text_size': 'normal', 'intro': True, 'rail': 'color', 'rail_chosen': False, 'rail_place': 'left',
                                                      'courses_panel': 'popup', 'space': 'all', 'hide': [], 'scene': True, 'globe': 'off', 'scene_engine': 'street', 'scene_quality': 'auto', 'flight_music': True, 'flight_loop': True, 'flight_sound': False, 'flight_effects': True, 'flight_photo': 'panorama', 'flight_hd': False})  # D426, S2b


class Layout(unittest.TestCase):
    def test_private_file_document_ref_and_inbox_view(self):
        from desmou.core.docking import default_layout, document_ref, validate as validate_layout
        document_ref({'file': 'a' * 64, 'name': 'Θέμα 1.pdf'})
        for bad in ({'file': 'a' * 63, 'name': 'x.pdf'}, {'file': 'a' * 64, 'name': '../x.pdf'}, {'file': 'a' * 64, 'name': '.x'},
                    {'file': 'a' * 64, 'name': 'x.pdf', 'path': 'x'}, {'file': 'A' * 64, 'name': 'x.pdf'}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                document_ref(bad)
        layout = default_layout()
        layout['views'] += [{'id': 'inbox-1', 'kind': 'inbox', 'ref': None, 'visible': True, 'year': '', 'period': '', 'page': 1, 'zoom': 100},
                            {'id': 'doc-1', 'kind': 'document', 'ref': {'file': 'b' * 64, 'name': 'a.pdf'}, 'visible': True, 'year': '', 'period': '',
                             'page': 2, 'zoom': 150}]
        layout['groups'][0]['tabs'].append('inbox-1')
        layout['groups'][1]['tabs'].append('doc-1')
        layout['groups'][1]['active'] = layout['groups'][1]['active'] or 'doc-1'
        validate_layout(layout)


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

    def req(self, path, method='GET', body=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            raw = response.read()
            return response.status, (json.loads(raw) if response.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def upload(self, name, data, **extra):
        headers = {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/octet-stream',
                   'X-DesMou-Name': quote(name, safe=''), **extra}
        return self.req('/api/inbox/import', 'POST', data, headers)

    def test_inbox_routes(self):
        self.assertEqual(self.req('/api/inbox')[0], 403)  # no session
        self.assertEqual(self.upload('a.pdf', b'x', **{'Origin': 'https://forum.example.org'})[0], 403)
        self.assertEqual(self.req('/api/inbox/import', 'POST', b'x', {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/octet-stream'})[0], 400)
        self.assertEqual(self.upload('a.pdf', b'x', **{'Content-Type': 'application/json'})[0], 400)
        self.assertEqual(self.req('/api/inbox/import', 'POST', b'x', {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/octet-stream',
                                                                      'X-DesMou-Name': '%FF.pdf'})[0], 400)  # not UTF-8
        self.assertEqual(self.req('/api/inbox/import', 'POST', b'', {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/octet-stream',
                                                                     'X-DesMou-Name': 'a', 'Content-Length': str(inbox_module.MAX_FILE + 1)})[0], 400)
        data = fixture()
        status, entry = self.upload('Θέμα 2.pdf', data)
        self.assertEqual((status, entry['name'], entry['sha256']), (200, 'Θέμα 2.pdf', sha(data)))
        status, listing = self.req('/api/inbox', headers=self.auth)
        self.assertEqual(status, 200)
        self.assertEqual([e['name'] for e in listing['entries']], ['Θέμα 2.pdf'])
        self.assertEqual(listing['forum_host'], 'shmmy.ntua.gr')
        self.assertEqual(listing['forum_window'], {'available': False, 'running': False, 'profile': None, 'kept_signin_stored': False})
        attach = {'name': 'Θέμα 2.pdf', 'sha256': sha(data), 'course_id': COURSE, 'year': '', 'period': '', 'problem': ''}
        self.assertEqual(self.req('/api/inbox/attach', 'POST', json.dumps(attach), {**self.auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
        self.assertEqual(self.req('/api/inbox/attach', 'POST', '{"name":1,"name":2}', self.write)[0], 400)
        status, row = self.req('/api/inbox/attach', 'POST', json.dumps(attach), self.write)
        self.assertEqual((status, row['course_id']), (200, COURSE))
        status, rows = self.req('/api/attachments', headers=self.auth)
        self.assertEqual((status, [r['id'] for r in rows['attachments']]), (200, [row['id']]))
        if sys.platform == 'linux' and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'):
            ref = {'file': sha(data), 'name': 'Θέμα 2.pdf'}
            status, png = self.req('/api/pdf-preview', 'POST', json.dumps({'ref': ref, 'page': 2, 'zoom': 100}), self.write)
            self.assertEqual(status, 200)
            self.assertTrue(png.startswith(b'\x89PNG'))
        self.assertEqual(self.req('/api/pdf-preview', 'POST', json.dumps({'ref': {'file': '0' * 64, 'name': 'x.pdf'}, 'page': 1, 'zoom': 100}), self.write)[0], 404)
        self.assertEqual(self.req('/api/inbox/discard', 'POST', json.dumps({'name': 'Θέμα 2.pdf', 'sha256': '0' * 64}), self.write)[0], 404)
        self.assertEqual(self.req('/api/inbox/discard', 'POST', json.dumps({'name': '../x', 'sha256': sha(data)}), self.write)[0], 400)
        self.assertEqual(self.req('/api/inbox/discard', 'POST', json.dumps({'name': 'Θέμα 2.pdf', 'sha256': sha(data)}), self.write)[0], 200)
        self.assertEqual(self.req('/api/inbox', headers=self.auth)[1]['entries'], [])
        self.assertEqual(self.req('/api/attachments/remove', 'POST', json.dumps({'id': row['id'], 'expected': None}), self.write)[0], 409)
        self.assertEqual(self.req('/api/attachments/remove', 'POST', json.dumps({'id': row['id'], 'expected': row['revision']}), self.write)[0], 200)
        # D394: the test dump routes need the session and the Origin, and one course id each.
        dump = lambda body, headers=None: self.req('/api/inbox/test-dump', 'POST', json.dumps(body), headers or self.write)
        self.assertEqual(dump({'courses': [COURSE]}, {**self.auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
        self.assertEqual(dump({'courses': [COURSE, 'bad id']})[0], 400)
        self.assertEqual(dump({'courses': [COURSE], 'x': 1})[0], 400)
        self.assertEqual(dump({'courses': [COURSE, 'ntua-ece:course:1']}), (200, {'created': 2, 'existing': 0}))
        self.assertEqual(dump({'courses': [COURSE]}), (200, {'created': 0, 'existing': 1}))
        status, rows = self.req('/api/attachments', headers=self.auth)
        self.assertEqual((status, [r['name'] for r in rows['attachments']]), (200, ['test dump to be deleted.pdf'] * 2))
        self.assertEqual(self.req('/api/inbox/test-dump-remove', 'POST', '{"x":1}', self.write)[0], 400)
        self.assertEqual(self.req('/api/inbox/test-dump-remove', 'POST', '{}', self.write), (200, {'removed': 2}))
        self.assertEqual(self.req('/api/attachments', headers=self.auth)[1]['attachments'], [])
        revealed = []
        self.server.inbox.revealer = revealed.append
        self.assertEqual(self.req('/api/inbox/reveal', 'POST', '{}', self.write), (200, {'revealed': True}))
        self.assertEqual(revealed, [self.server.inbox.folder])
        self.assertEqual(self.req('/api/forum-window/forget', 'POST', '{}', self.write), (200, {'forgotten': True}))

    def test_forum_links_follow_the_window_setting(self):
        opened = []
        self.server.opener = opened.append
        link = json.dumps({'url': 'https://shmmy.ntua.gr/forum/viewtopic.php?t=1'})
        status, reply = self.req('/api/open-external', 'POST', link, self.write)
        self.assertEqual((status, reply), (200, {'opened': True, 'where': 'browser'}))
        current = self.req('/api/settings', headers=self.auth)[1]
        value = current['value']
        value['forum']['window'] = 'app'
        self.assertEqual(self.req('/api/settings', 'POST', json.dumps({'expected': current['revision'], 'value': value}), self.write)[0], 200)
        # Without a known Chromium (e.g. --browser), the system browser is still used.
        self.assertEqual(self.req('/api/open-external', 'POST', link, self.write)[1]['where'], 'browser')
        started = []
        self.server.browser_exe = 'chromium'
        self.server.forum_window.spawn = lambda args: started.append(FakeProcess(args)) or started[-1]
        status, reply = self.req('/api/open-external', 'POST', link, self.write)
        self.assertEqual((status, reply), (200, {'opened': True, 'where': 'window', 'window': 'started'}))
        self.assertEqual(started[0].args[1], '--app=https://shmmy.ntua.gr/forum/viewtopic.php?t=1')
        self.assertEqual(self.req('/api/open-external', 'POST', json.dumps({'url': 'https://evil.example.org/'}), self.write)[0], 400)
        self.assertEqual(len(started), 1)
        self.assertTrue(self.req('/api/inbox', headers=self.auth)[1]['forum_window']['running'])
        self.server.forum_window.shutdown()
        for _ in range(50):
            if not opened:
                time.sleep(0.02)
        self.assertEqual(len(opened), 2)

    def test_discord_window_opens_the_fixed_address(self):
        # USER D180: the ΣΗΜΜΥ Discord in its own window at a fixed address; the person signs in there.
        from desmou.api.forum_window import DiscordWindow
        opened = []
        self.server.opener = opened.append
        status, reply = self.req('/api/discord/open', 'POST', json.dumps({'keep': True}), self.write)
        self.assertEqual((status, reply), (200, {'opened': True, 'where': 'browser'}))  # no known Chromium
        for _ in range(50):
            if not opened:
                time.sleep(0.02)
        self.assertEqual(opened, [DiscordWindow.URL])
        self.assertEqual(DiscordWindow.URL, 'https://discord.com/invite/semmu-947623366276284497')  # D190
        started = []
        self.server.browser_exe = 'chromium'
        self.server.discord_window.spawn = lambda args: started.append(FakeProcess(args)) or started[-1]
        status, reply = self.req('/api/discord/open', 'POST', json.dumps({'keep': True}), self.write)
        self.assertEqual((status, reply), (200, {'opened': True, 'where': 'window', 'window': 'started'}))
        self.assertEqual(started[0].args[1], '--app=' + DiscordWindow.URL)
        profile = self.server.discord_window.kept_profile
        self.assertEqual(profile.name, 'discord-profile')
        self.assertIn('--user-data-dir=' + str(profile), started[0].args)
        self.assertNotEqual(profile, self.server.forum_window.kept_profile)  # its own sign-in, not the Forum's
        state = self.req('/api/discord/status', 'POST', '{}', self.write)[1]
        self.assertEqual((state['running'], state['profile'], state['kept_signin_stored'], state['url']), (True, 'kept', True, DiscordWindow.URL))
        self.assertEqual(self.req('/api/discord/forget', 'POST', '{}', self.write)[0], 409)  # in use
        for bad in ({}, {'keep': 1}, {'keep': True, 'url': 'https://evil.example.org/'}):
            self.assertEqual(self.req('/api/discord/open', 'POST', json.dumps(bad), self.write)[0], 400)
        self.assertEqual(self.req('/api/discord/status', 'POST', json.dumps({'x': 1}), self.write)[0], 400)
        self.server.discord_window.shutdown()
        self.assertEqual(self.req('/api/discord/forget', 'POST', '{}', self.write), (200, {'forgotten': True}))
        self.assertFalse(profile.exists())
        self.assertFalse(self.req('/api/discord/status', 'POST', '{}', self.write)[1]['kept_signin_stored'])
        status, reply = self.req('/api/discord/open', 'POST', json.dumps({'keep': False}), self.write)
        self.assertEqual(reply['window'], 'started')
        self.assertTrue(Path(started[-1].args[2].split('=', 1)[1]).name.startswith('desmou-discord-'))
        self.server.discord_window.shutdown()
        self.assertEqual(self.server.discord_window.leftovers, [])


if __name__ == '__main__':
    unittest.main()
