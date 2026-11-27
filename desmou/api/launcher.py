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

from .server import Server
from .startup_profile import StartupProfile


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


def command(exe, url, profile):
    return [exe, '--app='+url, '--user-data-dir='+str(profile), '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-sync', '--disable-extensions', '--no-proxy-server']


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
    s = Server()
    if profile_startup:
        s.startup_profile = StartupProfile()
    phase('server_initialization_ms')
    thread = threading.Thread(target=s.serve_forever, daemon=True)
    thread.start()
    phase('server_thread_ms')
    proc = None
    profile = tempfile.TemporaryDirectory(prefix='desmou-profile-')
    phase('profile_creation_ms')
    url = s.origin + '/#' + s.secret + ':' + lang
    try:
        if profile_startup:
            s.startup_profile.mark('spawn')
        if tab:
            if not webbrowser.open(url):
                raise RuntimeError('browser fallback failed')
        else:
            proc = subprocess.Popen(command(exe, url, profile.name), stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        phase('browser_spawn_ms')
        deadline = time.monotonic()+20
        while not s.ready.wait(0.05):
            if time.monotonic() >= deadline or (proc is not None and proc.poll() is not None):
                raise RuntimeError('application readiness failed; try --browser explicitly')
        phase('authenticated_ready_wait_ms')
        if profile_startup:
            while not s.startup_profile.usable.wait(.05):
                if time.monotonic() >= deadline or (proc is not None and proc.poll() is not None):
                    raise RuntimeError('workspace bootstrap readiness failed')
            phases.update(s.startup_profile.snapshot())
            last = time.perf_counter()
        if smoke:
            print('DesMou browser readiness confirmed')
            return 0
        while not s.stop.wait(0.1):
            if proc is not None and proc.poll() is not None:
                break
        return 0
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError):
        print('DesMou launch failed; check browser availability or use --browser.', file=sys.stderr)
        return 2
    finally:
        phase('ready_to_shutdown_ms')
        s.shutdown()
        thread.join()
        s.server_close()
        s.scheduler.close()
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
            print(json.dumps({'launch_phases_ms': phases}), flush=True)
