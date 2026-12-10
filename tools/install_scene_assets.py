"""Explicit installer of the Ocean Drive scene's CC0 assets (D429, D432).

Same as the «Λήψη» button in Settings: the 23 files of the GitHub Release ocean-assets-v1 of ThanosZr/DesMou (an HDRI and
textures of Poly Haven, palms of Yughues/Nobiax, cars of Kenney; CC0 1.0), each checked by its size and SHA-256 pinned in
desmou/scene_assets.py, into <data root>/cache/assets/scene-ocean-v1. Never runs at startup.

    python -m tools.install_scene_assets [--root PATH]
"""
import argparse
import json

from desmou.scene_assets import SceneAssets


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', help='DesMou data root (default: the usual per-user folder)')
    args = parser.parse_args(argv)
    status = SceneAssets(args.root).install()
    status.pop('job', None)
    print(json.dumps(status, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
