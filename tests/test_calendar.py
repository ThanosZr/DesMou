"""USER D293, D294 (P3 (a)): Google Calendar's own page for one exam, the address built by the backend."""
import http.client
import json
import tempfile
import threading
import unittest
from urllib.parse import parse_qs, urlsplit

from desmou.api.server import Server
from desmou.core.calendar import calendar_link


class CalendarLinkTests(unittest.TestCase):
    def test_a_timed_event(self):
        url = calendar_link('Εξέταση · Σήματα και Συστήματα', '2027-01-18T08:30')
        parts = urlsplit(url)
        self.assertEqual((parts.scheme, parts.netloc, parts.path), ('https', 'calendar.google.com', '/calendar/render'))
        self.assertEqual(parse_qs(parts.query), {'action': ['TEMPLATE'], 'text': ['Εξέταση · Σήματα και Συστήματα'],
                                                 'dates': ['20270118T083000/20270118T113000']})

    def test_a_whole_day_and_the_hours(self):
        self.assertTrue(calendar_link('x', '2027-02-28').endswith('dates=20270228%2F20270301'))
        self.assertTrue(calendar_link('x', '2026-12-31').endswith('dates=20261231%2F20270101'))
        self.assertTrue(calendar_link('x', '2027-01-18T22:00', 4).endswith('dates=20270118T220000%2F20270119T020000'))
        self.assertTrue(calendar_link('  padded  ', '2027-01-18').split('text=')[1].startswith('padded&'))

    def test_only_these_fields_and_this_host(self):
        url = calendar_link('a&dates=1/2&details=evil https://example.org', '2027-01-18T08:30')
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(set(query), {'action', 'text', 'dates'})
        self.assertEqual(query['dates'], ['20270118T083000/20270118T113000'])
        self.assertEqual(urlsplit(url).netloc, 'calendar.google.com')

    def test_anything_else_is_refused(self):
        bad = [('', '2027-01-18'), ('   ', '2027-01-18'), ('x' * 201, '2027-01-18'), ('a\nb', '2027-01-18'), (None, '2027-01-18'),
               ('x', '2027-02-30'), ('x', '2027-1-18'), ('x', '2027-01-18T24:00'), ('x', '2027-01-18T08:30:00'),
               ('x', 'https://example.org'), ('x', None), ('x', 20270118)]
        for title, start in bad:
            with self.subTest(title=title, start=start), self.assertRaises(ValueError):
                calendar_link(title, start)
        for hours in (0, 13, '3', 2.5, True, None):
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                calendar_link('x', '2027-01-18T08:30', hours)


class OpenCalendarRouteTests(unittest.TestCase):
    def test_the_route_opens_only_the_built_address(self):
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            opened = []
            server.opener = opened.append
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                def post(body, headers=None):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    try:
                        conn.request('POST', '/api/open-calendar', body=json.dumps(body), headers=headers)
                        r = conn.getresponse()
                        return r.status, r.read()
                    finally:
                        conn.close()
                write = {'X-DesMou-Session': server.secret, 'Origin': server.origin, 'Content-Type': 'application/json'}
                status, body = post({'title': 'Εξέταση · Demo', 'start': '2027-01-18T08:30', 'hours': 3}, write)
                self.assertEqual((status, json.loads(body)), (200, {'opened': True, 'where': 'browser', 'host': 'calendar.google.com'}))
                for _ in range(100):
                    if opened:
                        break
                    threading.Event().wait(0.02)
                self.assertEqual(opened, [calendar_link('Εξέταση · Demo', '2027-01-18T08:30', 3)])
                for bad in ({'title': 'x', 'start': '2027-01-18', 'url': 'https://example.org'}, {'title': 'x'}, {'start': '2027-01-18'},
                            {'title': 'x', 'start': 'not a date'}, {'title': 'x', 'start': '2027-01-18', 'hours': 99}):
                    with self.subTest(body=bad):
                        self.assertEqual(post(bad, write)[0], 400)
                self.assertEqual(post({'title': 'x', 'start': '2027-01-18'}, {'Content-Type': 'application/json'})[0], 403)  # no session
                self.assertEqual(post({'title': 'x', 'start': '2027-01-18'}, {**write, 'Origin': 'https://example.org'})[0], 403)  # another site
                self.assertEqual(len(opened), 1, 'nothing else was opened')
            finally:
                server.shutdown()
                server.server_close()


if __name__ == '__main__':
    unittest.main()
