"""The Ocean Drive scene's CC0 assets (D429, D432): pinned, installed on an explicit action, served by DesMou itself.

The owner chose (10/12/2026, D432) to keep them out of the Git history: they are the assets of the GitHub Release
``ocean-assets-v2`` of ``ThanosZr/DesMou`` (D449; the list he approved in D447: HDRIs and textures of Poly Haven at 1k-4k, its
street lamp, palms of Yughues/Nobiax and cars of Kenney's Car Kit with their levels of detail derived by gltfpack 1.3.0, and
the files of ``ocean-assets-v1`` that the scene uses, byte for byte; all CC0 1.0; their sources and what was done to the
derived ones: ``docs/DESMOU_SOURCES.md``). DesMou fetches them only when the person presses «Λήψη» in Settings (or
``python -m tools.install_scene_assets``), checks each file's size and SHA-256 against the table below, keeps them in
``<root>/cache/assets/scene-ocean-v2`` (public, re-downloadable data, never private) and serves them at
``/scene-assets/<name>``, re-checked on the first read; it never fetches them at startup, and nothing of the person goes with
the request. Without them the scene stays procedural (``web/ocean.js``). A folder of v1 (``scene-ocean-v1``) left by an
earlier version is not read.
"""
import hashlib
import json
import threading
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from desmou.library import WorkspacePaths, default_root, directory

