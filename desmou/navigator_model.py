"""Optional local models for the Navigator (USER D222).

The Navigator's own rules (web/navigator.js) are the default: no weights, no download, ~1 ms an
answer, also in a packaged build. A person may choose a local multilingual embedding model in
the Navigator view; it is used only where the rules understand nothing, to find the feature,
guide, view or course whose meaning is nearest to the request ("Κατά το νόημα"). It proposes;
it never runs an action, and the request never leaves the computer (the model runs here).

Models (E5, MIT licence, Greek among their languages; ONNX conversions on Hugging Face):
``e5-small`` (the recommended one: good Greek, small, fast on a CPU), ``e5-base`` and
``e5-large`` (heavier, for people who want more). A model is downloaded only on the person's
click (``POST /api/navigator-model/install``, a job), from the pinned Hugging Face revision,
and nothing is written unless every file has its pinned size and SHA-256; files are replaced
atomically into ``<root>/cache/models/<id>`` (public, re-downloadable data). A model whose
pins are not recorded yet cannot be installed. The runtime is ``onnxruntime``, ``tokenizers``
and ``numpy``, installed by the person (``pip install ".[navigator]"``); DesMou never installs a
Python package. Loaded models are unloaded after IDLE_S seconds without a request.

``DESMOU_NAVIGATOR_FAKE_MODEL=1`` adds a model ``test-fake`` (MOCK, no weights: a hashed bag of
skeleton words) for tests and browser checks only; it is never offered otherwise.
"""
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import unicodedata
from urllib.request import urlopen

from desmou import packaged
from desmou.library import WorkspacePaths, default_root, directory

HF = 'https://huggingface.co/'
IDLE_S = 600
MAX_TARGETS = 800
MAX_TEXT = 400
MAX_QUERY = 500
CHUNK = 1024 * 1024
ID = re.compile(r'[a-z0-9][a-z0-9:_.-]{0,99}(@[0-9]{1,2})?')  # D225: '@n', the n-th passage of one target
HASH = re.compile(r'[0-9a-f]{16,64}')
# Every file of a model: name in the model folder -> (path in the repository, size, sha256).
# `revision` is the repository commit; None (and None sizes/digests) until it is recorded from a
# real download (tools/navigator_model_pin.py on CI): such a model cannot be installed.
# Pins read from the Hub's own metadata by tools/navigator_model_pin.py in the navigator-model
# workflow (run 46382703510, 30/11/2026): the repository commit, each file's size and SHA-256.
MODELS = {
    'e5-small': {'repo': 'Xenova/multilingual-e5-small', 'origin': 'intfloat/multilingual-e5-small',
                 'revision': '761b726dd34fb83930e26aab4e9ac3899aa1fa78', 'params': '118M', 'dims': 384, 'recommended': True,
                 'title': {'en': 'E5 small (recommended)', 'el': 'E5 small (προτεινόμενο)'},
                 'files': {'model.onnx': ('onnx/model_quantized.onnx', 118308185, 'f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193'),
                           'tokenizer.json': ('tokenizer.json', 17082730, '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39')}},
    'e5-base': {'repo': 'Xenova/multilingual-e5-base', 'origin': 'intfloat/multilingual-e5-base',
                'revision': '1ec9243030a27d1a115d5c340572074c125b58b2', 'params': '278M', 'dims': 768, 'recommended': False,
                'title': {'en': 'E5 base (heavier)', 'el': 'E5 base (βαρύτερο)'},
                'files': {'model.onnx': ('onnx/model_quantized.onnx', 278647662, 'df7a9a29309e3ad491e1783adf8baee710262cc06079c7cbab63c630277fac94'),
                          'tokenizer.json': ('tokenizer.json', 17082660, '62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626')}},
    'e5-large': {'repo': 'Xenova/multilingual-e5-large', 'origin': 'intfloat/multilingual-e5-large',
                 'revision': '00fc3aeb3dbb95842de2ac1961d33c6319acf57b', 'params': '560M', 'dims': 1024, 'recommended': False,
                 'title': {'en': 'E5 large (heaviest)', 'el': 'E5 large (το βαρύτερο)'},
                 'files': {'model.onnx': ('onnx/model_quantized.onnx', 561768762, '0a8d65db9a36f810ba5da15249f13145fcdc7890e6656f1fd38cd8b7c4db1fca'),
                           'tokenizer.json': ('tokenizer.json', 17082660, '62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626')}},
}
# The weights are intfloat's (their model cards declare MIT); the ONNX conversions by Xenova declare
# no licence of their own on the Hub (tools/navigator_model_pin.py reads both).
LICENCE = 'MIT (intfloat/multilingual-e5-*); ONNX conversion by Xenova on Hugging Face, no licence of its own declared'
RUNTIME = ('onnxruntime', 'tokenizers', 'numpy')
FAKE = 'test-fake'


