"""D429 acceptance of the Ocean Drive engine's light (web/ocean.js) in a real Chromium, headless, offline, on its software renderer.

    python -m tools.ocean_e2e

Chromium is started with ANGLE on SwiftShader (no graphics card on a CI runner, nor here), so WebGL2 and half-float targets are those of the
software renderer. In DesMou's own page the test mounts the engine on a box with the probe skipped and checks: the five programs of the HDR
image build (the scene, the accumulation, bloom down and up, the image) and none fell back to the single pass; a still picture (the clock
fixed) refines over its frames, its pixels neither black nor flat; the moving scene keeps drawing with the accumulation clamped to a moving
weight; `hdr: false` keeps the single pass of D428; no page error, nothing fetched from elsewhere. Not checked here: the look on a real card
(the owner's), its frame times (a software renderer says nothing about them).
"""
import json
import struct
import tempfile
import zlib
from pathlib import Path

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js  # page.wait_for_function polls by eval, which the page's policy refuses



def png(w, h, rgba):
    """A small RGBA PNG made here (no image library): the stand-in of a texture."""
    raw = b''.join(b'\0' + bytes(rgba) * w for _ in range(h))
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def hdr(w, h):
    """A small Radiance picture: a dim night with one lamp far past a half float (it must be clipped, not spread)."""
    pixels = bytearray()
    for k in range(w * h):
        pixels += bytes([255, 255, 255, 160]) if k == 0 else bytes([40, 60, 120, 124])
    return b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (h, w) + bytes(pixels)


# Stand-ins of the seven installed files the engine reads (D432), put in the in-process server's verified reads, so the browser
# fetches them from /scene-assets/ as it would the real ones, with no network.
STANDINS = {'asphalt_02_diff_1k.jpg': png(8, 8, (70, 70, 72, 255)), 'asphalt_02_nor_gl_1k.jpg': png(8, 8, (128, 128, 255, 255)),
            'asphalt_02_arm_1k.jpg': png(8, 8, (255, 150, 0, 255)), 'beige_wall_001_diff_2k.jpg': png(8, 8, (160, 140, 120, 255)),
            'beige_wall_001_nor_gl_2k.jpg': png(8, 8, (128, 128, 255, 255)), 'beige_wall_001_arm_2k.jpg': png(8, 8, (255, 220, 0, 255)),
            'blue_lagoon_night_2k.hdr': hdr(16, 8)}

# The canvas's pixels right after a frame (the drawing buffer is not kept past the task): mean and spread of the luminance, on a grid.
PIXELS = """(o) => { const gl = o.canvas.getContext('webgl2'), w = o.canvas.width, h = o.canvas.height, px = new Uint8Array(w * h * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const L = []; for (let y = 2; y < h; y += 7) for (let x = 2; x < w; x += 7) { const i = (y * w + x) * 4; L.push(0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]); }
  const m = L.reduce((a, b) => a + b, 0) / L.length, sd = Math.sqrt(L.reduce((a, b) => a + (b - m) * (b - m), 0) / L.length);
  return { mean: +m.toFixed(1), sd: +sd.toFixed(1), samples: L.length }; }"""


