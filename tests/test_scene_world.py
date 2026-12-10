"""D442: the scene engine's worlds, checked by the backend (desmou.scene_world, desmou.api.scene_world_http).

Checked: the shipped worlds (web/scene/worlds/) pass and name only files of the pinned release, within the owner's 150 MB;
one broken copy per rule is refused with that rule's name; the answer is stable (its SHA-256 is the ETag); the route on a
real server: 404 for an unknown or malformed id and for the scene while its assets are not installed, 200 with the ETag
for the globe, 304 for a matching If-None-Match, the page's policy on every answer, no session needed.
"""
import copy
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from desmou.scene_assets import SCENE_FILES
from desmou.scene_world import BUDGET_BYTES, WorldError, Worlds, check_world

FOLDER = Path(__file__).resolve().parents[1] / 'web' / 'scene' / 'worlds'


def shipped(wid):
    return json.loads((FOLDER / (wid + '.json')).read_text(encoding='utf-8'))


class Shipped(unittest.TestCase):
    def test_the_shipped_worlds(self):
        self.assertEqual(sorted(p.stem for p in FOLDER.glob('*.json')), ['globe', 'ocean-drive'])
        worlds = Worlds(FOLDER)
        scene, body, digest = worlds.get('ocean-drive')
        self.assertEqual(scene['world']['kind'], 'scene')
        self.assertEqual(list(scene['world']['profiles']), ['low', 'medium', 'high', 'ultra'])
        self.assertTrue(scene['assets'] and all(n in SCENE_FILES for n in scene['assets']))
        for name, a in scene['assets'].items():
            self.assertEqual((a['url'], a['sha256'], a['bytes']), ('/scene-assets/' + name, *SCENE_FILES[name]))
        self.assertLessEqual(sum(a['bytes'] for a in scene['assets'].values()), BUDGET_BYTES)
        self.assertEqual(json.loads(body), scene)
        self.assertEqual(worlds.get('ocean-drive')[2], digest, 'checked once, the same answer')
        globe = worlds.get('globe')[0]
        self.assertEqual((globe['world']['kind'], globe['assets']), ('globe', {}))
        # D443: what the globe's parts read, defaults filled where the file leaves them out
        g = globe['world']['globe']
        self.assertEqual((g['sphere']['gridColor'], g['ring']['color'], g['views']['color'], g['links']['opacity']), ('#3a5280', '#9aa8c4', '#e8eefc', 0.45))
        bare = shipped('globe')
        for key in ('views', 'links'):
            bare['globe'].pop(key)
        bare['globe']['sphere'].pop('gridColor')
        filled = check_world(bare, 'globe')[0]['world']['globe']
        self.assertEqual((filled['sphere']['gridColor'], filled['links'], filled['views']), ('#3a5280', {'color': '#9fb4d8', 'opacity': 0.45}, {'color': '#e8eefc'}))
        self.assertNotIn('profiles', globe['world'])
        for bad in ('../ocean-drive', 'Ocean', '', 'missing', None, 'a' * 41):
            with self.assertRaises(KeyError):
                worlds.get(bad)


