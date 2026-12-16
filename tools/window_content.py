"""OPT-092/093. Paired PDF and course sessions on one Linux display with or without popups."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from tools.memory_infra import slope_per_100


CYCLES = 500
POINTS = list(range(100, CYCLES + 1, 100))
KINDS = ('courses', 'documents')


def check(report, kind, tabs_only=False):
    """Reject incomplete runs and mismatched sampling before comparing any slopes."""
    if (report['window_soak'] != 'passed' or report['failed_cells'] or len(report['cells']) != 1
            or report['mode'] != 'headed' or report['os_window_identity'] != 'xwininfo'
            or report['memory_infra'] or report['arm'] != 'default' or report['layout'] != 'stacked'):
        raise ValueError('incompatible soak')
    cell = report['cells'][0]
    if tabs_only:
        if (cell.get('remounts') != 8*CYCLES or cell.get('decoded') != (8*CYCLES if kind == 'documents' else 0)
                or len(cell['samples']) != 11):
            raise ValueError('incomplete viewer control')
    returns = dict(default=167, reset=167, os_close=166) if not tabs_only else dict(default=0, reset=0, os_close=0)
    if (cell['view_kinds'] != kind or (cell['windows'], cell['views'], cell['cycles']) != (0 if tabs_only else 4, 8, CYCLES)
            or cell['return_methods'] != returns
            or not cell['pdf_slots_free'] or any(n != 0 for n in cell['orphans_after_last_cycle'].values())):
        raise ValueError('unexpected workload or incomplete cleanup')
    closed = [s for s in cell['samples'] if 'windows open' not in s['label']]
    if [s['label'] for s in closed] != ['cycle %d' % n for n in [0, 1, 10, 25, 50, 75]+POINTS]:
        raise ValueError('missing closed samples')
    for s in closed:
        if s['pages'] != 1 or s['app']['hosts'] or any(s['app']['detached'].values()):
            raise ValueError('stale registrations or pages')
    trend = cell['long_trend']
    if not trend or trend['cycles'] != POINTS:
        raise ValueError('unexpected trend interval')
    return cell


def compare(courses, documents, *, tabs_only=False):
    a, b = [check(report, kind, tabs_only) for report, kind in zip((courses, documents), KINDS)]
    if (a['browser_version'] != b['browser_version'] or courses['platform'] != documents['platform']
            or courses['python'] != documents['python']):
        raise ValueError('different hosts or browsers')
    result = {'cycles': POINTS, 'browser_version': a['browser_version'], 'kib_per_100_cycles': {},
              'unavailable': [], 'processes': {}, 'heap_bytes_per_100_cycles': {}}
    series = {}
    for kind, cell in zip(KINDS, (a, b)):
        trend = cell['long_trend']
        result['processes'][kind] = trend['processes']
        result['heap_bytes_per_100_cycles'][kind] = trend['heap_bytes_per_100_cycles']
        values = series[kind] = {}
        if trend['metric'] == 'pss':
            values['browser'] = trend['browser_kib']
            if 'renderer' in trend['by_role_kib_per_100_cycles']:
                values['renderer'] = trend['by_role_kib']['renderer']
            if 'browser' in trend['by_role_kib_per_100_cycles']:
                values['main'] = trend['by_role_kib']['browser']
        mappings = trend['renderer_pss_classes']
        if mappings and not mappings['missing'] and mappings['cycles'] == POINTS:
            values['anonymous'] = mappings['series_kib']['anonymous']
    for name in ('browser', 'renderer', 'anonymous', 'main'):
        left, right = (series[k].get(name) for k in KINDS)
        if not left or not right or len(left) != len(POINTS) or len(right) != len(POINTS):
            result['unavailable'].append(name)
            continue
        result['kib_per_100_cycles'][name] = {
            'courses': slope_per_100(list(zip(POINTS, left))),
            'documents': slope_per_100(list(zip(POINTS, right))),
            'documents_minus_courses': slope_per_100([(n, y-x) for n, x, y in zip(POINTS, left, right)])}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reverse', action='store_true', help='measure documents before courses')
    parser.add_argument('--tabs-only', action='store_true', help='remount the eight tabs without auxiliary windows')
    args = parser.parse_args(argv)
    reports = {}
    order = KINDS[::-1] if args.reverse else KINDS
    for kind in order:
        path = Path(('soak-tabs-' if args.tabs_only else 'soak-content-') + kind + '.json')
        print(json.dumps({'starting': kind, 'tabs_only': args.tabs_only}), flush=True)
        subprocess.run([sys.executable, '-m', 'tools.window_soak', '--cells', '0x8' if args.tabs_only else '4x8',
                        '--cycles', str(CYCLES), '--views', kind, '--out', str(path)], check=True)
        reports[kind] = json.loads(path.read_text(encoding='utf-8'))
    result = compare(**reports, tabs_only=args.tabs_only)
    print(json.dumps({'content_comparison': result, 'order': order, 'tabs_only': args.tabs_only}))


if __name__ == '__main__':
    main()
