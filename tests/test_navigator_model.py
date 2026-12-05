"""USER D222: the Navigator's optional local models (desmou/navigator_model.py).

The installer writes nothing unless every file has its pinned size and SHA-256, refuses a model
whose pins are not recorded, never installs the MOCK model; the person's choice is kept in
``private/navigator.json`` and only an installed model can be chosen; the targets and the ranking
are bounded and strict; the routes are the main session's only. With the MOCK engine (no
weights) the ranking is exercised end to end; with onnxruntime and tokenizers installed, the
real engine runs a tiny synthetic ONNX model and tokenizer made here (no downloaded weights: the
real models are measured on CI, DESMOU_OPTIMIZATION.md OPT-051)."""
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest import mock

from desmou import navigator_model as nm

PAYLOAD = {'model.onnx': b'synthetic model bytes ' * 50, 'tokenizer.json': b'{"synthetic": true}'}


def pinned_table(revision='0123456789abcdef0123456789abcdef01234567', payload=PAYLOAD):
    files = {name: ('x/' + name, len(data), hashlib.sha256(data).hexdigest()) for name, data in payload.items()}
    return {'tiny': {'repo': 'Example/tiny', 'revision': revision, 'params': '1', 'dims': 8, 'recommended': False,
                     'title': {'en': 'tiny', 'el': 'tiny'}, 'files': files}}


def getter(payload, calls=None):
    by_path = {'x/' + name: data for name, data in payload.items()}

    def get(repo, revision, path, size):
        if calls is not None:
            calls.append((repo, revision, path))
        data = by_path[path]
        for i in range(0, len(data), 100):
            yield data[i:i + 100]
    return get


