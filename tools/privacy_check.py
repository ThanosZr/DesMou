"""Conservative outbound source scan; human rights/privacy review remains required."""
import argparse
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOTS = {'desmou', 'web', 'tests', 'tools', 'docs', 'fixtures', '.github', 'relay'}  # relay: R58 Worker source (D089)
TOP = {'run.py', 'pyproject.toml', 'requirements.txt', 'requirements-pdf.txt', 'requirements-models.txt', 'requirements-window.txt',
       'LICENSE', 'readme.md', 'README.md', 'AGENTS.md', '.gitignore'}
DENY = {'private', 'workspace', 'outbox', 'cache', 'backups', 'browser-profile', '__pycache__', '.venv', 'screenshots', 'node_modules', '.wrangler'}
SUFFIX = {'.py', '.md', '.html', '.css', '.js', '.json', '.toml', '.txt', '.yml', '.yaml'}
# D378: the identity's pictures (web/brand/): vector files are read as text and scanned like any source; the one raster preview (a GIF) is checked by its signature and size and
# scanned byte for byte as latin-1, because a GIF can carry a comment. Nothing else outside SUFFIX, and nothing outside web/brand/, is allowed.
BRAND_DIR, BRAND_SUFFIX, RASTER_SUFFIX = 'web/brand/', {'.svg'}, {'.gif'}
RULES = {
    'credential': re.compile(r'\b(?:gh[pousr]_|github_pat_|sk-[a-zA-Z0-9_-]{8,})[a-zA-Z0-9_\-]{16,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----'),
    'literal secret': re.compile(r'''(?im)\b(?:password|client_secret|access_token|api_key)\s*[:=]\s*['"][^'"\n]{8,}['"]'''),
    'email': re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b'),
    'personal identifier': re.compile(r'(?i)\b(?:AMKA|ΑΜΚΑ|ΑΦΜ|AFM|student[_ ]?id)\s*[:=]\s*\d{5,}\b'),
    'local home': re.compile(r'(?i)(?:/home/|/Users/|[A-Z]:\\Users\\)[a-z0-9_.-]+'),
}


def inspect(path, data):
    p = PurePosixPath(path)
    if (p.is_absolute() or '..' in p.parts or '\\' in path or not p.parts
            or any(x.lower() in DENY or x.lower().startswith('.env') for x in p.parts)
            or (path not in TOP and (p.parts[0] not in ROOTS or not (p.suffix.lower() in SUFFIX or (path.startswith(BRAND_DIR) and p.suffix.lower() in BRAND_SUFFIX | RASTER_SUFFIX))))):
        return ['path not allowed']
    raster = path.startswith(BRAND_DIR) and p.suffix.lower() in RASTER_SUFFIX
    if len(data) > 1_000_000 or (b'\0' in data and not raster):
        return ['binary or size limit']
    if raster:
        if not data.startswith((b'GIF87a', b'GIF89a')):
            return ['not a GIF']
        source = data.decode('latin-1')
        return [name for name, pattern in RULES.items() if pattern.search(source)]
    try:
        source = data.decode('utf-8')
    except UnicodeError:
        return ['not UTF-8']
    return [name for name, pattern in RULES.items() if pattern.search(source)]


def git(*args):
    return subprocess.check_output(['git', *args])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--staged', action='store_true', help='scan staged blobs, not worktree')
    modes.add_argument('--tracked', action='store_true', help='scan HEAD blobs')
    modes.add_argument('--files', nargs='+', help='scan explicit outbound worktree files')
    args = parser.parse_args(argv)
    try:
        if args.staged:
            raw = git('diff', '--cached', '--name-only', '--diff-filter=ACMRT', '-z')
            paths = [p.decode('utf-8') for p in raw.split(b'\0') if p]
        elif args.tracked:
            paths = [p.decode('utf-8') for p in git('ls-tree', '-r', '--name-only', '-z', 'HEAD').split(b'\0') if p]
        else:
            paths = args.files
        failures = 0
        for index, path in enumerate(paths, 1):
            if args.files:
                p = Path(path)
                if any(q.is_symlink() for q in (p, *p.parents)):
                    errors = ['symlink']
                else:
                    errors = inspect(path, p.read_bytes())
            else:
                mode = git('ls-files', '-s', '--', path) if args.staged else git('ls-tree', 'HEAD', '--', path)
                if not mode.startswith((b'100644 ', b'100755 ')):
                    errors = ['not a regular blob']
                else:
                    errors = inspect(path, git('show', (':' if args.staged else 'HEAD:') + path))
            if errors:
                failures += 1
                print(f'REJECT file #{index}: {", ".join(errors)}')
        print(f'Privacy scan: {len(paths)} files, {failures} rejected; manual review still required.')
        return int(bool(failures))
    except (OSError, subprocess.SubprocessError, UnicodeError):
        print('Privacy scan failed closed.')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
