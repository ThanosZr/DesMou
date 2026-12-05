"""What a source folder from before R1 left under the package's old name (USER D304, D311).

Until R1 the package folder was `desmou/`; it is `desmou/` now. Four things that DesMou installs on
the person's request live inside the package folder and are not in Git (`.gitignore`): the PDF
renderer's packages (`api/pdf-runtime`), the pinned `api/pdfium.wasm` with its notices
(`api/pdfium-notices`), and the models' runtime (`model-runtime`). A `git pull` across R1 moves the
tracked files and leaves these in the old folder, where the code no longer looks. On the next
start they are moved once into the new folder, so nothing has to be installed again.

A move happens only when the old one exists and the new one does not (never an overwrite, never
two copies), with `os.replace` (the same disk: a rename, all or nothing). A failure is reported,
never raised: the person can still install again with the same button. A packaged build has no
such folders and is left alone. The person's data folder is not touched here (R2, D304)."""
import os
from pathlib import Path

from . import packaged

PACKAGE = Path(__file__).resolve().parent
ITEMS = ('api/pdf-runtime', 'api/pdfium.wasm', 'api/pdfium-notices', 'model-runtime')


def migrate(package=PACKAGE, old=None, replace=os.replace):
    """Move ITEMS from the old package folder into `package`; returns [(item, outcome)], where
    outcome is 'moved', 'kept' (the new one exists, the old one is left as it is) or the error."""
    if packaged():
        return []
    old = (package.parent / 'desmou') if old is None else old
    if not old.is_dir() or old.resolve() == package.resolve():
        return []
    done = []
    for item in ITEMS:
        source, target = old / item, package / item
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
            print('DesMou: moved %s from desmou/ to desmou/ (R1); nothing to install again.' % item, file=stream)
        elif outcome != 'kept':
            print('DesMou: could not move %s from desmou/ to desmou/ (%s); install it again from DesMou.' % (item, outcome),
                  file=stream)