def fake_enabled():
    return os.environ.get('DESMOU_NAVIGATOR_FAKE_MODEL') == '1'


def models():
    out = dict(MODELS)
    if fake_enabled():
        out[FAKE] = {'repo': None, 'revision': 'mock', 'params': '0', 'dims': 64, 'recommended': False, 'fake': True,
                     'title': {'en': 'Test model (MOCK)', 'el': 'Δοκιμαστικό μοντέλο (MOCK)'}, 'files': {}}
    return out


def pinned(spec):
    return bool(spec.get('fake')) or bool(spec['revision']) and all(size and digest for _, size, digest in spec['files'].values())


def download_bytes(spec):
    return sum(size or 0 for _, size, _ in spec['files'].values())


def runtime_missing(find=importlib.util.find_spec):
    """The Python packages of the runtime that are not installed (imports nothing). USER D240:
    a runtime installed in DesMou's own folder (desmou.model_runtime) is put on the path first."""
    from desmou import model_runtime
    model_runtime.activate()
    return [name for name in RUNTIME if find(name) is None]


# ------------------------------------------------------------------------------ installing
def fetch(repo, revision, path, size):
    """Stream one file of the pinned revision; at most size + 1 bytes are read."""
    url = HF + repo + '/resolve/' + revision + '/' + path
    with urlopen(url, timeout=60) as response:
        left = size + 1
        while left > 0:
            chunk = response.read(min(CHUNK, left))
            if not chunk:
                return
            left -= len(chunk)
            yield chunk


def folder(root, model):
    return WorkspacePaths(Path(root if root is not None else default_root()).absolute()).public_cache / 'models' / model


def install(model, root=None, get=fetch, checkpoint=lambda progress=None: None, table=None):
    """Download, check and install one model; returns its manifest. Nothing is written unless
    every file has its pinned size and SHA-256 (each file is checked before the next is fetched,
    into a temporary file, then all are moved into place)."""
    spec = (table or models()).get(model)
    if spec is None or spec.get('fake'):
        raise KeyError('unknown model')
    if not pinned(spec):
        raise PermissionError('model not pinned')
    target = folder(root, model)
    directory(target.parent.parent)
    directory(target.parent)
    directory(target)
    done, temps, total, got = {}, [], download_bytes(spec), 0
    try:
        for name, (path, size, digest) in spec['files'].items():
            h, n = hashlib.sha256(), 0
            with tempfile.NamedTemporaryFile(dir=target, prefix='.part-', delete=False) as stream:
                temps.append(Path(stream.name))
                for chunk in get(spec['repo'], spec['revision'], path, size):
                    n += len(chunk)
                    if n > size:
                        raise ValueError('file larger than pinned: ' + name)
                    h.update(chunk)
                    stream.write(chunk)
                    got += len(chunk)
                    checkpoint(int(90 * got / max(total, 1)))
            if n != size or h.hexdigest() != digest:
                raise ValueError('pinned size or SHA-256 mismatch: ' + name)
            done[name] = (temps[-1], digest, size)
        for name, (temp, _, _) in done.items():
            temp.replace(target / name)
        manifest = {'model': model, 'repo': spec['repo'], 'revision': spec['revision'], 'licence': spec.get('licence', LICENCE),
                    'files': {name: {'sha256': digest, 'size': size} for name, (_, digest, size) in done.items()}}
        (target / 'MANIFEST.json').write_text(json.dumps(manifest, sort_keys=True), encoding='utf-8')
        checkpoint(100)
        return manifest
    finally:
        for temp in temps:
            temp.unlink(missing_ok=True)


