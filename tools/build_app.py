"""Build DesMou as an executable for this computer's operating system (T014-A, USER D179 (d), D195).

    python -m pip install --only-binary=:all: --require-hashes -r tools/requirements-build.txt
    python tools/build_app.py              # build into dist/DesMou/
    python tools/build_app.py --measure    # and measure its start-up (a browser and a display)
    python tools/build_app.py --archive    # and write dist/DesMou-<version>-<os>-<arch>.zip or .tar.gz
    python tools/build_app.py --isolated dist/DesMou-<version>-linux-x64.tar.gz   # Linux: run it with no Python

Run it in the source folder, on each operating system for that system: PyInstaller does not
cross-build. Windows builds for Windows x64, macOS for the Mac's own architecture, Linux for
Linux x86_64 with the glibc of the build machine or newer. The result is one folder ("onedir":
nothing is unpacked at each start): dist/DesMou/ holds DesMou.exe (Windows), DesMou (Linux) or
DesMou.app (macOS), next to README.txt, LICENSE.txt (DesMou's MIT licence), THIRD_PARTY_NOTICES.txt, licenses/ and BUILD-INFO.json.

In the package: DesMou's code (desmou/), its interface files (web/), and the Python of the build
machine with the standard-library modules DesMou uses. Not in it: the PDF renderer (no PDF WASM
and no PDF Python package before a licence check; the packaged PDF viewer says so, and nothing
is installed into the package), tests, docs, fixtures, tools, and no data of anyone: the data
root stays in the account's application-data folder, as for a source checkout. Every native
binary of the build must be known to COMPONENTS (its component and licence) or the build stops;
GPL libraries (readline, gdbm) are refused. Unsigned: see README.txt (SmartScreen, Gatekeeper).
"""
import argparse
import ast
import glob
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import pkgutil
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PYINSTALLER = '6.22.3'
NAME = 'DesMou'
BUNDLE_ID = 'io.github.thanoszr.desmou'
READY = 'DesMou browser readiness confirmed'
# Not needed by DesMou; some are GPL (readline, gdbm) or LGPL (crypt, nis) libraries on Linux.
# The PDF packages stay out even when the build machine has them (T014-A: no PDF renderer).
EXCLUDES = ('tkinter', '_tkinter', 'turtle', 'turtledemo', 'idlelib', 'readline', 'curses', '_curses', '_curses_panel',
            'dbm', '_dbm', '_gdbm', 'crypt', '_crypt', 'nis', '_nis', 'spwd', 'ossaudiodev', 'unittest', 'test',
            'pydoc_data', 'ensurepip', 'venv', 'lib2to3', 'wasmtime', 'pypdfium2', 'PIL', 'pip', 'setuptools',
            'pkg_resources', 'PyInstaller')
FORBIDDEN = (re.compile(r'(^|/)pdfium\.wasm$'), re.compile(r'(^|/)pdfium-notices(/|$)'), re.compile(r'(^|/)pdf-runtime(/|$)'), re.compile(r'(^|/)model-runtime(/|$)'), re.compile(r'\.(sqlite3?|db|pem|key|pfx)$'),
             re.compile(r'(^|/)(private|outbox|backups|browser-profile|fixtures|tests|\.git)(/|$)'),
             re.compile(r'(^|/)(wasmtime|pypdfium2|PIL)(/|$)'))
