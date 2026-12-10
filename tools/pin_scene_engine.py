"""Derive the pinned table of the scene engine's libraries (D440) from local npm tarballs.

For each package of desmou.scene_engine.PACKAGES, read its tarball from a local file, print its size and npm integrity
(SHA-512, to compare with the registry's), derive the files DesMou serves with desmou.scene_engine.derive, and print the
table of their SHA-256 and sizes in the form of ENGINE_FILES. Nothing is fetched; the tarballs are the ones downloaded
and checked against npm's integrity by hand, with the owner's yes (D440).

    python -m tools.pin_scene_engine --three PATH --postprocessing PATH --rapier PATH [--check]

With --check it compares with the pinned PACKAGES and ENGINE_FILES and exits 1 on any difference.
"""
import argparse
import gzip
import hashlib
import sys
from pathlib import Path

from desmou import scene_engine


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in scene_engine.PACKAGES:
        parser.add_argument('--' + name, required=True, help='the local npm tarball of ' + name)
    parser.add_argument('--check', action='store_true', help='compare with the pinned tables')
    args = parser.parse_args(argv)
    ok, table, sizes = True, {}, {}
    for name, (_group, _served, url, size, want) in scene_engine.PACKAGES.items():
        data = Path(getattr(args, name)).read_bytes()
        got = scene_engine.integrity(data)
        print('%s: %s bytes %d integrity %s' % (name, url, len(data), got))
        if args.check and (len(data) != size or got != want):
            print('  differs from PACKAGES', file=sys.stderr)
            ok = False
        for path, body in sorted(scene_engine.derive(name, data).items()):
            table[path] = (hashlib.sha256(body).hexdigest(), len(body))
            sizes[path] = len(gzip.compress(body, 9, mtime=0))
    print('ENGINE_FILES = {')
    for path, (sha, size) in sorted(table.items()):
        print("    '%s': ('%s', %d),  # gzip %d" % (path, sha, size, sizes[path]))
    print('}')
    for group in scene_engine.GROUPS:
        paths = [p for p in table if scene_engine.group_of(p) == group]
        print('%s: %d files, %d bytes, %d gzip' % (group, len(paths), sum(table[p][1] for p in paths), sum(sizes[p] for p in paths)))
    if args.check and table != scene_engine.ENGINE_FILES:
        print('differs from ENGINE_FILES', file=sys.stderr)
        ok = False
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
