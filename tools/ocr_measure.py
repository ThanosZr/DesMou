"""Developer-only measurement for "equation image → LaTeX" (T007 slice 8, USER D135 (4), D144).

Nothing here is part of DesMou or its CI: it measures a candidate local engine before any decision
to offer one (OPT-042 in DESMOU_OPTIMIZATION.md). The test set is DesMou's own: the ready blocks of
the equation builder (web/doctools.js, DT_BLOCKS, read by Node), whose LaTeX is known. Each block
is typeset with real LaTeX (standalone class, pdfLaTeX), rendered at 200 dpi with pypdfium2 and
cropped; a second copy is degraded like an old scanned exam statement (55 % size, a 0.8° turn,
blur, noise, JPEG quality 35). The engine runs in its own interpreter (--engine-python, e.g. a
virtual environment with the engine installed) on the folder of images, so this script imports
none of it. Scores, per variant:
  exact      the predicted LaTeX equals the block's, spaces ignored;
  similarity 1 − token edit distance / longer token count (commands and characters as tokens);
  compiles   the prediction typesets with the same template;
  visual     the ink of the typeset prediction against the original (intersection over union,
             the prediction scaled to the original's box); 1.0 = the same picture.
Timing: engine start (models loaded) and per image (p50, p95); peak resident memory of the
engine's process. Example:
  python -m tools.ocr_measure --engine rapid-latex-ocr --engine-python /tmp/ocrvenv/bin/python --models /tmp/ocr_models --out /tmp/ocr-report.json
"""
import argparse
import json
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'web'
TEMPLATE = '\\documentclass[border=6pt,preview]{standalone}\n\\usepackage{amsmath,amssymb,mathtools}\n\\begin{document}\n$\\displaystyle %s$\n\\end{document}\n'
RUNNERS = {
    # RapidLaTeXOCR 0.0.9 (Apache-2.0): ONNX export of the pix2tex model (MIT), onnxruntime.
    'rapid-latex-ocr': textwrap.dedent('''
        import json, resource, sys, time
        from pathlib import Path
        models, folder = Path(sys.argv[1]), Path(sys.argv[2])
        t0 = time.perf_counter()
        from rapid_latex_ocr import LaTeXOCR
        engine = LaTeXOCR(image_resizer_path=str(models / 'image_resizer.onnx'), encoder_path=str(models / 'encoder.onnx'),
                          decoder_path=str(models / 'decoder.onnx'), tokenizer_json=str(models / 'tokenizer.json'))
        start = time.perf_counter() - t0
        out = {'start_s': round(start, 3), 'items': {}}
        for png in sorted(folder.glob('*.png')):
            t = time.perf_counter()
            try:
                text, _ = engine(png.read_bytes())
            except Exception as e:
                text = '<error %s>' % type(e).__name__
            out['items'][png.name] = {'latex': text, 'ms': round((time.perf_counter() - t) * 1000, 1)}
        out['peak_rss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
        print(json.dumps(out))
    '''),
}


def blocks():
    """[name, latex] of every ready block of the equation builder."""
    script = ("const fs=require('fs'),vm=require('vm'),path=require('path');const web=process.argv[1];"
              "const ctx=vm.createContext({console,lang:'en',JSON,Math,Number,Set,Map,Object,Array,String,RegExp,Promise,Date,setInterval:()=>1,clearInterval(){}});"
              "for(const f of ['navigator.js','markdown.js','doctools.js'])vm.runInContext(fs.readFileSync(path.join(web,f),'utf8'),ctx);"
              "process.stdout.write(vm.runInContext('JSON.stringify(DT_BLOCKS.map(b=>[b[0][0],b[1]]))',ctx));")
    return json.loads(subprocess.run(['node', '-e', script, str(WEB)], capture_output=True, text=True, check=True, timeout=60).stdout)


def typeset(code, work):
    """A cropped greyscale image of `code` typeset by pdfLaTeX, or None if it does not compile."""
    import pypdfium2
    from PIL import Image, ImageOps
    work.mkdir(parents=True, exist_ok=True)
    (work / 'e.tex').write_text(TEMPLATE % code, encoding='utf-8')
    try:
        r = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-no-shell-escape', 'e.tex'], cwd=work,
                           capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        return None
    if r.returncode != 0 or not (work / 'e.pdf').is_file():
        return None
    pdf = pypdfium2.PdfDocument(str(work / 'e.pdf'))
    try:
        image = pdf[0].render(scale=200 / 72).to_pil().convert('L')
    finally:
        pdf.close()
    box = ImageOps.invert(image).getbbox()
    if not box:
        return None
    pad = 8
    return image.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(image.width, box[2] + pad), min(image.height, box[3] + pad)))


