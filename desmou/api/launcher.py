"""Chromium application window with a fresh, isolated profile each launch."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

from desmou import packaged
from .server import Server
from .settings import launch_options
from .startup_profile import StartupProfile

# D076 (PROPOSED, opt-in setting): DesMou app windows have no omnibox, so Chromium's WebUI
# omnibox popup (drawn in the shared top-chrome renderer) is replaced by the native one.
NATIVE_OMNIBOX = '--disable-features=WebUIOmniboxPopup,WebUIOmniboxAimPopup,WebUIOmniboxFullPopup'
REPLAYED = ('DesMou stopped: its one-time launch ticket was used twice, so another local process '
            'may have read the browser command line. Start DesMou again.')


def find_browser(env=None, platform=None):
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    override = env.get('DESMOU_BROWSER')
    if override:
        return shutil.which(override) or (override if Path(override).is_file() else None)
    candidates = []
    if platform == 'win32':
        for base in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
            if env.get(base):
                for rel in ('Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe',
                            'Chromium/Application/chrome.exe', 'BraveSoftware/Brave-Browser/Application/brave.exe'):
                    candidates.append(Path(env[base]) / rel)
    elif platform == 'darwin':
        for base in (Path('/Applications'), Path.home() / 'Applications'):
            for app in ('Google Chrome', 'Microsoft Edge', 'Chromium', 'Brave Browser'):
                candidates.append(base / f'{app}.app/Contents/MacOS/{app}')
    for path in candidates:
        if path.is_file():
            return str(path)
    for name in ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser', 'chrome', 'msedge'):
        found = shutil.which(name)
        if found:
            return found
    return None


def command(exe, url, profile, switches=()):
    return [exe, '--app='+url, '--user-data-dir='+str(profile), '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-extensions', '--no-proxy-server', *switches]


def launch_switches(options):
    """Chromium switches chosen in the private settings (`experimental`, read at launch)."""
    return (NATIVE_OMNIBOX,) if options.get('native_omnibox') else ()


class NativeApp:
    """Separate ephemeral Chromium app profile/window, sharing only the loopback engine."""
    def __init__(self, exe, origin, ticket, geometry, switches=()):
        self.profile = tempfile.TemporaryDirectory(prefix='desmou-window-')
        try:
            args = command(exe, origin+'/#native:'+ticket, self.profile.name, switches)
            args += ['--window-position='+str(geometry['x'])+','+str(geometry['y']),
                     '--window-size='+str(geometry['width'])+','+str(geometry['height'])]
            self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except BaseException:
            self.profile.cleanup()
            raise

    def exited(self):
        return self.proc.poll() is not None

    def close(self):
        if not self.exited():
            self.proc.terminate()
            try: self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill(); self.proc.wait()
        try: self.profile.cleanup()
        except OSError: pass


def smoke_data_root(env, smoke):
    """Data root of a `--smoke-browser` check, or None for the account's default.

    Only the smoke check reads DESMOU_SMOKE_DATA_ROOT: a startup measurement
    (tools.startup_benchmark) gives every sample a fresh, empty data root through it on every
    platform, so the measurement never reads or writes a person's private data root and the
    browser discovery keeps the real environment (a per-user Chrome under LOCALAPPDATA).
    The value must be an existing absolute directory; a normal launch ignores it."""
    value = env.get('DESMOU_SMOKE_DATA_ROOT') if smoke else None
    if not value:
        return None
    path = Path(value)
    if not path.is_absolute() or not path.is_dir():
        raise ValueError('DESMOU_SMOKE_DATA_ROOT must name an existing absolute directory')
    return path


def packaged_tls(data_root, platform=None):
    """T014-A: a packaged build's OpenSSL may not find this computer's CA roots (desmou.tls);
    a source checkout keeps its Python's own. Returns desmou.tls.ensure's note or None."""
    platform = platform or sys.platform
    if not packaged() or platform == 'win32':  # Windows: Python reads the system store itself
        return None
    from desmou import tls
    from desmou.library import WorkspacePaths, default_root
    try:
        return tls.ensure(WorkspacePaths(data_root or default_root()).public_cache, platform)
    except (OSError, ValueError):
        return None  # HTTPS then fails closed on the certificate; offline use is unaffected


def launch(tab=False, lang='en', smoke=False):
    profile_startup = smoke and os.environ.get('DESMOU_STARTUP_PROFILE') == '1'
    phases = {}
    last = time.perf_counter()

    def phase(name):
        nonlocal last
        now = time.perf_counter()
        if profile_startup:
            phases[name] = round((now-last)*1000, 2)
        last = now

    exe = None if tab else find_browser()
    if not exe and not tab:
        print('No Chromium browser found. Install one or explicitly opt into --browser.', file=sys.stderr)
        return 2
    phase('browser_discovery_ms')
    try:
        data_root = smoke_data_root(os.environ, smoke)
    except ValueError as error:
        print('DesMou smoke check: %s.' % error, file=sys.stderr)
        return 2
    packaged_tls(data_root)
    s = Server(data_root)
    options = launch_options(data_root)  # D076/D081 opt-in; defaults on a missing or broken store
    s.static_cache = bool(options.get('static_cache'))
    s.browser_exe = exe  # R56: the Forum window uses the same Chromium (None with --browser)
    switches = launch_switches(options)
    if profile_startup:
        s.startup_profile = StartupProfile()
    phase('server_initialization_ms')
    thread = threading.Thread(target=s.serve_forever, daemon=True)
    thread.start()
    phase('server_thread_ms')
    proc = None
    profile = tempfile.TemporaryDirectory(prefix='desmou-profile-')
    phase('profile_creation_ms')
    # D080: only a one-time ticket goes into the browser's command line, never the session.
    url = s.origin + '/#boot:' + s.issue_launch_ticket() + ':' + lang
    # D064: separate windows are same-realm auxiliary documents of this app window. The
    # earlier separate-Chromium host stays available only behind an explicit flag.
    if not tab and not smoke and os.environ.get('DESMOU_NATIVE_WINDOWS') == '1':
        s.native_windows.launch = lambda ticket, geometry: NativeApp(exe, s.origin, ticket, geometry, switches)
    failure = None
    try:
        if profile_startup:
            s.startup_profile.mark('spawn')
        if tab:
            if not webbrowser.open(url):
                raise RuntimeError('browser fallback failed')
        else:
            proc = subprocess.Popen(command(exe, url, profile.name, switches), stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        phase('browser_spawn_ms')
        deadline = time.monotonic()+20
        while not s.ready.wait(0.05):
            if s.stop.is_set() or time.monotonic() >= deadline or (proc is not None and proc.poll() is not None):
                failure = ('launch_ticket_replay' if s.launch_replayed else 'browser_exit' if proc is not None and proc.poll() is not None
                           else 'authenticated_ready_timeout')
                raise RuntimeError('application readiness failed; try --browser explicitly')
        phase('authenticated_ready_wait_ms')
        if profile_startup:
            while not s.startup_profile.usable.wait(.05):
                if s.stop.is_set() or s.startup_profile.failure or time.monotonic() >= deadline or (proc is not None and proc.poll() is not None):
                    failure = ('launch_ticket_replay' if s.launch_replayed else 'bootstrap_failure' if s.startup_profile.failure
                               else 'browser_exit' if proc is not None and proc.poll() is not None else 'bootstrap_timeout')
                    raise RuntimeError('workspace bootstrap readiness failed')
            phases.update(s.startup_profile.snapshot())
            last = time.perf_counter()
        if smoke:
            print('DesMou browser readiness confirmed')
            return 0
        while not s.stop.wait(0.1):
            if proc is not None and proc.poll() is not None:
                break
        if s.launch_replayed:
            failure = 'launch_ticket_replay'
            print(REPLAYED, file=sys.stderr)
            return 2
        return 0
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError):
        failure = failure or 'launcher_error'
        print(REPLAYED if failure == 'launch_ticket_replay' else 'DesMou launch failed; check browser availability or use --browser.', file=sys.stderr)
        return 2
    finally:
        phase('ready_to_shutdown_ms')
        s.stop.set()
        s.shutdown()
        thread.join()
        s.native_windows.shutdown()
        s.forum_window.shutdown()
        s.github_window.shutdown()
        s.discord_window.shutdown()
        s.chat.shutdown()  # D202: the local-network chat stops with DesMou
        s.server_close()
        s.scheduler.close()
        s.navigator_models.close()  # D222: the idle unload timer of the optional model
        phase('server_shutdown_ms')
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        phase('browser_shutdown_ms')
        try:
            profile.cleanup()
        except OSError:
            print('Temporary browser profile cleanup incomplete.', file=sys.stderr)
        phase('profile_cleanup_ms')
        if profile_startup:
            report = {'launch_phases_ms': phases}
            if failure:
                report.update({'failure': failure, 'bootstrap': s.startup_profile.diagnostic()})
            print(json.dumps(report), flush=True)
