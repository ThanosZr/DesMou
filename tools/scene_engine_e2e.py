"""D440 (P0): the scene engine's libraries in DesMou's own page, under its content security policy as it is.

    python -m tools.scene_engine_e2e [--tarballs DIR]

The libraries are installed into the in-process server's temporary data root, from the three npm tarballs in DIR when
given (the ones checked by hand with the owner's yes), otherwise from registry.npmjs.org (the same press as Settings).
Chromium runs headless with a software renderer (ANGLE on SwiftShader, or on Mesa's llvmpipe where the browser picks it; the report names it),
so the times below are relative, never a claim about a real card. Checked: before the install /scene-lib/ says nothing is there and a module import fails; after it,
three.js, GLTFLoader, CSM and postprocessing load as ES modules from DesMou itself; a test scene builds with
`compileAsync` (instanced boxes and spheres with PBR materials, a shadow-casting sun, fog) and draws through
postprocessing's chain (bloom, tone mapping, SMAA with its lookup tables decoded to blob: images, vignette) with pixels neither black nor flat; the page's policy is
unchanged and reports no violation (each `securitypolicyviolation` event is recorded); no page error; nothing fetched
from elsewhere. Then Rapier (D441): the physics worker's response carries its own policy with 'wasm-unsafe-eval';
before the physics group is installed it answers «not-installed»; after it, Rapier loads in the worker and drives a car
twice, bit for bit the same; the page itself still cannot compile WebAssembly (refused by its own policy).
"""
import argparse
import io
import json
import tempfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js

WORKER_POLICY = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self' blob:; media-src 'self'; "
          "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")

SCENE = """async () => {
  const out = {}, t0 = performance.now();
  const THREE = await import('/scene-lib/three/build/three.module.js');
  const PP = await import('/scene-lib/postprocessing/build/index.js');
  const { GLTFLoader } = await import('/scene-lib/three/examples/jsm/loaders/GLTFLoader.js');
  const { CSM } = await import('/scene-lib/three/examples/jsm/csm/CSM.js');
  out.import_ms = Math.round(performance.now() - t0);
  out.revision = THREE.REVISION; out.addons = [typeof GLTFLoader, typeof CSM];
  const canvas = document.createElement('canvas'); canvas.width = 640; canvas.height = 360;
  canvas.id = 'engine-test'; document.body.append(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false });
  renderer.setSize(640, 360, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b1020); scene.fog = new THREE.FogExp2(0x0b1020, 0.012);
  const camera = new THREE.PerspectiveCamera(60, 640 / 360, 0.1, 500); camera.position.set(0, 6, 22); camera.lookAt(0, 2, 0);
  const sun = new THREE.DirectionalLight(0xffe0c0, 2.5); sun.position.set(30, 40, 20); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, far: 150 });
  scene.add(sun, new THREE.HemisphereLight(0x8090ff, 0x302020, 0.6));
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.MeshStandardMaterial({ color: 0x404048, roughness: 0.35, metalness: 0.0 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const boxes = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0xf8b8c6, roughness: 0.6 }), 1500);
  for (let i = 0; i < 1500; i++) { const a = i * 2.399963, r = 6 + (i % 97) * 0.7;
    p.set(Math.cos(a) * r, 0, Math.sin(a) * r); s.set(1 + (i % 5) * 0.3, 1 + (i % 11) * 0.9, 1 + (i % 3) * 0.4); p.y = s.y / 2;
    boxes.setMatrixAt(i, m.compose(p, q, s)); }
  boxes.castShadow = boxes.receiveShadow = true; scene.add(boxes);
  const lamps = new THREE.InstancedMesh(new THREE.SphereGeometry(0.3, 16, 8), new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xff40a0, emissiveIntensity: 6 }), 200);
  for (let i = 0; i < 200; i++) { p.set((i % 20 - 10) * 4, 5, Math.floor(i / 20) * -6); lamps.setMatrixAt(i, m.compose(p, q, s.set(1, 1, 1))); }
  scene.add(lamps);
  // SMAA's two lookup tables ship as data: URLs, which the page's img-src refuses; decoded here into blob: images (allowed)
  const blobImage = async (dataUrl) => { const bin = atob(dataUrl.slice(dataUrl.indexOf(',') + 1)), bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const url = URL.createObjectURL(new Blob([bytes], { type: 'image/png' })), img = new Image(); img.src = url; await img.decode(); URL.revokeObjectURL(url); return img; };
  const [search, area] = await Promise.all([blobImage(PP.SMAAEffect.searchImageDataURL), blobImage(PP.SMAAEffect.areaImageDataURL)]);
  const composer = new PP.EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType });
  composer.addPass(new PP.RenderPass(scene, camera));
  composer.addPass(new PP.EffectPass(camera, new PP.BloomEffect({ intensity: 1.2, luminanceThreshold: 0.8, mipmapBlur: true }),
    new PP.ToneMappingEffect({ mode: PP.ToneMappingMode.AGX }), new PP.SMAAEffect(search, area, PP.SMAAPreset.MEDIUM, PP.EdgeDetectionMode.COLOR), new PP.VignetteEffect()));
  const c0 = performance.now(); await renderer.compileAsync(scene, camera); out.compile_ms = Math.round(performance.now() - c0);
  const gl = renderer.getContext(); out.parallel = !!gl.getExtension('KHR_parallel_shader_compile');
  const f0 = performance.now(); composer.render(0.016); gl.finish(); out.first_frame_ms = Math.round(performance.now() - f0);
  const times = []; for (let i = 0; i < 20; i++) { const a = performance.now(); camera.position.x = Math.sin(i / 5) * 3; composer.render(0.016); gl.finish(); times.push(performance.now() - a); }
  times.sort((a, b) => a - b); out.frame_ms = { p50: +times[10].toFixed(1), p95: +times[18].toFixed(1) };
  renderer.info.autoReset = false; renderer.info.reset(); composer.render(0.016);
  out.programs = renderer.info.programs.length; out.calls = renderer.info.render.calls; out.triangles = renderer.info.render.triangles;
  const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const L = []; for (let y = 3; y < h; y += 9) for (let x = 3; x < w; x += 9) { const k = (y * w + x) * 4; L.push(0.2126 * px[k] + 0.7152 * px[k + 1] + 0.0722 * px[k + 2]); }
  const mean = L.reduce((a, b) => a + b, 0) / L.length; out.px = { mean: +mean.toFixed(1), sd: +Math.sqrt(L.reduce((a, b) => a + (b - mean) ** 2, 0) / L.length).toFixed(1) };
  out.renderer = (() => { const d = gl.getExtension('WEBGL_debug_renderer_info'); return d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'n/a'; })();
  composer.dispose(); renderer.dispose(); canvas.remove();
  return out; }"""