# component: (name, licence, words that its licence text contains)
COMPONENTS = {
    'pyinstaller': ('PyInstaller bootloader', 'GPL-2.0-or-later WITH PyInstaller Bootloader exception', ('bootloader exception',)),
    'cpython': ('CPython: interpreter, standard library, extension modules', 'PSF-2.0', ('python software foundation license',)),
    'openssl': ('OpenSSL', 'Apache-2.0', ('openssl',)),
    'sqlite': ('SQLite', 'blessing (public domain)', ('sqlite',)),
    'libffi': ('libffi', 'MIT', ('libffi',)),
    'xz': ('XZ Utils (liblzma)', '0BSD / public domain', ('xz',)),
    'bzip2': ('bzip2 (libbz2)', 'bzip2-1.0.6', ('bzip2',)),
    'zlib': ('zlib', 'Zlib', ('zlib',)),
    'expat': ('Expat', 'MIT', ('expat',)),
    'mpdecimal': ('mpdecimal (libmpdec)', 'BSD-2-Clause', ('mpdecimal',)),
    'libuuid': ('libuuid (util-linux)', 'BSD-3-Clause', ('util-linux',)),
    'ncurses': ('ncurses (libtinfo)', 'X11', ('ncurses',)),
    'msvc': ('Microsoft Visual C++ runtime', 'Microsoft Distributable Code (redistributable)', ('microsoft distributable code',)),
}
PATTERNS = (  # matched against the lower-case file name; first match wins
    ('refused', r'^lib(readline|history|gdbm(_compat)?)[.-]'),
    ('pyinstaller', r'^desmou(\.exe)?$'),
    ('cpython', r'^(python3\d*\.dll|libpython3\.\d+.*|python3?|.*\.pyd|[a-z0-9_]+\.cpython-3\d+[a-z]*-.*\.so|[a-z0-9_]+\.abi3\.so)$'),
    ('openssl', r'^lib(crypto|ssl)([-.].*)?\.(so(\.\d+)*|dll|dylib)$'),
    ('sqlite', r'^(lib)?sqlite3.*\.(so(\.\d+)*|dll|dylib)$'),
    ('libffi', r'^libffi.*\.(so(\.\d+)*|dll|dylib)$'),
    ('xz', r'^liblzma.*\.(so(\.\d+)*|dll|dylib)$'),
    ('bzip2', r'^libbz2.*\.(so(\.\d+)*|dll|dylib)$'),
    ('zlib', r'^(libz\.(so(\.\d+)*|(\d+\.)*dylib)|zlib\d*\.dll)$'),
    ('expat', r'^libexpat.*\.(so(\.\d+)*|dll|dylib)$'),
    ('mpdecimal', r'^libmpdec.*\.(so(\.\d+)*|dll|dylib)$'),
    ('libuuid', r'^libuuid.*\.(so(\.\d+)*|dll|dylib)$'),
    ('ncurses', r'^lib(tinfo|ncursesw?).*\.(so(\.\d+)*|dylib)$'),
    ('msvc', r'^(vcruntime140(_1)?|msvcp140(_\d+)?|concrt140|ucrtbase|api-ms-win-.*)\.dll$'),
)
# Module that the package check imports -> the library it brings (in a file of its own, built
# into CPython, or from the operating system).
RUNTIME = {'ssl': 'openssl', 'sqlite3': 'sqlite', 'ctypes': 'libffi', 'lzma': 'xz', 'bz2': 'bzip2', 'zlib': 'zlib',
           'pyexpat': 'expat', '_decimal': 'mpdecimal', '_uuid': 'libuuid'}
def runtime_libraries(present, os_name):
    """Libraries named in the notices from the modules the package imports. `_uuid` uses
    libuuid on Linux only (Windows: the system's RPC runtime; macOS: libSystem)."""
    return sorted({RUNTIME[m] for m, ok in present.items() if ok and m in RUNTIME and (m != '_uuid' or os_name == 'linux')})


MAGIC = (b'\x7fELF', b'MZ', b'\xfe\xed\xfa\xce', b'\xfe\xed\xfa\xcf', b'\xce\xfa\xed\xfe', b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe')
SPEC = '''# Generated by tools/build_app.py for one build; not kept.
import json
a = Analysis([{entry!r}], pathex=[{root!r}], binaries=[], datas=[({web!r}, 'web')], hiddenimports={hidden!r},
             hookspath=[], runtime_hooks=[], excludes={excludes!r}, noarchive=False, optimize=0)
with open({binaries!r}, 'w', encoding='utf-8') as stream:
    json.dump([[dest, src] for dest, src, kind in a.binaries], stream)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name={name!r}, debug=False, strip=False, upx=False,
          console={console!r}, disable_windowed_traceback=False, argv_emulation=False, codesign_identity=None,
          entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name={name!r})
if {macos!r}:
    app = BUNDLE(coll, name={name!r} + '.app', icon=None, bundle_identifier={bundle!r}, version={version!r},
                 info_plist={{'NSHighResolutionCapable': True, 'LSMinimumSystemVersion': '11.0',
                              'CFBundleShortVersionString': {version!r}}})
'''


class BuildError(RuntimeError):
    """A refusal with a message for the person who builds."""


def system(platform_name=None):
    platform_name = platform_name or sys.platform
    if platform_name == 'win32':
        return 'windows'
    if platform_name == 'darwin':
        return 'macos'
    if platform_name.startswith('linux'):
        return 'linux'
    raise BuildError('DesMou is built on Windows, macOS or Linux only (this is %s)' % platform_name)


def arch(machine=None):
    machine = (machine or platform.machine()).lower()
    return {'amd64': 'x64', 'x86_64': 'x64', 'arm64': 'arm64', 'aarch64': 'arm64'}.get(machine, machine)


def version():
    tree = ast.parse((ROOT / 'desmou' / '__init__.py').read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == '__version__' for t in node.targets):
            return node.value.value
    raise BuildError('no __version__ in desmou/__init__.py')


def preflight(get_version=importlib.metadata.version):
    if sys.version_info < (3, 11):
        raise BuildError('Python 3.11 or newer is needed (pyproject.toml)')
    for part in ('run.py', 'desmou', 'web'):
        if not (ROOT / part).exists():
            raise BuildError('run this from a DesMou source folder (%s is missing)' % part)
    try:
        found = get_version('pyinstaller')
    except importlib.metadata.PackageNotFoundError:
        found = None
    if found != PYINSTALLER:
        raise BuildError('PyInstaller %s is needed (found %s). Install the pinned build tool:\n'
                         '  python -m pip install --only-binary=:all: --require-hashes -r tools/requirements-build.txt'
                         % (PYINSTALLER, found or 'none'))


# Scripts that DesMou runs with its own Python, never imports; a package has no Python to run
# them with (desmou.packaged), and the Linux worker would bring libseccomp (LGPL-2.1) along.
WORKERS = ('desmou.api.pdf_worker', 'desmou.api.pdf_wasm_worker')


def hidden_imports():
    """Every module of the desmou package (some are imported only inside functions), but WORKERS."""
    import desmou
    names = ['desmou'] + [m.name for m in pkgutil.walk_packages(desmou.__path__, 'desmou.')]
    return sorted(n for n in names if n not in WORKERS)


def spec_text(work, os_name):
    return SPEC.format(entry=str(ROOT / 'run.py'), root=str(ROOT), web=str(ROOT / 'web'), hidden=hidden_imports(),
                       excludes=list(EXCLUDES + WORKERS), binaries=str(work / 'binaries.json'), name=NAME,
                       console=os_name == 'linux', macos=os_name == 'macos', bundle=BUNDLE_ID, version=version())


def run_pyinstaller(work, os_name):
    """PyInstaller from a spec written here, into work/dist; returns the bundled binaries (dest, source)."""
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    spec = work / (NAME + '.spec')
    spec.write_text(spec_text(work, os_name), encoding='utf-8')
    command = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--log-level', 'WARN',
               '--distpath', str(work / 'dist'), '--workpath', str(work / 'build'), str(spec)]
    if subprocess.run(command, cwd=str(ROOT)).returncode:
        raise BuildError('PyInstaller failed (its messages are above)')
    return [tuple(x) for x in json.loads((work / 'binaries.json').read_text(encoding='utf-8'))]


