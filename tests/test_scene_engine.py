"""D440: the scene engine's libraries (desmou.scene_engine, desmou.api.scene_engine_http).

Checked with synthetic npm tarballs (no network; the opener is replaced with local bytes): the derivation keeps only the
import closure of the entries plus the named extras, rewrites a bare 'three' to the relative path of three.module.js,
gives Rapier's extensionless specifiers their file and puts DesMou's shim in place of its bundler-only loader, and refuses
a foreign bare import, an import that leaves its package and a tarball member outside package/ or not a regular file;
install fetches only the asked group's packages, checks size and npm integrity, compares the derived files with the
pinned table and puts the group in place at once; reads are re-checked; the routes and the API. The real pinned table is
checked for its shape and for the shim's digest (its full derivation from the real tarballs: tools/pin_scene_engine.py --check).
"""
import hashlib
import io
import tarfile
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from desmou import scene_engine
from desmou.api import scene_engine_http
from desmou.scene_engine import (ENGINE_FILES, GROUPS, PACKAGES, RAPIER_SHIM, SceneEngine, derive, engine_type, group_of,
                                 integrity, unpack)


def tarball(files, extra=()):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        for name, data in files.items():
            info = tarfile.TarInfo('package/' + name)
            info.size, info.mtime = len(data), 0
            tar.addfile(info, io.BytesIO(data))
        for info in extra:
            tar.addfile(info)
    return buf.getvalue()


THREE = {
    'build/three.module.js': b"import { A } from './three.core.js';\nexport { A };\n",
    'build/three.core.js': b'export const A = 1;\n',
    'build/three.webgpu.js': b'export const unused = 1;\n',
    'examples/jsm/loaders/GLTFLoader.js': (b"import {\n\tMesh\n} from 'three';\nimport { u } from '../utils/BufferGeometryUtils.js';\n"
                                           b"/**\n * @three_import import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';\n */\n"
                                           b'export const L = 1;\n'),
    'examples/jsm/utils/BufferGeometryUtils.js': b"import { B } from 'three';\nexport const u = 1;\n",
    'examples/jsm/csm/CSM.js': b"import { C } from 'three';\nimport { F } from './CSMFrustum.js';\nexport const CSM = 1;\n",
    'examples/jsm/csm/CSMFrustum.js': b'export const F = 1;\n',
    'LICENSE': b'The MIT License (synthetic)\n',
}
POST = {'build/index.js': b'import { X } from "three";\nexport const P = 1;\n', 'LICENSE.md': b'Zlib (synthetic)\n'}
RAPIER = {
    'rapier.js': b'import * as R from "./exports";\nexport default R;\n',
    'exports.js': b'export * from "./dynamics";\nexport { version } from "./rapier_wasm3d";\n',
    'dynamics/index.js': b'export const D = 1;\n',
    'rapier_wasm3d.js': b'import * as wasm from "./rapier_wasm3d_bg.wasm";\n',
    'rapier_wasm3d_bg.js': b'export function version() { return "0"; }\nexport function __wbg_set_wasm(w) {}\n',
    'rapier_wasm3d_bg.wasm': b'\0asm\x01\0\0\0',
    'rapier.d.ts': b'export {};\n',
    'LICENSE': b'Apache-2.0 (synthetic)\n',
}
TARS = {'three': tarball(THREE), 'postprocessing': tarball(POST), 'rapier': tarball(RAPIER)}
URL = 'https://registry.npmjs.org/synthetic/'


class Net:
    """A stand-in for urlopen: the bytes of each URL, and the URLs asked."""
    def __init__(self, swap=None):
        self.swap, self.asked = swap or {}, []

    @contextmanager
    def __call__(self, url, timeout):
        self.asked.append(url)
        name = url[len(URL):]
        yield io.BytesIO(self.swap.get(name, TARS[name]))


@contextmanager
def synthetic():
    packages = {name: (g, served, URL + name, len(TARS[name]), integrity(TARS[name])) for name, (g, served, *_r) in PACKAGES.items()}
    table = {}
    for name, data in TARS.items():
        table.update({p: (hashlib.sha256(b).hexdigest(), len(b)) for p, b in derive(name, data).items()})
    with mock.patch.object(scene_engine, 'PACKAGES', packages), mock.patch.object(scene_engine, 'ENGINE_FILES', table):
        yield table


