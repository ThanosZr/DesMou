"""What the home hero costs the computer while it is on screen (D390, OPT-061): CPU seconds of every browser process over a window, by CDP.

    python -m tools.hero_cost [--variant default|static|reduced|only-sky|only-city|only-street] [--repeat 3] [--window 10] [--tree DIR]

`--tree DIR` measures another copy of the program (for the comparison with the canvas sky of an earlier commit: `git archive <commit> | tar -x -C DIR`,
then `python -m tools.hero_cost --tree DIR`); the page is the same, the window and the viewport are the same. Chromium only (the numbers come from the
DevTools protocol's SystemInfo.getProcessInfo and Performance.getMetrics); where it is another engine the tool says so and measures nothing.
The figures are relative: headless Chromium draws in software here, so a computer with a GPU spends differently. No claim is made for other machines.
"""
import argparse
import json
import os
import statistics
import sys
import tempfile
from pathlib import Path


def sample(tree, variant, window, width=1280, height=800, settle=7.0):
    """One run: a fresh browser, the home, `settle` seconds for the fades and the first paint, then `window` seconds of CPU of every process."""
    os.chdir(tree)
    sys.path.insert(0, str(tree))
    from tools.browser_e2e import running_server, tool
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='desmou-hero-cost-') as root, sync_playwright() as pw, running_server(Path(root).resolve()) as server:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={'width': width, 'height': height}, reduced_motion='reduce' if variant == 'reduced' else 'no-preference')
            page = context.new_page()
            page.goto(server.origin + '/#' + server.secret + ':en')
            page.wait_for_selector('.hero-card')
            if variant == 'static':
                tool(page, '#static').click()
            page.wait_for_timeout(int(settle * 1000))
            if variant.startswith('only-'):  # one layer alone: what each of the three costs
                page.evaluate("k=>{for(const i of document.querySelectorAll('.sky-layer'))if(!i.currentSrc.includes('hero-miami-'+k+'.svg'))i.remove()}", variant[5:])
                page.wait_for_timeout(1500)
            page_cdp = context.new_cdp_session(page)
            page_cdp.send('Performance.enable')
            browser_cdp = browser.new_browser_cdp_session()

            def processes():
                out = {}
                for p in browser_cdp.send('SystemInfo.getProcessInfo')['processInfo']:
                    out[p['type']] = out.get(p['type'], 0.0) + p['cpuTime']
                return out

            def metrics():
                return {m['name']: m['value'] for m in page_cdp.send('Performance.getMetrics')['metrics']}
            m0, p0 = metrics(), processes()
            page.wait_for_timeout(int(window * 1000))
            m1, p1 = metrics(), processes()
            dom = page.evaluate("()=>({layers:document.querySelectorAll('.sky-layer').length,canvas:document.querySelectorAll('canvas.sky-clouds').length})")
            cpu = {k: round(p1.get(k, 0.0) - p0.get(k, 0.0), 3) for k in sorted(p1)}
            return {'variant': variant, 'window_s': window, 'dom': dom, 'cpu_s': cpu, 'cpu_total_s': round(sum(cpu.values()), 3),
                    'page_task_s': round(m1['TaskDuration'] - m0['TaskDuration'], 4), 'page_script_s': round(m1['ScriptDuration'] - m0['ScriptDuration'], 4)}
        finally:
            browser.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--variant', default='default', choices=('default', 'static', 'reduced', 'only-sky', 'only-city', 'only-street'))
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--window', type=float, default=10.0)
    parser.add_argument('--tree', default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args(argv)
    from tools.e2e_engine import chromium
    if not chromium():
        print(json.dumps({'hero_cost': 'skipped', 'reason': 'Chromium only (DevTools protocol)'}))
        return 0
    runs = []
    for _ in range(args.repeat):
        # each run in a process of its own: the tree's modules and the working folder are the tree's
        import subprocess
        out = subprocess.run([sys.executable, '-c', 'import json,sys;sys.path.insert(0,%r);from tools.hero_cost import sample;print(json.dumps(sample(%r,%r,%r)))'
                              % (str(Path(__file__).resolve().parents[1]), args.tree, args.variant, args.window)], capture_output=True, text=True, timeout=300)
        if out.returncode:
            print(out.stderr[-800:], file=sys.stderr)
            return 1
        runs.append(json.loads(out.stdout.strip().splitlines()[-1]))
    totals = [r['cpu_total_s'] for r in runs]
    print(json.dumps({'tree': args.tree, 'variant': args.variant, 'window_s': args.window, 'runs': runs, 'cpu_total_s': totals,
                      'median_cpu_total_s': statistics.median(totals), 'cpu_percent_of_one_core': round(statistics.median(totals) / args.window * 100)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
