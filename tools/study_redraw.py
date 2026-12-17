"""OPT-094, Windows Chrome. Synthetic raster replay, never a production renderer test."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from tools.browser_e2e import running_server
from tools.pdf_complex_fixture import fixture
from tools.scene_p1_e2e import choose
from tools.study_resume import scan_pages
from tools.synthetic_cache import seed, offline_public_sources


ARMS = ('both', 'draw', 'clear', 'neither')


def summarize(rows, stride):
    """Five equal steps after baseline. Never fit a partial or mixed series."""
    if [r['cycle'] for r in rows] != [stride*i for i in range(6)]:
        raise ValueError('incomplete sample series')
    for row in rows:
        expected = 8 * row['cycle'] + 1
        if any(row[key] != expected for key in ('checks', 'loads', 'draws', 'clears')):
            raise ValueError('incomplete viewer work')
        if row['urls'] != 1 or row['processes'] != rows[0]['processes']:
            raise ValueError('URL or process count changed')
    summary = {}
    for key in ('browser', 'renderer', 'GPU'):
        slope = sum((i-3) * rows[i][key] for i in range(1, 6)) / 10
        summary[key] = dict(initial_kib=rows[0][key], final_kib=rows[-1][key])
        if stride == 100:
            summary[key]['kib_per_100'] = round(slope, 1)
    return summary


def measure(arm, stride, data, png):
    with tempfile.TemporaryDirectory() as root, offline_public_sources():
        seed(root, courses_panel='popup')
        with running_server(root) as server:
            choose(server, intro=False)
            options = dict(origin=server.origin, secret=server.secret, arm=arm, stride=stride,
                           file=hashlib.sha256(data).hexdigest(), digest=hashlib.sha256(png).hexdigest(),
                           png=base64.b64encode(png).decode('ascii'))
            run = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                                 input=json.dumps(options), text=True, stdout=subprocess.PIPE,
                                 timeout=240, check=True)
    rows = json.loads(run.stdout)
    summary = summarize(rows, stride)
    print(json.dumps(dict(arm=arm, samples=rows, private_memory=summary)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arms', nargs='*', help='both, draw, clear, neither or cached (synthetic text response)')
    parser.add_argument('--smoke', action='store_true', help='five cycles per arm, no slope')
    args = parser.parse_args()
    if sys.platform != 'win32':
        parser.error('this private-memory measurement needs Windows')
    arms = args.arms or (*ARMS, *reversed(ARMS))
    if any(arm not in (*ARMS, 'cached') for arm in arms):
        parser.error('unknown arm')
    data = fixture()
    png = scan_pages(data, 5, 4)[1, 90]['png']
    for arm in arms:
        measure(arm, 1 if args.smoke else 100, data, png)


if __name__ == '__main__':
    main()
