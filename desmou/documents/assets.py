"""Pinned offline assets of the study documents (T007 slice 1, USER D099).

Two public, licence-checked third-party assets are not kept in Git (the privacy gate allows
text sources only, and both carry binaries or third-party personal data such as an author's
e-mail address in a header). They are fetched only on an explicit action, either
``python -m tools.install_docs_assets`` or the "Install" button of the Documents view, and
verified against digests pinned here; DesMou never fetches them at startup:

* KaTeX 0.19.1 (MIT, Khan Academy and contributors), the npm tarball checked by its sha512
  integrity; only ``katex.min.js``, ``katex.min.css``, the 20 woff2 fonts and the licence
  are kept. It renders the math of the Markdown preview offline.
* The NTUA ECE thesis template ``ThanosZr/ntua-ece-thesis-template`` at commit 1d9012a
  (MIT, Evangelos Stamos 2020; improved version), 33 files, each checked by its git blob
  SHA-1. It is copied into a new private LaTeX project on request.

Both go to ``<root>/cache/assets`` (public, re-downloadable data, never private). Every read
re-checks the installed bytes against the pinned or recorded digests.
"""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import threading
import time
from urllib.request import urlopen
from uuid import uuid4

from desmou.library import WorkspacePaths, default_root, directory

KATEX_VERSION = '0.19.1'
KATEX_URL = 'https://registry.npmjs.org/katex/-/katex-%s.tgz' % KATEX_VERSION
KATEX_SIZE = 1499956
KATEX_INTEGRITY = 'sha512-jG8uKntjSEcm2EpQOh0XturpPuuC9r3Sq5HLHdsFdWZT27E672SF19QEi+of0/YeOy15lDgRhKvr5614uRrEfA=='
KATEX_FONT = re.compile(r'fonts/KaTeX_[A-Za-z0-9]+-[A-Za-z]+\.woff2')
KATEX_FILES = 23  # LICENSE, katex.min.js, katex.min.css and 20 woff2 fonts

THESIS_REPO = 'ThanosZr/ntua-ece-thesis-template'
THESIS_COMMIT = '1d9012af5b38a74912de7bbb457df0c6ead85eb9'
THESIS_BASE = 'https://raw.githubusercontent.com/%s/%s/' % (THESIS_REPO, THESIS_COMMIT)
# path -> (git blob SHA-1, size) at THESIS_COMMIT; docs/, tests/, .github/ and compile.py are
# left out (DesMou has its own compile adapter, desmou/documents/latex.py).
THESIS_FILES = {
    'LICENSE': ('5a12f12c6fff2c0b7f48fc16e959d440ce636622', 1073),
    'README.md': ('b9c63095a223a06d65bd2276cd21789d1aa7117d', 16358),
    'back_matter/abbreviations.tex': ('4b34034ae97b33c832ead09d8bd9d00f7abb03dd', 398),
    'back_matter/appA.tex': ('da1b4b06c0b86b95717eaad7490838d0c1374398', 3925),
    'back_matter/appB.tex': ('83f859918bc63ef722eb01b1d11e770becd88f89', 2178),
    'back_matter/appC.tex': ('9293750f2a9e82cde534879403d2036aa0176f42', 1232),
    'back_matter/appD.tex': ('01a51dc7d04301ccbb98b88931edf76bcedcdfa6', 725),
    'back_matter/appE.tex': ('3983af6762c77ae21ee0fed9808373d52374fd55', 341),
    'back_matter/glossary.tex': ('376e4c65f73ff76f4baef2670a06ce96f2ffa90b', 1113),
    'body_matter/chap2.tex': ('526e29169a33eff773533eb4bc6658f9bd3cbe0e', 2063),
    'body_matter/chap3.tex': ('7f2927b36da092242fd91f033384194e47807e75', 2202),
    'body_matter/chap4.tex': ('757be47364672e0eb4c4ca6ff6c98c252978bd0a', 2189),
    'body_matter/chap5.tex': ('30e2f141c31b991852c6110f3abe7ba06666b845', 3053),
    'body_matter/chap6.tex': ('d96e99a4455919613850e86846d513f5886df82b', 1962),
    'body_matter/chap7.tex': ('163ac042e8556993c6e63950e773f6f0354d4390', 3908),
    'body_matter/chap8.tex': ('acbfc4194f9987d11a0defa5f2df90822a62e336', 8594),
    'body_matter/chap9.tex': ('d47b43e41eea60af5746ca4df5103d03c2264fb8', 6580),
    'body_matter/intro.tex': ('ce5fe15a5fe1f1bf420615960f219c8a4a6d7bc5', 12081),
    'figures/2.png': ('4719e4957a4206735da1caa98dfbfc999c28c939', 5251),
    'figures/frog.jpg': ('5b889ef3cf71c83a4c027c4e4dc3d1a106b27809', 97080),
    'figures/peerArchitecture.pdf': ('d074edad45e60cfadc15d0ee445aef2d75f1ca52', 21782),
    'figures/rdf.png': ('9fef76451c617412d030c45ffc179ba24b3b6cee', 6239),
    'front_matter/abstract.tex': ('21c834865e8d6bdd304b4285482a85e5765ec272', 4488),
    'front_matter/acknowledgements.tex': ('1bf4da385783af563e6cfa0cecf887f293327ba8', 1176),
    'front_matter/preface.tex': ('ced31c44a8ddc050d93309f6cb4b949ff412b8b8', 349),
    'logo/pyrforos.eps': ('fdd59edaffd20cc4e9faad92516ad206444d86b9', 143946),
    'logo/pyrforos.pdf': ('b2cac27d10845de16a026ab9547df654e6f6b4ab', 58219),
    'main-bw.tex': ('c987bb67343d941a84823d3f3d558cc87aea368f', 854),
    'main.tex': ('78f021c7863cf330ebf145a88995e5d566a22b8a', 14756),
    'ntua-thesis.cls': ('6f68ea11ce75ce844be090f73994ab0ebf7d2fbc', 77602),
    'ntua.bst': ('7ce8375147440c575ecd0ff34699ee0e90e0098a', 32380),
    'references.bib': ('f33e59639ee78fa46610d81518e97b60e948ed62', 4288),
}
DOWNLOAD_BYTES = KATEX_SIZE + sum(size for _, size in THESIS_FILES.values())


