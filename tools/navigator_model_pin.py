"""Developer-only (USER D222): read the pins of the Navigator's models from Hugging Face.

For each model of desmou/navigator_model.py MODELS: the repository's current commit (the
revision to pin), its declared licence, and for each file the size and SHA-256 (Git LFS files:
from the Hub's own metadata, `lfs.oid`; other files: downloaded and hashed). Nothing is
installed. Run where huggingface.co is reachable (the navigator-model CI workflow); its output is
what is recorded in MODELS, so that the installer can check every byte it downloads.

    python -m tools.navigator_model_pin --out pins.json [--models e5-small,e5-base]
"""
import argparse
import hashlib
import json
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

from desmou.navigator_model import HF, MODELS


def get_json(url):
    with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=60) as response:
        return json.loads(response.read(8 * 1024 * 1024))


def hashed(url, limit=64 * 1024 * 1024):
    h, n = hashlib.sha256(), 0
    with urlopen(url, timeout=120) as response:
        for chunk in iter(lambda: response.read(1024 * 1024), b''):
            n += len(chunk)
            if n > limit:
                raise ValueError('too large to hash here')
            h.update(chunk)
    return n, h.hexdigest()


def pins(model):
    spec = MODELS[model]
    repo = spec['repo']
    info = get_json(HF + 'api/models/' + repo + '/revision/main')
    revision = info['sha']
    licence = (info.get('cardData') or {}).get('license')
    out = {'repo': repo, 'revision': revision, 'license': licence, 'files': {}}
    if spec.get('origin'):  # the repository of the weights the conversion was made from
        origin = get_json(HF + 'api/models/' + spec['origin'])
        out['origin'] = {'repo': spec['origin'], 'revision': origin.get('sha'), 'license': (origin.get('cardData') or {}).get('license')}
    for name, (path, _, _) in spec['files'].items():
        folder = path.rsplit('/', 1)[0] if '/' in path else ''
        listing = get_json(HF + 'api/models/' + repo + '/tree/' + revision + ('/' + quote(folder) if folder else ''))
        entry = next((e for e in listing if e.get('path') == path), None)
        if entry is None:
            raise KeyError('%s: %s not in the repository' % (repo, path))
        lfs = entry.get('lfs')
        if lfs and lfs.get('oid') and lfs.get('size'):
            size, digest, source = lfs['size'], lfs['oid'], 'hub lfs metadata'
        else:
            size, digest = hashed(HF + repo + '/resolve/' + revision + '/' + path)
            source = 'downloaded and hashed'
        out['files'][name] = [path, size, digest]
        out.setdefault('sources', {})[name] = source
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--models', default=','.join(MODELS))
    parser.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    result = {m: pins(m) for m in args.models.split(',')}
    with open(args.out, 'w', encoding='utf-8') as stream:
        json.dump(result, stream, indent=1, sort_keys=True)
    json.dump(result, sys.stdout, indent=1, sort_keys=True)
    print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
