"""The runtime of the optional local models (USER D240): onnxruntime, tokenizers and numpy, for the
Navigator's models (D222) and image → LaTeX (D243), installed from inside DesMou like the PDF
renderer's packages (D232): on the person's click, with the Python that runs DesMou,
`pip --require-hashes --only-binary=:all: --no-deps --target` from `requirements-models.txt`
(every wheel pinned by SHA-256, `python -m tools.pdf_runtime_pin`), into `desmou/model-runtime/<tag>`
(git-ignored, never in a package). The packages' own dependencies (sympy, protobuf, coloredlogs,
flatbuffers, huggingface-hub …) are not needed to run a model and are not installed.

The models run in DesMou's own process, so the folder is added to `sys.path` (`activate`), at the
start and after an install; a runtime installed with pip in the environment works as before."""
import importlib
import sys
from pathlib import Path
import sysconfig

from desmou.api import pdf_runtime

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = ROOT / 'requirements-models.txt'
BASE = Path(__file__).resolve().parent / 'model-runtime'
NUMPY = '2.5.5' if sys.version_info >= (3, 12) else '2.4.6'  # 2.5 needs Python 3.12
PINS = {'onnxruntime': '1.22.1', 'tokenizers': '0.23.3', 'numpy': NUMPY}


# The embedded Windows interpreter has no pip, and 1.22.1 lacks a cp314 wheel.
WIN314 = (sys.implementation.cache_tag == 'cpython-314' and sysconfig.get_platform() == 'win-amd64')
if WIN314:
    from desmou import windows_models
    PINS = {name.split('-')[0]: name.split('-')[1] for name, _, _ in windows_models.WHEELS}


def folder(base=None):
    if base is None and WIN314:
        from desmou.library import default_root
        base = default_root() / 'cache' / 'runtime-py314-1'
    return (BASE if base is None else Path(base)) / pdf_runtime.tag()


def ready(base=None):
    return pdf_runtime.installed(folder(base), want=PINS)


def activate(base=None, path=None):
    """DesMou's folder on the import path when it holds the pinned runtime; True if it does."""
    path = sys.path if path is None else path
    if not ready(base):
        return False
    entry = str(folder(base))
    if entry not in path:
        path.append(entry)
        importlib.invalidate_caches()
    return True


def install(checkpoint=lambda progress=None: None, base=None, **kwargs):
    """pip with the pinned hashes into DesMou's folder, then on the import path; RuntimeError(category)."""
    if WIN314:
        return windows_models.install(checkpoint, base=base, **kwargs)
    name = pdf_runtime.install(checkpoint, base=BASE if base is None else base, requirements=REQUIREMENTS, want=PINS, **kwargs)
    activate(base)
    return name