def installed(model, root=None, table=None):
    """Installed with the pinned files (sizes here; the digests again when it is loaded)."""
    spec = (table or models()).get(model)
    if spec is None:
        return False
    if spec.get('fake'):
        return True
    target = folder(root, model)
    try:
        manifest = json.loads((target / 'MANIFEST.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    if manifest.get('revision') != spec['revision'] or not pinned(spec):
        return False
    for name, (_, size, digest) in spec['files'].items():
        path = target / name
        entry = manifest.get('files', {}).get(name, {})
        if entry.get('sha256') != digest or not path.is_file() or path.is_symlink() or path.stat().st_size != size:
            return False
    return True


# ------------------------------------------------------------------------------ engines
def _skeleton(text):
    text = unicodedata.normalize('NFD', text.lower())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.findall(r'\w+', text.replace('ς', 'σ'))


class FakeEngine:
    """MOCK: a hashed bag of the words of 4+ letters and of their first four letters; no weights,
    deterministic, without meaning (it only lets the code around a model be tested)."""
    dims = 64

    def embed(self, texts, kind):
        out = []
        for text in texts:
            v = [0.0] * self.dims
            for w in _skeleton(text):
                if len(w) < 4:
                    continue
                for piece in (w, w[:4]):
                    v[int(hashlib.sha256(piece.encode()).hexdigest(), 16) % self.dims] += 1.0
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out


class OnnxEngine:
    """An E5 model: "query: " / "passage: " prefixes, mean pooling over the attention mask,
    L2-normalised vectors. Its files are re-checked against the pinned SHA-256 when loaded."""

    def __init__(self, path, spec, threads=2, check=True):
        import numpy
        import onnxruntime
        from tokenizers import Tokenizer
        path = Path(path)
        if check:
            for name, (_, size, digest) in spec['files'].items():
                h = hashlib.sha256()
                with open(path / name, 'rb') as stream:
                    for chunk in iter(lambda: stream.read(CHUNK), b''):
                        h.update(chunk)
                if h.hexdigest() != digest:
                    raise ValueError('installed file changed: ' + name)
        self.np = numpy
        self.tokenizer = Tokenizer.from_file(str(path / 'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id('<pad>') or 0, pad_token='<pad>')
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self.session = onnxruntime.InferenceSession(str(path / 'model.onnx'), options, providers=['CPUExecutionProvider'])
        self.inputs = [i.name for i in self.session.get_inputs()]
        self.dims = spec.get('dims')

    def embed(self, texts, kind):
        np = self.np
        prefix = 'query: ' if kind == 'query' else 'passage: '
        vectors = []
        for start in range(0, len(texts), 32):
            batch = self.tokenizer.encode_batch([prefix + t for t in texts[start:start + 32]])
            ids = np.array([e.ids for e in batch], dtype=np.int64)
            mask = np.array([e.attention_mask for e in batch], dtype=np.int64)
            feed = {'input_ids': ids, 'attention_mask': mask, 'token_type_ids': np.zeros_like(ids)}
            hidden = self.session.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0]
            summed = (hidden * mask[:, :, None]).sum(axis=1)
            pooled = summed / np.maximum(mask.sum(axis=1, keepdims=True), 1)
            pooled = pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
            vectors.extend(pooled.astype(float).tolist())
        return vectors


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


# ------------------------------------------------------------------------------ the service
class NavigatorModels:
    """The person's choice (``private/navigator.json``), the loaded engine and the target
    vectors of the Navigator's registry, per model and per hash of the targets' text."""

    def __init__(self, root=None, engine_for=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.root = self.paths.root
        self.lock = threading.RLock()
        self.engine, self.engine_model, self.used = None, None, 0.0
        self.targets = {}          # (model, hash) -> (ids, vectors)
        self.engine_for = engine_for or self._engine_for
        self.timer = None
        self.job = None            # the one install at a time: {model, state, progress, error}
        self.fetch = fetch

    # -- the choice
    @property
    def prefs_path(self):
        return self.paths.private / 'navigator.json'

    def selected(self):
        try:
            value = json.loads(self.prefs_path.read_text(encoding='utf-8'))
            model = value.get('model') if type(value) is dict and value.get('v') == 1 else None
        except (OSError, ValueError):
            model = None
        return model if model in models() and installed(model, self.root) else 'rules'

    def select(self, model):
        if model != 'rules' and (model not in models() or not installed(model, self.root)):
            raise PermissionError('model not installed')
        directory(self.paths.private)
        with tempfile.NamedTemporaryFile('w', dir=self.paths.private, prefix='.navigator-', suffix='.tmp', delete=False, encoding='utf-8') as stream:
            json.dump({'v': 1, 'model': model}, stream)
            temp = Path(stream.name)
        temp.replace(self.prefs_path)
        with self.lock:
            if model != self.engine_model:
                self._unload()
        return self.state()

    def state(self):
        missing = runtime_missing()
        out = []
        for model, spec in models().items():
            out.append({'id': model, 'title': spec['title'], 'params': spec['params'], 'dims': spec['dims'], 'recommended': spec['recommended'],
                        'bytes': download_bytes(spec), 'pinned': pinned(spec), 'installed': installed(model, self.root),
                        'mock': bool(spec.get('fake')), 'host': None if spec.get('fake') else 'huggingface.co'})
        # USER D223: the models run on the CPU; GPU acceleration is planned (a future extension).
        return {'selected': self.selected(), 'models': out, 'packaged': packaged(), 'runtime_missing': missing,
                'loaded': self.engine_model, 'licence': LICENCE, 'job': self.job_state(),
                'device': 'cpu', 'devices': [{'id': 'cpu', 'available': True}, {'id': 'gpu', 'available': False, 'planned': True}]}

    # -- installing, on the person's click (one at a time, in its own thread)
    def start_install(self, model):
        reason = self.can_install(model)
        if reason:
            raise PermissionError(reason)
        with self.lock:
            if self.job and self.job['state'] == 'running':
                raise RuntimeError('an install is running')
            job = self.job = {'model': model, 'state': 'running', 'progress': 0, 'error': None, 'cancel': False}

        def checkpoint(progress=None):
            if job['cancel']:
                raise InterruptedError('cancelled')
            if progress is not None:
                job['progress'] = progress

        def run():
            try:
                install(model, self.root, get=self.fetch, checkpoint=checkpoint)
                job['state'] = 'succeeded'
            except InterruptedError:
                job['state'] = 'cancelled'
            except PermissionError as error:
                job['state'], job['error'] = 'failed', str(error)
            except (OSError, ValueError, KeyError) as error:
                job['state'], job['error'] = 'failed', type(error).__name__ + (': ' + str(error)[:120] if isinstance(error, ValueError) else '')
        threading.Thread(target=run, name='desmou-navigator-model-install', daemon=True).start()
        return self.job_state()

    def job_state(self):
        job = self.job
        return None if job is None else {k: job[k] for k in ('model', 'state', 'progress', 'error')}

    def cancel_install(self):
        if self.job and self.job['state'] == 'running':
            self.job['cancel'] = True
        return self.job_state()

    def can_install(self, model):
        spec = models().get(model)
        if spec is None or spec.get('fake'):
            return 'unknown'
        if packaged():
            return 'package'
        if runtime_missing():
            return 'runtime'
        if not pinned(spec):
            return 'unpinned'
        return None

    # -- the engine
    def _engine_for(self, model):
        spec = models()[model]
        if spec.get('fake'):
            return FakeEngine()
        return OnnxEngine(folder(self.root, model), spec)

    def _unload(self):
        self.engine, self.engine_model = None, None
        self.targets = {key: value for key, value in self.targets.items() if key[0] == FAKE}

    def _arm(self):
        if self.timer is not None:
            self.timer.cancel()
        self.timer = threading.Timer(IDLE_S, self._idle)
        self.timer.daemon = True
        self.timer.start()

    def _idle(self):
        with self.lock:
            if time.monotonic() - self.used >= IDLE_S - 1:
                self._unload()

    def _ready(self):
        model = self.selected()
        if model == 'rules':
            raise LookupError('no model selected')
        if self.engine_model != model:
            self._unload()
            self.engine, self.engine_model = self.engine_for(model), model
        self.used = time.monotonic()
        self._arm()
        return model

    def close(self):
        if self.timer is not None:
            self.timer.cancel()

    # -- targets and ranking
    def put_targets(self, digest, targets):
        if type(digest) is not str or not HASH.fullmatch(digest) or type(targets) is not list or not 1 <= len(targets) <= MAX_TARGETS:
            raise ValueError('invalid targets')
        ids, texts = [], []
        for t in targets:
            if type(t) is not dict or set(t) != {'id', 'text'} or type(t['id']) is not str or not ID.fullmatch(t['id']) \
                    or type(t['text']) is not str or not 1 <= len(t['text']) <= MAX_TEXT:
                raise ValueError('invalid target')
            ids.append(t['id'])
            texts.append(t['text'])
        if len(set(ids)) != len(ids):
            raise ValueError('duplicate target')
        with self.lock:
            model = self._ready()
            start = time.perf_counter()
            vectors = self.engine.embed(texts, 'passage')
            np = getattr(self.engine, 'np', None)
            self.targets[(model, digest)] = (ids, np.array(vectors, dtype=np.float32) if np is not None else vectors)
            return {'model': model, 'count': len(ids), 'ms': round((time.perf_counter() - start) * 1000, 1)}

    def rank(self, digest, query, k=5):
        if type(digest) is not str or not HASH.fullmatch(digest) or type(query) is not str or not 1 <= len(query.strip()) or len(query) > MAX_QUERY \
                or type(k) is not int or not 1 <= k <= 10:
            raise ValueError('invalid rank request')
        with self.lock:
            model = self._ready()
            known = self.targets.get((model, digest))
            if known is None:
                raise KeyError('targets not sent')
            start = time.perf_counter()
            q = self.engine.embed([query.strip()], 'query')[0]
            ids, vectors = known
            np = getattr(self.engine, 'np', None)
            scores = (vectors @ np.array(q, dtype=np.float32)).tolist() if np is not None else [_dot(q, v) for v in vectors]
            # D225: a target may have several passages ('id@n'); it scores its best one. Each result
            # also says how far it stands above this request's scores over all targets (z), which
            # separates a request about DesMou from one that is not better than the bare similarity.
            best = {}
            for x, i in zip(scores, ids):
                base = i.split('@', 1)[0]
                if x > best.get(base, -2.0):
                    best[base] = float(x)
            values = list(best.values())
            mean = sum(values) / len(values)
            std = (sum((v - mean) ** 2 for v in values) / len(values)) ** 0.5 or 1e-9
            scored = sorted(((round(v, 4), i) for i, v in best.items()), key=lambda x: (-x[0], x[1]))[:k]
            return {'model': model, 'results': [{'id': i, 'score': s, 'z': round((s - mean) / std, 2)} for s, i in scored],
                    'targets': len(values), 'ms': round((time.perf_counter() - start) * 1000, 1)}