def git_blob_sha1(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def fetch(url, size, opener=urlopen):
    with opener(url, timeout=30) as response:
        data = response.read(size + 1)
    if len(data) != size:
        raise ValueError('unexpected asset size')
    return data


class Assets:
    """Install state and verified reads of the pinned assets of one data root."""

    def __init__(self, root=None, opener=urlopen):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.opener = opener  # tests replace the network with local bytes
        self.lock = threading.Lock()
        self.job = None  # {'state', 'step', 'error', 'started', 'finished'}
        self._katex = {}  # relative name -> verified bytes (served often, verified once)

    @property
    def folder(self):
        return self.paths.public_cache / 'assets'

    @property
    def katex_dir(self):
        return self.folder / ('katex-' + KATEX_VERSION)

    @property
    def thesis_dir(self):
        return self.folder / ('ntua-thesis-' + THESIS_COMMIT[:12])

    # ------------------------------------------------------------------ state
    def katex_installed(self):
        try:
            manifest = json.loads((self.katex_dir / 'MANIFEST.json').read_text(encoding='utf-8'))
            return type(manifest) is dict and len(manifest) == KATEX_FILES
        except (OSError, ValueError):
            return False

    def thesis_installed(self):
        return all((self.thesis_dir / name).is_file() for name in THESIS_FILES)

    def status(self):
        with self.lock:
            job = dict(self.job) if self.job else None
        return {'katex': {'installed': self.katex_installed(), 'version': KATEX_VERSION, 'licence': 'MIT'},
                'thesis': {'installed': self.thesis_installed(), 'repository': THESIS_REPO, 'commit': THESIS_COMMIT, 'licence': 'MIT'},
                'download_bytes': DOWNLOAD_BYTES, 'hosts': ['registry.npmjs.org', 'raw.githubusercontent.com'], 'job': job}

    # ------------------------------------------------------------------ reads
    def katex_file(self, name):
        """Verified bytes of one installed KaTeX file (katex.min.js, katex.min.css or a font)."""
        if type(name) is not str or not (name in ('katex.min.js', 'katex.min.css') or KATEX_FONT.fullmatch(name)):
            raise KeyError('not a KaTeX asset')
        cached = self._katex.get(name)
        if cached is not None:
            return cached
        try:
            manifest = json.loads((self.katex_dir / 'MANIFEST.json').read_text(encoding='utf-8'))
            expected = manifest[name]
            data = (self.katex_dir / name).read_bytes()
        except (OSError, ValueError, KeyError, TypeError):
            raise KeyError('KaTeX is not installed')
        if hashlib.sha256(data).hexdigest() != expected:
            raise KeyError('installed KaTeX file changed')
        self._katex[name] = data
        return data

    def thesis_files(self):
        """{path: bytes} of the installed thesis template, each re-checked by its blob SHA-1."""
        out = {}
        for name, (sha, size) in THESIS_FILES.items():
            try:
                data = (self.thesis_dir / name).read_bytes()
            except OSError:
                raise KeyError('the thesis template is not installed')
            if len(data) != size or git_blob_sha1(data) != sha:
                raise KeyError('installed thesis template file changed: ' + name)
            out[name] = data
        return out

    # --------------------------------------------------------------- install
    def start(self):
        """Explicit install in a background thread; one at a time."""
        with self.lock:
            if self.job and self.job['state'] == 'running':
                return dict(self.job)
            self.job = {'state': 'running', 'step': 'katex', 'error': '', 'started': time.time(), 'finished': None}
            job = dict(self.job)
        threading.Thread(target=self._install, name='desmou-assets', daemon=True).start()
        return job

    def _step(self, step):
        with self.lock:
            if self.job is not None:
                self.job['step'] = step

    def _install(self):
        state, error = 'succeeded', ''
        try:
            self.install()
        except Exception as exc:  # reported as a category only; nothing private is involved
            state, error = 'failed', type(exc).__name__
        with self.lock:
            self.job.update(state=state, error=error, finished=time.time(), step='')

    def install(self):
        directory(self.paths.root)
        self.folder.mkdir(parents=True, exist_ok=True)
        if not self.katex_installed():
            self._step('katex')
            self._install_katex()
        if not self.thesis_installed():
            self._step('thesis')
            self._install_thesis()
        self._katex.clear()
        return self.status()

    def _replace_dir(self, temp, target):
        old = None
        if target.exists():
            old = target.with_name('.old-' + uuid4().hex)
            os.replace(target, old)
        os.replace(temp, target)
        if old is not None:
            shutil.rmtree(old, ignore_errors=True)

    def _install_katex(self):
        raw = fetch(KATEX_URL, KATEX_SIZE, self.opener)
        if 'sha512-' + base64.b64encode(hashlib.sha512(raw).digest()).decode() != KATEX_INTEGRITY:
            raise ValueError('KaTeX integrity mismatch')
        wanted = {'package/LICENSE': 'LICENSE', 'package/dist/katex.min.js': 'katex.min.js', 'package/dist/katex.min.css': 'katex.min.css'}
        files = {}
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
            for member in archive.getmembers():
                name = member.name
                target = wanted.get(name)
                if target is None and name.startswith('package/dist/') and KATEX_FONT.fullmatch(name[len('package/dist/'):]):
                    target = name[len('package/dist/'):]
                if target is None:
                    continue
                if not member.isfile() or member.size > 1024 * 1024 or target in files:
                    raise ValueError('unexpected KaTeX archive member')
                files[target] = archive.extractfile(member).read()
        if len(files) != KATEX_FILES:
            raise ValueError('incomplete KaTeX archive')
        temp = self.folder / ('.new-' + uuid4().hex)
        (temp / 'fonts').mkdir(parents=True)
        try:
            for name, data in files.items():
                (temp / name).write_bytes(data)
            manifest = {name: hashlib.sha256(data).hexdigest() for name, data in files.items() if name != 'LICENSE'}
            manifest['LICENSE'] = hashlib.sha256(files['LICENSE']).hexdigest()
            (temp / 'MANIFEST.json').write_text(json.dumps(manifest, sort_keys=True, indent=1), encoding='utf-8')
            self._replace_dir(temp, self.katex_dir)
        finally:
            shutil.rmtree(temp, ignore_errors=True)

    def _install_thesis(self):
        files = {}
        for name, (sha, size) in THESIS_FILES.items():
            data = fetch(THESIS_BASE + name, size, self.opener)
            if git_blob_sha1(data) != sha:
                raise ValueError('thesis template file mismatch: ' + name)
            files[name] = data
        temp = self.folder / ('.new-' + uuid4().hex)
        temp.mkdir(parents=True)
        try:
            for name, data in files.items():
                target = temp / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            self._replace_dir(temp, self.thesis_dir)
        finally:
            shutil.rmtree(temp, ignore_errors=True)