class Installer(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name

    def tearDown(self):
        self.temp.cleanup()

    def test_pinned_files_are_installed_atomically(self):
        table, calls = pinned_table(), []
        manifest = nm.install('tiny', self.root, get=getter(PAYLOAD, calls), table=table)
        self.assertEqual(calls, [('Example/tiny', table['tiny']['revision'], 'x/model.onnx'), ('Example/tiny', table['tiny']['revision'], 'x/tokenizer.json')])
        target = nm.folder(self.root, 'tiny')
        self.assertEqual(sorted(p.name for p in target.iterdir()), ['MANIFEST.json', 'model.onnx', 'tokenizer.json'])
        self.assertEqual((target / 'model.onnx').read_bytes(), PAYLOAD['model.onnx'])
        self.assertEqual(manifest['files']['tokenizer.json']['sha256'], hashlib.sha256(PAYLOAD['tokenizer.json']).hexdigest())
        self.assertTrue(nm.installed('tiny', self.root, table=table))
        (target / 'model.onnx').write_bytes(b'changed')
        self.assertFalse(nm.installed('tiny', self.root, table=table), 'a changed size is not installed')

    def test_wrong_or_larger_bytes_write_nothing(self):
        table = pinned_table()
        for bad in ({**PAYLOAD, 'tokenizer.json': b'{"synthetic": fals}'}, {**PAYLOAD, 'model.onnx': PAYLOAD['model.onnx'] + b'x'}):
            with self.subTest(sizes=[len(v) for v in bad.values()]):
                with self.assertRaises(ValueError):
                    nm.install('tiny', self.root, get=getter(bad), table=table)
                target = nm.folder(self.root, 'tiny')
                self.assertEqual(list(target.iterdir()), [], 'no file, no partial file')
                self.assertFalse(nm.installed('tiny', self.root, table=table))

    def test_unpinned_unknown_and_mock_models_are_not_installed(self):
        unpinned = {'u': {'repo': 'Example/u', 'revision': None, 'files': {'model.onnx': ('x/model.onnx', None, None)}}}
        with self.assertRaises(PermissionError):
            nm.install('u', self.root, get=getter(PAYLOAD), table=unpinned)  # pins first, from the Hub's metadata
        with self.assertRaises(KeyError):
            nm.install('nothing', self.root, get=getter(PAYLOAD))
        with mock.patch.dict(os.environ, {'DESMOU_NAVIGATOR_FAKE_MODEL': '1'}):
            with self.assertRaises(KeyError):
                nm.install(nm.FAKE, self.root, get=getter(PAYLOAD))
        self.assertFalse(nm.pinned({'revision': 'r', 'files': {'a': ('a', None, None)}}))

    def test_the_offered_models(self):
        self.assertEqual(list(nm.MODELS), ['e5-small', 'e5-base', 'e5-large'])
        for spec in nm.MODELS.values():  # pinned: a commit, and each file's size and SHA-256
            self.assertTrue(nm.pinned(spec))
            self.assertRegex(spec['revision'], r'^[0-9a-f]{40}$')
            for path, size, digest in spec['files'].values():
                self.assertTrue(type(size) is int and size > 0)
                self.assertRegex(digest, r'^[0-9a-f]{64}$')
            self.assertTrue(spec['origin'].startswith('intfloat/multilingual-e5-'))
        self.assertLess(nm.download_bytes(nm.MODELS['e5-small']), nm.download_bytes(nm.MODELS['e5-base']))
        self.assertLess(nm.download_bytes(nm.MODELS['e5-base']), nm.download_bytes(nm.MODELS['e5-large']))
        self.assertEqual([m for m, s in nm.MODELS.items() if s['recommended']], ['e5-small'], 'the recommended one is not the biggest')
        for spec in nm.MODELS.values():
            self.assertEqual(set(spec['files']), {'model.onnx', 'tokenizer.json'})
            self.assertTrue(spec['title']['en'] and spec['title']['el'])
        self.assertNotIn(nm.FAKE, nm.models(), 'the MOCK model only for tests')


class Service(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {'DESMOU_NAVIGATOR_FAKE_MODEL': '1'})
        self.env.start()
        self.service = nm.NavigatorModels(self.temp.name)

    def tearDown(self):
        self.service.close()
        self.env.stop()
        self.temp.cleanup()

    def test_choice_targets_and_ranking(self):
        s = self.service
        self.assertEqual(s.selected(), 'rules')
        with self.assertRaises(LookupError):
            s.rank('a' * 16, 'πίνακας', 3)
        with self.assertRaises(PermissionError):
            s.select('e5-small')  # not installed
        self.assertEqual(s.select(nm.FAKE)['selected'], nm.FAKE)
        self.assertEqual(json.loads((Path(self.temp.name) / 'private' / 'navigator.json').read_text()), {'v': 1, 'model': nm.FAKE})
        with self.assertRaises(KeyError):
            s.rank('a' * 16, 'πίνακας', 3)  # targets not sent yet
        targets = [{'id': 'f:table', 'text': 'Βοηθός πινάκων. Table builder. Πίνακες Markdown και LaTeX'},
                   {'id': 'f:phone', 'text': 'HTML για το κινητό. HTML for your phone'},
                   {'id': 'c:ntua-ece:course:1', 'text': 'Γραμμική Άλγεβρα'}]
        self.assertEqual(s.put_targets('b' * 16, targets)['count'], 3)
        r = s.rank('b' * 16, 'βοηθός για πίνακες', 2)
        self.assertEqual([x['id'] for x in r['results']][0], 'f:table')
        self.assertEqual(len(r['results']), 2)
        self.assertEqual(r['model'], nm.FAKE)
        self.assertEqual(s.rank('b' * 16, 'γραμμική αλγεβρα', 1)['results'][0]['id'], 'c:ntua-ece:course:1', 'accents do not matter')
        # D225: passages of one target ('id@n'): it scores its best passage; z over the targets.
        passages = [{'id': 'f:table@0', 'text': 'Βοηθός πινάκων'}, {'id': 'f:table@1', 'text': 'Table builder'},
                    {'id': 'f:phone@0', 'text': 'HTML για το κινητό'}, {'id': 'c:ntua-ece:course:1@0', 'text': 'Γραμμική Άλγεβρα'}]
        self.assertEqual(s.put_targets('d' * 16, passages)['count'], 4)
        r = s.rank('d' * 16, 'table builder', 3)
        self.assertEqual([x['id'] for x in r['results']][0], 'f:table', 'the base id, scored by its best passage')
        self.assertEqual(len({x['id'] for x in r['results']}), len(r['results']), 'one result per target')
        self.assertEqual(r['targets'], 3)
        self.assertGreater(r['results'][0]['z'], r['results'][-1]['z'])
        with self.assertRaises(ValueError):
            s.put_targets('e' * 16, [{'id': 'f:table@0', 'text': 'a'}, {'id': 'f:table@0', 'text': 'b'}])
        with self.assertRaises(ValueError):
            s.put_targets('e' * 16, [{'id': 'f:table@100', 'text': 'a'}])
        self.assertEqual(s.select('rules')['selected'], 'rules')
        self.assertIsNone(s.engine_model, 'leaving the model unloads it')
        # USER D223: the CPU only; GPU acceleration is planned, not available.
        st = s.state()
        self.assertEqual(st['device'], 'cpu')
        self.assertEqual(st['devices'], [{'id': 'cpu', 'available': True}, {'id': 'gpu', 'available': False, 'planned': True}])

    def test_bounds(self):
        s = self.service
        s.select(nm.FAKE)
        good = [{'id': 'f:x', 'text': 'x'}]
        for digest, targets in (('short', good), ('b' * 16, []), ('b' * 16, [{'id': 'F X', 'text': 'x'}]), ('b' * 16, [{'id': 'f:x', 'text': 'x' * 401}]),
                                ('b' * 16, good * 2), ('b' * 16, [{'id': 'f:x', 'text': 'x', 'more': 1}]), ('b' * 16, [{'id': 'f:%d' % i, 'text': 'x'} for i in range(801)])):
            with self.subTest(digest=digest, n=len(targets)):
                with self.assertRaises(ValueError):
                    s.put_targets(digest, targets)
        s.put_targets('c' * 16, good)
        for q, k in (('', 3), (' ', 3), ('x' * 501, 3), ('x', 0), ('x', 11), ('x', True)):
            with self.subTest(q=q[:5], k=k):
                with self.assertRaises(ValueError):
                    s.rank('c' * 16, q, k)

    def test_install_job_runs_once_and_can_be_cancelled(self):
        s = self.service
        table = pinned_table()
        with mock.patch.dict(nm.MODELS, table), mock.patch.object(nm, 'runtime_missing', lambda: []):
            s.fetch = getter(PAYLOAD)
            job = s.start_install('tiny')
            for _ in range(100):
                if s.job_state()['state'] != 'running':
                    break
                time.sleep(0.02)
            self.assertEqual(s.job_state(), {'model': 'tiny', 'state': 'succeeded', 'progress': 100, 'error': None})
            self.assertEqual(job['model'], 'tiny')
            self.assertEqual(s.select('tiny')['selected'], 'tiny')
            gate = threading.Event()

            def slow(repo, revision, path, size):
                gate.wait(5)
                yield from getter(PAYLOAD)(repo, revision, path, size)
            s.fetch = slow
            s.start_install('tiny')
            with self.assertRaises(RuntimeError):
                s.start_install('tiny')  # one at a time
            s.cancel_install()
            gate.set()
            for _ in range(100):
                if s.job_state()['state'] != 'running':
                    break
                time.sleep(0.02)
            self.assertEqual(s.job_state()['state'], 'cancelled')
        with mock.patch.object(nm, 'runtime_missing', lambda: ['onnxruntime']):
            self.assertEqual(s.can_install('e5-small'), 'runtime')
        with mock.patch.object(nm, 'runtime_missing', lambda: []):
            self.assertIsNone(s.can_install('e5-small'), 'pinned and the runtime present')
            with mock.patch.dict(nm.MODELS, {'e5-small': {**nm.MODELS['e5-small'], 'revision': None}}):
                self.assertEqual(s.can_install('e5-small'), 'unpinned')
            with mock.patch.object(nm, 'packaged', lambda: True):
                self.assertEqual(s.can_install('e5-small'), 'package')
        self.assertEqual(s.can_install(nm.FAKE), 'unknown')


class Routes(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {'DESMOU_NAVIGATOR_FAKE_MODEL': '1'})
        self.env.start()
        from desmou.api.server import Server
        self.server = Server(self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.server.navigator_models.close()
        self.env.stop()
        self.temp.cleanup()

    def call(self, method, path, body=None, raw=None, session=True):
        host, port = self.server.server_address[:2]
        c = http.client.HTTPConnection(host, port, timeout=20)
        headers = {'Host': '%s:%d' % (host, port), 'Origin': self.server.origin}
        if session:
            headers['X-DesMou-Session'] = self.server.secret
        data = raw if raw is not None else None if body is None else json.dumps(body).encode()
        if data is not None:
            headers['Content-Type'] = 'application/json'
        c.request(method, path, data, headers)
        r = c.getresponse()
        out = r.read()
        c.close()
        return r.status, (json.loads(out) if r.status == 200 else None)

    def test_routes(self):
        status, state = self.call('GET', '/api/navigator-model')
        self.assertEqual(status, 200)
        self.assertEqual(state['selected'], 'rules')
        self.assertEqual([m['id'] for m in state['models']], ['e5-small', 'e5-base', 'e5-large', nm.FAKE])
        self.assertTrue(all(m['host'] == 'huggingface.co' for m in state['models'] if not m['mock']))
        # An install asks for the pinned files only (no network here: the fetch is a stub that fails).
        asked = []
        # The stub waits until the answer has been read, so 'running' is not lost to a fast failure on a
        # busy machine (D315: seen once with the browser tools running beside the unit tests).
        gate = threading.Event()

        def offline(repo, revision, path, size):
            asked.append((repo, revision, path, size))
            gate.wait(5)
            raise OSError('offline test')
        self.server.navigator_models.fetch = offline
        with mock.patch.object(nm, 'runtime_missing', lambda: []):
            status, job = self.call('POST', '/api/navigator-model/install', {'model': 'e5-small'})
        self.assertEqual((status, job['model'], job['state']), (200, 'e5-small', 'running'))
        gate.set()
        for _ in range(100):
            if self.server.navigator_models.job_state()['state'] != 'running':
                break
            time.sleep(0.02)
        self.assertEqual(self.server.navigator_models.job_state()['state'], 'failed')
        spec = nm.MODELS['e5-small']
        self.assertEqual(asked, [(spec['repo'], spec['revision'], spec['files']['model.onnx'][0], spec['files']['model.onnx'][1])])
        self.assertFalse(nm.installed('e5-small', self.temp.name), 'nothing installed')
        with mock.patch.object(nm, 'runtime_missing', lambda: ['onnxruntime']):
            self.assertEqual(self.call('POST', '/api/navigator-model/install', {'model': 'e5-small'})[0], 409, 'no runtime')
        self.assertEqual(self.call('POST', '/api/navigator-model/select', {'model': 'e5-small'})[0], 409, 'not installed')
        self.assertEqual(self.call('POST', '/api/navigator-model/rank', {'hash': 'a' * 16, 'q': 'x', 'k': 1})[0], 409, 'no model chosen')
        self.assertEqual(self.call('POST', '/api/navigator-model/select', {'model': nm.FAKE})[1]['selected'], nm.FAKE)
        self.assertEqual(self.call('POST', '/api/navigator-model/rank', {'hash': 'a' * 16, 'q': 'x', 'k': 1})[0], 404, 'targets first')
        targets = [{'id': 'f:md2tex', 'text': 'Markdown → LaTeX (.tex). Μετατροπή μιας λύσης Markdown σε έγγραφο LaTeX'},
                   {'id': 'v:chat', 'text': 'το chat. the chat'}]
        self.assertEqual(self.call('POST', '/api/navigator-model/targets', {'hash': 'd' * 16, 'targets': targets})[1]['count'], 2)
        status, r = self.call('POST', '/api/navigator-model/rank', {'hash': 'd' * 16, 'q': 'μετατροπή σε latex', 'k': 2})
        self.assertEqual((status, r['results'][0]['id']), (200, 'f:md2tex'))
        for body in ({'hash': 'd' * 16, 'q': 'x', 'k': 1, 'more': 1}, {'hash': 'd' * 16, 'q': 'x'}, {'model': 1}):
            self.assertEqual(self.call('POST', '/api/navigator-model/rank' if 'q' in body else '/api/navigator-model/select', body)[0], 400)
        self.assertEqual(self.call('POST', '/api/navigator-model/rank', raw=b'{"hash":"dddddddddddddddd","q":"x","k":1.5}')[0], 400, 'no floats')
        self.assertEqual(self.call('POST', '/api/navigator-model/rank', raw=b'{"hash":"dddddddddddddddd","q":"x","q":"y","k":1}')[0], 400, 'no duplicate keys')
        self.assertNotEqual(self.call('GET', '/api/navigator-model', session=False)[0], 200)
        self.assertNotEqual(self.call('POST', '/api/navigator-model/select', {'model': 'rules'}, session=False)[0], 200)
        status, served = self.call('GET', '/api/features')
        self.assertEqual(served['navigator_model'], nm.FAKE)


def tiny_model(folder):
    """A synthetic ONNX graph (an embedding table looked up by token id) and a word-level tokenizer."""
    import numpy
    import onnx
    from onnx import TensorProto, helper
    from tokenizers import Tokenizer, models, pre_tokenizers
    words = ['<pad>', '<unk>', 'query:', 'passage:', 'πίνακας', 'πίνακες', 'πινάκων', 'εξίσωση', 'κινητό', 'html', 'chat', 'βοηθός']
    vocab = {w: i for i, w in enumerate(words)}
    tok = Tokenizer(models.WordLevel(vocab, unk_token='<unk>'))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    tok.save(str(folder / 'tokenizer.json'))
    rng = numpy.random.default_rng(7)
    table = rng.normal(size=(len(words), 8)).astype(numpy.float32)
    table[vocab['πίνακες']] = table[vocab['πίνακας']] * 0.9 + 0.1 * table[vocab['πινάκων']]  # near words, near vectors
    graph = helper.make_graph(
        [helper.make_node('Gather', ['table', 'input_ids'], ['last_hidden_state'], axis=0)], 'tiny',
        [helper.make_tensor_value_info('input_ids', TensorProto.INT64, ['b', 's']), helper.make_tensor_value_info('attention_mask', TensorProto.INT64, ['b', 's'])],
        [helper.make_tensor_value_info('last_hidden_state', TensorProto.FLOAT, ['b', 's', 8])],
        [helper.make_tensor('table', TensorProto.FLOAT, table.shape, table.flatten().tolist())])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid('', 13)])
    model.ir_version = 8
    onnx.save(model, str(folder / 'model.onnx'))
    return {name: ('x/' + name, (folder / name).stat().st_size, hashlib.sha256((folder / name).read_bytes()).hexdigest()) for name in ('model.onnx', 'tokenizer.json')}


