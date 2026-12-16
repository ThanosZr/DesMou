"""Operator commands for trusted local DesMou SQLite snapshots only.

This private database includes revision history. Protect it like the original.
Files in Documents, attachments, public caches and OS credentials are separate.
"""
import argparse
from contextlib import closing
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

from desmou.library import Library, WorkspacePaths, check, connect, new_file, regular


def digest(path, copy=None):
    value = hashlib.sha256()
    with path.open('rb') as source:
        while chunk := source.read(128 * 1024):
            value.update(chunk)
            if copy is not None:
                copy.write(chunk)
    return value.hexdigest()


def backup(root):
    snapshot = Library.backup_existing(root)
    return snapshot, digest(snapshot)


def restore(snapshot, expected, root):
    """Check the very bytes being restored. Never read sidecars from the input directory."""
    if not re.fullmatch('[0-9a-f]{64}', expected):
        raise ValueError('invalid digest')
    regular(snapshot)
    if root.exists() or root.is_symlink():
        raise FileExistsError(root)
    with TemporaryDirectory(prefix='desmou-verify-') as tmp:
        staged = Path(tmp) / 'snapshot.sqlite3'
        new_file(staged)
        with staged.open('wb') as out:
            actual = digest(snapshot, out)
        if actual != expected:
            raise ValueError('digest mismatch')
        return Library.restore(staged, root)


def verify(snapshot, expected):
    """Rehearse the full recovery in disposable storage. Return current counts only."""
    with TemporaryDirectory(prefix='desmou-rehearsal-') as tmp:
        library = restore(snapshot, expected, Path(tmp) / 'trial')
        totals = dict(studies=0, drafts=0, notes=0, completed_steps=0, bookmarks=0)
        with library.current('study') as rows:
            for row in rows:
                totals['studies'] += 1
                totals['drafts'] += int('attempt' in row.value)
                totals['notes'] += len(row.value['notes'])
                totals['completed_steps'] += len(row.value.get('done', []))
        with library.current('study_page') as rows:
            totals['bookmarks'] = sum(1 for _ in rows)
        return totals


def compare(snapshot, expected, root):
    """Match current study and bookmark heads after installation, without printing private values."""
    paths = WorkspacePaths(root)
    if paths.root.is_symlink() or paths.private.is_symlink():
        raise ValueError('unsafe workspace')
    regular(paths.database)
    if paths.database.samefile(snapshot):
        raise ValueError('expected a separate workspace')
    # Rehearse the trusted bytes in isolation as for verify. A matching count
    # alone cannot tell an intact copy from later edits to the same fields.
    query = ("SELECT h.kind, h.entity_id, r.revision, r.parent, r.created_at, r.data "
             "FROM heads h JOIN revisions r USING(revision) WHERE h.kind IN ('study','study_page') "
             "ORDER BY h.kind, h.entity_id")
    with TemporaryDirectory(prefix='desmou-compare-') as tmp:
        reference = restore(snapshot, expected, Path(tmp) / 'trial')
        with closing(connect(reference.paths.database, True)) as left, closing(connect(paths.database, True)) as right:
            right.execute('BEGIN')
            check(right)
            return all(a == b for a, b in zip_longest(left.execute(query), right.execute(query)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation', required=True)
    save = commands.add_parser('backup', help='snapshot an existing workspace')
    save.add_argument('workspace', type=Path)
    recover = commands.add_parser('restore', help='restore a trusted snapshot to a new folder')
    trial = commands.add_parser('verify', help='rehearse a restore in temporary storage and count current study data')
    match = commands.add_parser('compare', help='check installed study and bookmark heads before editing')
    for command in (recover, trial, match):
        command.add_argument('snapshot', type=Path)
        command.add_argument('sha256', help='digest recorded at backup time')
    recover.add_argument('destination', type=Path)
    match.add_argument('workspace', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.operation == 'backup':
            path, sha = backup(args.workspace.absolute())
            print(path)
            print(sha)
        elif args.operation == 'compare':
            if not compare(args.snapshot.absolute(), args.sha256, args.workspace.absolute()):
                print('Current study or bookmark records differ.', file=sys.stderr)
                return 3
            print('Current study and bookmark records match.')
        elif args.operation == 'verify':
            print(json.dumps(verify(args.snapshot.absolute(), args.sha256), sort_keys=True))
        else:
            restore(args.snapshot.absolute(), args.sha256, args.destination.absolute())
            print('Private library restored. Separate files and caches were not copied.')
    except FileExistsError:
        print('Destination already exists. Choose a new folder.', file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error, ValueError, TypeError, RecursionError):
        print('Could not verify or copy the private library. Check the source, digest and storage.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
