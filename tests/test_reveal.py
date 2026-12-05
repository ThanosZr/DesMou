"""A folder opened from DesMou comes up maximized and in front on Windows (D265, D266).

The Win32 calls are recorded by a fake; the real result on a Windows computer is measured by
tools/reveal_probe.py (the owner's computer; an observation on the CI's Windows runner)."""
from pathlib import PurePosixPath, PureWindowsPath
import sys
import unittest
from unittest import mock

from desmou.api import reveal as module
from desmou.api.reveal import SW_SHOWMAXIMIZED, bring_forward, front, pick, reveal, title_matches

FOLDER = PureWindowsPath(r'D:\DesMou data\Μαθήματα')


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FakeWin32:
    """Explorer windows that appear over time; records every call that changes something."""

    def __init__(self, clock, windows=(), appear=(), foreground=500, me=7, threads=None,
                 attach_ok=True, set_ok=True):
        self.clock = clock
        self.windows = list(windows)          # [(hwnd, title)] there from the start
        self.appear = list(appear)            # [(time, hwnd, title)]
        self.fg = foreground
        self.me = me
        self.threads = threads or {500: 11}
        self.attach_ok, self.set_ok = attach_ok, set_ok
        self.calls = []
        self.zoomed = set()

    def explorer_windows(self):
        shown = list(self.windows)
        for at, hwnd, title in self.appear:
            if self.clock() >= at:
                shown = [w for w in shown if w[0] != hwnd] + [(hwnd, title)]
        return shown

    def ensure_queue(self):
        self.calls.append(('queue',))

    def current_thread(self):
        return self.me

    def foreground(self):
        return self.fg

    def thread_of(self, hwnd):
        return self.threads.get(hwnd, 0)

    def attach(self, me, other, on):
        self.calls.append(('attach', me, other, on))
        return self.attach_ok

    def show(self, hwnd, command):
        self.calls.append(('show', hwnd, command))
        if command == SW_SHOWMAXIMIZED:
            self.zoomed.add(hwnd)

    def bring_to_top(self, hwnd):
        self.calls.append(('top', hwnd))

    def set_foreground(self, hwnd):
        self.calls.append(('foreground', hwnd))
        if self.set_ok:
            self.fg = hwnd
        return self.set_ok

    def is_zoomed(self, hwnd):
        return hwnd in self.zoomed


class TitleTests(unittest.TestCase):
    def test_the_folder_name_or_its_full_path(self):
        self.assertTrue(title_matches('Μαθήματα', FOLDER))
        self.assertTrue(title_matches('μαθήματα', FOLDER))  # case is ignored
        self.assertTrue(title_matches(str(FOLDER), FOLDER))  # «Display the full path in the title bar»
        self.assertTrue(title_matches('Μαθήματα - File Explorer', FOLDER))  # Windows 11
        self.assertTrue(title_matches('Μαθήματα - Εξερεύνηση αρχείων', FOLDER))

    def test_other_titles(self):
        self.assertFalse(title_matches('', FOLDER))
        self.assertFalse(title_matches(None, FOLDER))
        self.assertFalse(title_matches('Μαθήματα 2', FOLDER))
        self.assertFalse(title_matches('Downloads', FOLDER))
        self.assertFalse(title_matches('Παλιά Μαθήματα', FOLDER))


class PickTests(unittest.TestCase):
    def test_a_new_window_with_the_folder_first(self):
        windows = [(1, 'Μαθήματα'), (2, 'Μαθήματα')]
        self.assertEqual(pick(windows, {1}, FOLDER, 0.0), (2, 'new'))

    def test_an_old_window_with_the_folder_only_after_a_moment(self):
        windows = [(1, 'Μαθήματα'), (3, 'Downloads')]
        self.assertIsNone(pick(windows, {1, 3}, FOLDER, 0.1))
        self.assertEqual(pick(windows, {1, 3}, FOLDER, module.REUSE_AFTER), (1, 'reused'))

    def test_a_lone_new_window_with_another_title_last(self):
        windows = [(4, 'Local Disk (C:)')]
        self.assertIsNone(pick(windows, set(), FOLDER, module.REUSE_AFTER))
        self.assertEqual(pick(windows, set(), FOLDER, module.LONE_AFTER), (4, 'new-other-title'))
        # two new windows with other titles: neither is taken
        self.assertIsNone(pick(windows + [(5, 'Downloads')], set(), FOLDER, 5.0))

    def test_nothing(self):
        self.assertIsNone(pick([], set(), FOLDER, 5.0))


