"""OPT-001 first-start outlier probe (Linux/Xvfb, developer and CI evidence only).

At d631c1c the first of 40 fresh-profile starts took 17.5 s (16.5 s of it between the
browser spawn and its first document request); the other 39 took 0.68-1.6 s. Earlier
batches showed the same shape (first start 4.4-11.2 s). The deadline is unchanged; this
probe measures instead of guessing. It runs the production launcher (`run.py
--smoke-browser`, fresh profile and data root, same as tools.startup_benchmark) in a
fixed sequence and records, per start, the phase profile, the bytes the system read
from block devices during the start (/proc/diskstats), how much of the browser's
installation was in the page cache beforehand (mincore over its files >= 1 MiB) and the
per-user fontconfig cache state:

  A  first start of the browser on this machine/session, as found;
  B  immediately again (warm);
  C  after dropping the page cache (`sync; echo 3 > /proc/sys/vm/drop_caches` through
     passwordless sudo, CI runners only; skipped and reported if not permitted);
  D  warm again;
  E  warm page cache, but an empty per-user cache directory (XDG_CACHE_HOME set to a new
     temporary directory, so fontconfig finds no user font cache and builds one there;
     nothing of the user's own cache is touched);
  F  again with E's cache directory (now populated).

If C reproduces A's tail and its disk reads, a cold file cache explains the outlier; if
A is slow but C is not, a one-time first-run initialisation does, and E/F test whether
it is the per-user fontconfig cache. To separate a first touch of the virtual disk (a
cloud runner's image blocks may be fetched lazily on first read, below the page cache)
from anything the browser does, the probe also times a plain sequential read of ~256
MiB of large files unrelated to the browser: once before A (first read on this machine)
and again right after the page-cache drop (same blocks, cold page cache). Only sizes, counts,
fractions and timings are printed: no paths, command lines or session data.
"""
import ctypes
import json
import mmap
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from desmou.api.launcher import find_browser
from tools.startup_benchmark import measure_start


def disk_read_bytes():
    """Bytes read by whole block devices (partitions and device-mapper would double count)."""
    devices = {d for d in os.listdir('/sys/block') if not d.startswith(('loop', 'ram', 'zram', 'dm-', 'md'))}
    total = 0
    with open('/proc/diskstats', encoding='ascii') as f:
        for line in f:
            parts = line.split()
            if parts[2] in devices:
                total += int(parts[5]) * 512
    return total


def residency(files):
    """Fraction of the bytes of `files` resident in the page cache (mincore)."""
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
    page = mmap.PAGESIZE
    resident = total = 0
    for path in files:
        size = path.stat().st_size
        if not size:
            continue
        with open(path, 'rb') as f, mmap.mmap(f.fileno(), size, access=mmap.ACCESS_COPY) as m:
            pages = (size + page - 1) // page
            vec = (ctypes.c_ubyte * pages)()
            address = ctypes.addressof(ctypes.c_char.from_buffer(m))
            try:
                if libc.mincore(ctypes.c_void_p(address), ctypes.c_size_t(size), vec) != 0:
                    raise OSError(ctypes.get_errno(), 'mincore')
                resident += sum(1 for v in vec if v & 1) * page
            finally:
                del address
            total += pages * page
    return {'files': len(files), 'mib': round(total / 2**20, 1), 'resident_fraction': round(resident / total, 3) if total else None}


def _script_target(script):
    """Executable a small launcher script execs (distribution wrappers), if found."""
    text = script.read_text(errors='replace')
    tokens = []
    for line in text.splitlines():  # targets of `exec [-a NAME] PROGRAM` first, then any absolute path
        words = line.split()
        if 'exec' in words:
            rest = words[words.index('exec') + 1:]
            while rest and rest[0].startswith('-'):
                rest = rest[2:] if rest[0] == '-a' else rest[1:]
            tokens += rest[:1]
    for raw in tokens + text.split():
        token = raw.strip('"\';').replace('${HERE}', str(script.parent)).replace('$HERE', str(script.parent))
        if token.startswith('/'):
            path = Path(token)
            if path.is_file() and path.resolve() != script and os.access(path, os.X_OK):
                return path.resolve()
    for name in ('chrome', 'chromium', 'msedge', 'brave'):
        sibling = script.parent / name
        if sibling.is_file() and sibling.resolve() != script:
            return sibling.resolve()
    return None


def browser_files():
    """The browser's installation files >= 1 MiB (following launcher scripts and links)."""
    exe = find_browser()
    if not exe:
        raise SystemExit('Chromium executable absent')
    real, visited = Path(exe).resolve(), set()
    while real not in visited and real.stat().st_size < 1 << 20 and real.read_bytes()[:2] == b'#!':
        visited.add(real)
        target = _script_target(real)
        if target is None:
            break
        real = target
    seen, files = set(), []
    for p in real.parent.rglob('*'):
        try:
            r = p.resolve()
            if r not in seen and r.is_file() and r.stat().st_size >= 1 << 20:
                seen.add(r)
                files.append(r)
        except OSError:
            continue
    return files, real


