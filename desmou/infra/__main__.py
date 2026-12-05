"""python -m desmou.infra serve|collect|check (see desmou/infra/__init__.py and docs/DESMOU_INFRA.md)."""
import argparse
import json
import sys

from desmou.infra import server, store


def main(argv=None):
    p = argparse.ArgumentParser(prog='python -m desmou.infra', description="DesMou's infrastructure service (grade statistics).")
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('serve', help='serve the well-known file and the statistics')
    s.add_argument('--data', required=True)
    s.add_argument('--host', default='127.0.0.1')
    s.add_argument('--port', type=int, default=8470)
    c = sub.add_parser('collect', help='validate and merge the aggregates of an incoming folder')
    c.add_argument('--data', required=True)
    c.add_argument('--incoming', required=True)
    k = sub.add_parser('check', help='validate a data folder and rewrite its index')
    k.add_argument('--data', required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == 'serve':
            store.check(a.data)
            httpd = server.make_server(a.data, a.host, a.port)
            print(json.dumps({'serving': f'http://{a.host}:{httpd.server_address[1]}', 'data': a.data}), flush=True)
            httpd.serve_forever()
        elif a.cmd == 'collect':
            print(json.dumps(store.collect(a.data, a.incoming), ensure_ascii=False))
        else:
            print(json.dumps({'courses': sorted(store.check(a.data)['courses'])}))
    except (OSError, ValueError) as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
