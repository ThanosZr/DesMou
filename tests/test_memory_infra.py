"""OPT-030 memory attribution helpers: dump parsing, mapping classes, per-role trend."""
import importlib.util
import unittest

from tools import memory_infra as mi
from tools.memory_infra import memory_trend


def size(kib):
    return {'attrs': {'size': {'type': 'scalar', 'units': 'bytes', 'value': '%x' % (kib * 1024)}}}


EVENTS = [
    {'ph': 'M', 'pid': 7, 'name': 'process_name', 'args': {'name': 'Renderer'}},
    {'ph': 'v', 'pid': 7, 'name': 'explicitly_triggered',
     'args': {'dumps': {'process_totals': {'private_footprint_bytes': '%x' % (900 * 1024),
                                           'is_peak_rss_resettable': True, 'Odd-Key': 'ff'}}}},
    {'ph': 'v', 'pid': 7, 'name': 'explicitly_triggered',
     'args': {'dumps': {'allocators': {
         'malloc': size(300), 'malloc/allocated_objects': size(250),
         'partition_alloc': size(100), 'partition_alloc/partitions/buffer': size(90),
         'partition_alloc/partitions/Bad Name': size(5),
         'blink_gc': size(40), 'v8': size(60), 'shared_memory': size(70), 'discardable': size(10),
         'cc': size(20), 'web_cache/resource_x/http_example': size(3),
         'blink_objects': size(30), 'blink_objects/Document': size(12), 'blink_objects/odd type': size(1),
         'global/0x1234': size(999), 'Strange': size(1), 'gpu': {'attrs': {'size': {'type': 'string', 'value': 'x'}}}}}}},
    {'ph': 'X', 'pid': 7, 'name': 'ThreadControllerImpl::RunTask'},
    {'ph': 'v', 'pid': 9, 'args': {'dumps': {'allocators': {'malloc': size(5)}}}},
    'not an event',
]


class DumpParsing(unittest.TestCase):
    def test_events_of_a_pid_are_merged_and_names_filtered(self):
        dumps = mi.parse_dumps(EVENTS)
        self.assertEqual(sorted(dumps), [7, 9])
        renderer = dumps[7]
        self.assertEqual(renderer['name'], 'renderer')
        self.assertEqual(renderer['totals'], {'private_footprint_bytes': 900})
        self.assertEqual(renderer['allocators'], {
            'blink_gc': 40, 'blink_objects': 30, 'blink_objects.Document': 12, 'cc': 20, 'discardable': 10, 'malloc': 300,
            'malloc.allocated_objects': 250, 'partition_alloc': 100, 'partition_alloc.buffer': 90, 'shared_memory': 70, 'v8': 60})
        # global dumps, non-identifier names, sub-dumps outside the allowlist and
        # non-byte attributes are dropped
        text = repr(dumps)
        for dropped in ('global', 'Strange', 'Bad', 'http', 'resource', 'gpu', 'odd'):
            self.assertNotIn(dropped, text)
        self.assertIsNone(dumps[9]['name'])

    def test_attribute_heaps_shared_and_remainders_per_role(self):
        dump = {'success': True, 'processes': mi.parse_dumps(EVENTS)}
        # No pid is in the harness tree here: each one is kept apart as unmatched (review R-13).
        roles = mi.attribute(dump, {}, smaps=False)
        self.assertEqual(sorted(roles), ['unmatched:renderer', 'unmatched:unknown'])
        renderer = roles['unmatched:renderer']
        self.assertEqual(renderer['processes'], 1)
        self.assertEqual(renderer['heaps_kib'], 300 + 100 + 40 + 60)
        self.assertEqual(renderer['shared_kib'], 80)
        self.assertEqual(renderer['unattributed_footprint_kib'], 900 - 500)
        self.assertIsNone(renderer['pss'])
        self.assertIsNone(renderer['unattributed_anon_pss_kib'])
        self.assertEqual(roles['unmatched:unknown']['heaps_kib'], 5)
        self.assertIsNone(roles['unmatched:unknown']['unattributed_footprint_kib'])
        self.assertEqual(mi.unmatched(dump, {}), 2)

    def test_unmatched_pids_never_read_proc(self):
        # A dumped pid outside the browser tree may name another process (pid namespace or
        # reuse): its smaps must not be read, even with smaps on.
        dump = {'success': True, 'processes': mi.parse_dumps(EVENTS)}
        original = mi.smaps_classes
        mi.smaps_classes = lambda pid: self.fail('smaps read for unmatched pid %d' % pid)
        try:
            roles = mi.attribute(dump, {}, smaps=True)
        finally:
            mi.smaps_classes = original
        self.assertIsNone(roles['unmatched:renderer']['pss'])

    @unittest.skipUnless(importlib.util.find_spec('psutil'), 'role from switches needs psutil (browser CI jobs)')
    def test_matched_pid_gets_switch_role_and_smaps(self):
        class Proc:
            def name(self): return 'chrome'
            def cmdline(self): return ['chrome', '--type=renderer', '--top-chrome-webui']
        dump = {'success': True, 'processes': mi.parse_dumps(EVENTS)}
        original, read = mi.smaps_classes, []
        mi.smaps_classes = lambda pid: read.append(pid) or {'anon': 700, 'lib': 50}
        try:
            roles = mi.attribute(dump, {7: Proc()}, smaps=True)
        finally:
            mi.smaps_classes = original
        self.assertEqual(read, [7])
        self.assertEqual(roles['renderer:top_chrome']['pss'], 750)
        self.assertEqual(roles['renderer:top_chrome']['unattributed_anon_pss_kib'], 700 - 500)
        self.assertEqual(mi.unmatched(dump, {7: Proc()}), 1)


