"""The scene engine's third-party libraries (D437–D440): pinned, installed on an explicit action, served by DesMou itself.

The owner approved the three npm packages and chose (10/12/2026, D440) to install them on a press, as KaTeX is
(``desmou/documents/assets.py``): the privacy gate keeps them out of Git (``three.core.js`` is over its 1 MB limit, Rapier's
``.wasm`` is binary). Two groups, so the Navigator's globe needs only the first:

* ``core``: three.js 0.187.0 (MIT, the three.js authors) and pmndrs/postprocessing 6.39.6 (Zlib, Raoul van Rüschen);
* ``physics``: Rapier 0.21.0, its deterministic build ``@dimforge/rapier3d-deterministic`` (Apache-2.0, Dimforge), only with
  the Ocean Drive scene.

Each npm tarball is fetched from registry.npmjs.org only when the person asks, checked by its size and npm ``integrity``
(SHA-512), and only the files the engine uses are kept: the closure of the ES-module imports of the entry files below, plus
the licences and Rapier's ``.wasm``. Two changes make them load in a browser without a bundler, the same bytes every time:

1. a bare ``'three'`` specifier becomes the relative path of ``three/build/three.module.js``;
2. Rapier: an extensionless relative specifier gets its ``.js`` (or ``/index.js``), and ``rapier_wasm3d.js``, which imports the
   ``.wasm`` as a module (bundlers only), is replaced by ``RAPIER_SHIM``, which instantiates it from bytes the caller passes.

Every kept file is pinned below by the SHA-256 and size of the bytes DesMou serves; the install puts a group in place only
when every file matches, and every read re-checks it. Files go to ``<root>/cache/assets/scene-engine-v1/<group>`` (public,
re-downloadable data, never private) and are served at ``/scene-lib/<path>``. Nothing is fetched at startup, and nothing
of the person goes with the request.
"""
import base64
import hashlib
import io
import json
import posixpath
import re
import tarfile
import threading
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from desmou.library import WorkspacePaths, default_root, directory

ENGINE_VERSION = 'scene-engine-v1'
NPM = 'https://registry.npmjs.org/'
# package -> (group, served folder, tarball URL, tarball bytes, npm integrity), read and checked on 10/12/2026 (D440)
PACKAGES = {
    'three': ('core', 'three', NPM + 'three/-/three-0.187.0.tgz', 4795351,
              'sha512-Qiu7R+Cmh8CstZsY1uJOSWnVlfo7ZtNLV7mF8Jltk3LB3AtDu9cRZlcnRKkAk8Y4z6KKw35z7Y7Urd7jWY8etA=='),
    'postprocessing': ('core', 'postprocessing', NPM + 'postprocessing/-/postprocessing-6.39.6.tgz', 675383,
                       'sha512-HIVhnU8R9tF2YBMXOF2x+TKt3ia+caSHGsycSqrfkd426vH/jwm7w19YQCWsA8jMQJXvAsniLYMiJaNugxUFtA=='),
    'rapier': ('physics', 'rapier', NPM + '@dimforge/rapier3d-deterministic/-/rapier3d-deterministic-0.21.0.tgz', 1470336,
               'sha512-ITZuCbM1hg4B1RXisactr9vQ+GU8UeuHQYXiv20itjt8aihV/lXhdkHqFJoloZJFyuY23gurCedICdWOMGguDw=='),
}
GROUPS = ('core', 'physics')
# the files the engine imports (their import closure is kept) and the files kept as they are
ENTRIES = {
    'three': ('build/three.module.js', 'examples/jsm/loaders/GLTFLoader.js', 'examples/jsm/csm/CSM.js'),
    'postprocessing': ('build/index.js',),
    'rapier': ('rapier.js',),
}
EXTRA = {'three': ('LICENSE',), 'postprocessing': ('LICENSE.md',), 'rapier': ('LICENSE', 'rapier_wasm3d_bg.wasm')}
THREE_MODULE = 'three/build/three.module.js'

