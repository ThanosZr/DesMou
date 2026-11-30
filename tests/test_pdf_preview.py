import importlib.util
import sys
import unittest
from desmou.api.pdf_preview import cached_pdf, render, PNG


def fixture():
    # Original synthetic two-page PDF, no external files or real exam content.
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 240 180] /Contents 5 0 R >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 240 180] /Contents 6 0 R >>']
    for stream in (b'1 0 0 rg 20 20 100 100 re f', b'0 0 1 rg 20 20 100 100 re f'):
        objects.append(b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream')
    output = bytearray(b'%PDF-1.4\n'); offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(output)); output.extend(f'{index} 0 obj\n'.encode() + obj + b'\nendobj\n')
    xref = len(output)
    output.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets:
        output.extend(f'{offset:010d} 00000 n \n'.encode())
    output.extend(f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return bytes(output)


class Preview(unittest.TestCase):
    def test_cached_reference(self):
        from tempfile import TemporaryDirectory
        from desmou.sync import PublicCache, git_hash, IntegrityError
        class Context:
            def checkpoint(self): pass
            def commit(self, action): action()
        with TemporaryDirectory() as root:
            cache = PublicCache(root); ctx = Context(); data = fixture(); sha = git_hash(data)
            path = '1o_Εξάμηνο/Demo/2026/KΑΝ/demo.pdf'
            entry = {'path': path, 'type': 'blob', 'mode': '100644', 'sha': sha, 'size': len(data)}
            sid = cache.publish(None, {'mplas': {'entries': [entry]}}, ctx)
            ref = {'snapshot': sid, 'path': path, 'blob': sha}
            with self.assertRaises(KeyError): cached_pdf(cache, ref)
            cache.put(sha, data, ctx)
            self.assertEqual(cached_pdf(cache, ref), data)
            for bad in ({**ref, 'blob': 'a'*40}, {**ref, 'path': '../private'}, {**ref, 'path': 'other.txt'}):
                with self.assertRaises(ValueError): cached_pdf(cache, bad)
            with self.assertRaises(KeyError): cached_pdf(cache, {**ref, 'snapshot': 'b'*64})
            with cache.db() as db: db.execute('UPDATE blobs SET data=?', (b'bad',))
            with self.assertRaises(IntegrityError): cached_pdf(cache, ref)

    @unittest.skipUnless(sys.platform == 'linux' and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'), 'optional Linux raster dependencies absent')
    def test_real_raster(self):
        import struct
        data = fixture()
        a = render(data, 1, 100); b = render(data, 2, 100); c = render(data, 99, 200)
        self.assertEqual((a['pages'], a['page'], c['page']), (2, 1, 2))
        self.assertTrue(a['png'].startswith(PNG)); self.assertNotEqual(a['png'], b['png'])
        self.assertEqual(struct.unpack('>II', a['png'][16:24]), (320, 240))
        self.assertEqual(struct.unpack('>II', c['png'][16:24]), (640, 480))
        with self.assertRaises(OSError): render(b'%PDF-1.4\ninvalid', 1, 100)
        with self.assertRaises(ValueError): render(data, 0, 100)

    @unittest.skipUnless(sys.platform == 'linux' and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'), 'optional Linux raster dependencies absent')
    def test_embedded_glyph_image_and_vector(self):
        import io
        from PIL import Image
        from tools.pdf_fidelity import fixture, check_pixels
        result = render(fixture(), 1, 100)
        self.assertEqual((result['pages'], result['page']), (1, 1))
        with Image.open(io.BytesIO(result['png'])) as image:
            self.assertEqual(image.size, (200, 200))
            rgb = image.convert('RGB')
            check_pixels(lambda x, y: rgb.getpixel((x, y)))

    @unittest.skipUnless(sys.platform == 'linux', 'Linux sandbox only')
    def test_sandbox_denies_open_and_socket(self):
        from pathlib import Path
        import subprocess
        worker = Path(__file__).resolve().parents[1] / 'desmou/api/pdf_worker.py'
        code = """import os, runpy, socket, sys
sandbox = runpy.run_path(sys.argv[1])['sandbox']
sandbox()
for operation in (lambda: os.open('/dev/null', os.O_RDONLY), lambda: socket.socket()):
    try:
        operation()
    except PermissionError:
        continue
    raise SystemExit(2)
"""
        subprocess.run([sys.executable, '-I', '-c', code, str(worker)], check=True, timeout=10)


    def test_unsupported_platform_fails_closed(self):
        from unittest.mock import patch
        for platform in ('freebsd', 'aix'):
            with self.subTest(platform=platform):
                with patch('desmou.api.pdf_preview.sys.platform', platform), patch('desmou.api.pdf_preview.supervise') as spawn:
                    with self.assertRaisesRegex(OSError, 'unavailable on this platform'):
                        render(fixture(), 1, 100)
                    spawn.assert_not_called()

    def test_portable_missing_asset_fails_closed(self):
        from unittest.mock import patch
        for platform in ('win32', 'darwin'):
            with self.subTest(platform=platform), patch('desmou.api.pdf_preview.sys.platform', platform), patch('desmou.api.pdf_preview.Path.is_file', return_value=False), patch('desmou.api.pdf_preview.supervise') as spawn:
                with self.assertRaisesRegex(OSError, 'asset unavailable'):
                    render(fixture(), 1, 100)
                spawn.assert_not_called()


    def test_renderer_missing_names_what_to_install(self):
        # USER D173 (D176): metadata and files only; nothing is imported or run.
        from importlib.metadata import PackageNotFoundError
        from desmou.api.pdf_preview import renderer_missing
        class File:
            def __init__(self, present): self.present = present
            def is_file(self): return self.present
        def version(found):
            def read(name):
                self.assertEqual(name, 'wasmtime')
                if found is None:
                    raise PackageNotFoundError(name)
                return found
            return read
        for platform in ('win32', 'darwin'):
            for found, present, expected in (('51.0.0', True, None), ('51.0.0', False, 'asset'), (None, True, 'runtime'),
                                             ('50.0.0', True, 'runtime'), (None, False, 'runtime_asset')):
                with self.subTest(platform=platform, found=found, present=present):
                    self.assertEqual(renderer_missing(platform, version=version(found), asset=File(present), runtime=lambda: False), expected)
        spec = lambda missing: (lambda name: None if name in missing else object())
        self.assertIsNone(renderer_missing('linux', find=spec(()), library=lambda name: 'libseccomp.so.2', runtime=lambda: False))
        self.assertEqual(renderer_missing('linux', find=spec(('pypdfium2',)), library=lambda name: 'x', runtime=lambda: False), 'runtime')
        self.assertEqual(renderer_missing('linux', find=spec(('PIL',)), library=lambda name: 'x', runtime=lambda: False), 'runtime')
        self.assertEqual(renderer_missing('linux', find=spec(()), library=lambda name: None, runtime=lambda: False), 'seccomp')
        self.assertEqual(renderer_missing('freebsd'), 'platform')


if __name__ == '__main__': unittest.main()