class Rules(unittest.TestCase):
    def refused(self, world, wid, rule):
        with self.assertRaises(WorldError) as caught:
            check_world(world, wid)
        self.assertEqual(caught.exception.rule, rule, caught.exception)

    def test_every_rule(self):
        base = shipped('ocean-drive')
        cases = [
            (lambda w: w.update(id='other'), 'id-not-file-name'),
            (lambda w: w.update(version=2), 'unknown-version'),
            (lambda w: w.update(kind='film'), 'bad-choice'),
            (lambda w: w.update(extra=1), 'unknown-key'),
            (lambda w: w.pop('layout'), 'missing-key'),
            (lambda w: w.update(globe={}), 'unknown-key'),
            (lambda w: w.update(release='ocean-assets-v9'), 'bad-choice'),
            (lambda w: w['day'].update(minutes=0), 'out-of-range'),
            (lambda w: w['timecycle'][1].update(hour=5), 'not-increasing'),
            (lambda w: w['timecycle'][0].update(sky='noon'), 'bad-choice'),
            (lambda w: w['timecycle'][0].update(fog=True), 'out-of-range'),
            (lambda w: w['textures']['asphalt'].update(file='asphalt_02_diff_4k.jpg'), 'unknown-file'),
            (lambda w: w['textures']['asphalt'].update(file='palm_bend.glb'), 'wrong-file-kind'),
            (lambda w: w['models']['car_taxi'].update(lod=['car_colormap.png']), 'wrong-file-kind'),
            (lambda w: w['models']['car_taxi'].update(lod=['car-taxi.glb', 'car-van.glb'], distances=[]), 'bad-list'),
            (lambda w: w['models']['car_taxi'].update(lod=['car-taxi.glb', 'car-van.glb', 'car-suv.glb'], distances=[40, 30]), 'not-increasing'),
            (lambda w: w['models']['car_taxi'].update(lod=['impostor:car', 'car-taxi.glb']), 'impostor-not-last'),
            (lambda w: w['models']['palm_bend']['wind'].update(bend=2), 'out-of-range'),
            (lambda w: w['models'].update({'Bad Name': {'lod': ['car-taxi.glb']}}), 'bad-name'),
            (lambda w: w['layout'][0].update(lanes=2.5), 'out-of-range'),
            (lambda w: w['layout'].insert(0, w['layout'].pop(1)), 'no-road-before'),
            (lambda w: w['layout'][1].update(model=['palm_giant']), 'unknown-model'),
            (lambda w: w['layout'][1].update(side=0), 'bad-choice'),
            (lambda w: w['layout'][4]['palette'].append('pink'), 'bad-colour'),
            (lambda w: w['layout'][4].update(floors=[9, 4]), 'not-increasing'),
            (lambda w: w['layout'][5]['cars'].append('car_tank'), 'unknown-model'),
            (lambda w: w['layout'].append({'kind': 'volcano'}), 'bad-choice'),
            (lambda w: w['layout'][0].update(texture='marble'), 'unknown-texture'),
            (lambda w: w['profiles'].pop('ultra'), 'missing-key'),
            (lambda w: w['profiles']['low'].update(aa='msaa'), 'bad-choice'),
            (lambda w: w['profiles']['high'].update(budgetMs=40), 'not-increasing'),
            (lambda w: w['profiles']['high'].update(fov=60), 'unknown-key'),
            (lambda w: w['profiles']['low'].update(motionBlur=0), 'bad-choice'),
            (lambda w: w['layout'][1].update(side=True), 'bad-choice'),
            (lambda w: w['profiles']['low'].update(aniso=2.0), 'bad-choice'),
        ]
        for i, (change, rule) in enumerate(cases):
            world = copy.deepcopy(base)
            change(world)
            with self.subTest(i=i, rule=rule):
                self.refused(world, 'ocean-drive', rule)
        globe = shipped('globe')
        for change, rule in [(lambda w: w['globe']['anchors'].pop('tool'), 'missing-key'),
                             (lambda w: w['globe']['sphere'].update(color='blue'), 'bad-colour'),
                             (lambda w: w.update(profiles={}), 'unknown-key'),
                             (lambda w: w.pop('globe'), 'missing-key'),
                             # D443: the optional colours of the grid, the ring and the views are checked too
                             (lambda w: w['globe']['sphere'].update(gridColor='#12345'), 'bad-colour'),
                             (lambda w: w['globe']['ring'].update(color=0x9aa8c4), 'bad-colour'),
                             (lambda w: w['globe']['views'].update(size=3), 'unknown-key'),
                             (lambda w: w['globe'].update(views=[]), 'not-an-object')]:
            world = copy.deepcopy(globe)
            change(world)
            self.refused(world, 'globe', rule)

    def test_the_budget(self):
        world = shipped('ocean-drive')
        with mock.patch('desmou.scene_world.BUDGET_BYTES', 1000):
            self.refused(world, 'ocean-drive', 'over-budget')

    def test_a_file_too_large_or_not_json(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'big.json').write_bytes(b' ' * (Worlds.MAX + 1))
            (Path(root) / 'nan.json').write_text('{"id": "nan", "version": NaN}', encoding='utf-8')
            worlds = Worlds(root)
            with self.assertRaises(WorldError):
                worlds.get('big')
            with self.assertRaises(WorldError):
                worlds.get('nan')


class Route(unittest.TestCase):
    def test_the_route(self):
        from desmou.api.server import PAGE_POLICY, Server
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                def get(path, headers=None):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    try:
                        conn.request('GET', path, headers={'Host': server.host, **(headers or {})})
                        r = conn.getresponse()
                        return r.status, r.getheader('ETag'), r.getheader('Content-Security-Policy'), r.read()
                    finally:
                        conn.close()
                for path in ('/scene-world/missing', '/scene-world/../index', '/scene-world/', '/scene-world/globe.json'):
                    self.assertEqual(get(path)[0], 404, path)
                self.assertEqual(get('/scene-world/ocean-drive')[0], 404, 'no scene without its installed files (D436)')
                status, etag, policy, body = get('/scene-world/globe')
                self.assertEqual((status, policy), (200, PAGE_POLICY))
                answer, _, digest = server.scene_worlds.get('globe')
                self.assertEqual((json.loads(body), etag), (answer, '"%s"' % digest))
                self.assertEqual(get('/scene-world/globe', {'If-None-Match': etag})[::3], (304, b''))
                self.assertEqual(get('/scene-world/globe', {'If-None-Match': '"x"'})[0], 200)
                server.scene_assets.installed = lambda: True
                status, etag, _, body = get('/scene-world/ocean-drive')
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)['world']['id'], 'ocean-drive')
                self.assertEqual(get('/scene-world/ocean-drive', {'Origin': 'https://example.com'})[0], 403, 'the same origin checks')
            finally:
                server.shutdown()
                server.server_close()
                server.scheduler.close()


if __name__ == '__main__':
    unittest.main()