class Derive(unittest.TestCase):
    def test_the_closure_and_the_rewrites(self):
        three = derive('three', TARS['three'])
        self.assertEqual(sorted(three), sorted('three/' + p for p in THREE if p != 'build/three.webgpu.js'), 'only the import closure and the licence')
        gltf = three['three/examples/jsm/loaders/GLTFLoader.js'].decode()
        self.assertIn("} from '../../../build/three.module.js';", gltf, 'a bare three becomes the relative path')
        self.assertIn("from 'three/addons/loaders/GLTFLoader.js'", gltf, 'a comment is left as it is')
        self.assertIn("from '../utils/BufferGeometryUtils.js'", gltf)
        self.assertIn("from './CSMFrustum.js'", three['three/examples/jsm/csm/CSM.js'].decode())
        self.assertEqual(three['three/build/three.core.js'], THREE['build/three.core.js'], 'a file without imports is unchanged')
        post = derive('postprocessing', TARS['postprocessing'])
        self.assertIn('from "../../three/build/three.module.js"', post['postprocessing/build/index.js'].decode())
        self.assertEqual(sorted(post), ['postprocessing/LICENSE.md', 'postprocessing/build/index.js'])
        rapier = derive('rapier', TARS['rapier'])
        self.assertEqual(rapier['rapier/rapier_wasm3d.js'], RAPIER_SHIM, 'the bundler-only loader is replaced by the shim')
        exports = rapier['rapier/exports.js'].decode()
        self.assertIn('from "./dynamics/index.js"', exports)
        self.assertIn('from "./rapier_wasm3d.js"', exports)
        self.assertIn('from "./exports.js"', rapier['rapier/rapier.js'].decode())
        self.assertEqual(rapier['rapier/rapier_wasm3d_bg.wasm'], RAPIER['rapier_wasm3d_bg.wasm'])
        self.assertNotIn('rapier/rapier.d.ts', rapier)
        self.assertEqual(derive('three', TARS['three']), three, 'the same bytes every time')

    def test_what_is_refused(self):
        bad = dict(POST, **{'build/index.js': b'import { x } from "left-pad";\n'})
        with self.assertRaises(ValueError):
            derive('postprocessing', tarball(bad))
        bad = dict(THREE, **{'build/three.module.js': b"import { A } from '../../outside.js';\n"})
        with self.assertRaises(ValueError):
            derive('three', tarball(bad))
        bad = dict(THREE, **{'build/three.module.js': b"import { A } from './missing.js';\n"})
        with self.assertRaises(ValueError):
            derive('three', tarball(bad))
        link = tarfile.TarInfo('package/build/link.js')
        link.type, link.linkname = tarfile.SYMTYPE, '/etc/passwd'
        with self.assertRaises(ValueError):
            unpack(tarball(POST, [link]))
        outside = tarfile.TarInfo('other/file.js')
        with self.assertRaises(ValueError):
            unpack(tarball(POST, [outside]))
        missing = dict(THREE)
        del missing['examples/jsm/csm/CSM.js']
        with self.assertRaises(ValueError):
            derive('three', tarball(missing))


