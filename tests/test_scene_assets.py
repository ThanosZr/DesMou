"""D432: the Ocean Drive scene's CC0 assets (desmou.scene_assets, desmou.api.scene_assets_http).

Checked: the pinned table (D449: the 65 files of ocean-assets-v2, safe names, known types, within the owner's 150 MB); nothing
installed at first and nothing fetched until install(); install fetches only the release's URLs, checks size and SHA-256, and puts
the files in place together (a wrong digest, a short or long body leave the previous state); reads are re-checked (a changed file
is refused); the routes serve an installed file with its type and 404 for anything else; the API is the main session's only.
No network: the opener is replaced with local bytes.
"""
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from desmou import scene_assets
from desmou.api import scene_assets_http
from desmou.scene_assets import SCENE_BASE, SCENE_FILES, SceneAssets, scene_type

SYNTH = {'a.hdr': b'#?RADIANCE\nsynthetic\n', 'b.jpg': b'\xff\xd8synthetic-jpeg', 'c.glb': b'glTF' + bytes(20)}


def table(files):
    return {name: (hashlib.sha256(data).hexdigest(), len(data)) for name, data in files.items()}


class Net:
    """A stand-in for urlopen: the bytes of each URL, and the URLs asked."""
    def __init__(self, files, swap=None):
        self.files, self.swap, self.asked = dict(files), swap or {}, []

    @contextmanager
    def __call__(self, url, timeout):
        self.asked.append(url)
        name = url[len(SCENE_BASE):]
        yield io.BytesIO(self.swap.get(name, self.files[name]))


@contextmanager
def synthetic():
    with mock.patch.object(scene_assets, 'SCENE_FILES', table(SYNTH)), mock.patch.object(scene_assets, 'SCENE_BYTES', sum(map(len, SYNTH.values()))):
        yield


class Table(unittest.TestCase):
    def test_the_release_table(self):
        # D449: ocean-assets-v2, the list of D447 (65 files), within the owner's 150 MB (D438)
        self.assertEqual(len(SCENE_FILES), 65)
        self.assertLessEqual(sum(size for _, size in SCENE_FILES.values()), 150 * 1000 * 1000, 'within the owner\'s budget')
        for name, (sha, size) in SCENE_FILES.items():
            self.assertRegex(name, r'^[A-Za-z0-9_\-]+\.(hdr|jpg|png|glb|txt)$')
            self.assertRegex(sha, r'^[0-9a-f]{64}$')
            self.assertGreater(size, 0)
            self.assertTrue(scene_type(name))
        self.assertEqual(SCENE_BASE, 'https://github.com/ThanosZr/DesMou/releases/download/ocean-assets-v2/')
        self.assertIn('blue_lagoon_night_2k.hdr', SCENE_FILES)
        self.assertEqual(SCENE_FILES['blue_lagoon_night_2k.hdr'], ('0dd42b7d55e9d1d8a9ba80b317613678a5065226c240bbfb9a31966030e2c61d', 6299487),
                         'v1\'s files byte for byte')
        self.assertEqual(SCENE_FILES['illovo_beach_balcony_2k.hdr'][1], 6028693, 'Poly Haven\'s 2k .hdr, the size its API gives')
        for lod in ('palm_straight_l1.glb', 'palm_straight_l2.glb', 'car-taxi_l1.glb', 'street_lamp_01.glb', 'street_lamp_01_l2.glb'):
            self.assertIn(lod, SCENE_FILES)