def degrade(image, seed):
    """Like an old scanned exam: smaller, slightly turned, blurred, noisy, JPEG."""
    import io
    from PIL import Image, ImageFilter
    rng = random.Random(seed)
    small = image.resize((max(8, int(image.width * 0.55)), max(8, int(image.height * 0.55))), Image.LANCZOS)
    turned = small.rotate(0.8, resample=Image.BICUBIC, expand=True, fillcolor=255).filter(ImageFilter.GaussianBlur(0.6))
    px = turned.load()
    for y in range(turned.height):
        for x in range(turned.width):
            px[x, y] = max(0, min(255, px[x, y] + int(rng.gauss(0, 14))))
    buf = io.BytesIO()
    turned.save(buf, format='JPEG', quality=35)
    buf.seek(0)
    return Image.open(buf).convert('L')


TOKEN = re.compile(r'\\[A-Za-z]+|\\.|\S')


def tokens(latex):
    return TOKEN.findall(latex or '')


def similarity(a, b):
    x, y = tokens(a), tokens(b)
    if not x and not y:
        return 1.0
    prev = list(range(len(y) + 1))
    for i, tx in enumerate(x, 1):
        cur = [i]
        for j, ty in enumerate(y, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (tx != ty)))
        prev = cur
    return 1 - prev[-1] / max(len(x), len(y))


def ink_iou(a, b):
    """Intersection over union of the dark pixels, `b` scaled to the size of `a`."""
    from PIL import Image
    b = b.resize(a.size, Image.LANCZOS)
    pa, pb = a.load(), b.load()
    inter = union = 0
    for yy in range(a.height):
        for xx in range(a.width):
            da, db = pa[xx, yy] < 128, pb[xx, yy] < 128
            inter += da and db
            union += da or db
    return inter / union if union else 1.0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--engine', choices=sorted(RUNNERS), required=True)
    parser.add_argument('--engine-python', required=True, help='the interpreter that has the engine installed')
    parser.add_argument('--models', required=True, help='the folder of the engine\'s model files')
    parser.add_argument('--out', help='write the report here too')
    args = parser.parse_args()
    for tool in ('node', 'pdflatex'):
        if not shutil.which(tool):
            raise SystemExit('%s is needed' % tool)
    report = {'engine': args.engine, 'set': 'DesMou equation builder blocks (web/doctools.js DT_BLOCKS)', 'variants': {}}
    with tempfile.TemporaryDirectory(prefix='desmou-ocr-') as root:
        root = Path(root)
        truth, skipped = {}, []
        for k, (name, code) in enumerate(blocks()):
            image = typeset(code, root / 'tex' / str(k))
            if image is None:
                skipped.append(name)
                continue
            truth['%02d' % k] = (name, code, image)
        report['blocks'] = len(truth)
        report['not_typeset'] = skipped
        for variant in ('clean', 'scan'):
            folder = root / variant
            folder.mkdir()
            for key, (_name, _code, image) in truth.items():
                (degrade(image, int(key)) if variant == 'scan' else image).save(folder / (key + '.png'))
            run = subprocess.run([args.engine_python, '-I', '-c', RUNNERS[args.engine], args.models, str(folder)],
                                 capture_output=True, text=True, timeout=3600)
            if run.returncode != 0:
                raise SystemExit('the engine failed: ' + run.stderr[-2000:])
            res = json.loads(run.stdout.strip().splitlines()[-1])
            rows, times = [], []
            for key, (name, code, image) in truth.items():
                item = res['items'][key + '.png']
                pred = item['latex']
                times.append(item['ms'])
                back = typeset(pred, root / 'pred' / variant / key)
                rows.append({'block': name, 'truth': code, 'predicted': pred, 'exact': re.sub(r'\s+', '', pred) == re.sub(r'\s+', '', code),
                             'similarity': round(similarity(code, pred), 3), 'compiles': back is not None,
                             'visual': round(ink_iou(image, back), 3) if back is not None else 0.0, 'ms': item['ms']})
            times.sort()
            report['variants'][variant] = {
                'exact': sum(r['exact'] for r in rows), 'of': len(rows),
                'similarity_mean': round(statistics.mean(r['similarity'] for r in rows), 3),
                'compiles': sum(r['compiles'] for r in rows),
                'visual_mean': round(statistics.mean(r['visual'] for r in rows), 3),
                'visual_ge_0_9': sum(r['visual'] >= 0.9 for r in rows),
                'start_s': res['start_s'], 'ms_p50': times[len(times) // 2], 'ms_p95': times[min(len(times) - 1, int(len(times) * 0.95))],
                'peak_rss_mb': res['peak_rss_mb'], 'rows': rows}
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')
    summary = {v: {k: x for k, x in d.items() if k != 'rows'} for v, d in report['variants'].items()}
    print(json.dumps({'engine': report['engine'], 'blocks': report['blocks'], 'not_typeset': report['not_typeset'], **summary}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