SCENE_RELEASE = 'ocean-assets-v2'
SCENE_BASE = 'https://github.com/ThanosZr/DesMou/releases/download/' + SCENE_RELEASE + '/'
# name -> (SHA-256, bytes): each file of the release (D449, 11/12/2026): the Poly Haven originals checked against Poly Haven's
# API (size, MD5) when downloaded, the derived ones as gltfpack 1.3.0 wrote them, v1's as pinned in D432
SCENE_FILES = {
    'asphalt_02_arm_1k.jpg': ('56bd8e591a3db579846fcb5185f60b0651e0bd4ea85c3529c339e6746243c9cf', 296770),
    'asphalt_02_arm_2k.jpg': ('ed70e88640e4ed51cf1c3e57cb20db26983599b20b867c2526439e3a2c849fea', 1299186),
    'asphalt_02_arm_4k.jpg': ('fb5adf08f774d0b8b6414b1217b6264a0d3d7f2c7c91195e5dcd70a15dac4bb8', 5168440),
    'asphalt_02_diff_1k.jpg': ('1aa5ce99f58a625c71d48cfc3e68b65ca85ccb00f39e045c0a928608a0ea25ed', 731707),
    'asphalt_02_diff_2k.jpg': ('28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c', 3075676),
    'asphalt_02_diff_4k.jpg': ('d1601354507b6c4a46aa741b9134f9f23f738596a2bdcd20792e50ca554018e0', 11654128),
    'asphalt_02_nor_gl_1k.jpg': ('42a1c381b53204e83a982db2864479a30bc127bbdeebb1006f8ee51bff099df3', 1240122),
    'asphalt_02_nor_gl_2k.jpg': ('ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21', 4943950),
    'asphalt_02_nor_gl_4k.jpg': ('7b62b8f4eb9b365e403a06152e4fadaabf51b584b0a3bf9dbae28632edee5791', 17407651),
    'beige_wall_001_arm_1k.jpg': ('2382c7cccde8baedb61830a3c61264c5567aca4fbf825425fcc0544d40323f3d', 87358),
    'beige_wall_001_arm_2k.jpg': ('a86cfe132a80195833f7d1e5e330960c9690860ab5b752eeb5623081e71c3431', 437640),
    'beige_wall_001_diff_1k.jpg': ('72104704d0b9bd3713c5f6238971252b63eccf6e61263059c674caa8f3d0fa6d', 33074),
    'beige_wall_001_diff_2k.jpg': ('222d4d2e7d5c425c97e5a66790852388cec7706714d773f769fba6bfe08cea4e', 235868),
    'beige_wall_001_nor_gl_1k.jpg': ('cec747be50f91da0693986080b6f59ef868d53cb2ab7d577982165ece63ed75e', 153434),
    'beige_wall_001_nor_gl_2k.jpg': ('7f5cbecd6766f44034f3b78b4addb1559e12bdd5a77501bd418a736609e7cedc', 815507),
    'blouberg_sunrise_1_2k.hdr': ('0b5e7be0f84913acd4d1d1e10744bb85e8a7aac032fac76c41585ae199c9c6bb', 5835870),
    'blue_lagoon_night_2k.hdr': ('0dd42b7d55e9d1d8a9ba80b317613678a5065226c240bbfb9a31966030e2c61d', 6299487),
    'car-hatchback-sports.glb': ('cad1095dca57bff70c103f49fc3986a7f41b069a48bfefcbc4880b044f4be952', 132176),
    'car-hatchback-sports_l1.glb': ('8fbd7d11a24c006b601d1fb9c6d4ca41c4a5ab90665d9c8e1d74ab99b638369b', 32372),
    'car-sedan-sports.glb': ('6ed1290ace88f82d36ab34cc007ab61527e6dd72e6a4268076562d819ee74a0a', 118060),
    'car-sedan-sports_l1.glb': ('4e981af43dc2128f315db0363ff8652109e9bea55eb03aaa55478f09f439a296', 32636),
    'car-sedan.glb': ('344e7f8350c8498259e510b7f9ee44d8ad7ccfd6239152945dafb3db78796aea', 115012),
    'car-sedan_l1.glb': ('39579223ad54b53b12f66e6ec7e8763e0f6c5a15142e1dbd0f1bcf9ea1739b5f', 31692),
    'car-suv.glb': ('4a4c448e004ed457d9385d1dafaa2d11d9af6a2c2c15f4e27e4abc4299ea744c', 138528),
    'car-suv_l1.glb': ('490a437dda9842c035a58203aa56a5350591e22bcd21c1f55fe2b8e65136f4fe', 38072),
    'car-taxi.glb': ('72f410aeab3f2f399a3bc90232cf61466498df5a153b0fee7f94591ca7d2504b', 117364),
    'car-taxi_l1.glb': ('0cd2b2a9522b9499690ef7b26cf8e0fe2ad13227fe25b7894a73709c6186d627', 32124),
    'car-van.glb': ('2969ef204aeb810b92ac782959f2645f0e191f4070e06715ee30528ae173375e', 117424),
    'car-van_l1.glb': ('998f757c7154359b74feb7c1fec3adcafa30b0ba758aae29e9158c4e40070b74', 32084),
    'car_colormap.png': ('96b3839b65f6c58894cd693a27384d0da35807c69d72b21afe68d901ed44052e', 11634),
    'illovo_beach_balcony_2k.hdr': ('0efba2e431c0833b4e193aedb6c221513a8f335e5a5378b0285b12a3fd6eebeb', 6028693),
    'kenney_car_kit_License.txt': ('068ebfb25d58425afa39fe4901dc0d74b9f2155a6b1c6f0487a7e986a50c706c', 710),
    'palm_bend.glb': ('e3f07f6ca8b232310506a6e04aa25d170081b8c5d0d5734946118191005c66da', 30200),
    'palm_bend_l1.glb': ('1adab856825cab4100fcbf2032b42e7fa55ed6d4c9cba66adc02f947b4b768dd', 15436),
    'palm_bend_l2.glb': ('25478718f5cd1a908331e9c08dfcfc76c915c7d15dd6a9eef1906d914e31e35f', 7256),
    'palm_diffuse_1k.png': ('2c6620bd7ee43a4230a1b3f2e90b2166eefca35f9cb1c4e56e614c4d7307ad4a', 2010790),
    'palm_dual.glb': ('48f3f4aa5aeb026896912cb85b89066bfd7e700d90de1af1570fafd59b93e927', 59464),
    'palm_dual_l1.glb': ('ee4d8215e896d36916568503e3018b63416b5a0761ca55419dab77a363a27522', 26980),
    'palm_dual_l2.glb': ('436ac4cbe2942d6d2c31a0447ee05bfb8247d04230d7aa7cb16f8842619c4aff', 13108),
    'palm_straight.glb': ('23cb27df8d7ecfed07c635e4cd311859e7d2a88dec51a2ac2b4978b9d06aa7a8', 30200),
    'palm_straight_l1.glb': ('43f1af482f7bad74a8a86d082a1bb60e20b2852e868a78e899593e100a0915c5', 13840),
    'palm_straight_l2.glb': ('d37a9e9d52b5fc037bf37b83b4c7111df3e6bb482d20a1a34d9376e7a06b8b41', 7008),
    'palm_trio.glb': ('7c829c8424610173d85386bc21476632e30165e8b830e7d890c7df7e91a3b0ab', 88724),
    'palm_trio_l1.glb': ('bd38cda7835483706b7506a24cf24583f1435856ab7532558326480c466354ed', 39800),
    'palm_trio_l2.glb': ('464b2c5f02b2a95657a2434ec6f6ca909dbe24194016410f7d40dd5b738e8432', 19264),
    'sand_03_arm_1k.jpg': ('6b497a5f4aaa6b8a6ffc35eb840c2ca3050db17eec7980426c531355a84704fa', 594822),
    'sand_03_arm_2k.jpg': ('ceb075a91634f980a3956ebe4edfc3d748e3211ed19bf843612021662b32ee2f', 2454594),
    'sand_03_arm_4k.jpg': ('9afce7cd41b2e5361275124b100b782979ea3e275b9b5306f2fa08099c31c21c', 10121274),
    'sand_03_diff_1k.jpg': ('e72144f9d7b81bdb7bbdb34222b53431738dcef79346dd89412d2abd541e4d30', 703132),
    'sand_03_diff_2k.jpg': ('538453033d28a64c671b89389a6ee904184af18d365adb5a15d5ea9e1eb5705b', 3353581),
    'sand_03_diff_4k.jpg': ('d908610f9923b69971066fec65fbaca57617602db34dfcaaca7f0099edb8e413', 14916951),
    'sand_03_nor_gl_1k.jpg': ('1bde5f49ea78f94bcad73592696bf3949711c4ac197133b710c0c8521b6e996b', 884706),
    'sand_03_nor_gl_2k.jpg': ('ce870ef363010e0b96faa47f3fac47982cdbb40e3a59c0fe23fa64f587f54c7f', 3654915),
    'sand_03_nor_gl_4k.jpg': ('775b9270b879a518fc52288f7bb1779e93643d6a717ff6547124a075de4110e2', 14562883),
    'square_concrete_pavers_arm_1k.jpg': ('2f32968744cdc5b2f3080fde2c9d14757c2f559763bd161daca7ccc4e7ef4028', 938912),
    'square_concrete_pavers_arm_2k.jpg': ('94fef0feb6ab1ae2dbeac98c366760ce395afe4abfbabf5d65780d6c146458e9', 3296998),
    'square_concrete_pavers_diff_1k.jpg': ('3b28251fd35ede8efccb13f16aa797b1a3e399f7ad9448444b1f02370af1a3f0', 787817),
    'square_concrete_pavers_diff_2k.jpg': ('a2a82b5dc1545d2372d6f942bf37d507e8015d6c92e2ac127492bbd695cd602b', 3272761),
    'square_concrete_pavers_nor_gl_1k.jpg': ('b1dc1be9f2b16074c1b63f0c54dafd31237ddbc5a79e0d7654636db75b2973ec', 941484),
    'square_concrete_pavers_nor_gl_2k.jpg': ('8b84303c5b56911079b7512862a46567aed298ff902bc581d0c860831c11113e', 3659435),
    'street_lamp_01.glb': ('80e62c032dff543338b0a1fde4e0f6e1b673f981efb8f94b1315743cf4ca23db', 2470268),
    'street_lamp_01_l1.glb': ('807c6cfea6773c354879f0a5543019dfb65ab2334bab7bc9a2c7878a32adffc4', 1967440),
    'street_lamp_01_l2.glb': ('e2b7d084b23e0fc9045bd1df2af711648ac8f115c9f7c6e63460b7cfa87b893c', 1779388),
    'victoria_sunset_2k.hdr': ('473446313876e7b997dfa4762766ed6bb2e317b412daeac6e20b7588e6234176', 6698120),
    'yughues_palms_readme.txt': ('afe0b5b6179ffbc56127b16cc5344bb40f90d20383a2512d3727852301fa5597', 853),
}
SCENE_BYTES = sum(size for _, size in SCENE_FILES.values())
SCENE_TYPES = {'.hdr': 'application/octet-stream', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary', '.txt': 'text/plain; charset=utf-8'}


def scene_fetch(url, size, opener=urlopen):
    """The bytes at `url`, exactly `size` of them (a redirect to GitHub's file host is followed)."""
    with opener(url, timeout=60) as response:
        data = response.read(size + 1)
    if len(data) != size:
        raise ValueError('unexpected asset size')
    return data


def scene_type(name):
    """The Content-Type of one asset by its extension."""
    return SCENE_TYPES['.' + name.rsplit('.', 1)[-1]]


class SceneAssets:
    """Install state and verified reads of the scene's assets in one data root."""

    def __init__(self, root=None, opener=urlopen):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.opener = opener  # tests replace the network with local bytes
        self.lock = threading.Lock()
        self.job = None  # {'state', 'done', 'total', 'error', 'started', 'finished'}
        self._read = {}   # name -> bytes verified once (served often)

    @property
    def folder(self):
        return self.paths.public_cache / 'assets' / 'scene-ocean-v2'

    def installed(self):
        try:
            manifest = json.loads((self.folder / 'MANIFEST.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return False
        return manifest == {name: sha for name, (sha, _) in SCENE_FILES.items()}

    def status(self):
        with self.lock:
            job = dict(self.job) if self.job else None
        return {'installed': self.installed(), 'release': SCENE_RELEASE, 'files': len(SCENE_FILES), 'bytes': SCENE_BYTES,
                'licence': 'CC0-1.0', 'hosts': ['github.com', 'objects.githubusercontent.com'], 'job': job}

    def file(self, name):
        """Verified bytes of one installed file; KeyError when it is not one of them, not installed, or changed since."""
        if type(name) is not str or name not in SCENE_FILES:
            raise KeyError('not a scene asset')
        cached = self._read.get(name)
        if cached is not None:
            return cached
        sha, size = SCENE_FILES[name]
        try:
            data = (self.folder / name).read_bytes()
        except OSError:
            raise KeyError('the scene assets are not installed')
        if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
            raise KeyError('an installed scene asset changed')
        self._read[name] = data
        return data

    def start(self):
        """Explicit install in a background thread; one at a time."""
        with self.lock:
            if self.job and self.job['state'] == 'running':
                return dict(self.job)
            self.job = {'state': 'running', 'done': 0, 'total': len(SCENE_FILES), 'error': '', 'started': time.time(), 'finished': None}
            job = dict(self.job)
        threading.Thread(target=self._install, name='desmou-scene-assets', daemon=True).start()
        return job

    def _install(self):
        state, error = 'succeeded', ''
        try:
            self.install()
        except Exception as exc:  # reported as a category only; nothing private is involved
            state, error = 'failed', type(exc).__name__
        with self.lock:
            self.job.update(state=state, error=error, finished=time.time())

    @staticmethod
    def _remove(folder):
        for f in folder.iterdir():
            f.unlink()
        folder.rmdir()

    def install(self):
        """Fetch every file and check it, then put them in place together (a failure leaves the previous state as it was)."""
        if self.installed():
            return self.status()
        directory(self.paths.root)
        self.folder.parent.mkdir(parents=True, exist_ok=True)
        temp = self.folder.parent / ('.new-scene-' + uuid4().hex)
        temp.mkdir()
        try:
            for name, (sha, size) in SCENE_FILES.items():
                data = scene_fetch(SCENE_BASE + name, size, self.opener)
                if hashlib.sha256(data).hexdigest() != sha:
                    raise ValueError('scene asset digest mismatch: ' + name)
                (temp / name).write_bytes(data)
                with self.lock:
                    if self.job is not None:
                        self.job['done'] += 1
            (temp / 'MANIFEST.json').write_text(json.dumps({n: s for n, (s, _) in SCENE_FILES.items()}, sort_keys=True), encoding='utf-8')
            old = None
            if self.folder.exists():
                old = self.folder.parent / ('.old-scene-' + uuid4().hex)
                self.folder.rename(old)
            temp.rename(self.folder)
            temp = None
            if old is not None:
                self._remove(old)
        finally:
            if temp is not None and temp.exists():
                self._remove(temp)
        self._read.clear()
        return self.status()