def fontconfig_cache(env=None):
    env = env or os.environ
    base = Path(env.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'fontconfig'
    files = [p for p in base.glob('*') if p.is_file()] if base.is_dir() else []
    return {'exists': base.is_dir(), 'files': len(files), 'mib': round(sum(p.stat().st_size for p in files) / 2**20, 2)}


UNRELATED_ROOTS = ('/usr/lib/jvm', '/usr/share/dotnet', '/usr/local/lib/android', '/opt/hostedtoolcache',
                   '/usr/share/swift', '/usr/local/share')


def unrelated_files(exclude, budget=256 << 20):
    """Large regular files that the browser does not use, up to `budget` bytes."""
    chosen, total, excluded = [], 0, {p.resolve() for p in exclude}
    for root in UNRELATED_ROOTS:
        for directory, _, names in os.walk(root):
            for name in names:
                path = Path(directory, name)
                try:
                    if path.is_symlink() or not path.is_file() or path.stat().st_size < 8 << 20 or path.resolve() in excluded:
                        continue
                except OSError:
                    continue
                chosen.append(path)
                total += path.stat().st_size
                if total >= budget:
                    return chosen
    return chosen


def read_throughput(files):
    """Sequential read of `files`; MiB, seconds and MiB/s (no paths reported)."""
    import time
    total, started = 0, time.perf_counter()
    for path in files:
        try:
            with open(path, 'rb', buffering=0) as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    total += len(chunk)
        except OSError:
            continue
    seconds = time.perf_counter() - started
    return {'files': len(files), 'mib': round(total / 2**20, 1), 'seconds': round(seconds, 3),
            'mib_per_s': round(total / 2**20 / seconds, 1) if seconds else None}


def drop_caches():
    if shutil.which('sudo') is None:
        return 'sudo unavailable'
    try:
        subprocess.run(['sudo', '-n', 'sh', '-c', 'sync; echo 3 > /proc/sys/vm/drop_caches'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return 'dropped'
    except (subprocess.SubprocessError, OSError):
        return 'not permitted'


def main():
    if not sys.platform.startswith('linux'):
        raise SystemExit('Linux only (diskstats/mincore)')
    files, binary = browser_files()
    report = {'startup_cold_probe': 'running', 'platform': platform.platform(), 'python': platform.python_version(),
              'browser_binary_mib': round(binary.stat().st_size / 2**20, 1), 'large_browser_files': len(files),
              'deadline_s': 20, 'samples': []}
    unrelated = unrelated_files(files)
    report['unrelated_first_read'] = read_throughput(unrelated) if unrelated else 'no unrelated large files found'
    with tempfile.TemporaryDirectory(prefix='desmou-cold-') as root:
        user_cache = Path(root) / 'xdg-cache'
        user_cache.mkdir()
        for label in ('A first start as found', 'B warm', 'C after page-cache drop', 'D warm',
                      'E empty user cache dir', 'F same user cache dir again'):
            extra = {'XDG_CACHE_HOME': str(user_cache)} if label[0] in 'EF' else None
            if label.startswith('C'):
                report['drop_caches'] = drop_caches()
                if report['drop_caches'] != 'dropped':
                    report['samples'].append({'label': label, 'skipped': report['drop_caches']})
                    continue
                if unrelated:  # same blocks as the first read, cold page cache again
                    report['unrelated_read_after_drop'] = read_throughput(unrelated)
                    drop_caches()  # the browser files must be as cold for C as they were dropped
            before_cache, fonts_before = residency(files), fontconfig_cache(extra)
            reads = disk_read_bytes()
            sample = measure_start(str(Path(root) / label[0]), 0, len(report['samples']) + 1, extra)
            phases = sample['launch_phases_ms']
            entry = {'label': label, 'ready_ms': sample['ready_ms'], 'spawn_to_document_ms': phases['spawn_to_document_ms'],
                     'document_to_last_asset_ms': phases['document_to_last_asset_ms'],
                     'last_asset_to_ready_ms': phases['last_asset_to_ready_ms'], 'ready_to_usable_ms': phases['ready_to_usable_ms'],
                     'disk_read_mib_during_start': round((disk_read_bytes() - reads) / 2**20, 1),
                     'browser_files_resident_before': before_cache, 'fontconfig_user_cache_before': fonts_before,
                     'fontconfig_user_cache_after': fontconfig_cache(extra)}
            report['samples'].append(entry)
            print(json.dumps({'cold_probe_sample': entry}), flush=True)
    report['startup_cold_probe'] = 'measured'
    print(json.dumps(report))


if __name__ == '__main__':
    main()
