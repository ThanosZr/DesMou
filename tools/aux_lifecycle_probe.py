"""OPT-030 control arm: Chromium's own cost of a separate window, apart from DesMou's views.

The window soak (`tools.window_soak`) opens separate windows by detaching views, moves the
views into them and back, and closes them. This probe keeps the same session state (the
same N course views open in the main window, never moved) and only opens empty separate
windows the way the product does: a trusted click runs `window.open('/viewhost.html')`, the
page pings the main workspace, and the main workspace closes it because no view is waiting
for it (`desmouAuxReady` without a host). So each cycle is window creation, the document and
its six sub-resources, the ping, and the close; no panel moves, no attach and no listeners.

Samples use the soak's settled snapshot (GC, critical pressure purge, per-role PSS and, with
--memory-infra, Chromium memory dumps) at the soak's sample points, and the report has the
soak's `long_trend`, so the per-window slopes compare directly with a soak cell of the same
window count. The test-only button is created over DevTools; nothing is added to the product.

`--renders N` (iteration 10) also runs the workspace's full `render()` N times per cycle
(the product cycle renders the main workspace about three times per window: detach, attach,
return); with `--windows 0` no window is opened, so the cycle is the renders alone.
`--hold-ms N` keeps each empty window open N ms with a bare section and an empty panel
element in it (no DesMou docking code, no view, no head), the way a product window stays
open during a cycle, before the probe closes it.
"""
import argparse
import json
import platform
import time

from tools.docking_e2e import distribution
from tools.synthetic_cache import offline_public_sources
from tools.window_soak import (ARMS, RENDERED_JS, Failure, Session, arm_effective, fresh_server, long_trend,
                               open_views, sample_points, settled_snapshot)

BUTTON_JS = '''()=>{
    const b=document.createElement("button"); b.id="probe-open"; b.textContent="probe";
    b.style.cssText="position:fixed;right:4px;bottom:4px;z-index:99999";
    window.__probeOpened=0; window.__probeBlocked=0;
    b.onclick=()=>{const w=window.open("/viewhost.html","probe-"+crypto.randomUUID().slice(0,8),
        "popup,left=120,top=120,width=900,height=700"); if(w) window.__probeOpened++; else window.__probeBlocked++;};
    document.body.append(b);}'''


HOLD_JS = '''(ms)=>{window.__probeHeld=0;
    globalThis.desmouAuxReady=function(w){
        try{const d=w.document,s=d.createElement("section"),p=d.createElement("div");s.className="dock-group dock-window";p.className="panel";s.append(p);d.getElementById("aux-root").replaceChildren(s);}catch{}
        setTimeout(()=>{try{w.close()}catch{} window.__probeHeld++;},ms);};}'''


def run(pw, server, refs, windows, views, cycles, memory_infra, arm='default', renders=0, hold_ms=0):
    s = Session(pw, server, 'headed', ARMS[arm], memory_infra)
    try:
        ids = open_views(s, refs, views, 'courses')
        s.poll(RENDERED_JS, None, 30, 'first view rendered')
        s.page.evaluate(BUTTON_JS)
        if hold_ms:
            s.page.evaluate(HOLD_JS, hold_ms)
        samples, cycle_ms = [settled_snapshot(s, ids, 'cycle 0')], []
        sample_at = sample_points(cycles)
        for n in range(1, cycles + 1):
            t0 = time.perf_counter()
            for _ in range(windows):
                s.page.bring_to_front()
                s.page.locator('#probe-open').click()
            if renders:
                s.page.evaluate('k=>{for(let i=0;i<k;i++)render()}', renders)
            deadline = time.monotonic() + 20 + hold_ms / 1000
            while s.page.evaluate('()=>window.__probeOpened') < n * windows or len(s.context.pages) != 1:
                if time.monotonic() > deadline:
                    raise Failure('cycle %d: empty windows not opened and closed (blocked %d)'
                                  % (n, s.page.evaluate('()=>window.__probeBlocked')))
                s.page.wait_for_timeout(10)
            cycle_ms.append((time.perf_counter() - t0) * 1000)
            if n in sample_at:
                samples.append(settled_snapshot(s, ids, 'cycle %d' % n))
        if s.errors or s.foreign:
            raise Failure('page errors %r / foreign requests %r' % (s.errors[:3], s.foreign[:3]))
        return {'cell': '%dx%d' % (windows, views), 'arm': 'empty_windows' if windows else 'renders_only', 'renders_per_cycle': renders, 'hold_ms': hold_ms,
                'switch_arm': arm,
                'arm_effective': arm_effective(arm, samples), 'cycles': cycles,
                'browser_version': s.browser.version, 'windows_opened': s.page.evaluate('()=>window.__probeOpened'),
                'blocked': s.page.evaluate('()=>window.__probeBlocked'), 'cycle_ms': distribution(cycle_ms),
                'long_trend': long_trend(samples), 'samples': samples}
    finally:
        s.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--windows', type=int, default=4, choices=(0, 1, 2, 4))
    parser.add_argument('--views', type=int, default=8, choices=(1, 4, 8))
    parser.add_argument('--cycles', type=int, default=300)
    parser.add_argument('--memory-infra', action='store_true')
    parser.add_argument('--arm', choices=sorted(ARMS), default='default', help='test-only Chromium switches (tools.window_soak)')
    parser.add_argument('--renders', type=int, default=0, help='full workspace render() calls per cycle (0-100)')
    parser.add_argument('--hold-ms', type=int, default=0, help='keep each empty window open this long (0-5000 ms)')
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    if not 1 <= args.cycles <= 1000:
        parser.error('cycles out of range')
    if not 0 <= args.renders <= 100 or (args.windows == 0 and not args.renders):
        parser.error('renders out of range (0-100; at least 1 without windows)')
    if not 0 <= args.hold_ms <= 5000:
        parser.error('hold-ms out of range')
    from playwright.sync_api import sync_playwright
    started = time.perf_counter()
    with offline_public_sources(), sync_playwright() as pw, fresh_server() as (server, refs):
        cell = run(pw, server, refs, args.windows, args.views, args.cycles, args.memory_infra, args.arm, args.renders, args.hold_ms)
    cell['wall_s'] = round(time.perf_counter() - started, 1)
    effective = cell['arm_effective'] is not False  # an ignored arm is reported with its data, exit 1
    report = {'aux_lifecycle_probe': 'passed' if effective else 'failed: test-only arm had no effect on the process roles',
              'platform': platform.platform(), 'python': platform.python_version(), 'cells': [cell]}
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as out:
            json.dump(report, out)
    print(json.dumps({k: v for k, v in cell.items() if k != 'samples'}))
    return 0 if effective else 1


if __name__ == '__main__':
    raise SystemExit(main())