RB = """async () => {
  const { rbOpen } = await import('/scene/rb/three.js');
  const C = await import('/scene/rb/contract.js');
  const make = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; document.body.append(c); return c; };
  const conformance = await C.rbConformance(await rbOpen(make(320, 180)));
  const canvas = make(400, 240), rb = await rbOpen(canvas, { background: 0x101828, preserve: true });
  const sphere = rb.geometry({ shape: 'sphere', size: 0.8, detail: 24 }), plane = rb.geometry({ shape: 'plane', size: 60 });
  const I = () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  rb.node(plane, rb.material('pbr', { color: 0x505058, roughness: 0.4 }), I());
  const spheres = rb.instances(sphere, rb.material('pbr', { color: 0xf8b8c6, roughness: 0.3 }), 9), m = new Float32Array(16 * 9);
  for (let i = 0; i < 9; i++) { m.set(I(), 16 * i); m[16 * i + 12] = (i - 4) * 2; m[16 * i + 13] = 1; }
  rb.transforms(spheres, m, 0, 9);
  const glow = rb.instances(sphere, rb.material('emissive', { color: 0xff40a0, intensity: 8 }), 3), g = new Float32Array(48);
  for (let i = 0; i < 3; i++) { g.set(I(), 16 * i); g[16 * i + 12] = (i - 1) * 6; g[16 * i + 13] = 4; g[16 * i + 14] = -6; }
  rb.transforms(glow, g, 0, 3);
  const sun = rb.light({ type: 'sun', intensity: 2.5, shadow: true, shadowSize: 1024 }); rb.set(sun, 'direction', [-0.4, -1, -0.3]);
  rb.light({ type: 'ambient', intensity: 0.4 });
  const cam = rb.camera({ fov: 50, near: 0.1, far: 200 });
  rb.view(cam, new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 12, 1]));
  for (const k of ['bloom', 'tonemap', 'lens', 'smaa']) rb.pass(k, {});
  const { ms } = await rb.compile();
  rb.frame({ camera: cam }); rb.frame({ camera: cam });
  const stats = rb.stats();
  const gl = rb.gl(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const L = []; for (let y = 3; y < h; y += 7) for (let x = 3; x < w; x += 7) { const k = (y * w + x) * 4; L.push(0.2126 * px[k] + 0.7152 * px[k + 1] + 0.0722 * px[k + 2]); }
  const mean = L.reduce((a, b) => a + b, 0) / L.length, sd = Math.sqrt(L.reduce((a, b) => a + (b - mean) ** 2, 0) / L.length);
  const pick = rb.pick(200, 120), miss = rb.pick(5, 5);
  rb.dispose(); document.querySelectorAll('canvas').forEach((c) => c.remove());
  return { conformance, compile_ms: ms, stats, px: { mean: +mean.toFixed(1), sd: +sd.toFixed(1) }, spheres, pick, miss };
}"""

