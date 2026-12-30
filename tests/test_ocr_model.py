"""USER D240: image → LaTeX (desmou/ocr_model.py, desmou/api/ocr_http.py) and the models' runtime
installed from inside DesMou (desmou/model_runtime.py). No network and no model here: the MOCK model
answers the routes; the real model is measured by the ocr-model workflow (tools/ocr_model_eval.py)."""
import base64
import http.client
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from desmou import model_runtime, ocr_model

ROOT = Path(__file__).resolve().parents[1]
PINNED = {'repo': 'x/y', 'revision': 'a' * 40, 'params': 'TrOCR', 'licence': 'MIT', 'title': {'en': 'T', 'el': 'T'},
          'files': {name: (name, 10, 'b' * 64) for name in ('encoder_model.onnx', 'decoder_model.onnx', 'config.json', 'tokenizer.json')}}


class Server:
    def __init__(self, test):
        from desmou.api.server import Server as S
        self.s = S(tempfile.mkdtemp())
        self.t = threading.Thread(target=self.s.serve_forever)
        self.t.start()
        test.addCleanup(self.close)

    def close(self):
        self.s.shutdown()
        self.t.join()
        self.s.server_close()
        self.s.scheduler.close()

    def req(self, path, body=None, method=None):
        c = http.client.HTTPConnection('127.0.0.1', self.s.server_port, timeout=5)
        headers = {'X-DesMou-Session': self.s.secret, 'Origin': self.s.origin, 'Content-Type': 'application/json'}
        try:
            c.request(method or ('POST' if body is not None else 'GET'), path, None if body is None else json.dumps(body), headers)
            r = c.getresponse()
            return r.status, json.loads(r.read() or b'null')
        finally:
            c.close()


