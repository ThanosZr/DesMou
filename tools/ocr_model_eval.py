"""Developer-only (USER D240): measure image → LaTeX on GitHub's runners (the ocr-model workflow).

With the pins read from Hugging Face (tools/ocr_model_pin.py; a developer override of MODELS),
DesMou's own installer downloads and checks every file; DesMou's engine (desmou/ocr_model.py) loads
the model on the CPU (2 threads) and reads the synthetic formulas of fixtures/ocr_formulas.json,
rendered by matplotlib's mathtext and cropped and resized as the page does (the region's box with a
margin, bilinear to the model's input). Reported: download size, install, load, time per formula
(p50/max), peak RSS, and per formula the expected and the recognised LaTeX, exact without spaces,
and the character error rate. Nothing is claimed beyond these numbers.

    python -m tools.ocr_model_eval --root DIR --pins pins.json --out eval.json
"""
import argparse
import io
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def render(latex, dpi=200):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot
    figure = pyplot.figure(figsize=(6, 1.4), dpi=dpi)
    figure.text(0.02, 0.5, '$' + latex + '$', fontsize=24, va='center')
    buffer = io.BytesIO()
    figure.savefig(buffer, format='png', dpi=dpi, facecolor='white')
    pyplot.close(figure)
    return buffer.getvalue()


def model_input(png, size):
    """As web/pdftools.js: the ink's box with a margin, resized to size × size (RGB bytes)."""
    from PIL import Image, ImageOps
    image = Image.open(io.BytesIO(png)).convert('RGB')
    box = ImageOps.invert(image.convert('L')).getbbox() or (0, 0, image.width, image.height)
    m = 8
    box = (max(0, box[0] - m), max(0, box[1] - m), min(image.width, box[2] + m), min(image.height, box[3] + m))
    return image.crop(box).resize((size, size), Image.BILINEAR).tobytes()


def squeeze(text):
    return ''.join(str(text).split())


def cer(expected, got):
    a, b = squeeze(expected), squeeze(got)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return round(row[-1] / max(1, len(a)), 3)


def rss_mb():
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(peak / (1024 * 1024 if sys.platform == 'darwin' else 1024), 1)
    except ImportError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', required=True)
    parser.add_argument('--pins', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    from desmou import navigator_model as store
    from desmou import ocr_model
    pins = json.loads(Path(args.pins).read_text(encoding='utf-8'))
    formulas = json.loads((ROOT / 'fixtures/ocr_formulas.json').read_text(encoding='utf-8'))['formulas']
    report = {}
    for model, pin in pins.items():
        spec = dict(ocr_model.MODELS[model], revision=pin['revision'], files={k: tuple(v) for k, v in pin['files'].items()})
        table = {model: spec}
        committed = ocr_model.MODELS[model]
        out = {'revision': pin['revision'], 'license': pin.get('license'), 'complete': ocr_model.complete(spec),
               # the pins recorded in MODELS are those of the Hub now (the files DesMou would install)
               'pins_match': committed['revision'] == pin['revision'] and all(tuple(pin['files'].get(k, ())) == tuple(v) for k, v in committed['files'].items()),
               'download_mb': round(store.download_bytes(spec) / 1e6, 1)}
        started = time.perf_counter()
        store.install(model, args.root, table=table)
        out['install_s'] = round(time.perf_counter() - started, 1)
        started = time.perf_counter()
        engine = ocr_model.OnnxEngine(store.folder(args.root, model), spec)
        out['load_s'] = round(time.perf_counter() - started, 2)
        out['input'] = engine.size
        rows, times = [], []
        for item in formulas:
            pixels = model_input(render(item['latex']), engine.size)
            started = time.perf_counter()
            got = engine.recognize(pixels, engine.size, engine.size)
            times.append((time.perf_counter() - started) * 1000)
            rows.append({'id': item['id'], 'expected': item['latex'], 'got': got['latex'], 'raw': got.get('raw'), 'tokens': got['tokens'],
                         'exact': squeeze(got['latex']) == squeeze(item['latex']), 'cer': cer(item['latex'], got['latex']),
                         # the same LaTeX up to spacing and the braces of one character (ocr_model.tidy on both sides)
                         'equivalent': squeeze(ocr_model.tidy(got['latex'])) == squeeze(ocr_model.tidy(item['latex']))})
        out.update({'formulas': rows, 'exact': sum(r['exact'] for r in rows), 'equivalent': sum(r['equivalent'] for r in rows), 'of': len(rows),
                    'cer_mean': round(statistics.mean(r['cer'] for r in rows), 3),
                    'ms_p50': round(statistics.median(times), 1), 'ms_max': round(max(times), 1), 'peak_rss_mb': rss_mb()})
        report[model] = out
    Path(args.out).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