RAPIER_SHIM = b'''// DesMou (D440): this file replaces rapier_wasm3d.js of @dimforge/rapier3d-deterministic 0.21.0 (Apache-2.0).
// The original imports rapier_wasm3d_bg.wasm as a module, which only a bundler can do. Here the WebAssembly module is
// instantiated once, from the bytes the caller passes, with the same imports; import this file and await
// rapierInstantiate(bytes) before importing rapier.js.
import * as bg from "./rapier_wasm3d_bg.js";
export * from "./rapier_wasm3d_bg.js";

let ready = null;

export function rapierInstantiate(bytes) {
    if (!ready) {
        ready = WebAssembly.instantiate(bytes, { "./rapier_wasm3d_bg.js": bg }).then(({ instance }) => {
            bg.__wbg_set_wasm(instance.exports);
            return true;
        });
    }
    return ready;
}
'''

# served path -> (SHA-256, bytes) of what DesMou serves, derived from the checked tarballs on 10/12/2026 (D440)
ENGINE_FILES = {
    'postprocessing/LICENSE.md': ('b7650918449bd5fb011ce30ce0e5bcda27aa9639db1fb3aef8c67c32945237f2', 858),  # gzip 486
    'postprocessing/build/index.js': ('d1d26835ee03cd0764350a05d53942956473900f35195d0a1aed8609f6dfe202', 636918),  # gzip 158738
    'rapier/LICENSE': ('4c05555705e3efde601fb1252ae48f1d63992af8a8fb8947745b7fa834e8f519', 11343),  # gzip 3976
    'rapier/coarena.js': ('07d16a12c325f0588e0a042f882f289de80ed6436859e2452471c795904996cb', 1749),  # gzip 622
    'rapier/control/character_controller.js': ('8f704e68e86de1ba4197ff2877ec187bc4a660c0253ed6916c6dfc77a46c6c7f', 11294),  # gzip 2588
    'rapier/control/index.js': ('856985dd1fa8a1a99a29fcd1500aa946259d2080a953401eaafaae3689829ce7', 185),  # gzip 136
    'rapier/control/pid_controller.js': ('d455c3a7a705e94b01b77b06f95d7e494f98126eda6134daaf62a691f4dad744', 3651),  # gzip 993
    'rapier/control/ray_cast_vehicle_controller.js': ('1fb5ff9bdb076ab4f905b5daa8b2bd48d5dbcac0edffd5d6cb0049214e729e2b', 14002),  # gzip 2532
    'rapier/dynamics/ccd_solver.js': ('5be5626b93d52d5a389a2b61b3e272b2f0c85f11617217e25b881957655c92cc', 580),  # gzip 351
    'rapier/dynamics/coefficient_combine_rule.js': ('7eecac639b0bd5bb272857f5ae0394c01d0e895bfd836855476d16edebedd433', 680),  # gzip 304
    'rapier/dynamics/impulse_joint.js': ('a2e7e6eb7abe87bda6824b133cbb47515ed5fe092ca5ea0de5b69a0a59fcb4a8', 23721),  # gzip 4063
    'rapier/dynamics/impulse_joint_set.js': ('6f3ed4a1ae7fdc95697010bbb98a7abf37d67e417f16a60ed98688c98a8cbe5c', 4090),  # gzip 1310
    'rapier/dynamics/index.js': ('3308b639c6dfa493f09295d1fdae6b2d1d794123b1272921a0ff9d59f066f8c9', 489),  # gzip 186
    'rapier/dynamics/integration_parameters.js': ('51e1e0ba7ede16737ac908d5ac3ad5a6d0fb083c917eca9694eabea3672f7658', 5755),  # gzip 1496
    'rapier/dynamics/island_manager.js': ('907057ab87d8d72ea121488fb51e0ac4daae4881ffa81c8479fe97958442371a', 939),  # gzip 500
    'rapier/dynamics/multibody_joint.js': ('c178dbf0aa9018512c53ac30f1d28ca7fb5c9c6254980f86b265537124546bd2', 3956),  # gzip 943
    'rapier/dynamics/multibody_joint_set.js': ('f28376d5defab08ffd40739d2e44ddaf22d26ac9a20e2060ecdc0c6a8660fdae', 3865),  # gzip 1227
    'rapier/dynamics/rigid_body.js': ('ebeae36b836ebd7c7a67c3d5c2df5893e8edd3c63e4d1c4b3e0612dbae061477', 46384),  # gzip 7378
    'rapier/dynamics/rigid_body_set.js': ('8790284535fcc6fc8d8b09ca93071de34208b04f6ac9fbe8a15af48756f7dca6', 6482),  # gzip 1874
    'rapier/dynamics/soft_body.js': ('e583bf0a20e28fe2a51127c9d8268459faa5160eb277ae1cd29ccfe0bba323a8', 55480),  # gzip 11006
    'rapier/dynamics/soft_body_set.js': ('d87dc5a8d7421cccd7f06482d355b9821f4561fe597cfd62cb5e3bfb20647617', 7172),  # gzip 1971
    'rapier/exports.js': ('ab4569ca0edebb70ac024b572a751aa44e9ef90b35b6b28b9a92b08abb5d1bf2', 1006),  # gzip 484
    'rapier/geometry/broad_phase.js': ('c9ed75c523ec7dfc4462480ea117b07d6b4ae6e438fc2c02965a40df1c9707e9', 14778),  # gzip 2637
    'rapier/geometry/collider.js': ('de6e32edb429f317f5f8f365f9786d280a4b1904ea068c7aa05fd053c18e27f7', 58253),  # gzip 10548
    'rapier/geometry/collider_set.js': ('e1452286756fae73a0e543cd95d70f61f4252e44b6f7f8e5985b289ad07b54ab', 8344),  # gzip 2138
    'rapier/geometry/contact.js': ('8875ad43bdb32e47ab85f3e8639d2eaeae4dd7e1f9c23b64a1b5ac153dde3eae', 1562),  # gzip 570
    'rapier/geometry/feature.js': ('259656eb4c1b19b13b1d21a4f26bf204fd1ef0c58ab1d43d2a3c339a9811fb62', 360),  # gzip 195
    'rapier/geometry/index.js': ('94a5d942742cf4e40307e85ecf4cd02e028cbed2cb296c820e362b3065e16be3', 377),  # gzip 156
    'rapier/geometry/interaction_groups.js': ('5f594c59df55870c2504034ba824056ba7ecae4bde72c60a1c969baaed844f07', 57),  # gzip 77
    'rapier/geometry/narrow_phase.js': ('2a2c0354fd04579e940c9026eaf16ef6bd45fdb754bf3de6cda06e62b9e6045f', 8097),  # gzip 1783
    'rapier/geometry/point.js': ('c6b20513c2bf91009934794dbd72d63e038e30af86dfac7536e2828d200cc935', 2545),  # gzip 704
    'rapier/geometry/ray.js': ('76f42c5b780ad6626cbf15af852e59bbe101df6f41373e9daf57532246950b15', 4176),  # gzip 952
    'rapier/geometry/shape.js': ('72909f8b385dc69ea6acaa043babac4a6517663acc36aabeee3e81e75e75eb59', 42912),  # gzip 7347
    'rapier/geometry/toi.js': ('806c5b5558e22793046f2a683fd08e4109d817d189e91779c821ea3f589906d5', 3513),  # gzip 885
    'rapier/init.js': ('d72d4bf9bc50bb506715f1c29ca09c135b88c5b0f2bcd16e80203e8ab474a282', 43),  # gzip 63
    'rapier/math.js': ('f97ddb2b8c3b48c1bd49a6c2cc013cb153c975a98b32bc5338138d5550fa1f8e', 3991),  # gzip 894
    'rapier/pipeline/debug_render_pipeline.js': ('3b4e7b55ee3bf111d35fa23ba071db7416442d23905d43f0e5fd8a9ce001629d', 1336),  # gzip 570
    'rapier/pipeline/event_queue.js': ('2fd234e419d3b6063190ff2fce89de2ed177657c10141c5bd25427ae1f464c40', 5228),  # gzip 1642
    'rapier/pipeline/index.js': ('faa62cf890ae6c127d9ee7a4cdd4f43a39c4bf66d129a0175bdccb4d5bb85906', 296),  # gzip 148
    'rapier/pipeline/physics_hooks.js': ('b4979bd9eb19e242326c1daa6e0660091df0fc8a0863947ce1706d4c39478081', 643),  # gzip 303
    'rapier/pipeline/physics_pipeline.js': ('fd5039c2f8d065553062a6fbc446efbba7ad5252e31076c8bd3f2ce400674d9a', 1197),  # gzip 455
    'rapier/pipeline/query_pipeline.js': ('db4cfe8cc97bd243ea473c8945b6a0f0d7807b6e567a6f6fc5bfaad0f25674c8', 1744),  # gzip 492
    'rapier/pipeline/serialization_pipeline.js': ('ebc955b72bdb0b7549f3ec77602c1da4c1510cfaa5cb8cc9a764e5cca7495fca', 2109),  # gzip 748
    'rapier/pipeline/world.js': ('da2c757ad7ced5072028b4f1de41d24c0cb2cdf1ae074b9b46caa10c4732068f', 44298),  # gzip 8512
    'rapier/rapier.js': ('ffa26dd120d096f240e05b18e355a943041b5a7c4ca8363147a89b7dd78f7caf', 127),  # gzip 108
    'rapier/rapier_wasm3d.js': ('092f88dff1e26b1c971094f85822fc5c0ef5e5432a48d0c2099ba2a97577a72f', 774),  # gzip 408
    'rapier/rapier_wasm3d_bg.js': ('62bd436077d116fe65dcf4710d3d993b64d19d0879b3ae23b58930347d1b1fff', 338178),  # gzip 33881
    'rapier/rapier_wasm3d_bg.wasm': ('4e9890fd2df60072f9db06a33e4030221249c1b3687b722b2388c21f09e97551', 3105893),  # gzip 1174800
    'rapier/raw.js': ('28f336d2d9935e9f111af9b2b09943926479960f70845cb853f7dc82664f2ecd', 67),  # gzip 86
    'three/LICENSE': ('8b378ebe60e2fe500158cb0ac71cb5e8b7d92953c2abcc63a0eb90499653b5bc', 1081),  # gzip 662
    'three/build/three.core.js': ('613e370f76638fdef83926642bf256dc9615684922de1ce1f63a8583e5d78578', 1474799),  # gzip 290581
    'three/build/three.module.js': ('104f56145899722094556490d787aae0617cc2fc3382f31df02d724ea1aee341', 658900),  # gzip 129584
    'three/examples/jsm/csm/CSM.js': ('a67af746c9b81d8ffdebfefcd6f980a7f3a42d27671981d1c937f89f8721310c', 13888),  # gzip 3798
    'three/examples/jsm/csm/CSMFrustum.js': ('a8e223372a1d450a0521cdd2ad78705d95372caa4bd0e13bb6b5bf521e737b66', 5306),  # gzip 1646
    'three/examples/jsm/csm/CSMShader.js': ('b28118e33f2ecd89802e493dfa0cf8cf78047f716194eefe0c6375bf29c9f520', 13426),  # gzip 3014
    'three/examples/jsm/loaders/GLTFLoader.js': ('008ec07cc51409a175fe6f9e24d9998a97069e1de0a42298cd9fdad93bf2bc22', 119886),  # gzip 26288
    'three/examples/jsm/utils/BufferGeometryUtils.js': ('fa8b3930d2c5bc6366516c636dee51fedcaecf51bfd3c245b350bda655fe194b', 39178),  # gzip 9097
    'three/examples/jsm/utils/SkeletonUtils.js': ('9e53f7de94e1a632b88113536c1c404e243dac973bad2e8e6d514ff49b569e65', 11560),  # gzip 3218
}