SMAPS = '''55d0c0000000-55d0c8000000 r-xp 00000000 08:01 1234 /opt/browser/chrome
Rss:                1000 kB
Pss:                 400 kB
55d0c8000000-55d0c9000000 r--p 00000000 08:01 1235 /opt/browser/resources.pak
Pss:                 100 kB
7f0000000000-7f0000100000 r-xp 00000000 08:01 1236 /usr/lib/x86_64-linux-gnu/libc.so.6
Pss:                  50 kB
7f0000100000-7f0000200000 rw-p 00000000 00:00 0
Pss:                 300 kB
7f0000200000-7f0000300000 rw-p 00000000 00:00 0 [anon:partition_alloc]
Pss:                 200 kB
7f0000300000-7f0000400000 rw-p 00000000 00:00 0 [anon:has space/and slash]
Pss:                   7 kB
7f0000400000-7f0000500000 rw-s 00000000 00:01 77 /memfd:shared_memory (deleted)
Pss:                  60 kB
7f0000500000-7f0000600000 rw-s 00000000 00:19 78 /dev/shm/.org.chromium.Chromium.x (deleted)
Pss:                  30 kB
7f0000600000-7f0000700000 r--p 00000000 08:01 79 /usr/share/fonts/truetype/synthetic.ttf
Pss:                  20 kB
55d0ca000000-55d0ca100000 rw-p 00000000 00:00 0 [heap]
Pss:                  11 kB
7ffd00000000-7ffd00100000 rw-p 00000000 00:00 0 [stack]
Pss:                   5 kB
7ffd00200000-7ffd00201000 r--p 00000000 00:00 0 [vvar]
Pss:                   0 kB
'''


