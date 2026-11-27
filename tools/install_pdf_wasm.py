"""Explicit installer for pinned public WASM and notices; never runs at startup."""
import hashlib
from pathlib import Path
import tempfile
from urllib.request import urlopen
from desmou.api.pdf_wasm import check_artifact, SIZE

BASE = 'https://raw.githubusercontent.com/hyzyla/pdfium/ff2083e4109840ce4157ec59ccdb1b253271d0bf/'
TARGET = Path(__file__).resolve().parents[1] / 'desmou' / 'api'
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


def main():
    data = fetch('src/vendor/pdfium.wasm', SIZE)
    digest = check_artifact(data)
    notices = {}
    for name, (sha, size) in NOTICES.items():
        raw = fetch(name, size)
        if hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != sha:
            raise ValueError('notice hash mismatch')
        notices[name] = raw
    directory = TARGET / 'pdfium-notices'
    directory.mkdir(exist_ok=True)
    for name, raw in notices.items():
        atomic(directory / name, raw)
    atomic(TARGET / 'pdfium.wasm', data)
    print('Installed pinned PDFium WASM SHA-256:', digest)


if __name__ == '__main__': main()
