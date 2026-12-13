"""Local-only synthetic School pilot. Run python -m tools.school_demo --open or --check."""
import argparse
import http.client
import json
import tempfile
import threading
import webbrowser
from contextlib import contextmanager, nullcontext
from pathlib import Path

from desmou.core import gradestats, infra
from desmou.infra import server, store
from tools.browser_e2e import running_server
from tools.scene_p1_e2e import choose
from tools.synthetic_cache import seed_catalogue, offline_public_sources


def prepare(root):
    root.mkdir(exist_ok=True)
    if any(root.iterdir()):
        raise ValueError('demo requires an empty directory')
    incoming = root / 'incoming'
    incoming.mkdir()
    for i, number in enumerate(['3173', '3069', '1234', '4321']):
        exams = []
        for year in range(2020, 2027):
            for j, period in enumerate(gradestats.PERIODS):
                counts = [[g, 1 + (g * 3 + year + i + j) % 12] for g in range(11)] if j < 2 else [[4, 2], [6, 3]]
                exams.append(dict(year=year, period=period, scale={'max': 10, 'pass': 5, 'step': 0.5},
                                  histogram=counts, source={'kind': 'contribution'}))
        value = dict(format=gradestats.FORMAT, course=number, title='DEMO ' + number, exams=exams)
        (incoming / (number + '.json')).write_bytes(store.dump(value))
    data = root / 'data'
    store.collect(data, incoming)
    (data / 'infra.json').write_bytes(store.dump({'name': 'DEMO — synthetic'}))
    return data


@contextmanager
def service(data):
    httpd = server.make_server(data, port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield 'http://127.0.0.1:' + str(httpd.server_port)
    finally:
        httpd.shutdown()
        thread.join()
        httpd.server_close()


def check(root, data):
    with service(data) as url:
        client = infra.Infra(lambda: url, root / 'cache', env={})
        conn = http.client.HTTPConnection(url.split('//')[1], timeout=5)
        try:
            path = '/grades/v1/courses/3173.json'
            conn.request('GET', path)
            res = conn.getresponse()
            res.read()
            conn.request('GET', path, headers={'If-None-Match': res.getheader('ETag')})
            reply = conn.getresponse()
            reply.read()
            if res.status != 200 or reply.status != 304:
                raise RuntimeError('conditional request failed')
        finally:
            conn.close()
        rows = [client.grades('ntua-ece:course:' + n)['exams'] for n in ('3173', '3069', '1234', '4321')]
        if any(len(r) != 21 or sum(bool(e.get('suppressed')) for e in r) != 7 for r in rows):
            raise RuntimeError('invalid synthetic result')
    cold = infra.Infra(lambda: url, root / 'cache', env={}).grades('ntua-ece:course:3173')
    if not cold['offline'] or cold['exams'] != rows[0]:
        raise RuntimeError('offline cache failed')
    print(json.dumps(dict(courses=4, exams=84, suppressed=28, conditional=304, offline=True)))


@contextmanager
def demo(root, data):
    profile = root / 'profile'
    profile.mkdir()
    seed_catalogue(profile)
    with service(data) as url, offline_public_sources(), running_server(profile) as app:
        choose(app, intro=False)
        app.infra = infra.Infra(lambda: url, profile / 'cache', env={})
        script, mime = app.assets['/app.js']
        app.assets['/app.js'] = script + b'\n;' + Path(__file__).with_suffix('.js').read_bytes(), mime
        css, mime = app.assets['/shell.css']
        app.assets['/shell.css'] = css + b'\n.demo-local{position:fixed;top:0;left:50%;transform:translateX(-50%);z-index:9999;background:#ffdd65;color:#171923;padding:6px;border-radius:6px}#demo-grades{width:min(90vw,760px);max-height:85vh;overflow:auto}', mime
        yield app.origin + '/#' + app.secret + ':el'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args()
    with (nullcontext(args.root) if args.root else tempfile.TemporaryDirectory()) as folder:
        root = Path(folder).resolve()
        data = prepare(root)
        if args.check:
            return check(root, data)
        with demo(root, data) as address:
            print('DEMO — synthetic data only. Ctrl+C to exit.', address, flush=True)
            if args.open:
                webbrowser.open(address)
            try:
                threading.Event().wait()
            except KeyboardInterrupt:
                pass


if __name__ == '__main__':
    main()
