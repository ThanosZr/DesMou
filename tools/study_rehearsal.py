"""Prepare or open a dedicated, synthetic S007 recovery exercise."""
import argparse
import hashlib
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
import sys
import tempfile
import webbrowser

from desmou.library import Library, WorkspacePaths, check, connect
from desmou.workflow import study
from desmou.workflow.auth import Credentials, MemoryStore
from desmou.workflow.github import GitHubError
from desmou.workflow.key import git_blob_sha
from tools.browser_e2e import running_server
from tools.library_recovery import backup, digest
from tools.study_e2e import BODY, PATH, REPO, FIGURE, ILLUSTRATED, signal_png
from tools.synthetic_cache import offline_public_sources


class OfflineGitHub:
    def request(self, *args, **kwargs):
        raise GitHubError(0, 'offline exercise')


def sources(images=False):
    for n in range(1, 27):
        text = (ILLUSTRATED if images and n in (1, 26) else BODY).replace('Θέμα 2', 'Θέμα 2 · ' + str(n), 1)
        yield n, text, git_blob_sha(text.encode('utf-8'))


def prepare(folder, *, statement=False, images=False, variants=False):
    """Make only new files. No user database or credentials are consulted."""
    images = images or variants
    folder.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        library = Library(root)
        for n, text, sha in sources(images):
            figures = []
            if images and n in (1, 26):
                image = signal_png(current=n == 26)
                figures.append((FIGURE, git_blob_sha(image)))
                with (folder / ('original.png' if n == 1 else 'signal.png')).open('xb') as out:
                    out.write(image)
            entry = study.snapshot(library, REPO, PATH, sha, 'Ενέργεια σήματος · ' + str(n), text, 1796000000+n,
                                   figures=figures)
            if n in (1, 26):
                line = text.splitlines().index('### Βήμα 1 · Ορισμός της ενέργειας') + 1
                value = dict(entry['value'], done=[line], attempt='1 + 1/4' if n == 1 else '1 + 1/4 + 1/16',
                             notes=[dict(line=line, text='Έλεγξε τον λόγο της σειράς.', updated=1796000100+n)])
                library.save('study', entry['id'], value, entry['revision'])
                if n == 1 and statement:
                    from tests.test_pdf_preview import fixture
                    pdf = fixture()
                    with (folder / 'statement.pdf').open('xb') as out:
                        out.write(pdf)
                    digest_pdf = hashlib.sha256(pdf).hexdigest()
                    library.save('study_page', study.bookmark_key(entry['id'], digest_pdf), dict(page=2, zoom=115))
                with (folder / ('first.md' if n == 1 else 'current.md')).open('xb') as out:
                    out.write(text.encode('utf-8'))
        if variants:
            # One more study of current.md with the blue image, no private fields.
            items = study.figure_manifest(entry['id'], [(FIGURE, git_blob_sha(signal_png()))])
            study.variant(library, entry['value'], items, 1796000100)
        source, sha256 = backup(root)
        with (folder / 'exercise.sqlite3').open('xb') as out:
            if digest(source, out) != sha256:
                raise ValueError('incomplete copy')
        return sha256


@contextmanager
def exercise(root, language):
    """Require exactly the 26 or 27 synthetic study heads before starting the local app."""
    paths = WorkspacePaths(root)
    if root.is_symlink() or paths.private.is_symlink():
        raise ValueError('unsafe workspace')
    expected = [{study.key(REPO, PATH, sha) for _, _, sha in sources(images)} for images in (False, True)]
    original = study.key(REPO, PATH, list(sources(True))[-1][2])
    items = study.figure_manifest(original, [(FIGURE, git_blob_sha(signal_png()))])
    expected.append(expected[-1] | {study.variant_key(original, study.figure_set(items))})
    with closing(connect(paths.database, readonly=True)) as db:
        check(db)
        actual = {r[0] for r in db.execute("SELECT entity_id FROM heads WHERE kind='study'")}
        if actual not in expected:
            raise ValueError('wrong workspace')
    with offline_public_sources(), running_server(root) as app:
        app.workflow.credentials = Credentials(MemoryStore())
        app.workflow.http = OfflineGitHub()
        yield app.origin + '/#boot:' + app.issue_launch_ticket() + ':' + language


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'open'))
    parser.add_argument('folder', type=Path)
    parser.add_argument('--statement', action='store_true', help='prepare a two-page PDF bookmarked in revision 1')
    parser.add_argument('--images', action='store_true', help='prepare a different statement image for each supplied source')
    parser.add_argument('--variants', action='store_true', help='include images and two studies of the same current.md')
    parser.add_argument('--lang', choices=('el', 'en'), default='el')
    args = parser.parse_args(argv)
    try:
        folder = args.folder.absolute()
        if args.action == 'prepare':
            print(prepare(folder, statement=args.statement, images=args.images, variants=args.variants))
        else:
            if args.statement or args.images or args.variants:
                parser.error('--statement, --images and --variants apply only to prepare')
            with exercise(folder, args.lang) as url:
                if not webbrowser.open(url):
                    raise OSError('browser unavailable')
                input('Synthetic exercise. Use only example text. Press Enter after closing the tab. ')
    except (OSError, sqlite3.Error, ValueError, EOFError):
        print('Use a new folder for prepare or the restored exercise workspace for open.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