class MappingClasses(unittest.TestCase):
    def test_classes_never_carry_file_names(self):
        classes = mi.parse_smaps(SMAPS)
        self.assertEqual(classes, {'anon': 300, 'anon:other': 7, 'anon:partition_alloc': 200, 'code': 400, 'file': 100,
                                   'font': 20, 'heap': 11, 'lib': 50, 'memfd': 60, 'shm': 30, 'special': 0, 'stack': 5})
        for key in classes:
            self.assertNotIn('/', key)
            self.assertNotIn('chrome', key)

    def test_mapping_class_cases(self):
        self.assertEqual(mi.mapping_class(''), 'anon')
        self.assertEqual(mi.mapping_class('[anon:v8]'), 'anon:v8')
        self.assertEqual(mi.mapping_class('[anon:' + 'x' * 60 + ']'), 'anon:other')
        self.assertEqual(mi.mapping_class('/SYSV00000000 (deleted)'), 'shm')
        self.assertEqual(mi.mapping_class('/opt/a/libfoo.so.1 (deleted)', 'r-xp'), 'lib')
        self.assertEqual(mi.mapping_class('/opt/a/icudtl.dat', 'r--p'), 'file')


def sample(cycle, pss_by_role, renderer_heaps=None, renderer_footprint=None):
    shot = {'label': 'cycle %d' % cycle, 'heap_used_bytes': 1000, 'dom_counters': {'nodes': 10, 'jsEventListeners': 0},
            'browser': {'pss_kib': sum(pss_by_role.values()), 'uss_kib': None, 'rss_kib': 1, 'processes': len(pss_by_role)},
            'browser_kib_by_role': {'pss': pss_by_role}}
    if renderer_heaps is not None:
        shot['memory_infra'] = {'by_role': {'renderer': {
            'processes': 1, 'heaps_kib': renderer_heaps, 'shared_kib': 5,
            'totals': {'private_footprint_bytes': renderer_footprint}, 'pss': pss_by_role['renderer'],
            'anon_pss_kib': renderer_footprint, 'unattributed_footprint_kib': renderer_footprint - renderer_heaps,
            'unattributed_anon_pss_kib': renderer_footprint - renderer_heaps,
            'allocators': {'blink_gc': renderer_heaps}, 'smaps': {'anon': renderer_footprint}}}}
    return shot