TYPES = {'.js': 'text/javascript; charset=utf-8', '.wasm': 'application/wasm', '': 'text/plain; charset=utf-8',
         '.md': 'text/plain; charset=utf-8'}
STATEMENT = re.compile(r'''(?m)^((?:import|export)\b[^;]*?\bfrom\s*|import\s*)(['"])([^'"\n]+)\2''')


def engine_type(path):
    """The Content-Type of one served file by its extension."""
    name = path.rsplit('/', 1)[-1]
    return TYPES[('.' + name.rsplit('.', 1)[-1]) if '.' in name else '']


def group_of(path):
    """The group a served path belongs to (its first folder names the package)."""
    folder = path.split('/', 1)[0]
    for group, served, *_ in PACKAGES.values():
        if served == folder:
            return group
    raise KeyError('not an engine file')


def integrity(data):
    return 'sha512-' + base64.b64encode(hashlib.sha512(data).digest()).decode('ascii')


def unpack(data):
    """{path: bytes} of the regular files under ``package/`` of an npm tarball; any other member is refused."""
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
        for member in tar.getmembers():
            name = member.name
            if member.isdir():
                continue
            if not member.isfile() or not name.startswith('package/') or '\\' in name:
                raise ValueError('unexpected tarball member')
            rel = posixpath.normpath(name[len('package/'):])
            if rel.startswith(('../', '/')) or rel in ('', '.', '..'):
                raise ValueError('unexpected tarball member')
            files[rel] = tar.extractfile(member).read()
    return files


