"""USER D231 (4): a page's text with a box per character from the sandboxed renderers (find,
select, copy) and the private drawings on PDF pages (highlighter, pen, text boxes)."""
import http.client
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from desmou.api.pdf_preview import check_text, extract_text, renderer_missing
from desmou.core.ink import validate

ROOT = Path(__file__).resolve().parents[1]


def text_pdf(lines, rotate=0, width=600, height=800):
    """A synthetic PDF: Helvetica lines [(x, y, size, text)] on one page (no upstream bytes)."""
    stream = b''.join(b'BT /F1 %d Tf %d %d Td (%s) Tj ET\n' % (size, x, y, text.encode('latin-1')) for x, y, size, text in lines)
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Rotate %d /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>' % (width, height, rotate),
            b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
    out = io.BytesIO()
    out.write(b'%PDF-1.4\n')
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b'%d 0 obj\n' % i + o + b'\nendobj\n')
    xref = out.tell()
    out.write(b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1))
    for o in offsets:
        out.write(b'%010d 00000 n \n' % o)
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref))
    return out.getvalue()


def renderers():
    """The renderers this computer has: the Linux sandbox and/or the portable WASM worker."""
    out = []
    if sys.platform == 'linux' and renderer_missing() is None:
        out.append(None)
    if (ROOT / 'desmou/api/pdfium.wasm').is_file() and importlib.util.find_spec('wasmtime') is not None:
        out.append(True)
    return out


class TextTests(unittest.TestCase):
    def test_text_and_boxes_follow_the_page_rotation(self):
        if not renderers():
            self.skipTest('no PDF renderer on this computer')
        data = text_pdf([(50, 700, 20, 'Kirchhoff'), (50, 100, 20, 'Ohm')])
        turned = text_pdf([(50, 700, 20, 'Kirchhoff'), (50, 100, 20, 'Ohm')], rotate=90)
        for portable in renderers():
            with self.subTest(portable=portable):
                value = extract_text(data, 1, portable=portable)
                self.assertEqual(value['pages'], 1)
                self.assertEqual(value['text'].replace('\r\n', '\n'), 'Kirchhoff\nOhm')
                k = value['boxes'][:4]
                # Upright: near the left (50/600) and the top ((800-715)/800).
                self.assertTrue(700 <= k[0] <= 950 and 600 <= k[1] <= 1300 and k[2] > k[0] and k[3] > k[1], k)
                o = value['boxes'][4 * value['text'].index('O'):][:4]
                self.assertTrue(o[1] > 8000, o)  # "Ohm" near the bottom
                # Turned 90° clockwise: the page's top-left text is shown at the top right, its
                # bottom-left text at the top left (PDFium then reads that one first).
                turn = extract_text(turned, 1, portable=portable)
                r = turn['boxes'][4 * turn['text'].index('K'):][:4]
                self.assertTrue(r[0] > 8000 and r[1] < 1500, r)
                r = turn['boxes'][4 * turn['text'].index('O'):][:4]
                self.assertTrue(r[0] < 1500 and r[1] < 1500, r)
                # A range of pages: texts only; a page past the end is the last one.
                self.assertEqual(extract_text(data, 1, 3, portable=portable), {'pages': 1, 'first': 1, 'texts': [value['text']]})
                self.assertEqual(extract_text(data, 9, portable=portable)['page'], 1)

    def test_greek_text_through_a_tounicode_map(self):
        if not renderers():
            self.skipTest('no PDF renderer on this computer')
        import runpy
        data = runpy.run_path(str(ROOT / 'tools/pdf_complex_fixture.py'))['fixture']()
        results = [extract_text(data, 1, portable=p) for p in renderers()]
        self.assertIn('ΑΩΔ', results[0]['text'])
        for other in results[1:]:
            self.assertEqual(other, results[0])  # the Linux and the WASM worker agree

    def test_parameters_and_answers_are_checked(self):
        for args in ((0,), (1, 26), (3, 2), ('1',)):
            with self.assertRaises(ValueError):
                extract_text(b'%PDF-1.4', *args)
        good = {'pages': 2, 'page': 1, 'text': 'ab', 'boxes': [0, 0, 1, 1, 2, 2, 3, 3]}
        self.assertEqual(check_text(good, 1, 1, True), good)
        for bad in ({**good, 'boxes': [0] * 7}, {**good, 'boxes': [0, 0, 0, 10001] + [0] * 4}, {**good, 'page': 2},
                    {**good, 'text': '\ud800b'}, {**good, 'extra': 1}, {**good, 'pages': 0}, [good]):
            with self.assertRaises((ValueError, TypeError)):
                check_text(bad, 1, 1, True)
        self.assertEqual(check_text({'pages': 3, 'first': 2, 'texts': ['x', 'y']}, 2, 5, False)['texts'], ['x', 'y'])
        for bad in ({'pages': 3, 'first': 2, 'texts': ['x', 'y', 'z']}, {'pages': 3, 'first': 1, 'texts': []}, {'pages': 3, 'first': 2, 'texts': [1]}):
            with self.assertRaises((ValueError, TypeError)):
                check_text(bad, 2, 5, False)


def item(**kw):
    base = {'id': 'a' * 16, 'page': 1, 'kind': 'pen', 'color': 'red', 'width': 25, 'points': [0, 0, 10, 10], 'text': '', 'created': 1}
    return {**base, **kw}


