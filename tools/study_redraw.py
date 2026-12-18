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


FAILURE_ARMS = ('headers404', 'consume404')
PDF_ARMS = ('reuse', 'replay', 'headers', 'consume', *FAILURE_ARMS)


def fail_repeats(server, body):
    '''Only this disposable server. Keep authentication, cache hits and bytes identical.'''
    class StatusControl(server.RequestHandlerClass):
        def reply(self, status, data, *args, **kwargs):
            if self.path == '/api/pdf-text' and status == 200 and data == body:
                with server.pdf_text_lock:
                    if server.sent_fixture:
                        status = 404
                    server.sent_fixture = True
            return super().reply(status, data, *args, **kwargs)

    server.sent_fixture = False
    server.RequestHandlerClass = StatusControl


def fixture_response():
    """Only our generated, unrotated first page. No caller-supplied PDF."""
    import pypdfium2 as pdf
    from desmou.api.pdf_preview import check_text
    doc = pdf.PdfDocument(fixture())
    try:
        page = doc[0]
        layer = page.get_textpage()
        width, height = page.get_size()
        text = layer.get_text_range()
        if 'DesMou' not in text or len(text) != layer.count_chars() or page.get_rotation():
            raise ValueError('unexpected PDF fixture')
        boxes = []
        for i in range(len(text)):
            l, b, r, t = layer.get_charbox(i)
            boxes.extend(max(0, min(10000, round(n * 10000))) for n in
                         (l/width, 1-t/height, r/width, 1-b/height))
        value = check_text(dict(pages=len(doc), page=1, text=text, boxes=boxes), 1, 1, True)
        return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()
    finally:
        doc.close()


def summarize(rows, stride, arm=None, routing=None):
    """Five equal steps after baseline. Never fit a partial or mixed series."""
    if [r['cycle'] for r in rows] != [stride*i for i in range(6)]:
        raise ValueError('incomplete sample series')
    for row in rows:
        expected = 8 * row['cycle'] + 1
        if any(row[key] != expected for key in ('checks', 'loads', 'draws', 'clears')):
            raise ValueError('incomplete viewer work')
        if row['urls'] != 1 or row['processes'] != rows[0]['processes']:
            raise ValueError('URL or process count changed')
        if arm in PDF_ARMS:
            # One viewer fetch. Extra operations run beside the cached viewer.
            wire = 1 if arm in ('reuse', 'replay') else expected
            bodies = expected if arm in ('consume', 'consume404', 'replay') else 1
            responses = 1 if arm == 'reuse' else expected
            errors = expected - 1 if arm in FAILURE_ARMS else 0
            if (row['textRequests'] != 1 or row['textErrors'] != errors or row['wire'] != wire
                    or row['bodies'] != bodies or row['ok'] != responses - errors or not row['hasText']):
                raise ValueError('incomplete PDF text work')
            if routing is not None:
                if (routing not in ('direct', 'routed') or row['routing'] != routing
                        or row['observed'] != wire or row['intercepted'] != (wire if routing == 'routed' else 0)
                        or row['blockMs'] != stride * 240 or row['missedBlocks']):
                    raise ValueError('inconsistent route comparison')
    summary = {}
    for key in ('browser', 'renderer', 'GPU'):
        slope = sum((i-3) * rows[i][key] for i in range(1, 6)) / 10
        summary[key] = dict(initial_kib=rows[0][key], final_kib=rows[-1][key])
        if stride == 100:
            summary[key]['kib_per_100'] = round(slope, 1)
    return summary


def idle_changes(rows, idle, delay):
    """Idle snapshots are separate from the six active samples."""
    end = rows[-1]
    if idle['idleMs'] < delay or any(idle[k] != end[k] for k in (
            'observed', 'intercepted', 'processes', 'wire', 'bodies', 'draws', 'loads', 'checks',
            'clears', 'urls', 'ok', 'textErrors', 'textRequests', 'hasText')):
        raise ValueError('work or processes changed during idle')
    return {key: idle[key] - end[key] for key in ('browser', 'renderer', 'GPU')}


def disposal_changes(idle, disposed, delay):
    """Compare equal delays on either side of cleanup, with no new work."""
    if (disposed['idleMs'] < delay or disposed['urls'] or idle['urls'] != 1
            or disposed['mounted'] or any(idle[k] != disposed[k] for k in (
                'observed', 'intercepted', 'processes', 'wire', 'bodies', 'draws', 'loads',
                'checks', 'ok', 'textErrors', 'textRequests'))):
        raise ValueError('inconsistent post-disposal sample')
    return {key: disposed[key] - idle[key] for key in ('browser', 'renderer', 'GPU')}


