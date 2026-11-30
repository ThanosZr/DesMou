"""Developer-only (USER D222): the Navigator's optional models measured on the Greek corpora.

For each model: installed through DesMou's own installer (desmou.navigator_model.install: every
file checked against its pins before anything is written; the pins of MODELS, or of a pins file
written by tools/navigator_model_pin.py from the Hub's metadata when MODELS has none yet), then
a real DesMou server is started on a temporary data root with that model chosen, and
tools/navigator_corpus.js answers the corpora through it (the page's own code, the model's
answers from the server). Reported per model: download size, install time, the first targets'
embedding time, the ranking time p50/p95/max, the server process's peak RSS, and the success
rate of each corpus with the rules only and with the model at every floor of FLOORS; the floor is
chosen on the development corpora (the main corpus, held-out set 1 and the semantic development
set of paraphrases and requests outside DesMou) and held-out set 2 is reported at that floor only.
At a floor, an answer by meaning replaces the rules' fallback; under a weak answer of the rules
the model's "maybe you mean" is shown (helpful where the rules were wrong and it is right, noise
where it is wrong). The floor maximises: right answers + helpful suggestions - noise / 2. Needs onnxruntime, tokenizers, numpy and Node, and huggingface.co.

    python -m tools.navigator_model_eval --root DIR [--pins pins.json] --models e5-small --out eval.json
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
DEV = ['fixtures/navigator_greek_corpus.json', 'fixtures/navigator_greek_heldout.json', 'fixtures/navigator_semantic_dev.json']
HELDOUT = ['fixtures/navigator_greek_heldout_2.json']
FLOORS = [0.0, 0.70, 0.75, 0.78, 0.80, 0.82, 0.84, 0.86, 0.88, 0.90]


def rss_peak_mb():
    try:
        import resource
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)  # Linux: KiB
    except (ImportError, AttributeError):
        return None


def harness(server, corpus, model_on):
    cmd = ['node', str(ROOT / 'tools' / 'navigator_corpus.js'), '--corpus', str(ROOT / corpus), '--json', '--items']
    if model_on:
        cmd += ['--server', server.origin, '--session', server.secret, '--floor', '0']
    run = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', timeout=1800)
    if run.returncode:
        raise RuntimeError(run.stderr[-3000:])
    return json.loads(run.stdout)


def at_floor(rules, model, floor):
    """Per item: the model's answer when it answered at or above the floor, else the rules'."""
    good = 0
    for r, m in zip(rules['items'], model['items']):
        use_model = m.get('semantic_score') is not None and m['semantic_score'] >= floor
        good += (m['ok'] if use_model else r['ok'])
    return good


def suggestions(rules, model, floor):
    """The model's "maybe you mean" under weak answers of the rules, at a floor."""
    shown = helped = noise = 0
    for r, m in zip(rules['items'], model['items']):
        if m.get('suggest_score') is None or m['suggest_score'] < floor:
            continue
        shown += 1
        helped += bool(m['suggest_ok'] and not r['ok'])
        noise += not m['suggest_ok']
    return {'shown': shown, 'helped': helped, 'noise': noise}


def objective(corpora, names, floor):
    good = sum(at_floor(corpora[c]['rules_items'], corpora[c]['model_items'], floor) for c in names)
    sug = [suggestions(corpora[c]['rules_items'], corpora[c]['model_items'], floor) for c in names]
    return good + sum(x['helped'] for x in sug) - sum(x['noise'] for x in sug) / 2


