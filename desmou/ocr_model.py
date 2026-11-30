"""Image → LaTeX, an optional local model (USER D179 (b), D240; D243).

Markdown Studio did this with pix2tex 0.1.4 on PyTorch (D238). DesMou uses Pix2Text-MFR
(``breezedeus/pix2text-mfr`` on Hugging Face: MIT; Microsoft's TrOCR architecture retrained on
formula images), in its ONNX form (an encoder and a decoder), run by the runtime that the
Navigator's models use (onnxruntime, tokenizers, numpy; desmou.model_runtime installs it on a
click): no PyTorch. Nothing is downloaded by itself: the person presses one button that installs
the runtime (pinned wheels) and the model (pinned files, every byte checked; the installer of
desmou.navigator_model) into ``<root>/cache/models/<id>``. A model whose pins are not recorded yet
cannot be installed: the pins come from Hugging Face's own metadata on GitHub's runners
(``tools/ocr_model_pin.py``, the ``ocr-model`` workflow), because the session cannot reach it.

Use: the page sends the pixels of a region the person chose, already resized to the model's input
(RGB bytes, 384 × 384 for TrOCR); the server normalises them, runs the encoder once and the decoder
greedily, and answers the LaTeX for review. It is never claimed correct, never inserted by itself,
and nothing leaves the computer. One recognition at a time; the model is unloaded after 10 idle
minutes. ``DESMOU_OCR_FAKE_MODEL=1`` adds a model ``test-fake`` (MOCK, no weights) for tests only.
"""
import json
import os
import threading
import time

from desmou import model_runtime
from desmou import navigator_model as store
from desmou.library import default_root

MODELS = {
    'p2t-mfr': {'repo': 'breezedeus/pix2text-mfr', 'revision': 'bea257edb2653f2ae413b084f2ac0e8299d08df0', 'params': 'TrOCR',
                'licence': 'MIT (breezedeus/pix2text-mfr; TrOCR architecture by Microsoft)',
                'title': {'en': 'Pix2Text-MFR (formulas)', 'el': 'Pix2Text-MFR (τύποι)'},
                # Filled from tools/ocr_model_pin.py: (path in the repository, size, SHA-256).
                # From tools/ocr_model_pin.py, ocr-model workflow run 46414829561 (the Hub's own metadata;
                # the card declares MIT): (path in the repository, size, SHA-256).
                'files': {'encoder_model.onnx': ('encoder_model.onnx', 87496990, 'bd8d5c322792e9ec45793af5569e9748f82a3d728a9e00213dbfc56c1486f37d'),
                          'decoder_model.onnx': ('decoder_model.onnx', 30114937, 'fd0f92d7a012f3dae41e1ac79421aea0ea888b5a66cb3f9a004e424f82f3daed'),
                          'config.json': ('config.json', 4556, '9f3812441d397c871b9b2a74e8d956b939aec5f4f45745bba9214e968d56449d'),
                          'generation_config.json': ('generation_config.json', 210, 'cbea88288d5576a9655ad04e2456768544be22273a1c5ca160e0d16384639b4f'),
                          'preprocessor_config.json': ('preprocessor_config.json', 450, '36a945a7cc645688b9ef64dabae16979cf5f7c1c448569cc306694edc0598b9b'),
                          'tokenizer.json': ('tokenizer.json', 39161, '3e2ab757277d22639bec28c9d7972e352d3d1dba223051fa674002dc5ab64df3')}},
}
NEEDED = ('encoder_model.onnx', 'decoder_model.onnx', 'config.json')
TOKENIZER = (('tokenizer.json',), ('vocab.json', 'merges.txt'))
FAKE = 'test-fake'
IDLE_S = 600
MAX_TOKENS = 256
SIZE = 384


def fake_enabled():
    return os.environ.get('DESMOU_OCR_FAKE_MODEL') == '1'


def models():
    out = dict(MODELS)
    if fake_enabled():
        out[FAKE] = {'repo': None, 'revision': 'mock', 'params': '0', 'fake': True, 'licence': 'test only',
                     'title': {'en': 'Test model (MOCK)', 'el': 'Δοκιμαστικό μοντέλο (MOCK)'}, 'files': {}}
    return out


def complete(spec):
    """Pinned, with the encoder, the decoder, the configuration and a tokenizer."""
    if spec.get('fake'):
        return True
    names = set(spec['files'])
    return store.pinned(spec) and set(NEEDED) <= names and any(set(t) <= names for t in TOKENIZER)


OPERATORS = ('lim', 'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'log', 'ln', 'exp', 'max', 'min', 'sup', 'inf', 'det', 'arg',
             'sinh', 'cosh', 'tanh', 'arcsin', 'arccos', 'arctan', 'deg', 'dim', 'gcd', 'ker', 'Pr')


