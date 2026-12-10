// D443: the Navigator's globe and the scene engine's core, in Node, on the recording backend (no browser, no GPU).
// The layout (bands, separation, stability, centroids, arcs, the ring, the camera and its projection), the core (parts checked,
// one compile, frames only when asked, a failure reported as one of four reasons, everything disposed), the globe's parts
// (one instanced set per kind made once at its capacity, redrawn only when the graph changes, picks mapped back to items) and
// the page's graph (web/globe.js: anchors per kind, the Navigator itself left out, windows numbered, the recent places closed,
// reachable and once each).
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const { pathToFileURL } = require('node:url');

let checks = 0;
const ok = (value, label) => { assert.ok(value, label); checks++; };
const eq = (a, b, label) => { assert.deepEqual(a, b, label); checks++; };
const near = (a, b, eps, label) => { assert.ok(Math.abs(a - b) <= eps, label + ': ' + a + ' vs ' + b); checks++; };

const WEB = path.join(__dirname, '..', 'web');

function copyScene() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'desmou-globe-'));
  for (const rel of ['core.js', 'globe.js', 'parts/globe-layout.js', 'parts/globe-parts.js', 'rb/contract.js', 'rb/record.js']) {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.copyFileSync(path.join(WEB, 'scene', rel), path.join(dir, rel));
  }
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type": "module"}\n');
  return dir;
}