class Trend(unittest.TestCase):
    def test_renderer_only_classes_and_incomplete_samples(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        procs = [SimpleNamespace(pid=i, role=k) for i, k in enumerate(('renderer', 'gpu', 'renderer'))]
        classes = [{'anon': 30, 'memfd': 10, 'lib': 1}, {'anon:synthetic': 12, 'shm': 5, 'file': 2}]
        with patch.object(mi, 'smaps_classes', side_effect=classes):
            sample = mi.renderer_classes(procs, lambda p: p.role, 2)
        self.assertEqual(sample, dict(anonymous=42, shared=15, code=1, other=2))
        with patch.object(mi, 'smaps_classes', return_value=classes[0]):
            self.assertIsNone(mi.renderer_classes(procs, lambda p: p.role, 3))
        with patch.object(mi, 'smaps_classes', return_value=None):
            self.assertIsNone(mi.renderer_classes(procs, lambda p: p.role, 2))
        points = [(n, {'renderer_classes_kib': dict(sample, anonymous=n)}) for n in (100, 200, 300, 400)]
        points[1] = (200, {})
        trend = mi.renderer_trend(points)
        self.assertEqual(trend['missing'], [200])
        self.assertEqual(trend['series_kib']['shared'], [15]*3)
        self.assertEqual(trend['kib_per_100_cycles']['anonymous'], 100)
        self.assertIsNone(mi.renderer_trend(points[:2])['kib_per_100_cycles'])
        self.assertIsNone(mi.renderer_trend([(100, {})]))

    @unittest.skipUnless(importlib.util.find_spec('psutil'), 'window soak needs psutil (browser CI jobs)')
    def test_entering_roles_are_attributed(self):
        from tools.window_soak import long_trend
        samples = [sample(100, {'browser': 100, 'renderer': 200}),
                   sample(200, {'browser': 100, 'renderer': 210}),
                   sample(300, {'browser': 100, 'renderer': 220, 'utility:on_device_model': 50, 'broker': 5}),
                   sample(300, {'browser': 1}) | {'label': 'cycle 300, 4 windows open'}]
        trend = long_trend(samples)
        self.assertEqual(trend['roles_entering'], ['broker', 'utility:on_device_model'])
        self.assertEqual(trend['by_role_kib']['utility:on_device_model'], [0, 0, 50])
        self.assertEqual(trend['by_role_kib_per_100_cycles'], {'browser': 0.0, 'renderer': 10.0})
        self.assertIsNone(trend['memory_infra'])

    @unittest.skipUnless(importlib.util.find_spec('psutil'), 'window soak needs psutil (browser CI jobs)')
    def test_report_is_written_incrementally_and_atomically(self):
        """Iteration 08 review R-07: an interrupted soak keeps its samples up to the last one."""
        import json
        import tempfile
        from pathlib import Path
        from tools.window_soak import write_report
        report = {'window_soak': 'running', 'cells': [], 'failed_cells': []}
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'soak.json'
            write_report(out, report, {'cell': '4x8', 'samples': [sample(0, {'renderer': 1})]})
            partial = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(partial['window_soak'], 'running')
            self.assertEqual(partial['running_cell']['cell'], '4x8')
            self.assertEqual(len(partial['running_cell']['samples']), 1)
            report['cells'].append({'cell': '4x8'})
            write_report(out, report)
            done = json.loads(out.read_text(encoding='utf-8'))
            self.assertNotIn('running_cell', done)
            self.assertEqual(done['cells'], [{'cell': '4x8'}])
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()), ['soak.json'])  # no partial file left

    def test_memory_trend_slopes(self):
        points = [(n, sample(n, {'renderer': 100 + n}, renderer_heaps=50 + n // 10, renderer_footprint=80 + n))
                  for n in (100, 200, 300)]
        trend = memory_trend(points)
        renderer = trend['renderer']
        self.assertEqual(renderer['processes'], [1, 1, 1])
        self.assertEqual(renderer['per_100_cycles']['heaps_kib'], 10.0)
        self.assertEqual(renderer['per_100_cycles']['unattributed_footprint_kib'], 90.0)
        self.assertEqual(renderer['per_100_cycles']['allocator.blink_gc'], 10.0)
        self.assertEqual(renderer['series']['smaps.anon'], [180, 280, 380])
        self.assertNotIn('allocator.v8', {k for k, v in renderer['per_100_cycles'].items() if v})

    def test_failed_dump_is_left_out_and_listed(self):
        """Iteration 08 review R-12: one failed dump no longer discards the whole trend."""
        from tools.memory_infra import failed_dumps
        points = [(n, sample(n, {'renderer': 100 + n}, renderer_heaps=50 + n // 10, renderer_footprint=80 + n))
                  for n in (100, 200, 300, 400)]
        points[1][1]['memory_infra'] = {'error': 'trace_timeout'}
        trend = memory_trend(points)
        self.assertEqual(trend['renderer']['processes'], [1, 1, 1])
        self.assertEqual(trend['renderer']['per_100_cycles']['allocator.blink_gc'], 10.0)
        self.assertEqual(failed_dumps(points), [200])
        self.assertEqual(failed_dumps([(n, {'label': 'x'}) for n in (1, 2)]), [])  # no --memory-infra
        self.assertIsNone(memory_trend(points[:1]))

    def test_arm_effect_is_checked(self):
        """Iteration 08 review R-11: an arm whose switch is ignored is reported, not read as
        "no difference"."""
        try:
            from tools.window_soak import arm_effective
        except ImportError as error:  # the soak module needs the browser-job dependencies
            self.skipTest(str(error))
        with_top = [{'by_role': {'renderer': 1, 'renderer:top_chrome': 1}}]
        without = [{'by_role': {'renderer': 1}}]
        self.assertFalse(arm_effective('no_webui_omnibox', with_top))
        self.assertTrue(arm_effective('no_webui_omnibox', without))
        self.assertFalse(arm_effective('no_spare', [{'by_role': {'renderer': 2}}]))
        self.assertIsNone(arm_effective('default', with_top))

class WindowContent(unittest.TestCase):
    def pair(self):
        def report(kind, slope):
            samples = [{'label': 'cycle %d' % n, 'pages': 1, 'app': {'hosts': 0, 'detached': {'docs': 0}}}
                       for n in (0, 1, 10, 25, 50, 75, 100, 200, 300, 400, 500)]
            samples.insert(1, {'label': 'cycle 1, 4 windows open'})
            points = [100, 200, 300, 400, 500]
            series = [2000 + slope*n//100 for n in points]
            trend = dict(cycles=points, metric='pss', browser_kib=series, processes=[12]*5,
                         heap_bytes_per_100_cycles=50, by_role_kib={'renderer': series, 'browser': series},
                         by_role_kib_per_100_cycles={'renderer': slope, 'browser': slope},
                         renderer_pss_classes=dict(cycles=points, missing=[], series_kib={'anonymous': series}))
            cell = dict(samples=samples, long_trend=trend, browser_version='test', view_kinds=kind,
                        windows=4, views=8, cycles=500, pdf_slots_free=True,
                        return_methods=dict(default=167, reset=167, os_close=166),
                        orphans_after_last_cycle=dict(hosts=0, os_windows=0, pages=0, pdf_workers=0))
            return dict(window_soak='passed', platform='linux', python='3.12', failed_cells=[], cells=[cell],
                        mode='headed', os_window_identity='xwininfo', arm='default', memory_infra=False, layout='stacked')
        return report('courses', 17), report('documents', 12)

    def test_compare_closed_points_only_and_omit_missing_pss(self):
        from tools.window_content import compare
        a, b = self.pair()
        result = compare(a, b)
        self.assertEqual(result['unavailable'], [])
        for name in ('renderer', 'anonymous', 'browser', 'main'):
            self.assertEqual(result['kib_per_100_cycles'][name],
                             dict(courses=17, documents=12, documents_minus_courses=-5))
        b['cells'][0]['long_trend']['renderer_pss_classes']['missing'] = [300]
        partial = compare(a, b)
        self.assertEqual(partial['unavailable'], ['anonymous'])
        self.assertNotIn('anonymous', partial['kib_per_100_cycles'])
        a['cells'][0]['long_trend']['metric'] = 'rss'
        self.assertEqual(compare(a, b)['kib_per_100_cycles'], {})

    def test_tab_control_requires_all_decodes_and_no_popups(self):
        from tools.window_content import compare
        courses, documents = self.pair()
        for report in (documents, courses):
            cell = report['cells'][0]
            cell['samples'].pop(1)
            cell.update(windows=0, remounts=4000, decoded=4000 if report is documents else 0,
                        return_methods=dict(default=0, reset=0, os_close=0))
        result = compare(documents=documents, courses=courses, tabs_only=True)
        self.assertEqual(result['kib_per_100_cycles']['browser']['documents_minus_courses'], -5)
        with self.assertRaises(ValueError):
            compare(courses, documents)
        for changes in (dict(decoded=3999), dict(remounts=3999), dict(windows=1)):
            cell = documents['cells'][0]
            before = cell.copy()
            cell.update(changes)
            with self.assertRaises(ValueError):
                compare(courses, documents, tabs_only=True)
            cell.update(before)

    def test_reject_incomplete_or_unmatched_runs(self):
        from tools.window_content import compare
        for change in (lambda c: c.update(browser_version='other'), lambda c: c.update(cycles=499),
                       lambda c: c.update(view_kinds='mixed'), lambda c: c['return_methods'].update(reset=165),
                       lambda c: c['samples'].pop(3), lambda c: c['orphans_after_last_cycle'].update(pages=1),
                       lambda c: c['samples'][0]['app']['detached'].update(docs=1)):
            a, b = self.pair()
            change(b['cells'][0])
            with self.assertRaises(ValueError):
                compare(a, b)


if __name__ == '__main__':
    unittest.main()
