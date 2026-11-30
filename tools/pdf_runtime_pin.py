"""Write requirements-pdf.txt: the `pdf` extra of pyproject.toml, pinned with the SHA-256 of
every wheel PyPI serves for the platforms of its marker (USER D230, D231).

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


def wanted(filename, marker):
    """A wheel for one of the marker's platforms (CPython 3.11+ where the wheel is per version)."""
    if not filename.endswith('.whl'):
        return False
    tags = filename[:-4].split('-')
    python, abi, platform = tags[-3], tags[-2], tags[-1]
    if python.startswith('cp'):
        if not python[2:].isdigit() or int(python[3:]) < 11:
            return False
    elif python != 'py3':
        return False
    linux = 'linux' in marker
    windows_mac = 'win32' in marker or 'darwin' in marker
    if linux and ('manylinux' in platform or 'musllinux' in platform):
        return True
    return windows_mac and (platform.startswith('win') or platform.startswith('macosx'))


def render(pins, metadata):
    lines = [HEADER]
    for name, version, marker in pins:
        files = sorted((u['filename'], u['digests']['sha256']) for u in metadata[name]['urls']
                       if u['packagetype'] == 'bdist_wheel' and not u.get('yanked') and wanted(u['filename'], marker))
        if not files:
            raise ValueError('no wheel for ' + name)
        marker = marker.replace("'", '"')
        lines.append(f'{name}=={version} ; {marker} \\\n')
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
    pins = extra()
    text = render(pins, {name: fetch(name, version) for name, version, _ in pins})
    if args.check:
        same = OUT.read_text(encoding='utf-8') == text
        print('requirements-pdf.txt ' + ('matches PyPI' if same else 'DIFFERS from PyPI'))
        return 0 if same else 1
    OUT.write_text(text, encoding='utf-8', newline='\n')
    print(f'wrote {OUT.name}: ' + ', '.join(f'{n}=={v}' for n, v, _ in pins))
    return 0


if __name__ == '__main__':
    sys.exit(main())
