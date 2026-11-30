"""Developer-only (USER D240): read the pins of the image → LaTeX model from Hugging Face.

For each model of desmou/ocr_model.py MODELS: the repository's current commit (the revision to pin),
its declared licence, and for every file the model needs that the repository has (the encoder and
the decoder in ONNX, config.json, generation and preprocessor configuration, the tokenizer), its
size and SHA-256 (Git LFS: the Hub's own metadata; other files: downloaded and hashed). Nothing is
installed. Run where huggingface.co is reachable (the ocr-model CI workflow); its output is what is
recorded in MODELS.

    python -m tools.ocr_model_pin --out pins.json
"""
import argparse
import json
import sys

from desmou.navigator_model import HF
from desmou.ocr_model import MODELS
from tools.navigator_model_pin import get_json, hashed

WANTED = ('encoder_model.onnx', 'decoder_model.onnx', 'config.json', 'generation_config.json', 'preprocessor_config.json',
          'tokenizer.json', 'vocab.json', 'merges.txt', 'tokenizer_config.json', 'special_tokens_map.json')


def pins(model):
    repo = MODELS[model]['repo']
    info = get_json(HF + 'api/models/' + repo + '/revision/main')
    revision = info['sha']
    listing = get_json(HF + 'api/models/' + repo + '/tree/' + revision)
    out = {'repo': repo, 'revision': revision, 'license': (info.get('cardData') or {}).get('license'),
           'tree': sorted(e.get('path') for e in listing), 'files': {}, 'sources': {}}
    for entry in listing:
        path = entry.get('path')
        if path not in WANTED:
            continue
        lfs = entry.get('lfs')
        if lfs and lfs.get('oid') and lfs.get('size'):
            size, digest, source = lfs['size'], lfs['oid'], 'hub lfs metadata'
        else:
            size, digest = hashed(HF + repo + '/resolve/' + revision + '/' + path)
            source = 'downloaded and hashed'
        out['files'][path] = [path, size, digest]
        out['sources'][path] = source
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    result = {model: pins(model) for model in MODELS}
    with open(args.out, 'w', encoding='utf-8') as stream:
        json.dump(result, stream, indent=1, sort_keys=True)
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
