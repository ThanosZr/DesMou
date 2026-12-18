"""The PDF renderer's Python packages, installed from inside DesMou (USER D230, D231).

`requirements-pdf.txt` pins the `pdf` extra with the SHA-256 of every wheel
(tools/pdf_runtime_pin.py). The PDF viewer's "Install the PDF renderer" button runs, on the
person's click only, as a cancellable job of the scheduler:

    <the Python that runs DesMou> -m pip install --require-hashes --only-binary=:all: --no-deps
        --target <temporary folder> -r requirements-pdf.txt

then checks the installed versions and moves the folder into `desmou/api/pdf-runtime/<tag>`
(beside the pinned pdfium.wasm; git-ignored; never in a package). Wheels only, so nothing is
built or run while installing; the person's Python environment is not changed; it is always
the Python that runs DesMou, not another one on PATH.

The workers run with `python -I`, which ignores the user's site-packages and PYTHONPATH, so the
host tells them where the packages are (`DESMOU_PDF_PATH`): this folder, or the folder of a
package installed outside the isolated path (`pip install --user`, D230 (1)).
"""
import importlib.metadata
import os
from pathlib import Path
import re
import shutil
import site
import subprocess
import sys
import sysconfig
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
REQUIREMENTS = ROOT / 'requirements-pdf.txt'
BASE = Path(__file__).resolve().parent / 'pdf-runtime'
ENV = 'DESMOU_PDF_PATH'
# The `pdf` extra (pyproject.toml); tests check that the three agree.
PINS = {'linux': {'pypdfium2': '5.8.0', 'pillow': '12.3.0'}, 'win32': {'wasmtime': '51.0.0'}, 'darwin': {'wasmtime': '51.0.0'}}
MAX_LOG = 64 * 1024
# What a failed pip said, in categories only (the page names what to do; never pip's text).
FAILURES = (('pip', re.compile(r'No module named pip')),
            ('network', re.compile(r'NewConnectionError|Max retries|ConnectionError|Temporary failure|timed out|'
                                   r'SSLError|ProxyError|Name or service not known|getaddrinfo', re.I)),
            ('hash', re.compile(r'DO NOT MATCH THE HASHES|Hashes are required|hash mismatch', re.I)),
            ('wheel', re.compile(r'No matching distribution|Could not find a version|is not a supported wheel', re.I)),
            ('space', re.compile(r'No space left|Errno 28', re.I)),
            ('permission', re.compile(r'Permission denied|Access is denied|Errno 13', re.I)))


