"""On-demand OCR for CPython 3.14 on Windows x64. No system pip or global install."""
import hashlib
import importlib
import os
from pathlib import Path
import tempfile
import threading
import urllib.request
import zipfile

# Exact CPython 3.14 Windows x64 wheels and SHA-256 from the release pages at pypi.org.
WHEELS = (
    ('numpy-2.5.5-cp314-cp314-win_amd64.whl',
     '74/e2/494516771374b43060c1b778b371cba53d576abd3aee1275eecd73896e3b',
     '20145b11776d2f7570cd61351b156a51d3a341822282095baa819d87272bc710'),
    ('onnxruntime-1.24.4-cp314-cp314-win_amd64.whl',
     'ef/60/4590910841bb28bd3b4b388a9efbedf4e2d2cca99ddf0c863642b4e87814',
     '311e309f573bf3c12aa5723e23823077f83d5e412a18499d4485c7eb41040858'),
    ('tokenizers-0.23.3-cp310-abi3-win_amd64.whl',
     'd1/6c/24f074c9a0efb98e61b20aafe6b2641922d5db24e447d5d6daffd9e17555',
     '1f0823bb00c5fdc98e487354d54dd55a03848d61a1a0bf29a68c77f24f3b26c3'),
)
LOCK = threading.Lock()


def download(url):
    return urllib.request.urlopen(url,timeout=45)


def install(checkpoint=lambda progress=None:None, base=None, *, fetch=download):
    # model_runtime reads WHEELS during its own initialization on Windows 3.14.
    from desmou import model_runtime as runtime
    with LOCK:
        target = runtime.folder(base)
        if runtime.ready(base):
            runtime.activate(base)
            return target.name
        try:
            target.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
                staging=Path(tmp)/'new'
                staging.mkdir()
                for i,(name,loc,digest) in enumerate(WHEELS):
                    checkpoint(i*30)
                    wheel=Path(tmp)/name
                    with fetch('https://files.pythonhosted.org/packages/'+loc+'/'+name) as response, wheel.open('xb') as f:
                        while block:=response.read(1<<18):
                            if f.tell()+len(block)>20_000_000:
                                raise RuntimeError('hash')
                            f.write(block)
                            checkpoint()
                    with wheel.open('rb') as f:
                        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
                            raise RuntimeError('hash')
                    with zipfile.ZipFile(wheel) as archive:
                        for member in archive.infolist():
                            path=Path(member.filename)
                            if path.anchor or '..' in path.parts or ':' in member.filename or member.filename.endswith('.pth'):
                                raise RuntimeError('wheel')
                        archive.extractall(staging)
                checkpoint(94)
                if not runtime.pdf_runtime.installed(staging,want=runtime.PINS):
                    raise RuntimeError('versions')
                # Only this version-specific cache belongs to the installer.
                if target.exists():
                    if runtime.ready(base):
                        runtime.activate(base)
                        return target.name
                    raise RuntimeError('versions')
                staging.rename(target)
                importlib.invalidate_caches()
                runtime.activate(base)
                return target.name
        except PermissionError as exc:
            raise RuntimeError('permission') from exc
        except InterruptedError:
            raise
        except zipfile.BadZipFile as exc:
            raise RuntimeError('wheel') from exc
        except OSError as exc:
            raise RuntimeError('space' if exc.errno==28 else 'network') from exc