class RoutesTests(unittest.TestCase):
    def test_not_pinned_yet_cannot_be_installed(self):
        server = Server(self)
        self.enterContext(patch.dict(ocr_model.MODELS, {'p2t-mfr': dict(ocr_model.MODELS['p2t-mfr'], revision='', files={})}))
        status, state = server.req('/api/ocr-model')
        self.assertEqual(status, 200)
        self.assertEqual(state['model'], 'p2t-mfr')
        self.assertFalse(state['pinned'])
        self.assertFalse(state['installed'])
        self.assertIn('MIT', state['licence'])
        self.assertEqual(server.req('/api/ocr-model/install', {})[0], 409)
        self.assertEqual(server.req('/api/ocr-model/install', {'x': 1})[0], 400)

    def test_mock_model_recognises_and_checks_the_pixels(self):
        with patch.dict(os.environ, {'DESMOU_OCR_FAKE_MODEL': '1'}):
            server = Server(self)
            state = server.req('/api/ocr-model')[1]
            self.assertEqual((state['model'], state['fake'], state['installed'], state['size']), ('test-fake', True, True, 384))
            pixels = base64.b64encode(bytes(384 * 384 * 3)).decode()
            status, out = server.req('/api/ocr-model/recognize', {'pixels': pixels, 'width': 384, 'height': 384})
            self.assertEqual(status, 200)
            self.assertTrue(out['latex'].startswith('\\frac{a}{b}'))
            self.assertEqual((out['model'], out['review']), ('test-fake', True))
            for bad in ({'pixels': pixels, 'width': 384, 'height': 383}, {'pixels': pixels[:-8], 'width': 384, 'height': 384},
                        {'pixels': '***', 'width': 384, 'height': 384}, {'pixels': pixels, 'width': 384}, {'pixels': pixels, 'width': 384.0, 'height': 384},
                        {'pixels': base64.b64encode(bytes(64 * 64 * 3)).decode(), 'width': 64, 'height': 64}):
                self.assertEqual(server.req('/api/ocr-model/recognize', bad)[0], 400, str(bad)[:60])
            server.s.ocr_models.busy.acquire()
            try:
                self.assertEqual(server.req('/api/ocr-model/recognize', {'pixels': pixels, 'width': 384, 'height': 384})[0], 429)
            finally:
                server.s.ocr_models.busy.release()

    def test_install_runtime_then_model_in_its_own_thread(self):
        calls = []
        with patch.dict(ocr_model.MODELS, {'p2t-mfr': PINNED}), \
                patch('desmou.ocr_model.runtime_missing', side_effect=lambda: [] if calls else ['onnxruntime']), \
                patch('desmou.model_runtime.install', side_effect=lambda checkpoint: calls.append('runtime') or 'tag'), \
                patch('desmou.navigator_model.install', side_effect=lambda *a, **k: calls.append('model')), \
                patch('desmou.navigator_model.installed', return_value=False):
            models = ocr_model.OcrModels(tempfile.mkdtemp())
            self.assertIn(models.start_install()['state'], ('running', 'succeeded'))  # a fast thread may already be done
            for _ in range(200):
                if models.job_state()['state'] != 'running':
                    break
                time.sleep(0.01)
            self.assertEqual((models.job_state()['state'], calls), ('succeeded', ['runtime', 'model']))
        # A pip failure is named by its category, nothing else.
        with patch.dict(ocr_model.MODELS, {'p2t-mfr': PINNED}), patch('desmou.ocr_model.runtime_missing', return_value=['numpy']), \
                patch('desmou.model_runtime.install', side_effect=RuntimeError('network')):
            models = ocr_model.OcrModels(tempfile.mkdtemp())
            models.start_install()
            for _ in range(200):
                if models.job_state()['state'] != 'running':
                    break
                time.sleep(0.01)
            self.assertEqual(models.job_state()['state'], 'failed')
            self.assertEqual(models.job_state()['error'], 'runtime:network')

    def test_complete_needs_encoder_decoder_config_and_a_tokenizer(self):
        self.assertTrue(ocr_model.complete(PINNED))
        bpe = dict(PINNED, files={k: v for k, v in PINNED['files'].items() if k != 'tokenizer.json'})
        self.assertFalse(ocr_model.complete(bpe))
        bpe['files'].update({'vocab.json': ('vocab.json', 1, 'c' * 64), 'merges.txt': ('merges.txt', 1, 'd' * 64)})
        self.assertTrue(ocr_model.complete(bpe))
        self.assertFalse(ocr_model.complete(dict(PINNED, revision='')))

    def test_config_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / 'config.json').write_text(json.dumps({'decoder': {'decoder_start_token_id': 2, 'eos_token_id': 2, 'pad_token_id': 1}}))
            cfg = ocr_model._config(folder)
            self.assertEqual((cfg['start'], cfg['eos'], cfg['pad'], cfg['size'], cfg['mean']), (2, 2, 1, 384, [0.5, 0.5, 0.5]))
            (folder / 'generation_config.json').write_text(json.dumps({'decoder_start_token_id': 0, 'max_length': 500}))
            (folder / 'preprocessor_config.json').write_text(json.dumps({'size': {'height': 256, 'width': 256}, 'image_mean': [0.4, 0.4, 0.4]}))
            cfg = ocr_model._config(folder)
            self.assertEqual((cfg['start'], cfg['size'], cfg['max'], cfg['mean']), (0, 256, ocr_model.MAX_TOKENS, [0.4, 0.4, 0.4]))


class TidyTests(unittest.TestCase):
    def test_spacing_braces_and_operators_only(self):
        for raw, tidy in (('x ^ { 2 } + y ^ { 2 } = z ^ { 2 }', 'x^2+y^2=z^2'), ('\\frac { a + b } { c }', '\\frac{a+b}{c}'),
                          ('\\operatorname* { l i m } _ { x \\to 0 } \\frac { \\operatorname { s i n } x } { x }', '\\lim_{x\\to 0}\\frac{\\sin x}{x}'),
                          ('Z = R + j \\omega L', 'Z=R+j\\omega L'), ('\\cdot 2', '\\cdot 2'), ('x ^ { \\prime }', 'x^{\\prime}'),
                          ('\\operatorname { a r g m a x } x', '\\operatorname{argmax}x')):
            self.assertEqual(ocr_model.tidy(raw), tidy)

    def test_the_model_is_pinned_and_complete(self):
        spec = ocr_model.MODELS['p2t-mfr']
        self.assertRegex(spec['revision'], '^[0-9a-f]{40}$')
        self.assertTrue(ocr_model.complete(spec))
        self.assertEqual(round(sum(size for _, size, _ in spec['files'].values()) / 1e6, 1), 117.7)