def normal(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def tag():
    """One folder per Python version and platform (Pillow's wheels are per CPython version)."""
    return re.sub(r'[^a-z0-9]+', '-', f'{sys.implementation.cache_tag}-{sysconfig.get_platform()}'.lower()).strip('-')


def folder(base=None):
    return (BASE if base is None else Path(base)) / tag()


def pins(platform=None):
    return PINS.get(sys.platform if platform is None else platform, {})


def installed(path, platform=None, want=None):
    """Exactly the pinned versions in `path` (a folder pip installed with --target); `want`
    (name -> version) for another set than the PDF renderer's (desmou/model_runtime.py)."""
    want = want or pins(platform)
    if not want or not Path(path).is_dir():
        return False
    found = {}
    for dist in importlib.metadata.distributions(path=[str(path)]):
        name = dist.metadata['Name']
        if name:
            found.setdefault(normal(name), dist.version)
    return all(found.get(name) == version for name, version in want.items())


def ready(platform=None, base=None):
    return installed(folder(base), platform)


def isolated_path():
    """The site folders a `python -I` worker of this interpreter has on its path."""
    paths = set()
    for path in [*site.getsitepackages(), sysconfig.get_paths()['purelib'], sysconfig.get_paths()['platlib']]:
        try:
            paths.add(Path(path).resolve())
        except OSError:
            pass
    return paths


def worker_path(platform=None, base=None, distribution=None, isolated=None):
    """The folders to put on a worker's path (`DESMOU_PDF_PATH`), in order: DesMou's own folder
    when it holds the pinned packages; otherwise the folders of the packages found by this
    Python that a `python -I` worker would not see (the user's site-packages). Reads package
    metadata only; imports nothing."""
    if ready(platform, base):
        return [str(folder(base))]
    distribution = distribution or importlib.metadata.distribution
    isolated = isolated_path() if isolated is None else isolated
    extra = []
    for name in pins(platform):
        try:
            where = Path(distribution(name).locate_file('')).resolve()
        except (importlib.metadata.PackageNotFoundError, OSError, TypeError):
            continue
        if where not in isolated and str(where) not in extra:
            extra.append(str(where))
    return extra


def worker_env(env, platform=None, base=None):
    """Provide the package path and the Windows architecture to the isolated PDF worker."""
    # Wasmtime uses platform.machine(). A stripped Windows environment can
    # return an empty machine when WMI is unavailable. Use the Python build
    # that will run the worker, without forwarding the host environment.
    if (sys.platform if platform is None else platform) == 'win32':
        arch = {'win-amd64': 'AMD64', 'win-arm64': 'ARM64'}.get(sysconfig.get_platform())
        if arch:
            env['PROCESSOR_ARCHITECTURE'] = arch
    paths = worker_path(platform, base)
    if paths:
        env[ENV] = os.pathsep.join(paths)
    return env


def classify(log):
    for name, pattern in FAILURES:
        if pattern.search(log):
            return name
    return 'pip_failed'


def command(target, python=None, requirements=None):
    return [python or sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input',
            '--no-color', '--require-hashes', '--only-binary=:all:', '--no-deps', '--target', str(target),
            '-r', str(REQUIREMENTS if requirements is None else requirements)]


def pip_env(environ=None):
    """The person's environment (their proxy, their index or mirror: the hashes still decide), less
    the settings that would send the install somewhere else or refuse it."""
    env = dict(os.environ if environ is None else environ)
    for key in ('PIP_USER', 'PIP_TARGET', 'PIP_PREFIX', 'PIP_ROOT', 'PIP_REQUIRE_VIRTUALENV', 'PIP_NO_DEPS',
                'PIP_ONLY_BINARY', 'PIP_NO_BINARY', 'PYTHONPATH', 'PYTHONHOME'):
        env.pop(key, None)
    env['PYTHONUTF8'] = '1'
    return env


def install(checkpoint=lambda progress=None: None, base=None, run=subprocess.Popen, python=None,
            requirements=None, platform=None, poll=0.2, want=None):
    """Install the pinned packages into DesMou's folder; returns the folder's tag, or raises
    `RuntimeError(category)` (pip, hash, wheel, network, space, permission, pip_failed, versions)
    after removing everything it wrote. `checkpoint` raises InterruptedError on cancel/timeout."""
    if not (want or pins(platform)):
        raise RuntimeError('platform')
    final = folder(base)
    final.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='.install-', dir=final.parent))
    try:
        target = work / 'site'
        with open(work / 'pip.log', 'w+b') as log:
            process = run(command(target, python, requirements), stdin=subprocess.DEVNULL, stdout=log,
                          stderr=subprocess.STDOUT, env=pip_env(), cwd=str(work))
            try:
                progress, started = 5, time.monotonic()
                while process.poll() is None:
                    progress = min(85, 5 + int((time.monotonic() - started) * 3))
                    checkpoint(progress)
                    time.sleep(poll)
            except BaseException:
                process.kill()
                process.wait()
                raise
            if process.returncode:
                log.seek(max(0, log.seek(0, os.SEEK_END) - MAX_LOG))
                raise RuntimeError(classify(log.read(MAX_LOG).decode('utf-8', 'replace')))
        checkpoint(90)
        if not installed(target, platform, want):
            raise RuntimeError('versions')
        old = final.with_name(final.name + '.old')
        shutil.rmtree(old, ignore_errors=True)
        if final.exists():
            final.replace(old)
        target.replace(final)
        shutil.rmtree(old, ignore_errors=True)
        checkpoint(95)
        return final.name
    finally:
        shutil.rmtree(work, ignore_errors=True)


def install_job(payload, ctx):
    """Scheduler handler of the PDF viewer's install button (USER D179, D230): what the route
    found missing, installed in order: the packages (pip, above), then the pinned asset
    (desmou.api.pdf_wasm_install). A pip failure is the result `{'error': category}`, so the
    page can say what to do; the asset installer's errors fail the job as before."""
    if set(payload) != {'missing'} or payload['missing'] not in ('runtime', 'asset', 'runtime_asset'):
        raise ValueError('invalid install request')
    from desmou.api import pdf_wasm_install
    out = {}
    if payload['missing'] in ('runtime', 'runtime_asset'):
        try:
            out['runtime'] = install(checkpoint=ctx.checkpoint)
        except RuntimeError as error:
            return {'error': str(error)}
    if payload['missing'] in ('asset', 'runtime_asset'):
        out['sha256'] = pdf_wasm_install.install(checkpoint=ctx.checkpoint)
    return out
