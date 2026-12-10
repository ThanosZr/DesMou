"""Explicit installer of the scene engine's libraries (D440).

The npm packages pinned in desmou/scene_engine.py, from registry.npmjs.org, each checked by its size and npm integrity;
only the files the engine imports are kept (with the two recorded changes that let a browser load them without a
bundler), each checked by its pinned SHA-256, into <data root>/cache/assets/scene-engine-v1. Never runs at startup.
Group core: three.js 0.187.0 and postprocessing 6.39.6 (the Navigator's globe and the scene); group physics: Rapier
0.21.0, deterministic build (the Ocean Drive scene only).

    python -m tools.install_scene_engine [--root PATH] [--physics] [--no-core]
"""
import argparse
import json

from desmou.scene_engine import SceneEngine


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', help='DesMou data root (default: the usual per-user folder)')
    parser.add_argument('--physics', action='store_true', help='also install Rapier (the scene\'s physics)')
    parser.add_argument('--no-core', action='store_true', help='do not install three.js and postprocessing')
    args = parser.parse_args(argv)
    groups = ([] if args.no_core else ['core']) + (['physics'] if args.physics else [])
    if not groups:
        parser.error('nothing to install')
    status = SceneEngine(args.root).install(groups)
    status.pop('job', None)
    print(json.dumps(status, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