def measure(model, root, pins):
    from desmou import navigator_model as nm
    if pins and model in pins and model in nm.MODELS and not nm.pinned(nm.MODELS[model]):
        p = pins[model]
        nm.MODELS[model] = {**nm.MODELS[model], 'revision': p['revision'], 'files': {k: tuple(v) for k, v in p['files'].items()}}
        source = 'pins of this run, from the Hub metadata'
    else:
        source = 'pins recorded in MODELS'
    if pins and model in pins and model in nm.MODELS and nm.pinned(nm.MODELS[model]):
        same = pins[model]['revision'] == nm.MODELS[model]['revision'] and {k: list(v) for k, v in nm.MODELS[model]['files'].items()} == pins[model]['files']
    else:
        same = None
    spec = nm.models()[model]  # the MOCK model too, with DESMOU_NAVIGATOR_FAKE_MODEL=1 (a dry run of this tool)
    if spec.get('fake'):
        source = 'MOCK model: no pins, no download'
    out = {'model': model, 'pins_source': source, 'pins_match_hub_now': same, 'bytes': nm.download_bytes(spec)}
    start = time.perf_counter()
    if not nm.installed(model, root):
        nm.install(model, root)
    out['install_s'] = round(time.perf_counter() - start, 1)
    from desmou.api.server import Server
    server = Server(str(root))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        server.navigator_models.select(model)
        start = time.perf_counter()
        server.navigator_models._ready()
        out['load_s'] = round(time.perf_counter() - start, 2)
        corpora = {}
        for corpus in DEV + HELDOUT:
            rules = harness(server, corpus, False)
            with_model = harness(server, corpus, True)
            corpora[corpus] = {'n': rules['n'], 'rules': rules['ok'], 'rules_items': rules, 'model_items': with_model,
                               'targets_ms': with_model.get('targets_ms'), 'rank_ms': with_model.get('rank_ms')}
        dev = {f: objective(corpora, DEV, f) for f in FLOORS}
        floor = max(FLOORS, key=lambda f: (dev[f], f))
        out['floor_chosen_on_dev'] = floor
        out['dev_objective_by_floor'] = {str(f): dev[f] for f in FLOORS}
        out['semantic_dev_by_floor'] = {str(f): at_floor(corpora[DEV[2]]['rules_items'], corpora[DEV[2]]['model_items'], f) for f in FLOORS}
        out['corpora'] = {c: {'n': v['n'], 'rules': v['rules'], 'with_model_at_floor': at_floor(v['rules_items'], v['model_items'], floor),
                              'answered_by_model': sum(1 for m in v['model_items']['items'] if (m.get('semantic_score') or -1) >= floor),
                              'suggestions': suggestions(v['rules_items'], v['model_items'], floor),
                              'rank_ms': v['rank_ms'], 'targets_ms': v['targets_ms']} for c, v in corpora.items()}
        # The development set's answers in full (it is development data); held-out set 2 only in numbers.
        out['semantic_dev_items'] = [{'q': m['q'], 'rules_ok': r['ok'], 'ok': m['ok'], 'score': m['semantic_score'], 'suggest': m['suggest_score']}
                                     for r, m in zip(corpora[DEV[2]]['rules_items']['items'], corpora[DEV[2]]['model_items']['items'])]
        out['rss_peak_mb'] = rss_peak_mb()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        server.scheduler.close()
        server.navigator_models.close()
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', required=True)
    parser.add_argument('--pins')
    parser.add_argument('--models', default='e5-small')
    parser.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    pins = json.loads(Path(args.pins).read_text(encoding='utf-8')) if args.pins else None
    results = []
    for model in args.models.split(','):
        # One process per model, so that the peak RSS is that model's.
        if len(args.models.split(',')) > 1:
            run = subprocess.run([sys.executable, '-m', 'tools.navigator_model_eval', '--root', args.root, '--models', model,
                                  '--out', args.out + '.' + model] + (['--pins', args.pins] if args.pins else []),
                                 cwd=ROOT, text=True, timeout=3600)
            if run.returncode:
                raise SystemExit(run.returncode)
            results += json.loads(Path(args.out + '.' + model).read_text(encoding='utf-8'))
            continue
        results.append(measure(model, Path(args.root), pins))
    Path(args.out).write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(results, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    os.environ.setdefault('PYTHONUTF8', '1')
    raise SystemExit(main())