class Install(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_nothing_until_asked_then_checked_files_in_place(self):
        with synthetic():
            net = Net(SYNTH)
            assets = SceneAssets(self.root, opener=net)
            self.assertFalse(assets.installed())
            with self.assertRaises(KeyError):
                assets.file('a.hdr')
            self.assertEqual(net.asked, [], 'nothing fetched before install')
            state = assets.install()
            self.assertTrue(state['installed'])
            self.assertEqual(sorted(net.asked), sorted(SCENE_BASE + n for n in SYNTH), 'only the release\'s URLs')
            for name, data in SYNTH.items():
                self.assertEqual(assets.file(name), data)
            self.assertEqual(state['files'], 3)
            self.assertEqual(state['licence'], 'CC0-1.0')
            net.asked.clear()
            assets.install()
            self.assertEqual(net.asked, [], 'installed: nothing fetched again')

    def test_a_wrong_digest_or_size_leaves_the_previous_state(self):
        with synthetic():
            for swap in ({'b.jpg': b'\xff\xd8tampered-jpeg!'}, {'b.jpg': SYNTH['b.jpg'][:-1]}, {'b.jpg': SYNTH['b.jpg'] + b'x'}):
                assets = SceneAssets(self.root, opener=Net(SYNTH, swap))
                with self.assertRaises(ValueError):
                    assets.install()
                self.assertFalse(assets.installed())
                self.assertFalse(any(p.name.startswith('.new-scene-') for p in assets.folder.parent.iterdir()), 'no half-written folder left')

    def test_a_changed_file_is_refused(self):
        with synthetic():
            assets = SceneAssets(self.root, opener=Net(SYNTH))
            assets.install()
            (assets.folder / 'c.glb').write_bytes(b'glTF' + bytes(19) + b'\x01')
            with self.assertRaises(KeyError):
                assets.file('c.glb')
            for bad in ('../MANIFEST.json', 'MANIFEST.json', 'x.hdr', '', None, 'a.hdr/'):
                with self.assertRaises(KeyError):
                    assets.file(bad)

    def test_the_background_job(self):
        with synthetic():
            assets = SceneAssets(self.root, opener=Net(SYNTH))
            job = assets.start()
            self.assertEqual(job['state'], 'running')
            for _ in range(200):
                if assets.status()['job']['state'] != 'running':
                    break
                import time
                time.sleep(0.01)
            self.assertEqual(assets.status()['job']['state'], 'succeeded')
            self.assertEqual(assets.status()['job']['done'], 3)


class Routes(unittest.TestCase):
    class Handler:
        def __init__(self, server, path, window=None):
            self.server, self.path, self.out = server, path, None
            if window is not None:
                self.window_context = window

        def reply(self, status, data, mime=None, cache=None):
            self.out = (status, data, mime, cache)

        def deny(self, status=403):
            self.out = (status, None, None, None)

    def test_serve_and_status(self):
        with synthetic(), tempfile.TemporaryDirectory() as root:
            server = mock.Mock()
            server.scene_assets = SceneAssets(root, opener=Net(SYNTH))
            h = self.Handler(server, '/scene-assets/')
            scene_assets_http.serve(h)
            self.assertEqual(h.out[:2], (200, {'installed': False}), 'the index says whether they are there')
            h = self.Handler(server, '/scene-assets/b.jpg')
            scene_assets_http.serve(h)
            self.assertEqual(h.out[0], 404, 'not installed: 404')
            server.scene_assets.install()
            ix = self.Handler(server, '/scene-assets/')
            scene_assets_http.serve(ix)
            self.assertEqual(ix.out[:2], (200, {'installed': True}))
            scene_assets_http.serve(h)
            self.assertEqual(h.out[:3], (200, SYNTH['b.jpg'], 'image/jpeg'))
            h = self.Handler(server, '/scene-assets/../secret')
            scene_assets_http.serve(h)
            self.assertEqual(h.out[0], 404)
            h = self.Handler(server, '/api/scene-assets')
            self.assertTrue(scene_assets_http.handle(h, 'GET'))
            self.assertEqual(h.out[0], 200)
            self.assertTrue(h.out[1]['installed'])
            h = self.Handler(server, '/api/scene-assets', window={'id': 'w'})
            self.assertTrue(scene_assets_http.handle(h, 'GET'))
            self.assertEqual(h.out[0], 403, 'a separate window cannot use the API')
            self.assertFalse(scene_assets_http.handle(self.Handler(server, '/api/other'), 'GET'))


if __name__ == '__main__':
    unittest.main()