class BringForwardTests(unittest.TestCase):
    def test_new_window_comes_forward_maximized_with_the_input_attached(self):
        clock = Clock()
        api = FakeWin32(clock, windows=[(1, 'Downloads')], appear=[(0.2, 42, 'Μαθήματα')])
        result = bring_forward(FOLDER, {1}, api, clock=clock, sleep=clock.sleep)
        self.assertEqual(result['how'], 'new')
        self.assertTrue(result['found'] and result['foreground'] and result['maximized'] and result['attached'])
        self.assertGreaterEqual(result['find_ms'], 200)
        self.assertLess(result['find_ms'], 300)
        # attach to the foreground thread, show maximized, raise, then detach: in this order
        self.assertEqual(api.calls, [('queue',), ('attach', 7, 11, True), ('show', 42, SW_SHOWMAXIMIZED),
                                     ('top', 42), ('foreground', 42), ('attach', 7, 11, False)])

    def test_reused_window(self):
        clock = Clock()
        api = FakeWin32(clock, windows=[(9, 'Μαθήματα')])
        result = bring_forward(FOLDER, {9}, api, clock=clock, sleep=clock.sleep)
        self.assertEqual((result['how'], result['foreground']), ('reused', True))
        self.assertGreaterEqual(result['find_ms'], round(module.REUSE_AFTER * 1000))

    def test_no_window_within_the_time(self):
        clock = Clock()
        api = FakeWin32(clock, windows=[(1, 'Downloads')])
        result = bring_forward(FOLDER, {1}, api, clock=clock, sleep=clock.sleep)
        self.assertEqual(result['found'], False)
        self.assertEqual(api.calls, [])  # nothing touched
        self.assertGreaterEqual(clock.now, module.FIND_SECONDS)
        self.assertLess(clock.now, module.FIND_SECONDS + 0.2)

    def test_detached_even_if_showing_fails(self):
        clock = Clock()
        api = FakeWin32(clock, appear=[(0.0, 42, 'Μαθήματα')])

        def broken(hwnd, command):
            api.calls.append(('show', hwnd, command))
            raise OSError('gone')
        api.show = broken
        with self.assertRaises(OSError):
            bring_forward(FOLDER, set(), api, clock=clock, sleep=clock.sleep)
        self.assertEqual(api.calls[-1], ('attach', 7, 11, False))

    def test_no_attach_without_a_foreground_window_or_on_the_same_thread(self):
        clock = Clock()
        api = FakeWin32(clock, foreground=0)
        front(api, 42)
        self.assertNotIn('attach', [c[0] for c in api.calls])
        api = FakeWin32(clock, foreground=500, me=11)  # the foreground is on this thread already
        front(api, 42)
        self.assertNotIn('attach', [c[0] for c in api.calls])

    def test_refused_foreground_is_reported_not_hidden(self):
        clock = Clock()
        api = FakeWin32(clock, set_ok=False, attach_ok=False)
        result = front(api, 42)
        self.assertEqual((result['set_foreground'], result['foreground'], result['attached']), (False, False, False))
        self.assertTrue(result['maximized'])
        self.assertNotIn(('attach', 7, 11, False), api.calls)  # never detach what was not attached


class RevealTests(unittest.TestCase):
    def test_windows_opens_maximized_then_brings_forward(self):
        clock = Clock()
        api = FakeWin32(clock, windows=[(1, 'Downloads')])
        opened = []

        def startfile(path, **options):
            opened.append((path, options))
            api.appear.append((0.0, 42, 'Μαθήματα'))
        result = reveal(FOLDER, platform='win32', startfile=startfile, api=api, background=False)
        self.assertEqual(opened, [(str(FOLDER), {'show_cmd': SW_SHOWMAXIMIZED})])
        self.assertEqual((result['how'], result['foreground'], result['maximized']), ('new', True, True))

    def test_windows_in_the_background_does_not_wait(self):
        api = FakeWin32(Clock())
        gate = mock.Mock()
        with mock.patch.object(module, 'bring_forward', side_effect=lambda *a, **k: gate()) as forward:
            thread = reveal(FOLDER, platform='win32', startfile=lambda path, **o: None, api=api)
            thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertTrue(thread.daemon)
        forward.assert_called_once()
        self.assertEqual(forward.call_args.args[1], set())  # no window before

    def test_a_failure_while_bringing_forward_is_swallowed_in_the_background(self):
        api = FakeWin32(Clock())
        with mock.patch.object(module, 'bring_forward', side_effect=OSError('EnumWindows failed')):
            thread = reveal(FOLDER, platform='win32', startfile=lambda path, **o: None, api=api)
            thread.join(5)
        self.assertFalse(thread.is_alive())

    def test_macos_and_linux_unchanged(self):
        with mock.patch.object(module.subprocess, 'Popen') as popen, \
                mock.patch.object(module.shutil, 'which', return_value='/usr/bin/xdg-open'):
            popen.return_value.wait.return_value = 0
            # A POSIX path as on those systems (a plain string would become \\tmp\\x on the Windows runner)
            self.assertIsNone(reveal(PurePosixPath('/tmp/x'), platform='darwin'))
            self.assertIsNone(reveal(PurePosixPath('/tmp/x'), platform='linux'))
        self.assertEqual([c.args[0] for c in popen.call_args_list], [['open', '/tmp/x'], ['/usr/bin/xdg-open', '/tmp/x']])
        with mock.patch.object(module.shutil, 'which', return_value=None):
            with self.assertRaises(OSError):
                reveal(PurePosixPath('/tmp/x'), platform='linux')

    def test_the_inbox_uses_it(self):
        from desmou.api import inbox
        with mock.patch.object(module, 'reveal') as called:
            inbox._reveal('/tmp/x')
        called.assert_called_once_with('/tmp/x')

    @unittest.skipUnless(sys.platform == 'win32', 'the real user32 is on Windows only')
    def test_the_real_win32_calls_load_and_list(self):
        api = module.Win32()
        api.ensure_queue()
        self.assertIsInstance(api.explorer_windows(), list)
        self.assertGreater(api.current_thread(), 0)


if __name__ == '__main__':
    unittest.main()