class RuntimeTests(unittest.TestCase):
    def test_windows_wheel_manifest_can_be_read_before_runtime(self):
        # This must work in a fresh process, including embedded Windows CPython 3.14.
        import subprocess
        probe = ("import sys; from desmou import windows_models as w; "
                 "assert 'desmou.model_runtime' not in sys.modules; "
                 "from desmou import model_runtime as m; "
                 "assert {name.split('-')[0] for name, _, _ in w.WHEELS} == set(m.PINS)")
        subprocess.run([sys.executable, '-B', '-c', probe], cwd=ROOT, timeout=30, check=True)

    def test_requirements_pin_the_runtime(self):
        text = (ROOT / 'requirements-models.txt').read_text(encoding='utf-8')
        self.assertIn('--only-binary :all:', text)
        self.assertIn('--require-hashes', text)
        logical = re.sub(r'\\\n\s*', ' ', text)
        found = {}
        for line in logical.splitlines():
            if line and not line.startswith(('#', '--')):
                name, version = line.split(' ')[0].split('==')
                self.assertTrue(re.search(r'--hash=sha256:[0-9a-f]{64}', line), line[:40])
                found.setdefault(name, set()).add(version)
        self.assertEqual(found, {'onnxruntime': {'1.22.1'}, 'tokenizers': {'0.23.3'}, 'numpy': {'2.4.6', '2.5.5'}})
        for name, version in model_runtime.PINS.items():
            if model_runtime.WIN314 and name == 'onnxruntime':
                self.assertEqual(version, '1.24.4')
            else:
                self.assertIn(version, found[name])
        self.assertIn('desmou/model-runtime/', (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines())

    def test_activate_and_install(self):
        with tempfile.TemporaryDirectory() as directory:
            path = ['/x']
            self.assertFalse(model_runtime.activate(directory, path))
            folder = model_runtime.folder(directory)
            for name, version in model_runtime.PINS.items():
                info = folder / f'{name}-{version}.dist-info'
                info.mkdir(parents=True)
                (info / 'METADATA').write_text(f'Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n')
            self.assertTrue(model_runtime.activate(directory, path))
            self.assertTrue(model_runtime.activate(directory, path))
            self.assertEqual(path, ['/x', str(folder)])  # once, after the person's own entries
        with patch.object(model_runtime, 'WIN314', False), patch('desmou.api.pdf_runtime.install', return_value='tag') as install, patch('desmou.model_runtime.activate') as activate:
            self.assertEqual(model_runtime.install(), 'tag')
            kwargs = install.call_args.kwargs
            self.assertEqual((kwargs['requirements'], kwargs['want'], kwargs['base']), (model_runtime.REQUIREMENTS, model_runtime.PINS, model_runtime.BASE))
            activate.assert_called_once()

    def test_windows_embedded_runtime_uses_pinned_wheels_without_pip(self):
        from desmou import windows_models
        self.assertEqual({name.split('-')[0] for name, _, _ in windows_models.WHEELS}, set(model_runtime.PINS))
        for name, _, digest in windows_models.WHEELS:
            self.assertRegex(digest, '^[0-9a-f]{64}$')
        with patch.object(model_runtime, 'WIN314', True), patch.object(model_runtime, 'windows_models', windows_models, create=True), \
                patch.object(windows_models, 'install', return_value='tag') as install:
            self.assertEqual(model_runtime.install(base=ROOT), 'tag')
            self.assertEqual(install.call_args.kwargs['base'], ROOT)


if __name__ == '__main__':
    unittest.main()
