"""T014-A: tools/build_app.py without running PyInstaller (the real builds run in CI, package.yml)."""
import json
import os
from pathlib import Path
import re
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import build_app as b

ELF = b'\x7fELF' + b'\0' * 12


def tree(root, files):
    for rel, data in files.items():
        path = Path(root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


class Names(unittest.TestCase):
    def test_systems_and_architectures(self):
        self.assertEqual([b.system(p) for p in ('win32', 'darwin', 'linux')], ['windows', 'macos', 'linux'])
        with self.assertRaises(b.BuildError):
            b.system('freebsd14')
        self.assertEqual([b.arch(m) for m in ('AMD64', 'x86_64', 'arm64', 'aarch64')], ['x64', 'x64', 'arm64', 'arm64'])

    def test_every_expected_binary_has_its_component(self):
        expected = {
            'DesMou': 'pyinstaller', 'DesMou.exe': 'pyinstaller', 'Python': 'cpython', 'python312.dll': 'cpython',
            'python3.dll': 'cpython', 'libpython3.12.so.1.0': 'cpython', 'libpython3.12.dylib': 'cpython',
            '_ssl.pyd': 'cpython', '_ssl.cpython-312-x86_64-linux-gnu.so': 'cpython', 'select.cpython-312-darwin.so': 'cpython',
            'libcrypto-3-x64.dll': 'openssl', 'libssl-3-x64.dll': 'openssl', 'libssl.so.3': 'openssl', 'libcrypto.3.dylib': 'openssl',
            'sqlite3.dll': 'sqlite', 'libsqlite3.so.0': 'sqlite', 'libsqlite3.0.dylib': 'sqlite',
            'libffi-8.dll': 'libffi', 'libffi.so.8': 'libffi', 'libffi.8.dylib': 'libffi',
            'liblzma.so.5': 'xz', 'liblzma.5.dylib': 'xz', 'libbz2.so.1.0': 'bzip2', 'libz.so.1': 'zlib', 'libz.1.dylib': 'zlib',
            'zlib1.dll': 'zlib', 'libexpat.so.1': 'expat', 'libmpdec.so.3': 'mpdecimal', 'libmpdec.4.dylib': 'mpdecimal',
            'libuuid.so.1': 'libuuid', 'libtinfo.so.6': 'ncurses', 'vcruntime140.dll': 'msvc', 'VCRUNTIME140_1.dll': 'msvc',
            'libreadline.so.8': 'refused', 'libgdbm.so.6': 'refused', 'libgdbm_compat.so.4': 'refused', 'libhistory.so.8': 'refused',
        }
        for name, key in expected.items():
            with self.subTest(name=name):
                self.assertEqual(b.component(name), key)
        for name in ('libseccomp.so.2', 'libwasmtime.so', 'pdfium.dll', 'libcrypt.so.1', 'libGL.so.1', 'evil.exe'):
            with self.subTest(name=name):
                self.assertIsNone(b.component(name))
        for key in set(expected.values()) - {'refused'}:
            self.assertIn(key, b.COMPONENTS)
        self.assertEqual(set(b.RUNTIME.values()) - set(b.COMPONENTS), set())


class Audit(unittest.TestCase):
    def test_known_binaries_pass_and_text_files_are_not_binaries(self):
        with tempfile.TemporaryDirectory() as root:
            tree(root, {'DesMou': ELF, '_internal/libpython3.12.so.1.0': ELF, '_internal/libssl.so.3': ELF,
                        '_internal/lib-dynload/_ssl.cpython-312-x86_64-linux-gnu.so': ELF,
                        '_internal/web/index.html': b'<!doctype html>', 'README.txt': b'DesMou readme'})
            self.assertEqual(b.audit(Path(root)), {'cpython': ['_ssl.cpython-312-x86_64-linux-gnu.so', 'libpython3.12.so.1.0'],
                                                   'openssl': ['libssl.so.3'], 'pyinstaller': ['DesMou']})

    def test_unknown_gpl_and_forbidden_files_stop_the_build(self):
        cases = ({'_internal/libseccomp.so.2': ELF}, {'_internal/libreadline.so.8': ELF},
                 {'_internal/desmou/api/pdfium.wasm': b'\0asm'}, {'_internal/pdfium-notices/LICENSE.md': b'x'},
                 {'_internal/wasmtime/__init__.py': b''}, {'_internal/private/library.sqlite3': b'x'},
                 {'_internal/tests/test_x.py': b''}, {'_internal/fixtures/a.json': b'{}'})
        for files in cases:
            with self.subTest(files=list(files)), tempfile.TemporaryDirectory() as root:
                tree(root, dict(files, DesMou=ELF))
                with self.assertRaises(b.BuildError) as raised:
                    b.audit(Path(root))
                self.assertIn(next(iter(files)), str(raised.exception))

    @unittest.skipIf(sys.platform == 'win32', 'symbolic links need privileges on Windows')
    def test_links_are_not_followed(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            tree(outside, {'libseccomp.so.2': ELF})
            tree(root, {'DesMou': ELF})
            os.symlink(Path(outside) / 'libseccomp.so.2', Path(root) / 'link.so')
            self.assertEqual(b.audit(Path(root)), {'pyinstaller': ['DesMou']})
            self.assertEqual(b.size(Path(root))['files'], 2)


class Licences(unittest.TestCase):
    def test_runtime_libraries_per_system(self):
        present = {'ssl': True, 'sqlite3': True, '_uuid': True, 'lzma': False, 'other': True}
        self.assertEqual(b.runtime_libraries(present, 'linux'), ['libuuid', 'openssl', 'sqlite'])
        for os_name in ('windows', 'macos'):
            self.assertEqual(b.runtime_libraries(present, os_name), ['openssl', 'sqlite'])

    def test_texts_found_by_their_words(self):
        texts = {'Python-LICENSE.txt': 'PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2', 'a.txt': 'OpenSSL License ...'}
        self.assertEqual(b.missing_texts(['cpython', 'openssl', 'sqlite', 'zlib'], texts), ['sqlite', 'zlib'])

    @unittest.skipIf(os.name == 'nt', 'Linux and macOS paths (dpkg, Homebrew)')
    def test_dpkg_and_homebrew_sources(self):
        class Result:
            def __init__(self, code, out): self.returncode, self.stdout = code, out
        calls = []
        def run(args, **kw):
            calls.append(args[2])
            if args[2].startswith('/lib/'):
                return Result(0, 'libssl3t64:amd64: /lib/x86_64-linux-gnu/libssl.so.3\n')
            return Result(1, '')
        self.assertEqual(b.dpkg_package('/usr/lib/x86_64-linux-gnu/libssl.so.3', run), 'libssl3t64')
        self.assertEqual(calls[-1], '/lib/x86_64-linux-gnu/libssl.so.3')
        self.assertIsNone(b.dpkg_package('/opt/x/libssl.so.3', lambda *a, **k: Result(1, '')))
        formula = b.homebrew_formula('/opt/homebrew/Cellar/openssl@3/3.6.0/lib/libssl.3.dylib')
        self.assertEqual(formula, ('openssl@3', Path('/opt/homebrew/Cellar/openssl@3/3.6.0')))
        self.assertIsNone(b.homebrew_formula('/opt/hostedtoolcache/Python/3.12.10/arm64/lib/libpython3.12.dylib'))

    def test_ported_notice_and_licence_files(self):
        notice = b.ported_notice()
        self.assertIn('MIT License. Copyright (c) 2020 Evangelos Stamos.', notice)
        self.assertTrue(notice.rstrip().endswith('THE SOFTWARE.'))
        self.assertIsNotNone(b.python_licence())
        with tempfile.TemporaryDirectory() as out:
            try:
                texts = b.licence_texts([], 'windows', Path(out))
            except b.BuildError as error:  # PyInstaller is not installed for the unit tests
                self.assertIn('COPYING', str(error))
                return
            self.assertEqual(sorted(texts), sorted(p.name for p in Path(out).iterdir()))

    def test_notices_name_every_component(self):
        text = b.notices({'cpython': ['python312.dll'], 'openssl': ['libssl-3-x64.dll']}, ['sqlite'],
                         {'Python-LICENSE.txt': 'x'}, ['sqlite'])
        for words in ('DesMou itself: the MIT licence (LICENSE.txt in this folder', 'OpenSSL: Apache-2.0', 'libssl-3-x64.dll',
                      'SQLite: blessing (public domain) (Python module sqlite3)', 'No licence text was found on the build machine for: SQLite',
                      'docs.python.org/%d.%d/license.html' % sys.version_info[:2], 'Not in this package: the PDF renderer'):
            self.assertIn(words, text)


class Spec(unittest.TestCase):
    def test_spec_per_system(self):
        with tempfile.TemporaryDirectory() as work:
            for os_name in ('windows', 'macos', 'linux'):
                with self.subTest(os_name=os_name):
                    text = b.spec_text(Path(work), os_name)
                    compile(text, 'DesMou.spec', 'exec')
                    self.assertIn('console=%s' % (os_name == 'linux'), text)
                    self.assertIn('if %s:' % (os_name == 'macos'), text)
                    hidden = json.loads(re.search(r'hiddenimports=(\[.*?\])', text).group(1).replace("'", '"'))
                    self.assertIn('desmou.api.server', hidden)
                    self.assertIn('desmou.package_check', hidden)
                    for worker in b.WORKERS:
                        self.assertNotIn(worker, hidden)
                        self.assertIn(repr(worker), text)
                    for name in ('wasmtime', 'pypdfium2', 'PIL', 'readline', 'tkinter', '_gdbm'):
                        self.assertIn(repr(name), text)

    def test_preflight_names_the_pinned_tool(self):
        def version(name):
            raise b.importlib.metadata.PackageNotFoundError(name)
        for get in (version, lambda name: '6.0.0'):
            with self.assertRaises(b.BuildError) as raised:
                b.preflight(get)
            self.assertIn('--require-hashes -r tools/requirements-build.txt', str(raised.exception))
        b.preflight(lambda name: b.PYINSTALLER)

    def test_requirements_are_pinned_with_hashes(self):
        text = (b.ROOT / 'tools' / 'requirements-build.txt').read_text(encoding='utf-8')
        entries = re.findall(r'^([A-Za-z0-9_.-]+)==(\S+)((?:\s*;[^\\\n]*)?)((?:\s*\\\n\s*--hash=sha256:[0-9a-f]{64})+)', text, re.M)
        names = {name.lower(): version for name, version, _, _ in entries}
        self.assertEqual(names['pyinstaller'], b.PYINSTALLER)
        self.assertEqual(set(names), {'pyinstaller', 'pyinstaller-hooks-contrib', 'altgraph', 'packaging', 'setuptools',
                                      'pefile', 'pywin32-ctypes', 'macholib'})
        self.assertEqual(len(re.findall('--hash=sha256:', text)), 10)

    def test_readme_in_both_languages(self):
        for os_name in ('windows', 'macos', 'linux'):
            text = b.readme(os_name, 'a' * 40)
            self.assertNotIn('{', text)
            self.assertIn('a' * 40, text)
            for words in ('This app is not signed', 'Η εφαρμογή δεν είναι υπογεγραμμένη', 'Run anyway', 'Open Anyway',
                          '%LOCALAPPDATA%\\DesMou', 'python run.py'):
                self.assertIn(words, text)


class Archive(unittest.TestCase):
    def test_check_archive_guards_contents_and_requires_a_fresh_package_check(self):
        with tempfile.TemporaryDirectory() as dist:
            target = Path(dist) / 'DesMou'
            tree(target, {'DesMou.exe': ELF, '_internal/web/study.js': b'study', 'README.txt': b'r'})
            info = b.archive(target, Path(dist), 'windows')
            path = Path(dist) / info['name']
            args = (target, path, info['sha256'], 'windows')
            with patch.object(b, 'package_check', return_value=dict(ok=True, packaged=True, exit=0, wall_ms=2)) as probe:
                self.assertEqual(b.check_archive(*args)['files_verified'], 3)
                self.assertTrue(probe.call_args.kwargs['clean'])
                self.assertNotEqual(probe.call_args.args[0].parent, target)
                probe.return_value['packaged'] = False
                with self.assertRaisesRegex(b.BuildError, 'extracted package'):
                    b.check_archive(*args)
                (target / 'README.txt').write_bytes(b'x')
                with self.assertRaisesRegex(b.BuildError, 'contents differ'):
                    b.check_archive(*args)
                with self.assertRaisesRegex(b.BuildError, 'digest changed'):
                    b.check_archive(target, path, '0' * 64, 'windows')
                self.assertEqual(probe.call_count, 2)

    def test_tar_and_zip_keep_the_folder(self):
        with tempfile.TemporaryDirectory() as dist:
            target = Path(dist) / 'DesMou'
            tree(target, {'DesMou': ELF, '_internal/web/index.html': b'x', 'README.txt': b'r'})
            (target / 'DesMou').chmod(0o755)
            for os_name in ('linux', 'windows'):
                info = b.archive(target, Path(dist), os_name)
                path = Path(dist) / info['name']
                self.assertTrue(info['name'].startswith('DesMou-%s-%s-' % (b.version(), os_name)))
                self.assertEqual((Path(dist) / (info['name'] + '.sha256')).read_text().split(), [info['sha256'], info['name']])
                if os_name == 'linux':
                    with tarfile.open(path) as tar:
                        names = tar.getnames()
                        if sys.platform != 'win32':
                            self.assertTrue(tar.getmember('DesMou/DesMou').mode & 0o100)
                else:
                    with zipfile.ZipFile(path) as z:
                        names = z.namelist()
                self.assertIn('DesMou/_internal/web/index.html', names)
                self.assertIn('DesMou/README.txt', names)

    @unittest.skipIf(os.name == 'nt', 'the isolated check runs on Linux only')
    def test_isolation_script(self):
        script = b.isolation_script(Path('/tmp/a b/DesMou'), ['/usr/lib/python3.12'], ['/usr/bin/python3.12'], Path('/tmp/h'),
                                    Path('/tmp/c.json'), Path('/tmp/s.txt'), Path('/tmp/r'), Path('/tmp/w'))
        lines = script.splitlines()
        self.assertEqual(lines[:3], ['set -e', 'mount -t tmpfs tmpfs /usr/lib/python3.12', 'mount --bind /dev/null /usr/bin/python3.12'])
        self.assertIn('exit 3', lines[3])
        self.assertEqual(lines[4], "cd '/tmp/a b/DesMou'")
        self.assertTrue(lines[5].startswith('env -i HOME=/tmp/h PATH=/usr/bin:/bin') and lines[5].endswith('./DesMou --package-check'))
        self.assertTrue(lines[6].endswith('DESMOU_BROWSER=/tmp/w ./DesMou --smoke-browser'))
        self.assertNotIn('--smoke-browser', b.isolation_script(Path('/x'), [], [], Path('/h'), Path('/c'), None, None, None))

    @unittest.skipUnless(sys.platform.startswith('linux') and hasattr(os, 'geteuid') and os.geteuid() == 0
                         and b.shutil.which('unshare') and b.shutil.which('python3'), 'Linux root with unshare and python3')
    def test_isolation_refuses_when_a_python_still_runs(self):
        import subprocess
        script = b.isolation_script(Path('/tmp'), [], [], Path('/tmp'), Path('/tmp/none.json'), None, None, None)
        result = subprocess.run(['unshare', '--mount', '--propagation', 'private', 'sh', '-c', script],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 3)
        self.assertIn('a Python still runs', result.stderr)

    def test_wait_line(self):
        class Done:
            def poll(self): return 0
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'r.txt'
            path.write_text('x\n' + b.READY + '\n', encoding='utf-8')
            self.assertIsNotNone(b.wait_line(path, b.READY, Done(), 1))
            path.write_text('x\n', encoding='utf-8')
            self.assertIsNone(b.wait_line(path, b.READY, Done(), 1))


if __name__ == '__main__':
    unittest.main()
