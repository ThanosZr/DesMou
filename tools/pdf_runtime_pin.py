"""Write requirements-pdf.txt (the `pdf` extra of pyproject.toml, USER D230, D231) and
requirements-models.txt (the models' runtime, USER D240) and requirements-window.txt (DesMou's own
window, USER D257), every wheel pinned by its SHA-256.

Developer tool, needs the network (pypi.org); DesMou never runs it. Wheels only (no sdist), so
installing builds and runs nothing; the files are listed as PyPI reports them. Run:

    python -m tools.pdf_runtime_pin            # writes requirements-pdf.txt
    python -m tools.pdf_runtime_pin --check    # exit 1 if the file differs
"""
import argparse
import json
from pathlib import Path
import re
import sys
import tomllib
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'requirements-pdf.txt'
# USER D240: the runtime of the optional local models (desmou/model_runtime.py), on every platform;
# numpy 2.5 needs Python 3.12, so 3.11 gets 2.4.6. Installed with --no-deps: the packages' own
# dependencies are not needed to run a model.
MODELS_OUT = ROOT / 'requirements-models.txt'
MODELS = [('onnxruntime', '1.22.1', None), ('tokenizers', '0.23.3', None),
          ('numpy', '2.4.6', 'python_version < "3.12"'), ('numpy', '2.5.5', 'python_version >= "3.12"')]
MODELS_HEADER = '''# The runtime of DesMou's optional local models (USER D240): the Navigator's models (D222) and
# image -> LaTeX (D243). Every wheel PyPI serves for Windows, macOS and Linux is pinned by its
# SHA-256 (python -m tools.pdf_runtime_pin). Wheels only; installed with --no-deps (the packages'
# own dependencies are not needed to run a model).
#
# The install button of image -> LaTeX installs these with the Python that runs DesMou, into
# DesMou's own folder (desmou/model-runtime). By hand, with the same Python:
#     python -m pip install --no-deps -r requirements-models.txt
--only-binary :all:
--require-hashes
'''
# USER D256/D257: DesMou's own window with the system's web view (desmou/api/embedded.py): pywebview
# and what it needs per platform; proxy_tools (sdist only) is replaced by DesMou itself, so these
# install with --no-deps. Linux uses the system's PyGObject and WebKitGTK (or Qt WebEngine).
WINDOW_OUT = ROOT / 'requirements-window.txt'
WINDOW = [('pywebview', '6.2.1', None), ('bottle', '0.13.5', None), ('typing_extensions', '4.16.0', None),
          ('pythonnet', '3.2.1', 'sys_platform == "win32"'), ('clr_loader', '0.3.1', 'sys_platform == "win32"'),
          ('cffi', '2.1.1', 'sys_platform == "win32"'), ('pycparser', '3.12', 'sys_platform == "win32"'),
          ('pyobjc-core', '13.1', 'sys_platform == "darwin"'), ('pyobjc-framework-Cocoa', '13.1', 'sys_platform == "darwin"'),
          ('pyobjc-framework-Quartz', '13.1', 'sys_platform == "darwin"'), ('pyobjc-framework-WebKit', '13.1', 'sys_platform == "darwin"'),
          ('pyobjc-framework-Security', '13.1', 'sys_platform == "darwin"'),
          ('pyobjc-framework-UniformTypeIdentifiers', '13.1', 'sys_platform == "darwin"')]
WINDOW_HEADER = '''# DesMou's own window with the system's web view (USER D256, D257; desmou/api/embedded.py):
# used when no Chromium-family browser is found, or with `--window`. Optional. Every wheel PyPI
# serves for the marker's platforms is pinned by its SHA-256 (python -m tools.pdf_runtime_pin).
# Wheels only and --no-deps: installing builds and runs nothing (pywebview's proxy_tools exists
# only as a source archive; DesMou replaces it). With the Python that runs DesMou:
#     python -m pip install --no-deps -r requirements-window.txt
# Windows uses WebView2 (part of Windows 10 and 11); macOS uses WKWebView; Linux also needs the
# system's PyGObject and WebKitGTK (e.g. apt install python3-gi gir1.2-webkit2-4.1), so on Linux
# DesMou runs with the system's Python or a venv created with --system-site-packages.
--only-binary :all:
--require-hashes
'''
HEADER = '''# The PDF renderer's packages: the `pdf` extra of pyproject.toml (USER D230, D231).
# Every wheel PyPI serves for the marker's platforms is pinned by its SHA-256
# (python -m tools.pdf_runtime_pin). Wheels only: installing builds and runs nothing.
#
# The PDF viewer's "Install the PDF renderer" button installs these with the Python that runs
# DesMou, into DesMou's own folder (desmou/api/pdf-runtime). By hand, with the same Python:
#     python -m pip install -r requirements-pdf.txt
# Windows and macOS also need the pinned pdfium.wasm (the same button, or
# python -m tools.install_pdf_wasm); Linux also needs the system library libseccomp.
--only-binary :all:
--require-hashes
'''
REQUIREMENT = re.compile(r'([A-Za-z0-9_.-]+)==([0-9][0-9A-Za-z.]*)\s*;\s*(.+)')


