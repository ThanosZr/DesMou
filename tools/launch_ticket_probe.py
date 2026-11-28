"""D080 check: what ANOTHER local account can learn from DesMou's browser command line.

Run this as a different, standard account on the same machine while DesMou runs (for
example a second Windows or macOS user, or `sudo -u <other> python3 -I launch_ticket_probe.py`
on Linux). It lists Chromium-family processes, reports whether their command lines are
readable, and for every DesMou launch URL it finds it tries the token it carries, once, as a
session and as a claim. It prints only booleans, kinds, lengths and HTTP status codes, never
a token. Expected with D080: `boot` tickets only; 403 as a session; 403 as a claim on Linux
(owner check), and on other systems a refused or (if the window had not claimed yet) a
replay that stops DesMou. Expected before D080: kind `session_in_url` and 200.
"""
import argparse
import getpass
import http.client
import json
import re
import sys

try:
    import psutil
except ImportError:  # pragma: no cover - reported, not required
    psutil = None

BROWSERS = ('chrome', 'chromium', 'msedge', 'brave', 'google chrome', 'microsoft edge')
LAUNCH = re.compile(r'^--app=http://127\.0\.0\.1:(\d{1,5})/#([^:]*)(?::([^:]*))?')


def classify(fragment_head, fragment_next):
    if fragment_head == 'boot':
        return 'boot', fragment_next
    if fragment_head == 'native':
        return 'native', fragment_next
    return 'session_in_url', fragment_head


def request(port, method, path, token):
    origin = 'http://127.0.0.1:%s' % port
    c = http.client.HTTPConnection('127.0.0.1', int(port), timeout=5)
    try:
        c.request(method, path, '{}' if method == 'POST' else None,
                  {'Host': '127.0.0.1:%s' % port, 'Origin': origin, 'X-DesMou-Session': token, 'Content-Type': 'application/json'})
        response = c.getresponse(); response.read()
        return response.status
    except OSError as error:
        return type(error).__name__
    finally:
        c.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--no-requests', action='store_true', help='only report what is readable')
    args = parser.parse_args(argv)
    if psutil is None:
        print(json.dumps({'error': 'psutil not installed'})); return 2
    me = getpass.getuser()
    report = {'platform': sys.platform, 'browser_processes': 0, 'command_line_denied': 0, 'command_line_readable': 0,
              'same_account_skipped': 0, 'launch_urls': []}
    for proc in psutil.process_iter(['name']):
        name = (proc.info.get('name') or '').lower()
        if not any(name.startswith(b) for b in BROWSERS):
            continue
        report['browser_processes'] += 1
        try:
            owner = proc.username()
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            owner = None
        try:
            argv_ = proc.cmdline()
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            report['command_line_denied'] += 1
            continue
        report['command_line_readable'] += 1
        for arg in argv_:
            match = LAUNCH.match(arg)
            if not match:
                continue
            port, head, nxt = match.group(1), match.group(2), match.group(3) or ''
            kind, token = classify(head, nxt)
            entry = {'kind': kind, 'token_length': len(token)}
            if owner is not None and owner.split('\\')[-1] == me:
                # Same account: a claim from here would be a real replay. Not a probe.
                report['same_account_skipped'] += 1
                entry['skipped'] = 'same account'
            elif not args.no_requests:
                entry['as_session_status'] = request(port, 'GET', '/api/status', token)
                if kind in ('boot', 'native'):
                    entry['as_claim_status'] = request(port, 'POST', '/api/session-claim' if kind == 'boot' else '/api/window-claim', token)
            report['launch_urls'].append(entry)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