class InkTests(unittest.TestCase):
    KEY, REF = 'pdf:' + 'b' * 40, {'snapshot': 'a' * 64, 'path': '1o/x.pdf', 'blob': 'b' * 40}

    def test_validate(self):
        good = {'ref': self.REF, 'name': 'x.pdf', 'items': [item(), item(id='c' * 16, kind='text', points=[5, 5], text='Λάθος', width=180),
                                                           item(id='d' * 16, kind='highlight', color='yellow', width=180)]}
        self.assertIs(validate(self.KEY, good), good)
        bad = [item(kind='circle'), item(color='purple'), item(points=[0, 0, 10]), item(points=[0, 0, 10, 10001]), item(points=[1.5, 0]),
               item(kind='text', points=[1, 2], text=''), item(kind='text', points=[1, 2, 3, 4], text='x'), item(text='x'),
               item(width=4), item(page=0), item(id='A' * 16), item(points=[0, 0] * 4001), {**item(), 'extra': 1}]
        for b in bad:
            with self.subTest(b=str(b)[:80]), self.assertRaises(ValueError):
                validate(self.KEY, {**good, 'items': [b]})
        with self.assertRaises(ValueError):
            validate(self.KEY, {**good, 'items': [item(), item()]})  # duplicate id
        with self.assertRaises(ValueError):
            validate('img:' + 'b' * 40, {**good, 'ref': self.REF})  # PDFs only
        with self.assertRaises(ValueError):
            validate('pdf:' + 'c' * 40, good)  # the key is the file's

    def test_store_and_routes(self):
        from desmou.api.server import Server
        s = Server(tempfile.mkdtemp())
        thread = threading.Thread(target=s.serve_forever)
        thread.start()
        self.addCleanup(lambda: (s.shutdown(), thread.join(), s.server_close(), s.scheduler.close()))
        auth = {'X-DesMou-Session': s.secret, 'Origin': s.origin, 'Content-Type': 'application/json'}

        def req(path, body):
            c = http.client.HTTPConnection('127.0.0.1', s.server_port, timeout=5)
            try:
                c.request('POST', path, json.dumps(body), auth)
                r = c.getresponse()
                return r.status, json.loads(r.read() or b'null')
            finally:
                c.close()
        status, first = req('/api/ink/read', {'key': self.KEY})
        self.assertEqual((status, first['value'], first['revision']), (200, None, None))
        value = {'ref': self.REF, 'name': 'x.pdf', 'items': [item()]}
        status, saved = req('/api/ink/write', {'key': self.KEY, 'expected': None, 'value': value})
        self.assertEqual(status, 200)
        self.assertEqual(req('/api/ink/write', {'key': self.KEY, 'expected': None, 'value': value})[0], 409)  # stale
        self.assertEqual(req('/api/ink/read', {'key': self.KEY})[1]['value'], value)
        self.assertEqual(req('/api/ink/write', {'key': self.KEY, 'expected': saved['revision'], 'value': {**value, 'items': [item(color='x')]}})[0], 400)
        status, gone = req('/api/ink/write', {'key': self.KEY, 'expected': saved['revision'], 'value': None})
        self.assertEqual((status, gone['value']), (200, None))
        # The comments of the same PDF are a separate record.
        self.assertEqual(s.annotations.read(self.KEY)['value'], None)

    def test_text_route(self):
        from desmou.api.server import Server
        s = Server(tempfile.mkdtemp())
        thread = threading.Thread(target=s.serve_forever)
        thread.start()
        self.addCleanup(lambda: (s.shutdown(), thread.join(), s.server_close(), s.scheduler.close()))
        auth = {'X-DesMou-Session': s.secret, 'Origin': s.origin, 'Content-Type': 'application/json'}

        def req(body):
            c = http.client.HTTPConnection('127.0.0.1', s.server_port, timeout=5)
            try:
                c.request('POST', '/api/pdf-text', json.dumps(body), auth)
                r = c.getresponse()
                return r.status, r.read()
            finally:
                c.close()
        ref = {'snapshot': 'a' * 64, 'path': '1o/x.pdf', 'blob': 'b' * 40}
        answer = {'pages': 1, 'page': 1, 'text': 'Ω', 'boxes': [1, 2, 3, 4]}
        with patch('desmou.api.pdf_http.pdf_bytes', return_value=b'%PDF-1.4 x'), \
                patch('desmou.api.pdf_http.extract_text', return_value=answer) as extract:
            for _ in range(3):
                status, body = req({'ref': ref, 'page': 1})
                self.assertEqual((status, json.loads(body)), (200, answer))
            self.assertEqual(extract.call_count, 1)  # the cache answers the same page again
            for bad in ({'ref': ref}, {'ref': ref, 'page': 0}, {'ref': ref, 'first': 1, 'last': 26}, {'ref': ref, 'first': 3, 'last': 2},
                        {'ref': ref, 'page': 1, 'first': 1}, {'ref': ref, 'page': True}):
                self.assertEqual(req(bad)[0], 400, bad)
        with patch('desmou.api.pdf_http.pdf_bytes', side_effect=KeyError('PDF not cached')):
            self.assertEqual(req({'ref': ref, 'page': 2})[0], 404)
        with patch('desmou.api.pdf_http.pdf_bytes', return_value=b'%PDF-1.4 y'), \
                patch('desmou.api.pdf_http.extract_text', side_effect=OSError('no renderer')), \
                patch('desmou.api.pdf_http.renderer_missing', return_value='runtime'):
            status, body = req({'ref': ref, 'page': 1})
            self.assertEqual((status, json.loads(body)['renderer']), (503, 'runtime'))


if __name__ == '__main__':
    unittest.main()