def extra(pyproject=ROOT / 'pyproject.toml'):
    """[(name, version, marker)] of the `pdf` extra, as written there."""
    out = []
    for line in tomllib.loads(pyproject.read_text(encoding='utf-8'))['project']['optional-dependencies']['pdf']:
        match = REQUIREMENT.fullmatch(line.strip())
        if not match:
            raise ValueError('unpinned requirement in the pdf extra: ' + line)
        out.append(match.groups())
    return out


def wanted(filename, marker, pure=False):
    """A wheel for one of the marker's platforms (CPython 3.11+ where the wheel is per version)."""
    if not filename.endswith('.whl'):
        return False
    tags = filename[:-4].split('-')
    python, abi, platform = tags[-3], tags[-2], tags[-1]
    if pure and '.' in python:  # a wheel for several Pythons, e.g. pythonnet's cp311.cp312...cp315
        ok = [t for t in python.split('.') if t == 'py3' or (t.startswith('cp3') and t[3:].isdigit() and int(t[3:]) >= 11)]
        return bool(ok) and (platform == 'any' or wanted(filename.replace(python, ok[0]), marker, pure))
    if python.startswith('cp'):
        # A stable-ABI wheel (abi3) built for an older CPython works on every later one.
        if not python[2:].isdigit() or (abi != 'abi3' and int(python[3:]) < 11):
            return False
    elif python != 'py3' and not (pure and 'py3' in python.split('.')):
        return False
    if platform == 'any':
        # A pure-Python wheel: only for packages that are pure Python (USER D257, the window's
        # pins); wasmtime's `any` wheel, for one, has no engine inside, so the PDF pins skip it.
        return pure
    if marker is None or 'sys_platform' not in marker:  # every platform
        return any(t in platform for t in ('manylinux', 'musllinux', 'macosx')) or platform.startswith('win')
    linux = 'linux' in marker
    windows_mac = 'win32' in marker or 'darwin' in marker
    if linux and ('manylinux' in platform or 'musllinux' in platform):
        return True
    return windows_mac and (platform.startswith('win') or platform.startswith('macosx'))


def render(pins, metadata, header=HEADER, pure=False):
    lines = [header]
    for name, version, marker in pins:
        files = sorted((u['filename'], u['digests']['sha256']) for u in metadata[(name, version)]['urls']
                       if u['packagetype'] == 'bdist_wheel' and not u.get('yanked') and wanted(u['filename'], marker, pure))
        if not files:
            raise ValueError('no wheel for ' + name)
        lines.append(f'{name}=={version} ; {marker.replace(chr(39), chr(34))} \\\n' if marker else f'{name}=={version} \\\n')
        lines += [f'    --hash=sha256:{digest} \\\n' for _, digest in files[:-1]]
        lines.append(f'    --hash=sha256:{files[-1][1]}\n')
    return ''.join(lines)


def fetch(name, version):
    with urlopen(f'https://pypi.org/pypi/{name}/{version}/json', timeout=30) as response:
        data = json.loads(response.read(8 * 1024 * 1024))
    if data['info']['version'] != version:
        raise ValueError('PyPI answered another version of ' + name)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='compare with requirements-pdf.txt instead of writing it')
    args = parser.parse_args(argv)
    status = 0
    for out, pins, header, pure in ((OUT, extra(), HEADER, False), (MODELS_OUT, MODELS, MODELS_HEADER, False), (WINDOW_OUT, WINDOW, WINDOW_HEADER, True)):
        text = render(pins, {(name, version): fetch(name, version) for name, version, _ in pins}, header, pure)
        if args.check:
            same = out.read_text(encoding='utf-8') == text
            print(out.name + (' matches PyPI' if same else ' DIFFERS from PyPI'))
            status |= 0 if same else 1
            continue
        out.write_text(text, encoding='utf-8', newline='\n')
        print(f'wrote {out.name}: ' + ', '.join(f'{n}=={v}' for n, v, _ in pins))
    return status


if __name__ == '__main__':
    sys.exit(main())
