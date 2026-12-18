"""D080: one-time launch ticket on the browser command line instead of the session secret,
and the Linux owner check of the claiming socket."""
import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from desmou.api.peer import peer_uid, same_user
from tools.browser_e2e import running_server

LINUX = sys.platform.startswith('linux')
LITTLE = sys.byteorder == 'little'

CLAIM_AS_OTHER_ACCOUNT = r'''
import http.client, json, sys
port, origin, token, path = sys.argv[1:5]
c = http.client.HTTPConnection('127.0.0.1', int(port), timeout=5)
c.request('POST', path, '{}', {'Origin': origin, 'X-DesMou-Session': token, 'Content-Type': 'application/json'})
r = c.getresponse(); r.read(); print(r.status)
'''


def call(server, path, token, data=None, method='POST'):
    c = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    try:
        body = None if method == 'GET' else json.dumps({} if data is None else data)
        c.request(method, path, body, {'Origin': server.origin, 'X-DesMou-Session': token, 'Content-Type': 'application/json'})
        r = c.getresponse()
        return r.status, json.loads(r.read())
    finally:
        c.close()


class LaunchTicketHTTP(unittest.TestCase):
    def test_claim_once_then_replay_stops_the_service(self):
        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            ticket = server.issue_launch_ticket()
            self.assertRegex(ticket, '^[0-9a-f]{64}$')
            self.assertNotEqual(ticket, server.secret)
            self.assertEqual(call(server, '/api/status', ticket, method='GET')[0], 403)  # a ticket is no session
            self.assertEqual(call(server, '/api/planner', ticket, method='GET')[0], 403)
            self.assertEqual(call(server, '/api/session-claim', '0' * 64)[0], 403)  # unknown ticket
            self.assertEqual(call(server, '/api/session-claim', server.secret)[0], 403)  # the session is no ticket
            self.assertEqual(call(server, '/api/session-claim', ticket, {'extra': 1})[0], 404)  # body must be {}
            self.assertFalse(server.stop.is_set())
            self.assertFalse(server.ready.is_set())
            status, row = call(server, '/api/session-claim', ticket)
            self.assertEqual(status, 200)
            # The claim also stands for /api/ready (one round trip at startup).
            self.assertEqual(row, {'session': server.secret, 'ready': True, 'profile_startup': False, 'native_windows': False, 'host': 'app'})  # host: USER D257
            self.assertTrue(server.ready.is_set())
            self.assertEqual(call(server, '/api/status', row['session'], method='GET')[0], 200)
            self.assertFalse(server.launch_replayed)
            self.assertEqual(call(server, '/api/session-claim', ticket)[0], 403)  # replay
            self.assertTrue(server.launch_replayed)
            self.assertTrue(server.stop.is_set())

    def test_connection_and_rejected_get_do_not_imply_document_or_claim(self):
        from desmou.api.startup_profile import StartupProfile
        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            server.startup_profile = profile = StartupProfile()
            profile.mark('spawn')
            ticket = server.issue_launch_ticket()
            self.assertEqual(call(server, '/api/status', ticket, method='GET')[0], 403)
            early = profile.diagnostic(elapsed=True)
            self.assertEqual(set(early['since_spawn_ms']), {'connection', 'first_get'})
            self.assertEqual(early['claim'], 'unobserved')
            self.assertNotIn(ticket, json.dumps(early))
            self.assertNotIn('/api/status', json.dumps(early))
            self.assertEqual(call(server, '/api/session-claim', ticket)[0], 200)
            later = profile.diagnostic(elapsed=True)
            self.assertEqual(later['claim'], 'in_time')
            for key, stamp in early['since_spawn_ms'].items():
                self.assertEqual(later['since_spawn_ms'][key], stamp)

    def test_profile_only_measures_matching_ticket_at_the_expiry_check(self):
        from desmou.api.startup_profile import StartupProfile
        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            for ttl, status, result in ((-1, 403, 'expired'), (30, 200, 'in_time')):
                server.startup_profile = profile = StartupProfile()
                ticket = server.issue_launch_ticket(ttl=ttl)
                profile.mark('spawn')
                self.assertEqual(call(server, '/api/session-claim', '0' * 64)[0], 403)
                before = profile.diagnostic(elapsed=True)
                self.assertEqual(before['claim'], 'unobserved')
                self.assertNotIn('claim_margin_ms', before)
                self.assertEqual(call(server, '/api/session-claim', ticket)[0], status)
                after = profile.diagnostic(elapsed=True)
                self.assertEqual(after['claim'], result)
                self.assertEqual(after['claim_margin_ms'] >= 0, ttl > 0)
                self.assertGreaterEqual(after['since_spawn_ms']['claim_checked'], 0)
                self.assertNotIn(ticket, json.dumps(after))
                self.assertNotIn(server.secret, json.dumps(after))
                self.assertNotIn('claim_checked', before['markers'])

    def test_expired_and_superseded_tickets_are_refused_without_stopping(self):
        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            expired = server.issue_launch_ticket(ttl=-1)
            self.assertEqual(call(server, '/api/session-claim', expired)[0], 403)
            first, second = server.issue_launch_ticket(), server.issue_launch_ticket()
            self.assertEqual(call(server, '/api/session-claim', first)[0], 403)
            self.assertFalse(server.stop.is_set())
            self.assertEqual(call(server, '/api/session-claim', second)[0], 200)
            self.assertFalse(server.stop.is_set())

    @unittest.skipUnless(LINUX and hasattr(os, 'geteuid') and os.geteuid() == 0, 'needs root on Linux to act as a second account')
    def test_another_local_account_cannot_claim(self):
        """A process of another account that read the ticket (and a native window ticket)
        from the command line is refused; the window can still claim afterwards."""
        def as_nobody(server, token, path):
            out = subprocess.run([sys.executable, '-I', '-c', CLAIM_AS_OTHER_ACCOUNT, str(server.server_port), server.origin, token, path],
                                 capture_output=True, text=True, timeout=20, env={}, cwd='/',
                                 preexec_fn=lambda: (os.setgroups([]), os.setgid(65534), os.setuid(65534)))
            return int(out.stdout.strip())

        class Host:
            def exited(self): return False
            def close(self): pass

        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            ticket = server.issue_launch_ticket()
            self.assertEqual(as_nobody(server, ticket, '/api/session-claim'), 403)
            self.assertFalse(server.stop.is_set())
            self.assertEqual(call(server, '/api/session-claim', ticket)[0], 200)
            tickets = []
            server.native_windows.launch = lambda t, g: (tickets.append(t), Host())[1]
            view = {'id': 'view-1', 'kind': 'course', 'ref': 'synthetic', 'visible': True, 'page': 1, 'zoom': 100, 'year': '', 'period': ''}
            self.assertEqual(call(server, '/api/windows/create', server.secret,
                                  {'view': view, 'geometry': {'x': 0, 'y': 0, 'width': 900, 'height': 700}, 'lang': 'en'})[0], 200)
            self.assertEqual(as_nobody(server, tickets[0], '/api/window-claim'), 403)
            self.assertEqual(call(server, '/api/window-claim', tickets[0])[0], 200)


