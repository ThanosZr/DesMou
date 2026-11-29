"""Explicit installer of the pinned PDFium WASM and its licence notices.

Never at startup and never by itself: `python -m tools.install_pdf_wasm` runs it, and since
USER D179 the "Install the PDF renderer" button of the PDF viewer runs the same code on the
person's click, as a job (POST /api/pdf-renderer/install). The bytes must have the pinned size
and SHA-256 (desmou.api.pdf_wasm.check_artifact) and the notices their pinned Git blob SHAs
before anything is written; files are replaced atomically."""
import hashlib
from pathlib import Path
import tempfile
from urllib.request import urlopen
from desmou.api.pdf_wasm import check_artifact, SIZE

BASE = 'https://raw.githubusercontent.com/hyzyla/pdfium/ff2083e4109840ce4157ec59ccdb1b253271d0bf/'
TARGET = Path(__file__).resolve().parent
NOTICES = {'LICENSE.md': ('1d33c227855356cc994d0e1b1ca06bcde845cec9', 1059),
           'THIRD_PARTY_NOTICES.md': ('8de408acaca677b20b222d86f4c64d0307e9b269', 107162)}


def fetch(path, size):
    with urlopen(BASE + path, timeout=30) as response:
        data = response.read(size+1)
    if len(data) != size:
        raise ValueError('unexpected asset size')
    return data


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def install(get=fetch, target=TARGET, checkpoint=lambda progress=None: None):
    """Download, check and install; returns the SHA-256 of the installed pdfium.wasm."""
    data = get('src/vendor/pdfium.wasm', SIZE)
    checkpoint(60)
    digest = check_artifact(data)
    notices = {}
    for name, (sha, size) in NOTICES.items():
        raw = get(name, size)
        if hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != sha:
            raise ValueError('notice hash mismatch')
        notices[name] = raw
    checkpoint(90)
    directory = target / 'pdfium-notices'
    directory.mkdir(exist_ok=True)
    for name, raw in notices.items():
        atomic(directory / name, raw)
    atomic(target / 'pdfium.wasm', data)
    return digest


def install_job(payload, ctx):
    """Scheduler handler of the PDF viewer's button (USER D179)."""
    if payload:
        raise ValueError('no options')
    return {'sha256': install(checkpoint=ctx.checkpoint)}
