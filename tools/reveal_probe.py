"""Measure, on a real Windows, what DesMou's «open the folder» does (D266, S0).

Opens a new, empty, uniquely named folder the way DesMou does (desmou.api.reveal, the same code)
and reports whether its File Explorer window was found, how, how fast, and whether it ended up
maximized and in the foreground; then closes that window and removes the folder.

Run from a terminal, this process is not the one that received the last input (the terminal
is), which is DesMou's server's situation after a click in its window. The owner's measurement
inside DesMou itself (a click in the Chromium window and in the own window) is a person's
observation, recorded in the decisions.

    python tools/reveal_probe.py              # report as JSON, exit 0
    python tools/reveal_probe.py --strict     # exit 1 unless found, maximized and in front
    python tools/reveal_probe.py --keep       # leave the window and the folder open
"""
import argparse
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from desmou.api.reveal import Win32, reveal  # noqa: E402

WM_CLOSE = 0x0010


def describe(api, hwnd):
    if not hwnd:
        return None
    ctypes = api.ctypes
    name = ctypes.create_unicode_buffer(64)
    api.user32.GetClassNameW(hwnd, name, 64)
    return name.value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--strict', action='store_true', help='exit 1 unless found, maximized and in front')
    parser.add_argument('--keep', action='store_true', help='leave the window and the folder open')
    args = parser.parse_args(argv)
    if sys.platform != 'win32':
        print(json.dumps({'platform': sys.platform, 'skipped': 'Windows only: macOS and Linux are unchanged (D266)'}))
        return 0
    api = Win32()
    w = api.wintypes
    api.user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    folder =Path(tempfile.gettempdir()) / ('DesMou reveal probe ' + secrets.token_hex(3))
    folder.mkdir()
    report = {'platform': sys.platform, 'windows': sys.getwindowsversion().build,
              'foreground_before': describe(api, api.foreground())}
    started = time.monotonic()
    try:
        result = reveal(folder, api=api, background=False)
        report.update(result)
        report['total_ms'] = round((time.monotonic() - started) * 1000)
        report['foreground_after'] = describe(api, api.foreground())
    finally:
        if not args.keep:
            for hwnd, title in api.explorer_windows():
                if title.casefold().startswith(folder.name.casefold()):
                    api.user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            time.sleep(.5)
            shutil.rmtree(folder, ignore_errors=True)
    print(json.dumps(report, ensure_ascii=False))
    if args.strict and not (report.get('found') and report.get('maximized') and report.get('foreground')):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