def held_changes(idle, held, delay):
    if not idle['mounted'] or not held['mounted'] or idle['urls'] != 1 or not held['hasText']:
        raise ValueError('viewer not retained')
    return idle_changes([idle], held, delay)


def measure(arm, stride, data, png, routing=None, idle_ms=0, dispose=False, hold=False):
    if (hold or dispose) and (not idle_ms or (hold and dispose)):
        raise ValueError('choose one second interval')
    with tempfile.TemporaryDirectory() as root, offline_public_sources():
        seed(root, courses_panel='popup')
        with running_server(root) as server:
            choose(server, intro=False)
            options = dict(origin=server.origin, secret=server.secret, arm=arm, stride=stride, routing=routing, idleMs=idle_ms, dispose=dispose, hold=hold,
                           file=hashlib.sha256(data).hexdigest(), digest=hashlib.sha256(png).hexdigest(),
                           png=base64.b64encode(png).decode('ascii'))
            if arm in PDF_ARMS:
                # Keep the actual authenticated HTTP handler and its cache hit path.
                if data != fixture():
                    raise ValueError('unknown fixture')
                response = fixture_response()
                server.workflow._statements['probe'] = (options['file'], data)
                server.pdf_texts[options['file'], 1] = response
                options['body'] = response.decode()
                if arm in FAILURE_ARMS:
                    fail_repeats(server, response)
            run = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                                 input=json.dumps(options), text=True, stdout=subprocess.PIPE,
                                 timeout=240, check=True)
    rows = json.loads(run.stdout)
    after = rows.pop() if dispose or hold else None
    idle = rows.pop() if idle_ms else None
    summary = summarize(rows, stride, arm, routing)
    if idle_ms:
        summary['idle_delta_kib'] = idle_changes(rows, idle, idle_ms)
        summary['idle'] = idle
    if hold:
        summary['held_delta_kib'] = held_changes(idle, after, idle_ms)
        summary['held'] = after
    if dispose:
        summary['disposal_delta_kib'] = disposal_changes(idle, after, idle_ms)
        summary['disposed'] = after
    print(json.dumps(dict(arm=arm, samples=rows, private_memory=summary)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arms', nargs='*', help='both, draw, clear, neither, cached, reuse, replay, headers, consume, headers404 or consume404')
    parser.add_argument('--smoke', action='store_true', help='five cycles per arm, no slope')
    parser.add_argument('--routes', action='store_true',
                        help='compare routed/direct then direct/routed at equal pacing for each PDF arm')
    parser.add_argument('--status', action='store_true',
                        help='four fresh direct sessions, 200/404/404/200, read every body, measure idle')
    parser.add_argument('--dispose', action='store_true',
                        help='404/200/200/404, idle with viewer, release it and idle again')
    parser.add_argument('--paired', action='store_true',
                        help='two equal idle periods, keep or release the viewer for the second')
    args = parser.parse_args()
    if args.paired and (args.status or args.routes or args.dispose or args.arms):
        parser.error('--paired has its own fixed sequence')
    if args.dispose and (args.status or args.routes or args.arms):
        parser.error('--dispose has its own fixed sequence')
    if args.status and (args.arms or args.routes):
        parser.error('--status has its own fixed sequence')
    if sys.platform != 'win32':
        parser.error('this private-memory measurement needs Windows')
    arms = args.arms or (*ARMS, *reversed(ARMS))
    if any(arm not in (*ARMS, 'cached', *PDF_ARMS) for arm in arms):
        parser.error('unknown arm')
    if args.routes and any(arm not in PDF_ARMS for arm in arms):
        parser.error('specify PDF arms for --routes')
    data = fixture()
    png = scan_pages(data, 5, 4)[1, 90]['png']
    if args.paired:
        # Reverse the order of the two conditions for the second HTTP status.
        for arm, release in (('consume404', False), ('consume404', True), ('consume', True), ('consume', False)):
            measure(arm, 1 if args.smoke else 100, data, png, 'direct', 1000 if args.smoke else 30000,
                    dispose=release, hold=not release)
        return
    if args.dispose:
        for arm in ('consume404', 'consume', 'consume', 'consume404'):
            measure(arm, 1 if args.smoke else 100, data, png, 'direct', 1000 if args.smoke else 30000, True)
        return
    if args.status:
        for arm in ('consume', 'consume404', 'consume404', 'consume'):
            measure(arm, 1 if args.smoke else 100, data, png, 'direct', 1000 if args.smoke else 30000)
        return
    for arm in arms:
        for routing in (('routed', 'direct', 'direct', 'routed') if args.routes else (None,)):
            measure(arm, 1 if args.smoke else 100, data, png, routing)


if __name__ == '__main__':
    main()
