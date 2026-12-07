"""What versions before USER D330 wrote under the earlier name, read so that nothing is lost.

Since D330 and D378 no file, text or identifier of DesMou carries an earlier name: they are kept here only
as bytes, to find and read what older versions left on people's computers and in repositories.
Everything is written under the new names; what can be moved is moved once (`moved`). (D378: what
is protocol, a deployed address, an external repository or a name already inside people's documents
and repositories is not renamed yet: it waits, listed, for the owner's yes: tests/test_legacy.py.)

D378, the second earlier name (`PREV_*`): the data folder moves once from it (`data_folder`), the
environment variables that began with it are read under the new prefix (`desmou/__init__.py`), and
the folders of a source copy that installs things inside the package are moved from it too (`migrate`).

- `NAMESPACE`: the prefix of every stable ID (`catalogue.model.stable_id`), so no ID changes.
- `KEY_TEXT`: the first line hashed by a confirmation key (`workflow.key`), so keys already posted
  in the Forum still check.
- The data folder, a document's hidden folder, the organized folders' manifest: moved to the new
  name on first use (`moved`); when the move is refused (a file in use), read where they are.
- The credential store's entries (`workflow.auth`): read once, saved under the new name, removed.
- In a solutions repository: the roles file and its schema, a solution's manifest and its schema.

`migrate`/`report` (R1, USER D304, D311): until R1 the package folder had the earlier name; four
things that DesMou installs on the person's request live inside the package folder and are not in
Git (`.gitignore`): the PDF renderer's packages (`api/pdf-runtime`), the pinned `api/pdfium.wasm`
with its notices (`api/pdfium-notices`), and the models' runtime (`model-runtime`). A `git pull`
across R1 moves the tracked files and leaves these in the old folder, where the code no longer
looks. On the next start they are moved once into the new folder, so nothing has to be installed
again. A move happens only when the old one exists and the new one does not (never an overwrite,
never two copies), with `os.replace` (the same disk: a rename, all or nothing). A failure is
reported, never raised. A packaged build has no such folders and is left alone."""
import os
from pathlib import Path

from . import packaged

LOW = bytes.fromhex('6d6172766c').decode('ascii')
PREV_LOW = bytes.fromhex('6b796b6c6f6d61').decode('ascii')      # D378: the name before DesMou
PREV_TITLE = bytes.fromhex('4b796b6c6f6d61').decode('ascii')
PREV_ENV = bytes.fromhex('4b594b4c4f4d415f').decode('ascii')    # the prefix of its environment variables
TITLE = bytes.fromhex('4d6172566c').decode('ascii')

NAMESPACE = LOW + ':'
KEY_TEXT = LOW + '-key-v1'
DATA_FOLDER = TITLE
HIDDEN = '.' + LOW
FOLDERS_MANIFEST = '.%s-folders.json' % LOW
ROLES_PATH = '.%s/roles.json' % LOW
ROLES_SCHEMA = LOW + '-roles-v1'
SOLUTION_MANIFEST = LOW + '.json'
SOLUTION_SCHEMA = LOW + '-solution-v1'
KEYCHAIN_SERVICE = TITLE
SECRET_SERVICE = LOW
WINDOWS_TARGET = TITLE + '/github'

PACKAGE = Path(__file__).resolve().parent
ITEMS = ('api/pdf-runtime', 'api/pdfium.wasm', 'api/pdfium-notices', 'model-runtime')


def moved(new, old, replace=os.replace):
    """`new`, after moving `old` there when only `old` exists; `old` when the move is refused
    (on Windows a file in use), so the data is still read where it is, nothing copied or lost."""
    new, old = Path(new), Path(old)
    if os.path.lexists(new) or not os.path.lexists(old) or old.is_symlink():
        return new
    try:
        replace(old, new)
    except OSError:
        return old
    return new


def data_folder(base):
    """DesMou's data folder under `base`, moved once from the one named after the name before it, and from
    the first earlier one (D330); when a move is refused (a file in use) the old place is read as it is."""
    new = Path(base) / 'DesMou'
    first = moved(new, Path(base) / PREV_TITLE)
    if first != new:
        return first
    return moved(new, Path(base) / DATA_FOLDER)


def hidden(folder):
    """A document folder's own hidden folder (the last PDF, SyncTeX, the submission)."""
    return moved(Path(folder) / ('.' + PREV_LOW), Path(folder) / HIDDEN)


def migrate(package=PACKAGE, old=None, replace=os.replace):
    """Move ITEMS from the old package folders into `package`; returns [(item, outcome)], where
    outcome is 'moved', 'kept' (the new one exists, the old one is left as it is) or the error.
    The old folders are the one named after the name before DesMou (D378) and the first earlier one (R1)."""
    if packaged():
        return []
    olds = (package.parent / PREV_LOW, package.parent / LOW) if old is None else (old,)
    done = []
    for folder in olds:
        if not folder.is_dir() or folder.resolve() == package.resolve():
            continue
        for item in ITEMS:
            source, target = folder / item, package / item
            if not (source.is_file() or source.is_dir()) or source.is_symlink():
                continue
            if target.exists() or target.is_symlink():
                done.append((item, 'kept'))
                continue
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                replace(source, target)
            except OSError as error:
                done.append((item, '%s: %s' % (type(error).__name__, error)))
            else:
                done.append((item, 'moved'))
    return done


def report(done, stream):
    """One line per item moved or failed, for the terminal; nothing when there was nothing."""
    for item, outcome in done:
        if outcome == 'moved':
            print('DesMou: moved %s from the old package folder to desmou/; nothing to install again.' % item, file=stream)
        elif outcome != 'kept':
            print('DesMou: could not move %s from the old package folder to desmou/ (%s); install it again from DesMou.'
                  % (item, outcome), file=stream)