def _resolve(files, base, spec, package):
    """The file a relative specifier names, from the folder `base`; Rapier's may omit `.js` or name a folder."""
    target = posixpath.normpath(posixpath.join(base, spec))
    if target.startswith('../'):
        raise ValueError('an import leaves its package')
    candidates = (target,) if package != 'rapier' else (target, target + '.js', target + '/index.js')
    for candidate in candidates:
        if candidate in files:
            return candidate
    raise ValueError('an import names no file: ' + spec)


def derive(package, data):
    """{served path: bytes}: the kept and changed files of one checked npm tarball (the same bytes every time)."""
    _, served, *_ = PACKAGES[package]
    files = unpack(data)
    if package == 'rapier':
        files['rapier_wasm3d.js'] = RAPIER_SHIM
    keep, todo, out = set(), list(ENTRIES[package]), {}
    while todo:
        path = todo.pop()
        if path in keep:
            continue
        if path not in files:
            raise ValueError('an entry is missing: ' + path)
        keep.add(path)
        source = files[path].decode('utf-8')
        base = posixpath.dirname(path)

        def rewrite(m):
            head, quote, spec = m.group(1), m.group(2), m.group(3)
            if spec == 'three' and package in ('three', 'postprocessing'):
                own = posixpath.dirname(served + '/' + path)
                spec = posixpath.relpath(THREE_MODULE, own)
                spec = spec if spec.startswith('.') else './' + spec
                return head + quote + spec + quote
            if spec.startswith(('./', '../')):
                target = _resolve(files, base, spec, package)
                todo.append(target)
                spec = posixpath.relpath(target, base or '.')
                spec = spec if spec.startswith('.') else './' + spec
                return head + quote + spec + quote
            raise ValueError('a bare import other than three: ' + spec)

        out[served + '/' + path] = STATEMENT.sub(rewrite, source).encode('utf-8')
    for path in EXTRA[package]:
        out[served + '/' + path] = files[path]
    return out