@unittest.skipUnless(all(importlib.util.find_spec(m) for m in ('onnxruntime', 'tokenizers', 'numpy', 'onnx')), 'the model runtime (pip install ".[navigator]") and onnx are needed')
class RealRuntime(unittest.TestCase):
    def test_the_engine_runs_a_real_onnx_graph(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            files = tiny_model(folder)
            spec = {'files': files, 'dims': 8}
            engine = nm.OnnxEngine(folder, spec)
            vectors = engine.embed(['πίνακας', 'πίνακες', 'κινητό html', 'βοηθός πίνακας'], 'passage')
            self.assertEqual([len(v) for v in vectors], [8] * 4)
            for v in vectors:
                self.assertAlmostEqual(sum(x * x for x in v), 1.0, places=5)
            q = engine.embed(['πίνακες'], 'query')[0]
            scores = [sum(a * b for a, b in zip(q, v)) for v in vectors]
            self.assertEqual(max(range(4), key=scores.__getitem__) in (0, 1, 3), True)
            self.assertGreater(scores[1], scores[2], 'a near word is nearer than an unrelated one')
            (folder / 'tokenizer.json').write_bytes((folder / 'tokenizer.json').read_bytes() + b' ')
            with self.assertRaises(ValueError):
                nm.OnnxEngine(folder, spec)  # an installed file that changed is refused at load


if __name__ == '__main__':
    unittest.main()