def assemble(work, dist, os_name):
    """dist/DesMou/ with the onedir folder (Windows, Linux) or DesMou.app (macOS) in it."""
    target = dist / NAME
    if target.exists():
        shutil.rmtree(target)
    dist.mkdir(parents=True, exist_ok=True)
    if os_name == 'macos':
        target.mkdir()
        shutil.move(str(work / 'dist' / (NAME + '.app')), str(target / (NAME + '.app')))
    else:
        shutil.move(str(work / 'dist' / NAME), str(target))
    return target


def executable(target, os_name):
    if os_name == 'windows':
        return target / (NAME + '.exe')
    if os_name == 'macos':
        return target / (NAME + '.app') / 'Contents' / 'MacOS' / NAME
    return target / NAME


def files(target):
    """(relative POSIX path, Path) of every file and link under target, links not followed."""
    out = []
    for base, dirs, names in os.walk(target):
        for name in sorted(dirs + names):
            path = Path(base) / name
            if path.is_symlink() or path.is_file():
                out.append((path.relative_to(target).as_posix(), path))
    return sorted(out)


def native(path):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open('rb') as stream:
        head = stream.read(4)
    return any(head.startswith(m) for m in MAGIC)


def component(name):
    lower = name.lower()
    for key, pattern in PATTERNS:
        if re.match(pattern, lower):
            return key
    return None


def audit(target):
    """Forbidden files, and the component of every native binary; raises on anything unknown."""
    listing = files(target)
    forbidden = [rel for rel, _ in listing if any(p.search(rel) for p in FORBIDDEN)]
    found, unknown, refused = {}, [], []
    for rel, path in listing:
        if not native(path):
            continue
        key = component(path.name)
        if key is None:
            unknown.append(rel)
        elif key == 'refused':
            refused.append(rel)
        else:
            found.setdefault(key, []).append(path.name)
    problems = []
    if forbidden:
        problems.append('files that must not be in a package: ' + ', '.join(forbidden))
    if refused:
        problems.append('GPL libraries (refused): ' + ', '.join(refused))
    if unknown:
        problems.append('native binaries with no recorded component and licence (add them to COMPONENTS '
                        'after checking their licence): ' + ', '.join(unknown))
    if problems:
        raise BuildError('; '.join(problems))
    return {key: sorted(set(names)) for key, names in sorted(found.items())}


def size(target):
    listing = files(target)
    return {'files': len(listing), 'bytes': sum(p.lstat().st_size for _, p in listing)}


# --- licence texts, collected from the build machine (nothing is downloaded) ---

def python_licence():
    version_dir = 'python%d.%d' % sys.version_info[:2]
    for base in {Path(sys.base_prefix), Path(sys.prefix)}:
        for candidate in (base / 'LICENSE.txt', base / 'lib' / version_dir / 'LICENSE.txt', base / 'Lib' / 'LICENSE.txt'):
            if candidate.is_file():
                return candidate
    return None


def pyinstaller_licence():
    try:
        files = importlib.metadata.distribution('pyinstaller').files or ()
    except importlib.metadata.PackageNotFoundError:
        return None
    for item in files:
        if item.name == 'COPYING.txt':
            return Path(item.locate())
    return None


def ported_notice():
    """The MIT notice of the code ported into desmou/documents/latex.py (D101); bytecode drops comments."""
    doc = ast.get_docstring(ast.parse((ROOT / 'desmou' / 'documents' / 'latex.py').read_text(encoding='utf-8')))
    start = doc.index('MIT License.')
    end = doc.index('THE SOFTWARE.', start) + len('THE SOFTWARE.')
    return ('desmou/documents/latex.py of DesMou contains a ported, changed subset of compile.py of\n'
            'ThanosZr/ntua-ece-thesis-template at commit 1d9012af5b38a74912de7bbb457df0c6ead85eb9.\n'
            'Original notice of that repository:\n\n' + ' '.join(doc[start:end].split()) + '\n')


