"""Open a folder in the system's file manager; on Windows maximized and in front (D265, D266).

Windows gives the foreground only to the process that received the person's last input. A click
in DesMou's window is input to the browser's (or the own window's) process, so a folder that
DesMou's server opens with ShellExecute comes up behind, at normal size, its taskbar button
flashing. Here the folder is opened maximized (``show_cmd``), then its File Explorer window
(class ``CabinetWClass``) is looked for, for at most two seconds, and brought to the front: the
looking thread attaches its input to the foreground thread (``AttachThreadInput``), which lets
``SetForegroundWindow`` succeed, and detaches again. macOS (``open`` brings Finder forward) and
Linux (the window manager decides) are unchanged.

The Win32 calls sit behind a small interface (``Win32``), so the choice of window and the order
of the calls are tested on every system with a recorded fake; ``tools/reveal_probe.py`` measures
the real result on a Windows computer.
"""
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path, PurePath

SW_SHOWMAXIMIZED = 3
EXPLORER_CLASS = 'CabinetWClass'
FIND_SECONDS = 2.0      # the longest wait for the folder's window
STEP_SECONDS = 0.05     # between two looks
REUSE_AFTER = 0.4       # an already open window showing the folder is taken after this, if no new one came
LONE_AFTER = 1.0        # a single new Explorer window whose title did not match is taken after this


