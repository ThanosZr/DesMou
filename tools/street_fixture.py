"""Launch the isolated local server for street_measure.js. Only validated scene assets are copied."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

from desmou.scene_engine import SceneEngine
from tools.browser_e2e import running_server
from tools.human_model_e2e import HTML
from tools.synthetic_cache import offline_public_sources, seed


def main():
    source = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as name, offline_public_sources():
        root = Path(name)
        seed(root)
        engine = SceneEngine(root)
        for group in ('core', 'physics'):
            expected = engine.expected(group)
            for path, digest in expected.items():
                src = source / group / path
                if hashlib.sha256(src.read_bytes()).hexdigest() != digest:
                    raise ValueError(f'Unexpected scene module {path}')
                target = engine.folder / group / path
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(src, target)
            (engine.folder / group / 'MANIFEST.json').write_text(json.dumps(expected), encoding='utf-8')
            if not engine.installed(group):
                raise ValueError(f'Invalid engine group {group}')
        with running_server(root) as server:
            print(json.dumps(dict(origin=server.origin, html=HTML)), flush=True)
            sys.stdin.read()


if __name__ == '__main__':
    main()
