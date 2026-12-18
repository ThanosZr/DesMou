"""Offline application entry point."""
import argparse
import os
from pathlib import Path
import sys

from . import __version__, packaged

REPORT = 'DESMOU_REPORT_FILE'


def quiet_streams():
    """A windowed packaged build (the Windows .exe, the macOS .app) starts without a console,
    so sys.stdout and sys.stderr are None and print() would fail: their output goes nowhere."""
    for name in ('stdout', 'stderr'):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, 'w', encoding='utf-8'))


def report_stream(env):
    """In a packaged build, `--smoke-browser` and `--package-check` write their lines to the file
    named by DESMOU_REPORT_FILE (an absolute path in an existing folder): tools/build_app.py reads
    them there, since a windowed build has no stdout. A normal start and a source checkout ignore it."""
    value = env.get(REPORT)
    if not value or not packaged():
        return None
    path = Path(value)
    if not path.is_absolute() or not path.parent.is_dir():
        raise ValueError(REPORT + ' must name a file in an existing folder by its absolute path')
    stream = open(path, 'w', encoding='utf-8', buffering=1)
    sys.stdout = sys.stderr = stream
    return stream


def child_environment(env=None):
    """PyInstaller points LD_LIBRARY_PATH (Linux) at the bundle for DesMou's own process and keeps
    the person's value in LD_LIBRARY_PATH_ORIG. Programs that DesMou starts (the browser, TeX, the
    file manager) get the person's value back, never the bundle's libraries. DesMou itself has
    loaded its libraries by then (the loader reads the variable at process start)."""
    env = os.environ if env is None else env
    bundle = getattr(sys, '_MEIPASS', None)
    for name in ('LD_LIBRARY_PATH', 'DYLD_LIBRARY_PATH'):
        original = env.pop(name + '_ORIG', None)
        if original is not None:
            env[name] = original
        elif bundle and env.get(name, '').split(os.pathsep)[0] == bundle:
            del env[name]
    return env


def main(argv=None):
    quiet_streams()
    if packaged():
        child_environment()
    parser = argparse.ArgumentParser(prog='DesMou' if packaged() else None, description='DesMou — Open Engineering Workspace')
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('--lang', choices=('en', 'el'), default='en')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--status', action='store_true')
    modes.add_argument('--solutions', action='store_true', help='open the signed-out solutions reader')
    modes.add_argument('--browser', action='store_true', help='explicit system browser fallback')
    modes.add_argument('--smoke-browser', action='store_true', help='launch, await authenticated UI, close')
    parser.add_argument('--window', action='store_true',
                        help="DesMou's own window with the system web view (pywebview), even if a Chromium browser exists")
    modes.add_argument('--package-check', action='store_true',
                       help='check what this build needs to start (offline, no window); prints JSON')
    args = parser.parse_args(argv)
    if args.window and (args.browser or args.solutions or args.status or args.package_check):
        parser.error('--window goes alone or with --smoke-browser')
    if args.smoke_browser or args.package_check:
        try:
            report_stream(os.environ)
        except (OSError, ValueError) as error:
            print('DesMou: %s.' % error, file=sys.stderr)
            return 2
    if args.status:
        message = {'en': 'Application foundation (T002)', 'el': 'Βάση εφαρμογής (T002)'}[args.lang]
        print(f'DesMou {__version__}: {message}')
        return 0
    if args.package_check:
        from .package_check import main as check
        return check()
    from .legacy import migrate, report
    report(migrate(), sys.stderr)
    from .api.launcher import launch
    if args.solutions:
        return launch(lang=args.lang, solutions=True)
    return launch(args.browser, args.lang, args.smoke_browser, window=args.window)


if __name__ == '__main__':
    raise SystemExit(main())