def tidy(raw):
    """The model writes one token per word ("x ^ { 2 }"); the same LaTeX, as a person writes it:
    no space except after a command before a letter ("\\sin x"), a single character not braced
    after ^ or _, and the operators it spells out (\\operatorname*{l i m}) as their commands.
    Only spacing, braces and spelling change: what it renders does not."""
    import re
    tokens = str(raw).split()
    out = ''
    for token in tokens:
        if out and re.search(r'\\[A-Za-z]+$', out) and re.match(r'[A-Za-z0-9]', token):
            out += ' '
        out += token
    for name in OPERATORS:
        out = re.sub(r'\\operatorname\*?\{' + name + r'\}', lambda m: '\\' + name, out)
    out = re.sub(r'([\^_])\{([A-Za-z0-9])\}', r'\1\2', out)
    return re.sub(r'\\(' + '|'.join(OPERATORS) + r')([A-Za-z])', r'\\\1 \2', out)


def runtime_missing():
    model_runtime.activate()
    return store.runtime_missing()


def _config(folder):
    config = json.loads((folder / 'config.json').read_text(encoding='utf-8'))
    extra = {}
    for name in ('generation_config.json', 'preprocessor_config.json'):
        path = folder / name
        if path.is_file():
            extra[name] = json.loads(path.read_text(encoding='utf-8'))
    decoder = config.get('decoder') or {}
    gen = extra.get('generation_config.json', {})

    def first(*values, default=None):
        return next((v for v in values if isinstance(v, int) and not isinstance(v, bool)), default)
    start = first(gen.get('decoder_start_token_id'), config.get('decoder_start_token_id'), decoder.get('decoder_start_token_id'), default=2)
    eos = first(gen.get('eos_token_id'), config.get('eos_token_id'), decoder.get('eos_token_id'), default=2)
    pad = first(gen.get('pad_token_id'), config.get('pad_token_id'), decoder.get('pad_token_id'), default=1)
    pre = extra.get('preprocessor_config.json', {})
    size = pre.get('size', SIZE)
    if isinstance(size, dict):
        size = size.get('height') or size.get('shortest_edge') or SIZE
    mean = pre.get('image_mean', [0.5, 0.5, 0.5])
    std = pre.get('image_std', [0.5, 0.5, 0.5])
    return {'start': start, 'eos': eos, 'pad': pad, 'size': int(size), 'mean': mean, 'std': std,
            'max': min(MAX_TOKENS, first(gen.get('max_length'), default=MAX_TOKENS))}


class FakeEngine:
    size = SIZE

    def recognize(self, pixels, width, height):
        dark = sum(1 for b in pixels[::97] if b < 128)
        return {'latex': '\\frac{a}{b} + %d' % (dark % 10), 'tokens': 7}


class OnnxEngine:
    """The encoder once, then the decoder greedily over the whole sequence (the ONNX export
    without a past cache), on the CPU with 2 threads; the files' digests checked when loaded."""

    def __init__(self, folder, spec, threads=2, check=True):
        import hashlib
        import numpy
        import onnxruntime
        if check:
            for name, (_, size, digest) in spec['files'].items():
                path = folder / name
                h = hashlib.sha256()
                with open(path, 'rb') as stream:
                    for chunk in iter(lambda: stream.read(1 << 20), b''):
                        h.update(chunk)
                if path.stat().st_size != size or h.hexdigest() != digest:
                    raise ValueError('installed model file changed: ' + name)
        self.np = numpy
        self.cfg = _config(folder)
        self.size = self.cfg['size']
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        providers = ['CPUExecutionProvider']
        self.encoder = onnxruntime.InferenceSession(str(folder / 'encoder_model.onnx'), options, providers=providers)
        self.decoder = onnxruntime.InferenceSession(str(folder / 'decoder_model.onnx'), options, providers=providers)
        names = [i.name for i in self.decoder.get_inputs()]
        self.ids_name = next(n for n in names if 'input_ids' in n)
        self.states_name = next(n for n in names if 'encoder_hidden_states' in n)
        self.mask_name = next((n for n in names if 'encoder_attention_mask' in n), None)
        from tokenizers import Tokenizer
        if (folder / 'tokenizer.json').is_file():
            self.tokenizer = Tokenizer.from_file(str(folder / 'tokenizer.json'))
        else:
            from tokenizers import ByteLevelBPETokenizer
            self.tokenizer = ByteLevelBPETokenizer(str(folder / 'vocab.json'), str(folder / 'merges.txt'))

    def recognize(self, pixels, width, height):
        np, cfg = self.np, self.cfg
        if width != self.size or height != self.size or len(pixels) != width * height * 3:
            raise ValueError('pixels are not the model input')
        image = np.frombuffer(pixels, dtype=np.uint8).reshape(height, width, 3).astype(np.float32) / 255.0
        image = (image - np.array(cfg['mean'], dtype=np.float32)) / np.array(cfg['std'], dtype=np.float32)
        states = self.encoder.run(None, {self.encoder.get_inputs()[0].name: image.transpose(2, 0, 1)[None].astype(np.float32)})[0]
        ids = [cfg['start']]
        for _ in range(cfg['max']):
            feed = {self.ids_name: np.array([ids], dtype=np.int64), self.states_name: states}
            if self.mask_name:
                feed[self.mask_name] = np.ones(states.shape[:2], dtype=np.int64)
            logits = self.decoder.run(None, feed)[0]
            token = int(logits[0, -1].argmax())
            if token == cfg['eos']:
                break
            ids.append(token)
        body = [t for t in ids[1:] if t not in (cfg['eos'], cfg['pad'], cfg['start'], 0)]
        raw = self.tokenizer.decode(body).strip()
        return {'latex': tidy(raw), 'raw': raw, 'tokens': len(body)}