def engine_fetch(url, size, opener=urlopen):
    """The bytes at `url`, exactly `size` of them."""
    with opener(url, timeout=120) as response:
        data = response.read(size + 1)
    if len(data) != size:
        raise ValueError('unexpected tarball size')
    return data


class SceneEngine:
    """Install state and verified reads of the engine's libraries in one data root."""

    def __init__(self, root=None, opener=urlopen):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.opener = opener  # tests replace the network with local bytes
        self.lock = threading.Lock()
        self.job = None  # {'state', 'groups', 'done', 'total', 'error', 'started', 'finished'}
        self._read = {}   # served path -> bytes verified once

    @property
    def folder(self):
        return self.paths.public_cache / 'assets' / ENGINE_VERSION

    @staticmethod
    def expected(group):
        return {path: sha for path, (sha, _) in ENGINE_FILES.items() if group_of(path) == group}

    def installed(self, group):
        if group not in GROUPS:
            return False
        try:
            manifest = json.loads((self.folder / group / 'MANIFEST.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return False
        return bool(self.expected(group)) and manifest == self.expected(group)

    def state(self):
        return {group: self.installed(group) for group in GROUPS}

    def status(self):
        with self.lock:
            job = dict(self.job) if self.job else None
        groups = {}
        for group in GROUPS:
            names = [name for name, (g, *_rest) in PACKAGES.items() if g == group]
            groups[group] = {'installed': self.installed(group), 'packages': names,
                             'download': sum(PACKAGES[n][3] for n in names),
                             'bytes': sum(size for path, (_, size) in ENGINE_FILES.items() if group_of(path) == group)}
        return {'version': ENGINE_VERSION, 'groups': groups, 'hosts': ['registry.npmjs.org'], 'job': job}

    def file(self, path):
        """Verified bytes of one installed file; KeyError when it is not one of them, not installed, or changed since."""
        if type(path) is not str or path not in ENGINE_FILES:
            raise KeyError('not an engine file')
        cached = self._read.get(path)
        if cached is not None:
            return cached
        sha, size = ENGINE_FILES[path]
        group = group_of(path)
        if not self.installed(group):
            raise KeyError('the engine is not installed')
        try:
            data = (self.folder / group / path).read_bytes()
        except OSError:
            raise KeyError('the engine is not installed')
        if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
            raise KeyError('an installed engine file changed')
        self._read[path] = data
        return data

    def start(self, groups):
        """Explicit install of the named groups in a background thread; one at a time."""
        groups = self._groups(groups)
        with self.lock:
            if self.job and self.job['state'] == 'running':
                return dict(self.job)
            total = sum(1 for g in PACKAGES.values() if g[0] in groups)
            self.job = {'state': 'running', 'groups': list(groups), 'done': 0, 'total': total, 'error': '',
                        'started': time.time(), 'finished': None}
            job = dict(self.job)
        threading.Thread(target=self._install, args=(groups,), name='desmou-scene-engine', daemon=True).start()
        return job

    @staticmethod
    def _groups(groups):
        if type(groups) is not list or not groups or len(groups) > len(GROUPS) or len(set(groups)) != len(groups) \
                or any(g not in GROUPS for g in groups):
            raise ValueError('invalid groups')
        return [g for g in GROUPS if g in groups]

    def _install(self, groups):
        state, error = 'succeeded', ''
        try:
            self.install(groups)
        except Exception as exc:  # reported as a category only; nothing private is involved
            state, error = 'failed', type(exc).__name__
        with self.lock:
            self.job.update(state=state, error=error, finished=time.time())

    @staticmethod
    def _remove(folder):
        for f in sorted(folder.rglob('*'), key=lambda p: len(p.parts), reverse=True):
            f.rmdir() if f.is_dir() else f.unlink()
        folder.rmdir()

    def install(self, groups=('core',)):
        """Fetch, check and derive each group's packages, then put the group in place at once (a failure leaves it as it was)."""
        for group in self._groups(list(groups)):
            if self.installed(group):
                continue
            expected = {path: pin for path, pin in ENGINE_FILES.items() if group_of(path) == group}
            if not expected:
                raise ValueError('no pinned files for ' + group)
            derived = {}
            for name, (g, _served, url, size, want) in PACKAGES.items():
                if g != group:
                    continue
                data = engine_fetch(url, size, self.opener)
                if integrity(data) != want:
                    raise ValueError('npm integrity mismatch: ' + name)
                derived.update(derive(name, data))
                with self.lock:
                    if self.job is not None:
                        self.job['done'] += 1
            if set(derived) != set(expected):
                raise ValueError('the derived files differ from the pinned list')
            for path, data in derived.items():
                sha, size = expected[path]
                if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
                    raise ValueError('engine file digest mismatch: ' + path)
            directory(self.paths.root)
            self.folder.mkdir(parents=True, exist_ok=True)
            temp = self.folder / ('.new-' + group + '-' + uuid4().hex)
            temp.mkdir()
            try:
                for path, data in derived.items():
                    target = temp / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                (temp / 'MANIFEST.json').write_text(json.dumps(self.expected(group), sort_keys=True), encoding='utf-8')
                final, old = self.folder / group, None
                if final.exists():
                    old = self.folder / ('.old-' + group + '-' + uuid4().hex)
                    final.rename(old)
                temp.rename(final)
                temp = None
                if old is not None:
                    self._remove(old)
            finally:
                if temp is not None and temp.exists():
                    self._remove(temp)
        self._read.clear()
        return self.status()