async function main() {
  const dir = copyScene();
  try {
    const L = await import(pathToFileURL(path.join(dir, 'parts', 'globe-layout.js')).href);
    const P = await import(pathToFileURL(path.join(dir, 'parts', 'globe-parts.js')).href);
    const C = await import(pathToFileURL(path.join(dir, 'core.js')).href);
    const G = await import(pathToFileURL(path.join(dir, 'globe.js')).href);
    const { rbOpen } = await import(pathToFileURL(path.join(dir, 'rb', 'record.js')).href);
    const world = JSON.parse(fs.readFileSync(path.join(WEB, 'scene', 'worlds', 'globe.json'), 'utf8'));
    const len = (p) => Math.hypot(p[0], p[1], p[2]);
    const angle = (a, b) => Math.acos(Math.max(-1, Math.min(1, (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / (len(a) * len(b))))) * 180 / Math.PI;
    const lat = (p) => Math.asin(p[1] / len(p)) * 180 / Math.PI;

    // ---- the layout
    eq(L.globeHash('course:1'), L.globeHash('course:1'), 'the hash is stable');
    ok(L.globeHash('course:1') !== L.globeHash('course:2'), 'and tells keys apart');
    const anchors = [];
    for (let i = 0; i < 14; i++) anchors.push({ key: 'course:c' + i, kind: 'course', label: 'Course ' + i });
    anchors.push({ key: 'person:p1', kind: 'person', label: 'Μαρία' }, { key: 'tool:planner', kind: 'tool', label: 'Planner' },
                 { key: 'tool:docs', kind: 'tool', label: 'Docs' }, { key: 'window:w1', kind: 'window', label: 'Window 1' },
                 { key: 'bad', kind: 'planet' }, { key: 'course:c1', kind: 'course', label: 'again' }, null);
    const laid = L.globeAnchors(anchors);
    eq(laid.length, 18, 'unknown kinds, repeated keys and nulls are dropped');
    eq(laid.map((a) => a.key), laid.map((a) => a.key).slice().sort(), 'in key order');
    eq(L.globeAnchors([{ key: 'course:x', kind: 'course', label: 'X', open: { kind: 'course', ref: 'x' } }])[0].open, { kind: 'course', ref: 'x' }, 'an anchor keeps where it leads');
    for (const a of laid) {
      near(len(a.pos), 1, 1e-9, 'on the unit sphere ' + a.key);
      const [lo, hi] = L.GLOBE_BANDS[a.kind];
      ok(lat(a.pos) >= lo - 1e-6 && lat(a.pos) <= hi + 1e-6, 'in its band ' + a.key + ' ' + lat(a.pos));
    }
    const courses = laid.filter((a) => a.kind === 'course');
    let closest = 180;
    for (let i = 0; i < courses.length; i++) for (let j = i + 1; j < courses.length; j++) closest = Math.min(closest, angle(courses[i].pos, courses[j].pos));
    ok(closest > 6, 'fourteen courses kept apart: ' + closest.toFixed(1) + '°');
    eq(L.globeAnchors(anchors).map((a) => a.pos), laid.map((a) => a.pos), 'the same anchors give the same globe');
    const more = L.globeAnchors([...anchors, { key: 'course:c99', kind: 'course', label: 'New' }]);
    const moved = laid.filter((a) => angle(a.pos, more.find((b) => b.key === a.key).pos) > 0.5).length;
    ok(moved <= 6, 'one more course moves only its neighbours: ' + moved + ' of 18 moved');
    eq(L.globeAnchors(Array.from({ length: 100 }, (_, i) => ({ key: 'course:' + i, kind: 'course' }))).length, L.GLOBE_CAPACITY.anchors, 'at most the capacity');

    const views = L.globeViews([
      { key: 'view:a', label: 'Course 3', anchors: ['course:c3'] },
      { key: 'view:b', label: 'Docs of course 3', anchors: ['course:c3', 'tool:docs'] },
      { key: 'view:c', label: 'Planner', anchors: ['tool:planner'] },
      { key: 'view:d', label: 'Planner in a window', anchors: ['tool:planner', 'window:w1'] },
      { key: 'view:e', label: 'Course 3 again', anchors: ['course:c3'] },
      { key: 'view:f', label: 'Nowhere', anchors: ['course:gone'] },
    ], laid);
    eq(views.map((v) => v.key), ['view:a', 'view:b', 'view:c', 'view:d', 'view:e'], 'a view with no known anchor is left out');
    const at = (k) => laid.find((a) => a.key === k).pos;
    for (const v of views) {
      near(len(v.pos), 1, 1e-9, 'a view on the sphere');
      const centre = v.anchors.map(at).reduce((s, p) => [s[0] + p[0], s[1] + p[1], s[2] + p[2]], [0, 0, 0]);
      ok(angle(v.pos, centre) < 12, 'near the centroid of its anchors: ' + v.key + ' ' + angle(v.pos, centre).toFixed(1));
      ok(angle(v.pos, centre) > 3, 'but not on it: ' + v.key);
    }
    ok(angle(views[0].pos, views[4].pos) > 5, 'two views of the same course do not cover each other');
    const links = L.globeLinks(views, laid);
    ok(links.length >= 7 && links.every((k) => Math.abs(len(k.seg[0]) - 1.004) < 1e-9 && Math.abs(len(k.seg[1]) - 1.004) < 1e-9), 'links follow great circles just above the sphere');
    const ofB = links.filter((k) => k.view === 'view:b');
    eq([...new Set(ofB.map((k) => k.anchor))].sort(), ['course:c3', 'tool:docs'], 'a view is linked to each of its anchors');
    const arc = L.globeArc([1, 0, 0], [0, 0, 1], 1);
    eq(arc.length, 12, 'a 90° arc in at most 12 segments');
    near(angle(arc[0][0], [1, 0, 0]), 0, 1e-9, 'from a'); near(angle(arc[11][1], [0, 0, 1]), 0, 1e-6, 'to b');
    eq(L.globeArc([1, 0, 0], [1, 0, 0]), [], 'no arc between the same point');

    const ring = L.globeRing(Array.from({ length: 30 }, (_, i) => ({ key: 'place:' + i, label: 'P' + i })), { radius: 1.45, max: 24 });
    eq(ring.length, 24, 'the ring keeps the newest 24');
    ok(ring.every((x) => Math.abs(len(x.pos) - 1.45) < 1e-9), 'on its radius');

    const cam = L.globeOrbit({ yaw: 0.6, pitch: 0.3, distance: 3.6 });
    near(len(cam.eye), 3.6, 1e-9, 'the camera at its distance');
    const centre = L.globeProject(cam, 40, 800, 600, [0, 0, 0], false);
    near(centre.x, 400, 1e-6, 'the target in the middle (x)'); near(centre.y, 300, 1e-6, 'the target in the middle (y)');
    const facing = L.globeProject(cam, 40, 800, 600, L.globeDir(0, 0).map((v) => v)), toCam = cam.eye.map((v) => v / 3.6);
    ok(L.globeProject(cam, 40, 800, 600, toCam).front, 'the point facing the camera is in front');
    ok(!L.globeProject(cam, 40, 800, 600, toCam.map((v) => -v)).front, 'its antipode is behind');
    ok(typeof facing.front === 'boolean', 'a projection says whether it is in front');
    const bar = L.globeBar([0, 0, 0], [0, 0, 2], 0.1);
    eq([bar[8], bar[9], bar[10], bar[12], bar[13], bar[14]], [0, 0, 2, 0, 0, 1], 'a bar from p to q: its length along z, its middle');

    // ---- the core
    const refuse = (fn, code) => { try { fn(); } catch (e) { eq(e.code, code, 'refused: ' + code); return; } assert.fail('accepted: ' + code); };
    refuse(() => C.corePart({ id: 'x', init() {} }), 'bad-part');
    refuse(() => C.corePart({ id: 'Bad Id', init() {}, update() {}, setQuality() {}, resize() {}, dispose() {} }), 'bad-part');
    eq(C.coreReason(new Error('Error creating WebGL context.')), 'webgl', 'no WebGL');
    eq(C.coreReason(new TypeError('Failed to fetch dynamically imported module: /scene-lib/three/build/three.module.js')), 'not-installed', 'no library');
    eq(C.coreReason({ code: 'lost' }), 'lost', 'a lost context');
    eq(C.coreReason(new Error('shader')), 'build', 'anything else');
    const fakeCanvas = () => ({ width: 640, height: 400, remove() {}, parentNode: null });
    let failedWith = null;
    const broken = await C.coreMount(null, { canvas: fakeCanvas(), rbOpen: async () => { throw new Error('Error creating WebGL context.'); }, parts: [], onFail: (r) => { failedWith = r; } });
    eq([broken.info.failed, failedWith], ['webgl', 'webgl'], 'a backend that cannot open is reported once, as a reason');

    // ---- the globe's parts through the core, on the recording backend
    let rb = null, frames = [];
    const raf = (fn) => { frames.push(fn); return frames.length; }, flush = () => { const f = frames; frames = []; for (const fn of f) fn(16); };
    const graph = { anchors: anchors.filter(Boolean), views: [{ key: 'view:a', label: 'Course 3', anchors: ['course:c3'] }, { key: 'view:c', label: 'Planner', anchors: ['tool:planner'] }],
                    recent: [{ key: 'place:x', label: 'Inbox' }, { key: 'place:y', label: 'Help' }] };
    const data = { version: 1, layout: G.globeLayout(graph, world), mark: null, ringShown: true };
    const parts = P.globeParts();
    const mount = await C.coreMount(null, { canvas: fakeCanvas(), rbOpen: async (c, o) => (rb = await rbOpen(c, o)), parts, world, data, raf, caf() {}, dpr: 1,
                                            camera: { fov: G.GLOBE_FOV, near: 0.05, far: 50 }, passes: [['fxaa', {}]] });
    eq(mount.info.failed, null, 'the globe mounts on the recording backend');
    eq(parts.map((p) => p.id), ['globe-sphere', 'globe-links', 'globe-anchors', 'globe-views', 'globe-ring', 'globe-mark'], 'its parts, in order');
    const kinds = rb.calls.filter((c) => c[0] === 'material').length, sets = rb.calls.filter((c) => c[0] === 'instances').length;
    eq([kinds, sets], [10, 8], 'two materials for the sphere and grid, eight sets of instances (four kinds, views, links, ring, mark)');
    eq(rb.calls.filter((c) => c[0] === 'compile').length, 1, 'one compile, before the first frame');
    eq(rb.stats().passes, ['fxaa'], 'no post but FXAA');
    eq(mount.info.frames, 1, 'the first frame drawn at once');
    const transforms = () => rb.calls.filter((c) => c[0] === 'transforms').length;
    const t1 = transforms();
    ok(t1 >= 8, 'every set placed at the first frame: ' + t1);
    flush();
    eq(mount.info.frames, 1, 'nothing asked: no frame');
    mount.render(); flush();
    eq([mount.info.frames, transforms()], [2, t1], 'a frame asked: drawn, but nothing placed again (the graph did not change)');
    data.layout = G.globeLayout({ ...graph, views: [...graph.views, { key: 'view:z', label: 'Docs', anchors: ['tool:docs', 'course:c1'] }] }, world);
    data.version++;
    mount.render(); flush();
    ok(transforms() > t1, 'a new graph: the sets placed again');
    eq(rb.calls.filter((c) => c[0] === 'instances').length, sets, 'and no new backend resource');
    const anchorsPart = parts.find((p) => p.id === 'globe-anchors'), viewsPart = parts.find((p) => p.id === 'globe-views');
    const courseSet = anchorsPart.sets.course;
    eq(anchorsPart.owns({ id: courseSet, instance: 0 }).kind, 'course', 'a hit on the courses set is a course');
    eq(viewsPart.owns({ id: viewsPart.set, instance: 2 }, mount.ctx).key, 'view:z', 'a hit on the views set is that view');
    eq(anchorsPart.owns({ id: 9999, instance: 0 }), null, 'a hit elsewhere is not an anchor');
    const linksPart = parts.find((p) => p.id === 'globe-links');
    eq(linksPart.owns({ id: linksPart.set, instance: 0 }, mount.ctx).key, data.layout.links[0].view, 'a link leads to its view');
    mount.setQuality('high');
    eq(mount.info.quality, 'high', 'a tier is passed on');
    refuse(() => mount.setQuality('cinematic'), 'bad-quality');
    mount.stop();
    refuse(() => rb.frame({ camera: 1 }), 'disposed');
    mount.render(); flush();
    eq(mount.info.frames, 3, 'after stop nothing is drawn');

    // ---- the page's graph (web/globe.js, a classic script)
    const ctx = vm.createContext({ console, lang: 'el' });
    vm.runInContext(fs.readFileSync(path.join(WEB, 'globe.js'), 'utf8') + '\n;this.globeGraph = globeGraph; this.globeSignature = globeSignature; this.globeMode = globeMode;', ctx);
    const tabs = [
      { id: 'v1', kind: 'course', course: 'ece:1' }, { id: 'v2', kind: 'docs', course: 'ece:1' }, { id: 'v3', kind: 'planner' },
      { id: 'v4', kind: 'navigator' }, { id: 'v5', kind: 'profile', ref: 'u7' }, { id: 'v6', kind: 'inbox' }, { id: 'v7', kind: 'chat' },
      { id: 'v8', kind: 'course', course: 'ece:2', detached: true },
    ];
    const groupOf = (id) => (id === 'v6' ? { id: 'g9', place: 'window' } : { id: 'g1', place: 'center' });
    const env = {
      tabs, groupOf, courseTitle: (id) => 'T ' + id, personTitle: (id) => 'Person ' + id, toolTitle: (k) => 'Tool ' + k, viewTitle: (t) => 'View ' + t.id,
      chatPerson: () => 'u8',
      hist: { list: [{ kind: 'help' }, { kind: 'forum' }, { kind: 'planner' }, { kind: 'forum' }, { kind: 'navigator' }, { kind: 'organize' }, { kind: 'editor', ref: 'gone' }], at: 6 },
      histKey: (p) => JSON.stringify([p.kind, p.ref ?? null]), histOpen: (p) => p.kind === 'planner', histReachable: (p) => p.kind !== 'editor', histTitle: (p) => 'Place ' + p.kind,
    };
    const g = JSON.parse(JSON.stringify(ctx.globeGraph(env))); // out of the vm's realm, so deepEqual compares values
    eq(g.views.map((v) => v.view), ['v1', 'v2', 'v3', 'v5', 'v6', 'v7'], 'every open view but the Navigator itself and a detached one');
    eq(g.views.find((v) => v.view === 'v2').anchors, ['course:ece:1', 'tool:docs'], 'a course\'s documents: the course and the tool');
    eq(g.views.find((v) => v.view === 'v5').anchors, ['person:u7'], 'a profile: its person');
    eq(g.views.find((v) => v.view === 'v6').anchors, ['tool:inbox', 'window:g9'], 'a view in a window: its tool and its window');
    eq(g.views.find((v) => v.view === 'v7').anchors, ['person:u8', 'tool:chat'], 'a private conversation: the person and the chat');
    eq(g.anchors.find((a) => a.key === 'window:g9').label, 'Παράθυρο 1', 'windows numbered in Greek');
    eq(g.anchors.find((a) => a.key === 'course:ece:1').open, { kind: 'course', ref: 'ece:1' }, 'an anchor knows where it leads');
    eq(g.recent.map((r) => r.label), ['Place organize', 'Place forum', 'Place help'], 'the recent places: newest first, once each, not open, reachable, not the Navigator');
    eq(ctx.globeSignature(g), ctx.globeSignature(ctx.globeGraph(env)), 'the same state, the same signature');
    tabs.push({ id: 'v9', kind: 'feed' });
    ok(ctx.globeSignature(g) !== ctx.globeSignature(ctx.globeGraph(env)), 'a new view changes it');
    eq(ctx.globeMode(), 'off', 'no settings: off');
    ctx.settingsValue = { workspace: { globe: 'beside' } };
    eq(ctx.globeMode(), 'beside', 'the setting read');
    ctx.settingsValue = { workspace: { globe: 'everywhere' } };
    eq(ctx.globeMode(), 'off', 'anything else: off');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log('globe JS contract: ' + checks + ' checks passed');
}

main().catch((e) => { console.error(e); process.exit(1); });