@contextmanager
def local_opener(folder):
    from desmou.scene_engine import PACKAGES
    files = {url: Path(folder) / url.rsplit('/', 1)[1] for _g, _s, url, _n, _i in PACKAGES.values()}

    @contextmanager
    def opener(url, timeout):
        yield io.BytesIO(files[url].read_bytes())
    yield opener


def run(browser, server):
    errors, foreign, violations = [], [], []
    context = browser.new_context(viewport={'width': 800, 'height': 500}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(60000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    response = page.goto(server.origin + '/#' + server.secret + ':en')
    require(response.headers.get('content-security-policy') == POLICY, 'the page\'s policy is as it was: %r' % response.headers.get('content-security-policy'))
    page.evaluate("() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push([e.violatedDirective, (e.blockedURI || '').slice(0, 60)])); }")
    wait_js(page, "() => typeof oceanMount === 'function'")
    out = {}
    # another URL than the real module's: a failed module fetch is kept in the page's module map, so importing the real URL
    # here would make the later import fail too (seen in CI's Chromium, D441); the engine itself asks /scene-lib/ first
    before = page.evaluate("async () => { const s = await (await fetch('/scene-lib/')).json(); let failed = false; try { await import('/scene-lib/three/build/three.module.js?before'); } catch { failed = true; } return { s, failed }; }")
    require(before == {'s': {'core': False, 'physics': False}, 'failed': True}, 'nothing there before the install: %r' % before)
    # D442: the worlds come from the backend, checked; the scene's only once its files are installed (D436)
    worlds = page.evaluate("async () => { const g = await fetch('/scene-world/globe'), s = await fetch('/scene-world/ocean-drive'); return { globe: g.status, kind: (await g.json()).world.kind, etag: !!g.headers.get('etag'), scene: s.status }; }")
    require(worlds == {'globe': 200, 'kind': 'globe', 'etag': True, 'scene': 404}, 'the worlds from the backend: %r' % worlds)
    out['worlds'] = worlds
    status = server.scene_engine.install(['core'])
    require(status['groups']['core']['installed'] and not status['groups']['physics']['installed'], 'core installed, physics not: %r' % status['groups'])
    out['core_bytes'] = status['groups']['core']['bytes']
    report = page.evaluate(SCENE)
    require(report['revision'] == '187' and report['addons'] == ['function', 'function'], 'three.js and its addons loaded: %r' % report)
    require(report['px']['mean'] > 5 and report['px']['sd'] > 3, 'a picture, neither black nor flat: %r' % report['px'])
    out.update(report)
    out['policy_violations'] = page.evaluate('() => window.__csp')
    # D441: the render-backend contract on the three.js backend, in DesMou's page: the same conformance run as on the
    # recording backend in Node, then a picture through it and a pick of a known instance
    rb = page.evaluate(RB)
    # D449: version 2: the sky's dome and light, the water, fog, a sky light from a geometry refused; D451: version 3: a colour table,
    # every pass of the contract switched off and on after compile (a frame drawn each time), a program's own parameter refused then,
    # more instances drawn than a set holds refused
    c = rb['conformance']
    order = ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'fxaa', 'lens']
    require(c['version'] == 3 and c['passes'] == order and c.get('lut') and c['badLut'] == 'bad-lut' and c['fixedAfter'] == 'unsupported'
            and c['switched'] == order and c['stats']['passesOn'] == order and c['badDrawn'] == 'bad-count', 'the contract\'s version 3 on three.js: %r' % c)
    require(rb['conformance']['version'] == 3 and rb['conformance']['refused'] == ['bad-param', 'unknown-param', 'unknown-material', 'bad-param']
            and rb['conformance']['badTransforms'] == 'bad-transforms' and rb['conformance']['badHandle'] == 'bad-handle'
            and rb['conformance']['badSource'] == 'bad-handle' and rb['conformance'].get('skyLight') and rb['conformance'].get('fog')
            and rb['conformance']['compiled'] and rb['conformance']['stats']['draws'] >= 4, 'the contract on three.js: %r' % rb['conformance'])
    require(rb['px']['mean'] > 5 and rb['px']['sd'] > 3, 'a picture through the backend: %r' % rb['px'])
    require(rb['pick'] == {'id': rb['spheres'], 'instance': 4} and rb['miss'] is None, 'the pick finds the middle instance: %r' % rb)
    out['rb_three'] = {'kinds': rb['conformance']['kinds'], 'passes': rb['conformance']['passes'], 'compile_ms': rb['compile_ms'],
                       'draws': rb['stats']['draws'], 'programs': rb['stats']['programs'], 'px': rb['px']}
    out['policy_violations'] += page.evaluate('() => window.__csp.slice()')
    # D441: Rapier in its worker, whose response alone allows 'wasm-unsafe-eval'; the page itself still cannot compile WebAssembly
    worker_csp = page.evaluate("async () => (await fetch('/scene/physics-worker.js')).headers.get('content-security-policy')")
    require(worker_csp == WORKER_POLICY, 'the worker\'s own policy: %r' % worker_csp)
    ask = "() => new Promise((ok) => { const w = new Worker('/scene/physics-worker.js', { type: 'module' }); w.onmessage = (e) => { ok(e.data); w.terminate(); }; w.onerror = (e) => ok({ type: 'worker-error', error: String(e.message) }); w.postMessage({ type: 'check' }); })"
    early = page.evaluate(ask)
    require(early == {'type': 'error', 'error': 'not-installed'}, 'without the physics group the worker says so: %r' % early)
    status = server.scene_engine.install(['physics'])
    require(status['groups']['physics']['installed'], 'physics installed: %r' % status['groups'])
    physics = page.evaluate(ask)
    require(physics.get('type') == 'checked' and physics['version'] == '0.21.0' and physics['same'] is True and physics['contact'] is True
            and physics['forward'] > 1, 'Rapier in its worker: two drives, bit for bit the same: %r' % physics)
    out['physics_worker'] = {k: physics[k] for k in ('version', 'instantiateMs', 'forward', 'height', 'same')}
    page.evaluate("() => { window.__csp.length = 0; }")
    refused = page.evaluate("async () => { try { await WebAssembly.compile(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0])); return 'compiled'; } catch (e) { return e.name; } }")
    require(refused != 'compiled', 'the page itself still cannot compile WebAssembly: %r' % refused)
    page.wait_for_timeout(200)
    page_violations = page.evaluate('() => window.__csp')
    require(page_violations and all(v[0].startswith('script-src') for v in page_violations), 'the page\'s refusal was its policy\'s: %r' % page_violations)
    out['page_wasm'] = {'refused': refused, 'directive': page_violations[0][0]}
    require(not errors, 'no page error: %r' % errors[:3])
    require(not foreign, 'nothing fetched from elsewhere: %r' % foreign[:3])
    context.close()
    return out


def main(argv=None):
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tarballs', help='a folder with the three checked npm tarballs (else they are fetched)')
    args = parser.parse_args(argv)
    if not chromium():
        print(json.dumps({'scene_engine_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option'}))
        return 0
    with tempfile.TemporaryDirectory(prefix='desmou-engine-e2e-') as root, sync_playwright() as pw, running_server(Path(root).resolve()) as server:
        if args.tarballs:
            with local_opener(args.tarballs) as opener:
                server.scene_engine.opener = opener
        browser = launch_engine(pw, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        try:
            report = run(browser, server)
        finally:
            browser.close()
    violations = report.get('policy_violations')
    print(json.dumps({'scene_engine_e2e': 'passed' if not violations else 'passed with policy violations', 'renderer': 'ANGLE on SwiftShader (software)', **report}, ensure_ascii=False))
    return 0 if not violations else 1


if __name__ == '__main__':
    raise SystemExit(main())
