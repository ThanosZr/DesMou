"""The Ocean Drive scene's CC0 assets (D429, D432): pinned, installed on an explicit action, served by DesMou itself.

The owner chose (10/12/2026, D432) to keep them out of the Git history: they are the assets of the GitHub Release
``ocean-assets-v1`` of ``ThanosZr/DesMou`` (an HDRI and textures of Poly Haven, palms of Yughues/Nobiax, cars of Kenney's
Car Kit, all CC0 1.0; their sources and what was done to the derived ones: ``docs/DESMOU_SOURCES.md``). DesMou fetches them
only when the person presses «Λήψη» in Settings (or ``python -m tools.install_scene_assets``), checks each file's size and
SHA-256 against the table below, keeps them in ``<root>/cache/assets/scene-ocean-v1`` (public, re-downloadable data, never
private) and serves them at ``/scene-assets/<name>``, re-checked on the first read; it never fetches them at startup, and
nothing of the person goes with the request. Without them the scene stays procedural (``web/ocean.js``).
"""
import hashlib
import json
import threading
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from desmou.library import WorkspacePaths, default_root, directory

SCENE_RELEASE = 'ocean-assets-v1'
SCENE_BASE = 'https://github.com/ThanosZr/DesMou/releases/download/' + SCENE_RELEASE + '/'
# name -> (SHA-256, bytes): each file of the release, as verified against it on 10/12/2026 (D432)
SCENE_FILES = {
    'asphalt_02_arm_1k.jpg': ('56bd8e591a3db579846fcb5185f60b0651e0bd4ea85c3529c339e6746243c9cf', 296770),
    'asphalt_02_diff_1k.jpg': ('1aa5ce99f58a625c71d48cfc3e68b65ca85ccb00f39e045c0a928608a0ea25ed', 731707),
    'asphalt_02_nor_gl_1k.jpg': ('42a1c381b53204e83a982db2864479a30bc127bbdeebb1006f8ee51bff099df3', 1240122),
    'beige_wall_001_arm_2k.jpg': ('a86cfe132a80195833f7d1e5e330960c9690860ab5b752eeb5623081e71c3431', 437640),
    'beige_wall_001_diff_2k.jpg': ('222d4d2e7d5c425c97e5a66790852388cec7706714d773f769fba6bfe08cea4e', 235868),
    'beige_wall_001_nor_gl_2k.jpg': ('7f5cbecd6766f44034f3b78b4addb1559e12bdd5a77501bd418a736609e7cedc', 815507),
    'blue_lagoon_night_2k.hdr': ('0dd42b7d55e9d1d8a9ba80b317613678a5065226c240bbfb9a31966030e2c61d', 6299487),
    'car-hatchback-sports.glb': ('cad1095dca57bff70c103f49fc3986a7f41b069a48bfefcbc4880b044f4be952', 132176),
    'car-sedan-sports.glb': ('6ed1290ace88f82d36ab34cc007ab61527e6dd72e6a4268076562d819ee74a0a', 118060),
    'car-sedan.glb': ('344e7f8350c8498259e510b7f9ee44d8ad7ccfd6239152945dafb3db78796aea', 115012),
    'car-suv.glb': ('4a4c448e004ed457d9385d1dafaa2d11d9af6a2c2c15f4e27e4abc4299ea744c', 138528),
    'car-taxi.glb': ('72f410aeab3f2f399a3bc90232cf61466498df5a153b0fee7f94591ca7d2504b', 117364),
    'car-van.glb': ('2969ef204aeb810b92ac782959f2645f0e191f4070e06715ee30528ae173375e', 117424),
    'car_colormap.png': ('96b3839b65f6c58894cd693a27384d0da35807c69d72b21afe68d901ed44052e', 11634),
    'kenney_car_kit_License.txt': ('068ebfb25d58425afa39fe4901dc0d74b9f2155a6b1c6f0487a7e986a50c706c', 710),
    'palm_bend.glb': ('e3f07f6ca8b232310506a6e04aa25d170081b8c5d0d5734946118191005c66da', 30200),
    'palm_diffuse_1k.png': ('2c6620bd7ee43a4230a1b3f2e90b2166eefca35f9cb1c4e56e614c4d7307ad4a', 2010790),
    'palm_dual.glb': ('48f3f4aa5aeb026896912cb85b89066bfd7e700d90de1af1570fafd59b93e927', 59464),
    'palm_normal_1k.png': ('179cf0b8b42e19c8a4bd4b6e985f8f63aa1a0af9973a5794ca3bf1671ddcc6a6', 1606212),
    'palm_straight.glb': ('23cb27df8d7ecfed07c635e4cd311859e7d2a88dec51a2ac2b4978b9d06aa7a8', 30200),
    'palm_translucency_512.png': ('bf6d3aa4c92b936f2cc4b7692e4b693e76080799e9e6c51c4a9d9fee35574fef', 51039),
    'palm_trio.glb': ('7c829c8424610173d85386bc21476632e30165e8b830e7d890c7df7e91a3b0ab', 88724),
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
        return self.paths.public_cache / 'assets' / 'scene-ocean-v1'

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