class LoopbackPeer(unittest.TestCase):
    @unittest.skipUnless(LINUX, 'socket owners are read from /proc/net on Linux')
    def test_owner_of_a_real_loopback_connection(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0)); listener.listen()
            with socket.create_connection(listener.getsockname()) as client:
                conn, address = listener.accept()
                with conn:
                    self.assertEqual(address, client.getsockname())
                    self.assertEqual(peer_uid(address, conn.getsockname()), os.geteuid())
                    self.assertTrue(same_user(address, conn.getsockname()))
                    self.assertFalse(same_user(address, conn.getsockname(), uid=os.geteuid() + 1))
                    # Reversed ends name the server's own accepted socket (same account here);
                    # a port pair with no socket has no owner.
                    self.assertEqual(peer_uid(conn.getsockname(), address), os.geteuid())
                    self.assertIsNone(peer_uid(('127.0.0.1', 1), conn.getsockname()))

    @unittest.skipUnless(LITTLE, 'the literal rows below are little-endian')
    def test_table_rows_ipv4_and_mapped_ipv6(self):
        header = '  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n'
        v4 = '   0: 0100007F:A3F5 0100007F:1F90 01 00000000:00000000 00:00000000 00000000  1000        0 11 1 0 20 4 30 10 -1\n'
        v6 = ('   0: 0000000000000000FFFF00000100007F:A3F6 0000000000000000FFFF00000100007F:1F90 01 '
              '00000000:00000000 00:00000000 00000000  1001        0 12 1 0 20 4 30 10 -1\n')
        with tempfile.TemporaryDirectory() as temp:
            tcp, tcp6 = Path(temp, 'tcp'), Path(temp, 'tcp6')
            tcp.write_text(header + v4, encoding='ascii'); tcp6.write_text(header + v6, encoding='ascii')
            tables = (str(tcp), str(tcp6))
            self.assertEqual(peer_uid(('127.0.0.1', 0xA3F5), ('127.0.0.1', 0x1F90), tables), 1000)
            self.assertEqual(peer_uid(('127.0.0.1', 0xA3F6), ('127.0.0.1', 0x1F90), tables), 1001)
            self.assertIsNone(peer_uid(('127.0.0.1', 0xA3F7), ('127.0.0.1', 0x1F90), tables))
            self.assertTrue(same_user(('127.0.0.1', 0xA3F5), ('127.0.0.1', 0x1F90), 'linux', tables, uid=1000))
            self.assertFalse(same_user(('127.0.0.1', 0xA3F6), ('127.0.0.1', 0x1F90), 'linux', tables, uid=1000))

    def test_lookup_failure_refuses_on_linux_and_other_platforms_are_not_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = (str(Path(temp, 'none')), str(Path(temp, 'none6')))
            unreadable = (temp, temp)  # a directory: the read fails
            self.assertFalse(same_user(('127.0.0.1', 1), ('127.0.0.1', 2), 'linux', missing, uid=0))
            self.assertFalse(same_user(('127.0.0.1', 1), ('127.0.0.1', 2), 'linux', unreadable, uid=0))
            for platform in ('win32', 'darwin'):
                self.assertTrue(same_user(('127.0.0.1', 1), ('127.0.0.1', 2), platform, missing, uid=0))


class ProbeTool(unittest.TestCase):
    def test_launch_url_kinds(self):
        from tools.launch_ticket_probe import LAUNCH, classify
        cases = {'--app=http://127.0.0.1:4321/#boot:' + 'a' * 64 + ':el': ('boot', 64),
                 '--app=http://127.0.0.1:4321/#native:' + 'b' * 32: ('native', 32),
                 '--app=http://127.0.0.1:4321/#' + 'C' * 43 + ':en': ('session_in_url', 43)}
        for arg, (kind, length) in cases.items():
            match = LAUNCH.match(arg)
            got_kind, token = classify(match.group(2), match.group(3) or '')
            self.assertEqual((got_kind, len(token)), (kind, length))
        self.assertIsNone(LAUNCH.match('--app=https://example.org/#boot:x'))


if __name__ == '__main__':
    unittest.main()