def run(browser, server):
    from urllib.parse import urlsplit
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 640, 'height': 400}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(30000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':en')
    wait_js(page, "() => typeof oceanMount === 'function'")
    page.evaluate('() => { window.__px = ' + PIXELS + '; }')  # defined once (a function the evaluation returned would be called)
    # the canvas fills its box (the page's own rule for it is scoped to the hero and the startup picture; its policy refuses an inline <style>)
    page.evaluate("() => { window.__fill = (o) => { o.canvas.style.display = 'block'; o.canvas.style.width = '100%'; o.canvas.style.height = '100%'; return o; }; }")
    out = {}
    # 0. D435: the mount asks the card nothing about its build (the page goes on loading while a driver translates the shaders: on
    # Windows that took longer than DesMou's 20 s start); the canvas stays hidden until its first frame, which comes by itself.
    quick = page.evaluate("""() => { const box = document.createElement('div'); box.id = 'ocean-quick'; box.style.cssText = 'position:fixed;left:0;top:0;width:320px;height:180px;z-index:99999';
      document.body.append(box);
      const proto = WebGL2RenderingContext.prototype, real = proto.getProgramParameter, realSh = proto.getShaderParameter; let asked = 0;
      proto.getProgramParameter = function (p, n) { if (n === this.LINK_STATUS) asked++; return real.call(this, p, n); };
      proto.getShaderParameter = function (s, n) { if (n === this.COMPILE_STATUS) asked++; return realSh.call(this, s, n); };
      const t0 = performance.now(), o = oceanMount(box, { probe: false, tier: 4, onReady: () => { window.__quickReady = true; } }), ms = performance.now() - t0;
      proto.getProgramParameter = real; proto.getShaderParameter = realSh;
      window.__quick = window.__fill(o);
      return { asked, ms, info: o.info(), hidden: o.canvas.style.visibility }; }""")
    require(quick['asked'] == 0 and quick['info']['building'] is True and quick['hidden'] == 'hidden',
            'the mount returned without waiting for the build, its canvas hidden: %r' % quick)
    wait_js(page, "() => window.__quickReady === true && window.__quick.info().frame >= 1 && !window.__quick.info().building", timeout=60000)
    built = page.evaluate("() => { const o = window.__quick; const r = { info: o.info(), shown: o.canvas.style.visibility }; o.stop(); o.stop(); o.pause(false); r.removed = !o.canvas.isConnected; document.getElementById('ocean-quick').remove(); return r; }")
    require(built['removed'], 'stopping twice must detach the canvas permanently')
    require(built['shown'] == '' and built['info']['hdr'] is True and isinstance(built['info']['buildMs'], int), 'built in the background, then shown: %r' % built)
    out['background_build'] = {'mount_ms': round(quick['ms'], 1), 'build_ms': built['info']['buildMs'], 'parallel_extension': built['info']['parallel']}
    # 1. A still picture: the clock fixed, the probe skipped; the HDR passes build and the frames refine it.
    still = page.evaluate("""() => { const px = window.__px;
      const box = document.createElement('div'); box.id = 'ocean-test'; box.style.cssText = 'position:fixed;left:0;top:0;width:480px;height:270px;z-index:99999';
      document.body.append(box);
      const o = oceanMount(box, { time: 20, probe: false, tier: 3 }); if (!o) return { err: oceanMount.lastError || 'null' }; window.__fill(o);
      window.__ocean = o; const first = (o.render(), px(o));
      for (let i = 0; i < 11; i++) o.render();
      return { info: o.info(), first, last: px(o), hdrError: oceanMount.hdrError || null }; }""")
    require('err' not in still, 'the engine mounted: %r' % still)
    require(still['info']['hdr'] is True and still['hdrError'] is None, 'the HDR programs built and none fell back: %r' % still)
    require(still['info']['passes'] >= 6 and still['info']['accumulated'] >= 12, 'the passes ran and the frames accumulated: %r' % still['info'])
    require(still['last']['mean'] > 8 and still['last']['sd'] > 6, 'a picture, neither black nor flat: %r' % still['last'])
    out['still'] = {'hdr': True, 'passes': still['info']['passes'], 'frames': still['info']['accumulated'], 'size': [still['info']['w'], still['info']['h']],
                    'first': still['first'], 'last': still['last']}
    page.evaluate("() => { window.__ocean.stop(); document.getElementById('ocean-test').remove(); }")
    # 2. The moving scene: its own clock, drawn by the page's frames; it keeps drawing and its accumulation is a moving one.
    page.evaluate("""() => { const box = document.createElement('div'); box.id = 'ocean-move'; box.style.cssText = 'position:fixed;left:0;top:0;width:320px;height:180px;z-index:99999';
      document.body.append(box); window.__move = window.__fill(oceanMount(box, { probe: false, tier: 4 })); }""")
    wait_js(page, "() => window.__move && window.__move.info().frame >= 6", timeout=60000)
    moving = page.evaluate("() => { window.__move.render(); return { info: window.__move.info(), px: window.__px(window.__move) }; }")
    require(moving['info']['hdr'] is True and moving['px']['mean'] > 8, 'the moving scene draws in HDR: %r' % moving)
    out['moving'] = {'frames': moving['info']['frame'], 'px': moving['px'], 'assets': moving['info']['assets']}
    page.evaluate("() => { window.__move.stop(); document.getElementById('ocean-move').remove(); }")
    require(moving['info']['assets'] == 'missing', 'not installed: the scene stays procedural: %r' % moving['info'])
    # 2b. The installed assets (D432): read from DesMou itself, decoded (the HDRI clipped), bound; the picture neither black, flat nor broken.
    server.scene_assets._read.update(STANDINS)
    server.scene_assets.installed = lambda: True  # the index says so too (the stand-ins are not on the disk)
    withassets = page.evaluate("""() => { const box = document.createElement('div'); box.id = 'ocean-test'; box.style.cssText = 'position:fixed;left:0;top:0;width:480px;height:270px;z-index:99999';
      document.body.append(box); window.__as = window.__fill(oceanMount(box, { time: 20, probe: false, tier: 3 })); return window.__as.info().assets; }""")
    require(withassets == 'loading', 'asked for the installed assets: %r' % withassets)
    wait_js(page, "() => window.__as.info().assets !== 'loading'", timeout=30000)
    tex = page.evaluate("() => { const o = window.__as; for (let i = 0; i < 12; i++) o.render(); return { info: o.info(), px: window.__px(o) }; }")
    require(tex['info']['assets'] == 'ready' and tex['info']['hdr'] is True, 'the assets were read and bound: %r' % tex['info'])
    require(tex['px']['mean'] > 8 and tex['px']['sd'] > 6 and tex['px']['mean'] < 200, 'a picture with them, neither black, flat nor blown out: %r' % tex['px'])
    out['assets'] = {'state': 'ready', 'px': tex['px'], 'fetched': sorted(STANDINS)}
    page.evaluate("() => { window.__as.stop(); document.getElementById('ocean-test').remove(); }")
    # 3. hdr: false keeps D428's single pass.
    single = page.evaluate("""() => { const px = window.__px; const box = document.createElement('div'); box.id = 'ocean-single'; box.style.cssText = 'position:fixed;left:0;top:0;width:320px;height:180px';
      document.body.append(box); const o = window.__fill(oceanMount(box, { time: 20, probe: false, tier: 4, hdr: false })); o.render();
      const r = { info: o.info(), px: px(o) }; o.stop(); box.remove(); return r; }""")
    require(single['info']['hdr'] is False and single['info']['passes'] == 1 and single['px']['mean'] > 8, 'the single pass of D428: %r' % single)
    out['single_pass'] = single['px']
    require(not errors, 'no page error: %r' % errors[:3])
    require(not foreign, 'nothing fetched from elsewhere: %r' % foreign[:3])
    context.close()
    return out


def main():
    from playwright.sync_api import sync_playwright
    if not chromium():
        print(json.dumps({'ocean_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option; the other engines draw the picture (D390)'}))
        return 0
    with tempfile.TemporaryDirectory(prefix='desmou-ocean-e2e-') as root, sync_playwright() as pw, running_server(Path(root).resolve()) as server:
        browser = launch_engine(pw, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        try:
            report = run(browser, server)
        finally:
            browser.close()
    print(json.dumps({'ocean_e2e': 'passed', 'renderer': 'ANGLE on SwiftShader (software)', 'network': 'none', **report}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