class Install(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_a_group_on_request_then_checked_reads(self):
        with synthetic():
            net = Net()
            engine = SceneEngine(self.root, opener=net)
            self.assertEqual(engine.state(), {'core': False, 'physics': False})
            with self.assertRaises(KeyError):
                engine.file('three/build/three.module.js')
            self.assertEqual(net.asked, [], 'nothing fetched before install')
            status = engine.install(['core'])
            self.assertEqual(sorted(net.asked), [URL + 'postprocessing', URL + 'three'], 'only the core group\'s packages')
            self.assertEqual(engine.state(), {'core': True, 'physics': False})
            self.assertEqual(status['hosts'], ['registry.npmjs.org'])
            self.assertTrue(engine.file('three/build/three.module.js').endswith(b'export { A };\n'))
            with self.assertRaises(KeyError):
                engine.file('rapier/rapier.js')
            net.asked.clear()
            engine.install(['core', 'physics'])
            self.assertEqual(net.asked, [URL + 'rapier'], 'an installed group is not fetched again')
            self.assertEqual(engine.file('rapier/rapier_wasm3d.js'), RAPIER_SHIM)

    def test_a_wrong_tarball_leaves_the_previous_state(self):
        with synthetic():
            other = tarball(dict(POST, **{'LICENSE.md': b'changed\n'}))
            for swap in ({'three': TARS['three'][:-1]}, {'three': TARS['three'] + b'x'}, {'postprocessing': other[:len(TARS['postprocessing'])].ljust(len(TARS['postprocessing']), b'\0')}):
                engine = SceneEngine(self.root, opener=Net(swap))
                with self.assertRaises(ValueError):
                    engine.install(['core'])
                self.assertFalse(engine.installed('core'))
                self.assertFalse(any(p.name.startswith('.new-') for p in engine.folder.iterdir()) if engine.folder.exists() else False)

    def test_a_derived_file_that_differs_from_the_pin_is_refused(self):
        with synthetic() as table:
            table['three/LICENSE'] = ('0' * 64, table['three/LICENSE'][1])
            engine = SceneEngine(self.root, opener=Net())
            with self.assertRaises(ValueError):
                engine.install(['core'])
            self.assertFalse(engine.installed('core'))

    def test_a_changed_file_and_bad_paths_are_refused(self):
        with synthetic():
            engine = SceneEngine(self.root, opener=Net())
            engine.install(['core'])
            (engine.folder / 'core' / 'three' / 'LICENSE').write_bytes(b'The MIT License (changed!)\n')
            with self.assertRaises(KeyError):
                engine.file('three/LICENSE')
            for bad in ('../MANIFEST.json', 'MANIFEST.json', 'core/MANIFEST.json', 'three/build/three.webgpu.js', '', None, 'three/'):
                with self.assertRaises(KeyError):
                    engine.file(bad)

    def test_the_groups_asked_are_checked(self):
        engine = SceneEngine(self.root, opener=Net())
        for bad in ([], ['ui'], ['core', 'core'], 'core', None, ['core', 'physics', 'x']):
            with self.assertRaises(ValueError):
                engine.start(bad)

    def test_the_background_job(self):
        with synthetic():
            engine = SceneEngine(self.root, opener=Net())
            job = engine.start(['physics', 'core'])
            self.assertEqual((job['state'], job['groups'], job['total']), ('running', ['core', 'physics'], 3))
            for _ in range(300):
                if engine.status()['job']['state'] != 'running':
                    break
                time.sleep(0.01)
            self.assertEqual(engine.status()['job']['state'], 'succeeded')
            self.assertEqual(engine.state(), {'core': True, 'physics': True})


class PinnedTable(unittest.TestCase):
    def test_the_real_table(self):
        self.assertEqual(len(ENGINE_FILES), 58)
        for name, (group, served, url, size, want) in PACKAGES.items():
            self.assertIn(group, GROUPS)
            self.assertTrue(url.startswith('https://registry.npmjs.org/') and url.endswith('.tgz'))
            self.assertGreater(size, 0)
            self.assertRegex(want, r'^sha512-[A-Za-z0-9+/]{86}==$')
        for path, (sha, size) in ENGINE_FILES.items():
            self.assertRegex(path, r'^(three|postprocessing|rapier)/[A-Za-z0-9_./-]+$')
            self.assertNotIn('..', path)
            self.assertRegex(sha, r'^[0-9a-f]{64}$')
            self.assertGreater(size, 0)
            self.assertTrue(engine_type(path))
            self.assertIn(group_of(path), GROUPS)
        self.assertEqual(ENGINE_FILES['rapier/rapier_wasm3d.js'], (hashlib.sha256(RAPIER_SHIM).hexdigest(), len(RAPIER_SHIM)), 'the shim is pinned as written')
        core = sum(size for p, (_, size) in ENGINE_FILES.items() if group_of(p) == 'core')
        self.assertLess(core, 3 * 1024 * 1024, 'the globe needs the core group only, under 3 MB')
        self.assertEqual(engine_type('rapier/rapier_wasm3d_bg.wasm'), 'application/wasm')
        self.assertEqual(engine_type('three/LICENSE'), 'text/plain; charset=utf-8')


class Routes(unittest.TestCase):
    class Handler:
        def __init__(self, server, path, window=None, body=None):
            self.server, self.path, self.out = server, path, None
            self.headers = mock.Mock()
            self.headers.get_all = lambda name, default=None: []
            self.body = body or b''
            self.rfile = io.BytesIO(self.body)
            if window is not None:
                self.window_context = window

        def one(self, name):
            return {'Content-Length': str(len(self.body)), 'Content-Type': 'application/json'}.get(name)

        def reply(self, status, data, mime=None, cache=None):
            self.out = (status, data, mime, cache)

        def deny(self, status=403):
            self.out = (status, None, None, None)

    def test_serve_status_and_install(self):
        with synthetic(), tempfile.TemporaryDirectory() as root:
            server = mock.Mock()
            server.scene_engine = SceneEngine(root, opener=Net())
            h = self.Handler(server, '/scene-lib/')
            scene_engine_http.serve(h)
            self.assertEqual(h.out[:2], (200, {'core': False, 'physics': False}))
            h = self.Handler(server, '/scene-lib/three/build/three.module.js')
            scene_engine_http.serve(h)
            self.assertEqual(h.out[0], 404, 'not installed: 404')
            for body in (b'{}', b'{"groups": ["x"]}', b'{"groups": ["core"], "more": 1}', b'[]', b'{"groups": 1.5}'):
                h = self.Handler(server, '/api/scene-engine/install', body=body)
                self.assertTrue(scene_engine_http.handle(h, 'POST'))
                self.assertEqual(h.out[0], 400, body)
            h = self.Handler(server, '/api/scene-engine/install', body=b'{"groups": ["core"]}')
            self.assertTrue(scene_engine_http.handle(h, 'POST'))
            self.assertEqual(h.out[0], 200)
            for _ in range(300):
                if server.scene_engine.status()['job']['state'] != 'running':
                    break
                time.sleep(0.01)
            h = self.Handler(server, '/scene-lib/three/build/three.module.js')
            scene_engine_http.serve(h)
            self.assertEqual(h.out[:3], (200, server.scene_engine.file('three/build/three.module.js'), 'text/javascript; charset=utf-8'))
            for bad in ('/scene-lib/../secret', '/scene-lib/core/MANIFEST.json', '/scene-lib/rapier/rapier.js'):
                h = self.Handler(server, bad)
                scene_engine_http.serve(h)
                self.assertEqual(h.out[0], 404, bad)
            h = self.Handler(server, '/api/scene-engine')
            self.assertTrue(scene_engine_http.handle(h, 'GET'))
            self.assertEqual(h.out[0], 200)
            self.assertTrue(h.out[1]['groups']['core']['installed'])
            self.assertFalse(h.out[1]['groups']['physics']['installed'])
            h = self.Handler(server, '/api/scene-engine', window={'id': 'w'})
            self.assertTrue(scene_engine_http.handle(h, 'GET'))
            self.assertEqual(h.out[0], 403, 'a separate window cannot use the API')
            self.assertFalse(scene_engine_http.handle(self.Handler(server, '/api/other'), 'GET'))


class WorkerPolicy(unittest.TestCase):
    """D441: only the physics worker's response allows 'wasm-unsafe-eval'; the page and every other file keep the page's policy."""
    def test_only_the_worker_compiles_webassembly(self):
        import http.client
        import threading
        from desmou.api.server import ASSETS, PAGE_POLICY, Server, WORKER_POLICIES
        self.assertNotIn('wasm', PAGE_POLICY)
        self.assertEqual(WORKER_POLICIES, {'/scene/physics-worker.js': "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"})
        self.assertEqual(ASSETS['/scene/physics-worker.js'], ('scene/physics-worker.js', 'text/javascript; charset=utf-8'))
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                def policy(path):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    try:
                        conn.request('GET', path, headers={'Host': server.host})
                        response = conn.getresponse()
                        response.read()
                        return response.status, response.getheader('Content-Security-Policy')
                    finally:
                        conn.close()
                self.assertEqual(policy('/scene/physics-worker.js'), (200, WORKER_POLICIES['/scene/physics-worker.js']))
                for path in ('/', '/app.js', '/ocean.js', '/brand.js', '/scene-lib/', '/scene-lib/rapier/rapier.js', '/scene-assets/'):
                    status, csp = policy(path)
                    self.assertEqual(csp, PAGE_POLICY, path)
                    self.assertNotIn('wasm', csp, path)
            finally:
                server.shutdown()
                server.server_close()
                server.scheduler.close()


if __name__ == '__main__':
    unittest.main()