def dpkg_package(source, run=subprocess.run):
    real = os.path.realpath(source)
    tries = [real]
    if real.startswith('/usr/lib/'):
        tries.append(real[4:])  # merged /usr: dpkg may know /lib/...
    for path in tries:
        try:
            result = run(['dpkg', '-S', path], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return None
        if result.returncode == 0 and ':' in result.stdout:
            return result.stdout.split(':', 1)[0].split(',')[0].strip()
    return None


def homebrew_formula(source):
    """(formula, its Cellar folder) of a Homebrew library, or None."""
    match = re.search(r'^(.*/Cellar/([^/]+)/[^/]+)/', os.path.realpath(source))
    return (match.group(2), Path(match.group(1))) if match else None


def licence_texts(binaries, os_name, out_dir, run=subprocess.run):
    """Copy the licence texts the build machine has for the bundled binaries into out_dir.

    Python's own LICENSE.txt and PyInstaller's COPYING.txt always; on Linux the Debian
    copyright file of each system package a binary came from; on macOS the LICENSE/COPYING
    files of each Homebrew formula. Returns {file name: text} of what was written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = {}

    def put(name, text):
        (out_dir / name).write_text(text, encoding='utf-8', newline='\n')
        written[name] = text

    licence = python_licence()
    if licence is None:
        raise BuildError("the build interpreter's LICENSE.txt was not found")
    put('Python-LICENSE.txt', licence.read_text(encoding='utf-8', errors='replace'))
    copying = pyinstaller_licence()
    if copying is None:
        raise BuildError("PyInstaller's COPYING.txt was not found")
    put('PyInstaller-COPYING.txt', copying.read_text(encoding='utf-8', errors='replace'))
    put('ntua-ece-thesis-template-MIT.txt', ported_notice())
    sources = sorted({src for _, src in binaries})
    if os_name == 'linux' and shutil.which('dpkg'):
        for package in sorted({p for p in (dpkg_package(s, run) for s in sources) if p}):
            copyright_file = Path('/usr/share/doc') / package / 'copyright'
            if copyright_file.is_file():
                put('debian-%s.copyright.txt' % package, copyright_file.read_text(encoding='utf-8', errors='replace'))
    if os_name == 'macos':
        for formula, cellar in sorted({f for f in (homebrew_formula(s) for s in sources) if f}):
            for item in sorted(cellar.glob('*')):
                if re.match(r'(?i)^(license|licence|copying|notice)', item.name) and item.is_file():
                    put('homebrew-%s-%s.txt' % (formula, item.name.split('.')[0]), item.read_text(encoding='utf-8', errors='replace'))
    return written


def missing_texts(components, texts):
    corpus = '\n'.join(texts.values()).lower()
    return sorted(key for key in components if not any(word in corpus for word in COMPONENTS[key][2]))


def notices(components, runtime, texts, missing):
    lines = ['DesMou %s - notices for the software in this package' % version(), '=' * 60, '',
             'DesMou itself: the MIT licence (LICENSE.txt in this folder; USER D215). This build is',
             'for testing and is not a release (unsigned).', '',
             'Native files in this package, by component, with their licences:', '']
    for key, names in components.items():
        name, spdx, _ = COMPONENTS[key]
        lines.append('- %s: %s' % (name, spdx))
        lines.append('  files: ' + ', '.join(names))
    lines += ['', 'Libraries used by the Python modules of this package (built into the files above, in',
              'files of their own, or provided by the operating system), with their licences:', '']
    for key in runtime:
        name, spdx, _ = COMPONENTS[key]
        lines.append('- %s: %s (Python module %s)' % (name, spdx, ', '.join(m for m, k in RUNTIME.items() if k == key)))
    lines += ['', 'CPython also incorporates software under other licences (for example HACL*, libmpdec,',
              'Expat, mimalloc): https://docs.python.org/%d.%d/license.html lists them with their texts.' % sys.version_info[:2],
              '', 'Licence texts copied from the build machine into licenses/:', '']
    lines += ['- ' + name for name in sorted(texts)]
    if missing:
        lines += ['', 'No licence text was found on the build machine for: ' + ', '.join(COMPONENTS[k][0] for k in missing) + '.',
                  'Their licence is named above; the texts must be added before any release.']
    lines += ['', 'Not in this package: the PDF renderer (pdfium.wasm, wasmtime, pypdfium2), KaTeX and the',
              'NTUA ECE thesis template. DesMou fetches KaTeX and the template only when you press their',
              '"Install" button, into your own data folder.', '']
    return '\n'.join(lines)


def built_for(os_name):
    """What the build runs on, in words (the machine's architecture; on Linux its glibc or newer)."""
    if os_name == 'linux':
        libc, libc_version = platform.libc_ver()
        return 'Linux %s, %s %s or newer' % (arch(), libc or 'glibc', libc_version or '?')
    if os_name == 'macos':
        return 'macOS 11 or newer on %s' % ('Apple silicon (arm64)' if arch() == 'arm64' else 'Intel (x64)')
    return 'Windows 10 or 11, %s' % arch()


def readme(os_name, commit):
    text = (ROOT / 'tools' / 'package_readme.txt').read_text(encoding='utf-8')
    for key, value in (('{version}', version()), ('{commit}', commit or 'unknown'), ('{built_for}', built_for(os_name)),
                       ('{system}', {'windows': 'Windows', 'macos': 'macOS', 'linux': 'Linux'}[os_name])):
        text = text.replace(key, value)
    return text


def git_state():
    try:
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=str(ROOT), capture_output=True, text=True, timeout=30)
        dirty = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=str(ROOT),
                               capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None, None
    if commit.returncode:
        return None, None
    return commit.stdout.strip(), bool(dirty.stdout.strip()) if dirty.returncode == 0 else None


# --- checks of the built package ---

def wait_line(path, wanted, process, timeout):
    """Seconds from now until `wanted` is a line of the file at path, or None (timeout or exit)."""
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        try:
            if wanted in path.read_text(encoding='utf-8', errors='replace').splitlines():
                return time.perf_counter()
        except OSError:
            pass
        if process.poll() is not None:
            try:
                return time.perf_counter() if wanted in path.read_text(encoding='utf-8', errors='replace').splitlines() else None
            except OSError:
                return None
        time.sleep(.005)
    return None


def start_once(command, scratch, packaged):
    """One --smoke-browser start with a fresh data root; ready = the readiness line written."""
    scratch.mkdir(parents=True)
    (scratch / 'root').mkdir()
    report = scratch / 'report.txt'
    report.write_text('', encoding='utf-8')
    env = dict(os.environ, DESMOU_SMOKE_DATA_ROOT=str(scratch / 'root'), DESMOU_STARTUP_PROFILE='1')
    env.pop('PYTHONPATH', None)
    if packaged:
        env['DESMOU_REPORT_FILE'] = str(report)
        stdout = subprocess.DEVNULL
    else:
        stdout = report.open('w', encoding='utf-8')
    start = time.perf_counter()
    try:
        process = subprocess.Popen(command + ['--smoke-browser'], cwd=str(scratch if packaged else ROOT), env=env,
                                   stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.DEVNULL)
    finally:
        if stdout is not subprocess.DEVNULL:
            stdout.close()
    try:
        ready = wait_line(report, READY, process, 60)
        code = process.wait(timeout=40)
        end = time.perf_counter()
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    phases, profile, lines = None, {}, []
    for line in report.read_text(encoding='utf-8', errors='replace').splitlines():
        if line.startswith('{"launch_phases_ms"'):
            profile = json.loads(line)
            phases = profile['launch_phases_ms']
        elif line.strip():
            lines.append(line[:200])
    if ready is None or code != 0:
        # DesMou's own lines only (a fresh, empty data root): the launcher's message and the
        # redacted failure category of its startup profile.
        return {'ok': False, 'exit': code, 'ready_seen': ready is not None, 'failure': profile.get('failure'),
                'bootstrap': profile.get('bootstrap'), 'lines': lines[-5:], 'phases_ms': phases}
    return {'ok': True, 'ready_ms': round((ready-start)*1000, 1), 'lifetime_ms': round((end-start)*1000, 1),
            'phases_ms': phases}


def summary(samples):
    values = sorted(s['ready_ms'] for s in samples if s['ok'])
    if not values:
        return {'samples': len(samples), 'ok': 0}
    return {'samples': len(samples), 'ok': len(values), 'first_ms': next(s['ready_ms'] for s in samples if s['ok']),
            'p50_ms': values[len(values)//2], 'max_ms': values[-1], 'min_ms': values[0]}


def measure_start(exe, samples, scratch):
    """Alternating package and source starts on this computer, same browser, fresh data roots.

    One source start comes first and is not counted: the browser's first start on a machine
    (its own caches) took 8.7 s on the Linux runner and would fall on whichever came first."""
    warmup = start_once([sys.executable, '-u', 'run.py'], scratch / 'warmup', False)
    package, source = [], []
    for i in range(samples):
        package.append(start_once([str(exe)], scratch / ('package-%d' % i), True))
        source.append(start_once([sys.executable, '-u', 'run.py'], scratch / ('source-%d' % i), False))
    return {'package': summary(package), 'source': summary(source), 'package_samples': package, 'source_samples': source,
            'warmup_ms': warmup.get('ready_ms')}


def package_check(exe, scratch, *, clean=False):
    scratch.mkdir(parents=True, exist_ok=True)
    report = scratch / 'package-check.json'
    env = dict(os.environ, DESMOU_REPORT_FILE=str(report))
    if clean:
        for name in list(env):
            if name.startswith(('PYTHON', 'VIRTUAL_ENV', 'CONDA_', '_PYI_')):
                del env[name]
        env.update(HOME=str(scratch), USERPROFILE=str(scratch), PATH=str(scratch),
                   APPDATA=str(scratch), LOCALAPPDATA=str(scratch), XDG_DATA_HOME=str(scratch))
    start = time.perf_counter()
    code = subprocess.run([str(exe), '--package-check'], cwd=str(scratch), env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120).returncode
    elapsed = round((time.perf_counter()-start)*1000, 1)
    try:
        result = json.loads(report.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise BuildError('the package check wrote no report (exit %s)' % code)
    result['exit'], result['wall_ms'] = code, elapsed
    return result


def check_archive(target, archive_path, digest, os_name):
    """Check only a freshly built archive, moved away from the build and source trees."""
    with archive_path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
            raise BuildError('archive digest changed')
    with tempfile.TemporaryDirectory(prefix='dm-check-') as tmp:
        root = Path(tmp).resolve()
        dest = root / 'New install'
        dest.mkdir()
        if os_name == 'linux':
            with tarfile.open(archive_path) as tar:
                tar.extractall(dest, filter='data')
        elif os_name == 'macos':
            if subprocess.run(['ditto', '-x', '-k', str(archive_path), str(dest)], timeout=120).returncode:
                raise BuildError('ditto extraction failed')
        else:
            with zipfile.ZipFile(archive_path) as zipped:
                zipped.extractall(dest)
        installed = dest / NAME
        # Compare actual file contents, including media, notices and transitive libraries.
        def manifest(folder):
            entries = {}
            for name, path in files(folder):
                if path.is_symlink():
                    entries[name] = ('link', os.readlink(path))
                else:
                    with path.open('rb') as stream:
                        entries[name] = ('file', hashlib.file_digest(stream, 'sha256').digest())
            return entries

        original = manifest(target)
        if not original or original != manifest(installed):
            raise BuildError('archive contents differ from the build')
        result = package_check(executable(installed, os_name), root / 'profile', clean=True)
        if not (result.get('ok') and result.get('packaged') and result.get('exit') == 0):
            raise BuildError('extracted package check failed')
        return {'files_verified': len(original), 'clean_profile': True, 'check_ms': result['wall_ms']}


def codesign(target):
    app = target / (NAME + '.app')
    verify = subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], capture_output=True, text=True, timeout=120)
    info = subprocess.run(['codesign', '-dv', str(app)], capture_output=True, text=True, timeout=60)
    signature = re.search(r'^Signature=(.+)$', info.stderr, re.M)
    # Gatekeeper's verdict on this Mac (expected: rejected, since the app is not notarized).
    assess = subprocess.run(['spctl', '--assess', '--type', 'execute', str(app)], capture_output=True, text=True, timeout=120)
    return {'verify': 'ok' if verify.returncode == 0 else 'failed', 'signature': signature.group(1) if signature else None,
            'gatekeeper': 'accepted' if assess.returncode == 0 else 'rejected'}


def archive(target, dist, os_name):
    base = '%s-%s-%s-%s' % (NAME, version(), os_name, arch())
    if os_name == 'linux':
        path = dist / (base + '.tar.gz')
        with tarfile.open(path, 'w:gz') as tar:
            tar.add(str(target), arcname=NAME)
    elif os_name == 'macos':
        path = dist / (base + '.zip')
        # ditto keeps the .app's symbolic links and signature, which zipfile would not.
        if subprocess.run(['ditto', '-c', '-k', '--sequesterRsrc', '--keepParent', str(target), str(path)]).returncode:
            raise BuildError('ditto failed')
    else:
        path = dist / (base + '.zip')
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for rel, item in files(target):
                z.write(item, NAME + '/' + rel)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (dist / (path.name + '.sha256')).write_text('%s  %s\n' % (digest, path.name), encoding='utf-8')
    return {'name': path.name, 'bytes': path.stat().st_size, 'sha256': digest}


# Every place a Python could be found on a Linux runner or desktop (directories, then files).
HIDE_DIRS = ('/usr/lib/python3*', '/usr/lib64/python3*', '/usr/local/lib/python3*', '/opt/hostedtoolcache', '/opt/python*')
HIDE_FILES = ('/usr/bin/python*', '/usr/local/bin/python*', '/bin/python*', '/usr/lib/*/libpython3*', '/usr/lib64/libpython3*',
              '/usr/local/lib/libpython3*')


def isolation_script(app_dir, hide_dirs, hide_files, home, check_report, smoke_report, smoke_root, browser):
    """Shell commands run in a new mount namespace: hide every Python, prove none runs, then run
    the extracted package's check and one window start with an empty environment."""
    q = shlex.quote
    lines = ['set -e']
    lines += ['mount -t tmpfs tmpfs %s' % q(d) for d in hide_dirs]
    lines += ['mount --bind /dev/null %s' % q(f) for f in hide_files]
    lines += ['for p in python3 python; do if command -v "$p" >/dev/null 2>&1 && "$p" -c 0 >/dev/null 2>&1; then '
              'echo "a Python still runs: $p" >&2; exit 3; fi; done',
              'cd %s' % q(str(app_dir))]
    base = 'env -i HOME=%s PATH=/usr/bin:/bin DISPLAY="${DISPLAY:-}" XAUTHORITY="${XAUTHORITY:-}"' % q(str(home))
    lines.append('%s DESMOU_REPORT_FILE=%s ./%s --package-check' % (base, q(str(check_report)), NAME))
    if smoke_report is not None:
        lines.append('%s DESMOU_REPORT_FILE=%s DESMOU_SMOKE_DATA_ROOT=%s DESMOU_BROWSER=%s ./%s --smoke-browser'
                     % (base, q(str(smoke_report)), q(str(smoke_root)), q(str(browser)), NAME))
    return '\n'.join(lines) + '\n'


def isolated_check(archive_path, smoke=True):
    """Linux: the extracted archive run where no Python can be found (a mount namespace, as root
    or in a user namespace). The browser runs through a test-only wrapper with --no-sandbox,
    because Chromium refuses to run as (namespace) root without it."""
    if system() != 'linux':
        raise BuildError('--isolated runs on Linux only')
    browser = shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser')
    if smoke and not browser:
        raise BuildError('no Chromium browser for the isolated start')
    with tempfile.TemporaryDirectory(prefix='desmou-isolated-') as scratch:
        scratch = Path(scratch)
        with tarfile.open(archive_path) as tar:
            tar.extractall(scratch / 'x', filter='data')
        app_dir = scratch / 'x' / NAME
        if not (app_dir / NAME).is_file():
            raise BuildError('the archive has no %s/%s' % (NAME, NAME))
        hide_dirs = sorted({d for pattern in HIDE_DIRS for d in glob.glob(pattern) if os.path.isdir(d) and not os.path.islink(d)})
        # Real files only (a link is hidden with its target), and none inside a hidden directory.
        inside = lambda f: any(f == d or f.startswith(d.rstrip('/') + '/') for d in hide_dirs)
        hide_files = sorted({os.path.realpath(f) for pattern in HIDE_FILES for f in glob.glob(pattern) if os.path.isfile(f)}
                            - {f for f in map(os.path.realpath, (g for p in HIDE_FILES for g in glob.glob(p))) if inside(f)})
        for name in ('home', 'root'):
            (scratch / name).mkdir()
        wrapper = scratch / 'chromium-no-sandbox'
        wrapper.write_text('#!/bin/sh\nexec %s --no-sandbox "$@"\n' % shlex.quote(browser or '/bin/false'), encoding='utf-8')
        wrapper.chmod(0o755)
        os.chmod(scratch, 0o755)
        reports = scratch / 'check.json', scratch / 'smoke.txt'
        for report in reports:
            report.write_text('', encoding='utf-8')
        script = isolation_script(app_dir, hide_dirs, hide_files, scratch / 'home', reports[0],
                                  reports[1] if smoke else None, scratch / 'root', wrapper)
        prefix = ['unshare', '--mount', '--propagation', 'private'] if os.geteuid() == 0 else \
            ['unshare', '--user', '--map-root-user', '--mount', '--propagation', 'private']
        start = time.perf_counter()
        result = subprocess.run(prefix + ['sh', '-c', script], capture_output=True, text=True, timeout=180)
        wall = round((time.perf_counter() - start) * 1000, 1)
        try:
            check = json.loads(reports[0].read_text(encoding='utf-8'))
        except ValueError:
            raise BuildError('isolated check: no package-check report (exit %d): %s' % (result.returncode, result.stderr[-500:]))
        lines = reports[1].read_text(encoding='utf-8', errors='replace').splitlines()
        out = {'archive': Path(archive_path).name, 'exit': result.returncode, 'wall_ms': wall,
               'hidden_python_dirs': len(hide_dirs), 'hidden_python_files': len(hide_files),
               'package_check_ok': bool(check.get('ok') and check.get('packaged')), 'package_check': check,
               'smoke': None if not smoke else READY in lines}
        if result.returncode or not out['package_check_ok'] or (smoke and not out['smoke']):
            raise BuildError('isolated check failed: ' + json.dumps({k: out[k] for k in out if k != 'package_check'})
                             + ' ' + result.stderr[-500:])
        return out


def build(dist, measure=False, do_archive=False, samples=5):
    os_name = system()
    preflight()
    work = ROOT / 'build' / 'package'
    started = time.perf_counter()
    binaries = run_pyinstaller(work, os_name)
    target = assemble(work, dist, os_name)
    build_s = round(time.perf_counter() - started, 1)
    components = audit(target)
    exe = executable(target, os_name)
    # Resolved scratch paths: on macOS the temporary folder is under /var, a symbolic link, and
    # DesMou refuses a data root with a linked parent (desmou.sync.PublicCache, by design; D197).
    with tempfile.TemporaryDirectory(prefix='desmou-package-check-') as scratch:
        check = package_check(exe, Path(scratch).resolve())  # offline, no window: always
    if not (check.get('ok') and check.get('packaged') and check.get('exit') == 0):
        raise BuildError('the package check failed: ' + json.dumps(check, sort_keys=True))
    runtime = runtime_libraries(check.get('runtime', {}), os_name)
    texts = licence_texts(binaries, os_name, target / 'licenses')
    missing = missing_texts(sorted(set(components) | set(runtime)), texts)
    if missing:
        print('DesMou build: no licence text on this machine for: %s (named in THIRD_PARTY_NOTICES.txt; '
              'needed before any release)' % ', '.join(missing), file=sys.stderr)
    (target / 'THIRD_PARTY_NOTICES.txt').write_text(notices(components, runtime, texts, missing), encoding='utf-8', newline='\n')
    commit, dirty = git_state()
    (target / 'README.txt').write_text(readme(os_name, commit), encoding='utf-8', newline='\n')
    (target / 'LICENSE.txt').write_text((ROOT / 'LICENSE').read_text(encoding='utf-8'), encoding='utf-8', newline='\n')  # USER D215: MIT
    info = {'desmou': version(), 'commit': commit, 'dirty': dirty, 'os': os_name, 'arch': arch(),
            'python': platform.python_version(), 'pyinstaller': PYINSTALLER, 'built_for': built_for(os_name),
            'built_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'build_s': build_s,
            'app': size(target), 'components': components, 'runtime_libraries': runtime, 'licence_texts': sorted(texts),
            'licence_texts_missing': missing, 'excluded_modules': list(EXCLUDES + WORKERS),
            'pdf_renderer': 'not included (T014-A)', 'package_check': check}
    if os_name == 'macos':
        info['codesign'] = codesign(target)
    if measure:
        with tempfile.TemporaryDirectory(prefix='desmou-package-start-') as scratch:
            info['startup'] = measure_start(exe, samples, Path(scratch).resolve())
        failed = [x for x in info['startup']['package_samples'] if not x['ok']]
        if failed:
            info['failure'] = 'start-up'
            (dist / 'build-report.json').write_text(json.dumps(info, indent=1, sort_keys=True) + '\n', encoding='utf-8')
            raise BuildError('the packaged DesMou did not start every time (%d of %d failed); first failure: %s; source: %s'
                             % (len(failed), samples, json.dumps(failed[0], sort_keys=True), json.dumps(info['startup']['source'])))
    (target / 'BUILD-INFO.json').write_text(json.dumps(info, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    info['app'] = size(target)  # with the files written above
    if do_archive:
        info['archive'] = archive(target, dist, os_name)
        bundle = info['archive']
        bundle['extracted'] = check_archive(target, dist / bundle['name'], bundle['sha256'], os_name)
    (dist / 'build-report.json').write_text(json.dumps(info, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return info


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--dist', default=str(ROOT / 'dist'), help='output folder (default: dist/ in the source folder)')
    parser.add_argument('--measure', action='store_true',
                        help='measure start-up of the package and of the source (needs a Chromium browser and a display)')
    parser.add_argument('--samples', type=int, default=5, help='start-up samples of each (default 5)')
    parser.add_argument('--archive', action='store_true', help='also write the .zip (Windows, macOS) or .tar.gz (Linux) and its SHA-256')
    parser.add_argument('--isolated', metavar='ARCHIVE', help='Linux, no build: extract ARCHIVE and run its check and one start '
                        'where no Python can be found (a mount namespace; root or user namespaces)')
    args = parser.parse_args(argv)
    if not 1 <= args.samples <= 50:
        parser.error('--samples must be 1 to 50')
    if args.isolated:
        try:
            out = isolated_check(Path(args.isolated).resolve())
        except BuildError as error:
            print('DesMou build: %s' % error, file=sys.stderr)
            return 1
        report = Path(args.dist).resolve() / 'isolated-report.json'
        report.write_text(json.dumps(out, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        print(json.dumps({k: out[k] for k in out if k != 'package_check'}, indent=1, sort_keys=True))
        return 0
    try:
        info = build(Path(args.dist).resolve(), args.measure, args.archive, args.samples)
    except BuildError as error:
        print('DesMou build: %s' % error, file=sys.stderr)
        return 1
    short = {k: info[k] for k in ('desmou', 'os', 'arch', 'app', 'components', 'runtime_libraries', 'licence_texts_missing')}
    short['package_check'] = {k: info['package_check'][k] for k in ('ok', 'tls', 'pdf_renderer_missing', 'sqlite')}
    for key in ('archive', 'codesign'):
        if key in info:
            short[key] = info[key]
    short['licence_texts'] = info['licence_texts']
    if 'startup' in info:
        short['startup'] = {k: info['startup'][k] for k in ('package', 'source', 'warmup_ms')}
        short['startup']['ready_ms'] = {k: [x.get('ready_ms') for x in info['startup'][k + '_samples']] for k in ('package', 'source')}
        short['startup']['lifetime_ms'] = {k: [x.get('lifetime_ms') for x in info['startup'][k + '_samples']] for k in ('package', 'source')}
        # The launcher's own phases (redacted timings) of every sample, to see where time goes.
        short['startup']['phases_ms'] = {k: [x.get('phases_ms') for x in info['startup'][k + '_samples']] for k in ('package', 'source')}
    print(json.dumps(short, indent=1, sort_keys=True))
    print('Built %s' % executable(Path(args.dist).resolve() / NAME, system()))
    return 0


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
