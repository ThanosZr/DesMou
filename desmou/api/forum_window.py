"""R56 Forum window: an isolated Chromium app window for the external Forum (iteration 11).

The Forum window is a separate browser process with its own profile, started with a Forum
address and nothing else. It never gets the DesMou session: it is another profile on another
origin, the local API needs the session header and DesMou's exact Origin, and DesMou does not
inject scripts, read pages, cookies or passwords, or automate a sign-in. The only thing DesMou
writes into the profile is its download preferences, before the window starts: downloads go
to the private Inbox (desmou.api.inbox) without a prompt, PDFs are saved instead of shown in
the window, and no downloaded type is ever opened automatically.

Profile: temporary by default (created for the window, removed when it closes or DesMou
stops; a removal that fails while the browser's helpers still write into it is retried for
``SWEEP_SECONDS`` and on every later status read, never given up silently); with the opt-in
setting ``forum.keep_signin`` it is kept in
``<root>/private/forum-profile`` so the Forum sign-in survives a restart, and "Forget the
Forum sign-in" deletes it. Unlike the DesMou window, the Forum window keeps Chromium's normal
network behaviour (system proxy, Safe Browsing for downloads): it browses the real web.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time

from desmou.library import WorkspacePaths, default_root, directory

MAX_PREFERENCES = 4 * 1024 * 1024
WINDOW = '--window-size=1180,860'


def command(exe, url, profile):
    """Chromium command of a Forum window: no DesMou switch that weakens or bypasses
    anything, and none of the DesMou window's offline switches (it browses the web)."""
    return [exe, '--app=' + url, '--user-data-dir=' + str(profile), '--no-first-run', '--no-default-browser-check',
            '--disable-sync', '--disable-extensions', WINDOW]


def download_preferences(prefs, inbox):
    """`prefs` (a Chromium Preferences object) with the Inbox download settings applied."""
    folder = str(inbox)
    download = prefs.get('download') if type(prefs.get('download')) is dict else {}
    prefs['download'] = download
    download.update({'default_directory': folder, 'prompt_for_download': False, 'directory_upgrade': True,
                     'extensions_to_open': ''})
    savefile = prefs.get('savefile') if type(prefs.get('savefile')) is dict else {}
    savefile['default_directory'] = folder
    prefs['savefile'] = savefile
    plugins = prefs.get('plugins') if type(prefs.get('plugins')) is dict else {}
    plugins['always_open_pdf_externally'] = True  # a PDF is saved to the Inbox, not shown here
    prefs['plugins'] = plugins
    return prefs


def write_preferences(profile, inbox):
    """Apply the Inbox download settings to `<profile>/Default/Preferences` (created if
    missing; an unreadable or oversized file is replaced). Written atomically."""
    default = Path(profile) / 'Default'
    default.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = default / 'Preferences'
    if path.is_symlink():
        raise ValueError('unsafe Forum profile')
    prefs = {}
    try:
        if path.is_file() and path.stat().st_size <= MAX_PREFERENCES:
            loaded = json.loads(path.read_text(encoding='utf-8'))
            prefs = loaded if type(loaded) is dict else {}
    except (OSError, ValueError):
        prefs = {}
    download_preferences(prefs, inbox)
    part = default / ('.Preferences.desmou.part')
    part.unlink(missing_ok=True)
    fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as out:
        json.dump(prefs, out, ensure_ascii=False)
        out.flush()
        os.fsync(out.fileno())
    os.replace(part, path)
    return path


SWEEP_SECONDS = 10.0  # a browser's helper processes may still write into its profile just after it exits
# D182 (CI 46270936227): a helper may even re-create the profile just after a successful removal
# (Default/Cache, Network Persistent State); a removed profile is watched this long and removed again.
SETTLE_SECONDS = 2.0


