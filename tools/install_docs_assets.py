"""Explicit installer of the pinned offline assets of the study documents (T007, D099).

Same as the "Install offline files" button of the Documents view: KaTeX 0.19.1 (npm tarball,
sha512 integrity) and the NTUA ECE thesis template at commit 1d9012a (each file checked by
its git blob SHA-1), into <data root>/cache/assets. Never runs at startup.

    python -m tools.install_docs_assets [--root PATH]
"""
import argparse
import json

from desmou.documents.assets import Assets


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', help='DesMou data root (default: the usual per-user folder)')
    args = parser.parse_args(argv)
    status = Assets(args.root).install()
    status.pop('job', None)
    print(json.dumps(status, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