class OcrModels:
    """The installed models, the loaded engine and the one install at a time (its own thread:
    the runtime's wheels and the model's files can take longer than a scheduler job's minute)."""

    def __init__(self, root=None, engine_for=None):
        self.root = root if root is not None else default_root()
        self.lock = threading.RLock()
        self.busy = threading.Lock()
        self.engine, self.engine_model, self.used = None, None, 0.0
        self.engine_for = engine_for or self._engine_for
        self.job = None
        self.fetch = store.fetch
        self.timer = None

    def model(self):
        table = models()
        return FAKE if FAKE in table else 'p2t-mfr'

    def state(self):
        model = self.model()
        spec = models()[model]
        missing = [] if spec.get('fake') else runtime_missing()
        return {'model': model, 'title': spec['title'], 'licence': spec['licence'], 'pinned': complete(spec),
                'bytes': store.download_bytes(spec), 'installed': store.installed(model, self.root, table=models()),
                'runtime_missing': missing, 'runtime_installable': bool(missing) and bool(model_runtime.PINS),
                'size': SIZE if spec.get('fake') or self.engine is None else self.engine.size,
                'loaded': self.engine_model, 'job': self.job_state(), 'fake': bool(spec.get('fake'))}

    def job_state(self):
        job = self.job
        return None if job is None else {k: job[k] for k in ('state', 'step', 'progress', 'error')}

    def start_install(self):
        model = self.model()
        spec = models()[model]
        if spec.get('fake') or not complete(spec):
            raise PermissionError('model not available yet')
        with self.lock:
            if self.job and self.job['state'] == 'running':
                raise RuntimeError('an install is running')
            job = self.job = {'state': 'running', 'step': 'runtime', 'progress': 0, 'error': None, 'cancel': False}

        def checkpoint(progress=None):
            if job['cancel']:
                raise InterruptedError('cancelled')
            if progress is not None:
                job['progress'] = progress

        def run():
            try:
                if runtime_missing():
                    model_runtime.install(lambda p=None: checkpoint(None if p is None else p // 3))
                job['step'] = 'model'
                if not store.installed(model, self.root, table=models()):
                    store.install(model, self.root, get=self.fetch, checkpoint=lambda p=None: checkpoint(None if p is None else 33 + p * 2 // 3), table=models())
                job['state'], job['progress'] = 'succeeded', 100
            except InterruptedError:
                job['state'] = 'cancelled'
            except RuntimeError as error:  # a pip category (desmou.api.pdf_runtime)
                job['state'], job['error'] = 'failed', 'runtime:' + str(error)[:40]
            except (OSError, ValueError, KeyError, PermissionError) as error:
                job['state'], job['error'] = 'failed', type(error).__name__
        threading.Thread(target=run, name='desmou-ocr-install', daemon=True).start()
        return self.job_state()

    def cancel_install(self):
        if self.job and self.job['state'] == 'running':
            self.job['cancel'] = True
        return self.job_state()

    def _engine_for(self, model):
        spec = models()[model]
        if spec.get('fake'):
            return FakeEngine()
        if runtime_missing():
            raise LookupError('runtime missing')
        if not store.installed(model, self.root, table=models()):
            raise LookupError('model not installed')
        return OnnxEngine(store.folder(self.root, model), spec)

    def recognize(self, pixels, width, height):
        if not self.busy.acquire(blocking=False):
            raise BlockingIOError('busy')
        try:
            model = self.model()
            with self.lock:
                if self.engine_model != model:
                    self.engine, self.engine_model = self.engine_for(model), model
                engine = self.engine
            if width != engine.size or height != engine.size:
                raise ValueError('pixels are not the model input')
            started = time.perf_counter()
            out = engine.recognize(pixels, width, height)
            self.used = time.monotonic()
            self._arm()
            return {**out, 'model': model, 'ms': round((time.perf_counter() - started) * 1000, 1), 'review': True}
        finally:
            self.busy.release()

    def _arm(self):
        if self.timer is not None:
            self.timer.cancel()
        self.timer = threading.Timer(IDLE_S, self._idle)
        self.timer.daemon = True
        self.timer.start()

    def _idle(self):
        with self.lock:
            if time.monotonic() - self.used >= IDLE_S - 1:
                self.engine, self.engine_model = None, None

    def close(self):
        if self.timer is not None:
            self.timer.cancel()