def reveal(folder, *, platform=None, startfile=None, api=None, background=True):
    """Open ``folder`` in the file manager. On Windows returns the thread that brings its window
    forward (``background``) or that step's result (a dict); elsewhere ``None``."""
    platform = platform or sys.platform
    folder = _path(folder)
    if platform == 'win32':
        return reveal_windows(folder, startfile=startfile, api=api, background=background)
    opener = 'open' if platform == 'darwin' else shutil.which('xdg-open')
    if not opener:
        raise OSError('no file manager opener')
    process = subprocess.Popen([opener, str(folder)], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    threading.Thread(target=process.wait, daemon=True).start()
    return None


def reveal_windows(folder, *, startfile=None, api=None, background=True, clock=time.monotonic, sleep=time.sleep):
    api = api or Win32()
    startfile = startfile or os.startfile  # noqa: the folder itself, never a file in it
    try:
        before = {hwnd for hwnd, _ in api.explorer_windows()}
    except OSError:
        before = set()
    startfile(str(folder), show_cmd=SW_SHOWMAXIMIZED)
    if not background:
        return bring_forward(folder, before, api, clock=clock, sleep=sleep)
    thread = threading.Thread(target=_quietly, args=(bring_forward, folder, before, api),
                              name='desmou-reveal', daemon=True)
    thread.start()
    return thread


def _path(folder):
    return folder if isinstance(folder, PurePath) else Path(folder)


def _quietly(function, *args):
    try:
        function(*args)
    except Exception:  # noqa: the folder is open already; bringing it forward is a courtesy
        pass


def title_matches(title, folder):
    """Whether an Explorer window's title names ``folder``: its name or full path (the «Display the
    full path in the title bar» option), alone or before « - File Explorer» (Windows 11)."""
    text = (title or '').strip().casefold()
    if not text:
        return False
    for name in {folder.name.casefold(), str(folder).casefold()}:
        if name and (text == name or text.startswith(name + ' - ')):
            return True
    return False


def pick(windows, before, folder, elapsed):
    """The folder's window among ``windows`` [(hwnd, title)], or None to look again later.
    A new window naming the folder first; an old one naming it (Explorer reused it) after
    REUSE_AFTER; a lone new window with another title (a drive, a special folder) after LONE_AFTER."""
    new = [(hwnd, title) for hwnd, title in windows if hwnd not in before]
    for hwnd, title in new:
        if title_matches(title, folder):
            return hwnd, 'new'
    if elapsed >= REUSE_AFTER:
        for hwnd, title in windows:
            if hwnd in before and title_matches(title, folder):
                return hwnd, 'reused'
    if elapsed >= LONE_AFTER and len(new) == 1:
        return new[0][0], 'new-other-title'
    return None


def bring_forward(folder, before, api, *, clock=time.monotonic, sleep=time.sleep, timeout=FIND_SECONDS):
    """Look for the folder's Explorer window and bring it forward maximized; the result says what
    happened (also what a person's Windows did, through ``tools/reveal_probe.py``)."""
    folder = _path(folder)
    start = clock()
    found = None
    while True:
        elapsed = clock() - start
        found = pick(api.explorer_windows(), before, folder, elapsed)
        if found or elapsed >= timeout:
            break
        sleep(STEP_SECONDS)
    result = {'found': bool(found), 'how': found[1] if found else None,
              'find_ms': round((clock() - start) * 1000)}
    if not found:
        return result
    result.update(front(api, found[0]))
    return result


def front(api, hwnd):
    """Show ``hwnd`` maximized and make it the foreground window."""
    api.ensure_queue()  # AttachThreadInput needs a message queue on both threads
    me = api.current_thread()
    foreground = api.foreground()
    other = api.thread_of(foreground) if foreground else 0
    attached = False
    if other and other != me:
        attached = bool(api.attach(me, other, True))
    try:
        api.show(hwnd, SW_SHOWMAXIMIZED)
        api.bring_to_top(hwnd)
        accepted = bool(api.set_foreground(hwnd))
    finally:
        if attached:
            api.attach(me, other, False)
    return {'attached': attached, 'set_foreground': accepted,
            'foreground': api.foreground() == hwnd, 'maximized': bool(api.is_zoomed(hwnd))}


class Win32:
    """The few user32/kernel32 calls of this module (Windows only)."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ctypes, self.wintypes = ctypes, wintypes
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        self.EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows.argtypes = [self.EnumProc, wintypes.LPARAM]
        user32.EnumWindows.restype = wintypes.BOOL
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
        user32.AttachThreadInput.restype = wintypes.BOOL
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.BringWindowToTop.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.restype = wintypes.BOOL
        user32.IsZoomed.argtypes = [wintypes.HWND]
        user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
        kernel32.GetCurrentThreadId.restype = wintypes.DWORD
        self.user32, self.kernel32 = user32, kernel32

    def explorer_windows(self):
        found = []
        ctypes, user32 = self.ctypes, self.user32

        def each(hwnd, _):
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, name, 64)
            if name.value == EXPLORER_CLASS and user32.IsWindowVisible(hwnd):
                size = user32.GetWindowTextLengthW(hwnd)
                text = ctypes.create_unicode_buffer(size + 1)
                user32.GetWindowTextW(hwnd, text, size + 1)
                found.append((int(hwnd), text.value))
            return True
        if not user32.EnumWindows(self.EnumProc(each), 0):
            raise OSError('EnumWindows failed')
        return found

    def ensure_queue(self):
        message = self.wintypes.MSG()
        self.user32.PeekMessageW(self.ctypes.byref(message), None, 0, 0, 0)  # PM_NOREMOVE

    def current_thread(self):
        return int(self.kernel32.GetCurrentThreadId())

    def foreground(self):
        return int(self.user32.GetForegroundWindow() or 0)

    def thread_of(self, hwnd):
        return int(self.user32.GetWindowThreadProcessId(hwnd, None))

    def attach(self, me, other, on):
        return self.user32.AttachThreadInput(me, other, bool(on))

    def show(self, hwnd, command):
        return self.user32.ShowWindow(hwnd, command)

    def bring_to_top(self, hwnd):
        return self.user32.BringWindowToTop(hwnd)

    def set_foreground(self, hwnd):
        return self.user32.SetForegroundWindow(hwnd)

    def is_zoomed(self, hwnd):
        return self.user32.IsZoomed(hwnd)