class ForumWindow:
    """At most one Forum browser instance per DesMou session; later links are handed to it
    (Chromium's single instance per profile opens them as further app windows)."""
    PROFILE = 'forum-profile'
    PREFIX = 'desmou-forum-'

    def __init__(self, root=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.lock = threading.Lock()
        self.proc = None
        self.kind = None          # 'temporary' | 'kept' while running
        self._temporary = None    # path of the temporary profile while the window runs
        self.leftovers = []       # temporary profiles not removed yet: retried, never forgotten
        self.cleanup_error = None # the last failed removal (error type and errno only), for diagnostics
        self.cleanup_retries = 0
        self.removed = {}         # removed temporary profiles -> time until a re-created one is removed again (D182)
        self.recreated = 0        # how many times a removed profile came back (diagnostics)
        self.spawn = lambda args: subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @property
    def kept_profile(self):
        return self.paths.private / self.PROFILE

    @property
    def inbox(self):
        return self.paths.private / 'inbox'

    @property
    def temporary_profile(self):
        return Path(self._temporary) if self._temporary is not None else None

    def _remove_leftovers(self):
        """One pass over the temporary profiles still on disk (with the lock held). A failed
        removal stays listed: before, an error here was ignored and the profile, with the Forum
        sign-in of that window, stayed on the disk (CI 46251333426)."""
        now = time.monotonic()
        for path, until in list(self.removed.items()):
            if now > until:
                del self.removed[path]
            elif os.path.lexists(path) and path not in self.leftovers:
                self.leftovers.append(path)  # re-created by a helper after the removal (D182)
                self.recreated += 1
        for path in list(self.leftovers):
            try:
                shutil.rmtree(path)  # refuses a symbolic link; DesMou made the folder with mkdtemp
            except FileNotFoundError:
                pass
            except OSError as e:
                self.cleanup_error = '%s errno %s' % (type(e).__name__, getattr(e, 'errno', None))
                continue
            self.leftovers.remove(path)
            self.removed[path] = time.monotonic() + SETTLE_SECONDS
        return not self.leftovers

    def _reap(self):
        """Forget an exited instance and remove its temporary profile."""
        if self.proc is not None and self.proc.poll() is not None:
            self.proc = None
            self.kind = None
            if self._temporary is not None:
                self.leftovers.append(self._temporary)
                self._temporary = None
        if self.leftovers:
            self._remove_leftovers()

    def _sweep(self, seconds):
        """Retry the removal of temporary profiles for up to `seconds`, the lock released between
        passes. True when none is left."""
        deadline = time.monotonic() + seconds
        while True:
            with self.lock:
                if self._remove_leftovers():
                    if not self.removed:  # settled: nothing re-created for SETTLE_SECONDS (D182)
                        return True
                else:
                    self.cleanup_retries += 1
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.1)

    def running(self):
        with self.lock:
            self._reap()
            return self.proc is not None

    def status(self, available):
        with self.lock:
            self._reap()
            return {'available': bool(available), 'running': self.proc is not None, 'profile': self.kind,
                    'kept_signin_stored': self.kept_profile.is_dir() and not self.kept_profile.is_symlink()}

    def open(self, exe, url, keep):
        """Open `url` (already checked to be on the configured Forum host) in the Forum
        window; start it if it is not running. Returns 'started' or 'handed'."""
        with self.lock:
            self._reap()
            if self.proc is not None:
                profile = self.kept_profile if self.kind == 'kept' else Path(self._temporary)
                helper = self.spawn(command(exe, url, profile))
                threading.Thread(target=helper.wait, daemon=True).start()  # exits once handed over
                return 'handed'
            directory(self.paths.root)
            directory(self.paths.private)
            directory(self.inbox)
            if keep:
                directory(self.kept_profile)
                profile, temporary = self.kept_profile, None
            else:
                temporary = tempfile.mkdtemp(prefix=self.PREFIX)  # 0700, this account only
                profile = Path(temporary)
            try:
                write_preferences(profile, self.inbox)
                self.proc = self.spawn(command(exe, url, profile))
            except BaseException:
                if temporary is not None:
                    shutil.rmtree(temporary, ignore_errors=True)
                raise
            self.kind, self._temporary = ('kept' if keep else 'temporary'), temporary
            threading.Thread(target=self._watch, args=(self.proc,), daemon=True).start()
            return 'started'

    def _watch(self, proc):
        proc.wait()
        with self.lock:
            if self.proc is proc:
                self._reap()
        self._sweep(SWEEP_SECONDS)

    def forget(self):
        """Delete the kept Forum profile (the stored sign-in). Refused while it is in use."""
        with self.lock:
            self._reap()
            if self.proc is not None and self.kind == 'kept':
                raise RuntimeError('the Forum window is open')
            path = self.kept_profile
            if path.is_symlink():
                raise ValueError('unsafe Forum profile')
            if path.is_dir():
                shutil.rmtree(path)
            return {'forgotten': True}

    def shutdown(self):
        """Close the Forum window when DesMou stops (its Inbox is watched only meanwhile)."""
        with self.lock:
            proc = self.proc
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        with self.lock:
            self._reap()
        self._sweep(SWEEP_SECONDS / 2)


class GitHubWindow(ForumWindow):
    """The GitHub window (USER D135, 17:43: "να ανοίγει … μέσα από την εφαρμογή … για να κάνει εκεί
    τις εγκρίσεις"): the same isolated app window as the Forum window, for github.com pages (a
    pull request, the device-code page, the token page). GitHub's own sign-in and review pages run
    there; DesMou never sees the password, cookies or the page, and github.com is not framed. Its
    profile is temporary unless the person keeps the GitHub sign-in (``private/github-profile``);
    downloads go to the Inbox like the Forum window's."""
    PROFILE = 'github-profile'
    PREFIX = 'desmou-github-'


class DiscordWindow(ForumWindow):
    """The ΣΗΜΜΥ Discord (USER D180, 29/11/2026: "βάλε και το discord της σημμυ να μπορούν να
    μπαίνουν τα παιδιά και από εκεί … να συνδέονται κανονικά"): the same isolated app window, on
    the server's invite page (D190; before, its page in Discord's discovery). The person signs in to Discord there with their
    own account; DesMou never sees the password, cookies or messages, reads nothing and posts
    nothing. The sign-in is kept in ``private/discord-profile`` only if the person chooses so, and
    can be forgotten; downloads go to the Inbox like the Forum window's."""
    PROFILE = 'discord-profile'
    PREFIX = 'desmou-discord-'
    # D190 (USER D187): the server's invite, so a student who is not yet a member can join.
    URL = 'https://discord.com/invite/semmu-947623366276284497'
