// DesMou scene engine · the Navigator's globe: where everything goes (D443; docs/DESMOU_SCENE_BACKEND_DESIGN.md §5).
//
// Pure functions, no backend and no DOM, so Node tests them as the browser runs them. The globe is a unit sphere, y up.
// Anchors (courses, people, tools, windows) sit in a band of latitude per kind, at a longitude from a hash of their key,
// then pushed apart where two are too close (a fixed number of rounds, in key order: the same anchors give the same
// globe, and one more anchor moves only its neighbours). Each open view sits near the normalised centroid of its anchors
// (an idea of `semmy-flow-map`, the owner's code, written anew), on a small circle so that views of the same anchors do
// not cover each other or their anchor. Links follow the great circle from a view to each of its anchors, cut into
// short segments that the backend draws as thin instanced boxes (the contract has no lines that change). The closed and
// recent places sit on a ring round the sphere.

export const GLOBE_KINDS = Object.freeze(['course', 'person', 'tool', 'window']);
// degrees of latitude per kind: the courses round the equator, people to the north, tools to the south, windows at the top
export const GLOBE_BANDS = Object.freeze({ course: [-20, 20], person: [26, 50], tool: [-50, -26], window: [56, 70] });
export const GLOBE_CAPACITY = Object.freeze({ anchors: 64, views: 160, segments: 1600, ring: 48 });

const DEG = Math.PI / 180;

// FNV-1a over UTF-16 code units: 32 bits, the same in every engine
export function globeHash(text) {
  let h = 0x811c9dc5;
  const s = String(text);
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h >>> 0;
}
const unit = (h) => (h % 100003) / 100003;

export function globeDir(latDeg, lonDeg) {
  const lat = latDeg * DEG, lon = lonDeg * DEG;
  return [Math.cos(lat) * Math.cos(lon), Math.sin(lat), Math.cos(lat) * Math.sin(lon)];
}
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => { const l = len(a); return l > 1e-12 ? scale(a, 1 / l) : [0, 1, 0]; };
const latOf = (p) => Math.asin(Math.max(-1, Math.min(1, p[1]))) / DEG;
const lonOf = (p) => Math.atan2(p[2], p[0]) / DEG;

// anchors: [{key, kind, label}] -> [{key, kind, label, pos}] in key order; unknown kinds and repeated keys are dropped
export function globeAnchors(anchors, opts = {}) {
  const seen = new Set(), list = [];
  for (const a of anchors || []) {
    if (!a || typeof a.key !== 'string' || !GLOBE_KINDS.includes(a.kind) || seen.has(a.key)) continue;
    seen.add(a.key);
    list.push({ ...a, label: String(a.label ?? a.key) }); // the caller's own fields (where an anchor leads) stay with it
  }
  list.sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0));
  const kept = list.slice(0, opts.capacity ?? GLOBE_CAPACITY.anchors);
  for (const a of kept) {
    const [lo, hi] = GLOBE_BANDS[a.kind], h = globeHash(a.key);
    a.lat = lo + (hi - lo) * unit(Math.imul(h, 2654435761) >>> 0);
    a.lon = unit(h) * 360 - 180;
  }
  // push apart to a fixed minimum angle (not one that depends on how many there are, which would move them all when one
  // more comes), in a fixed number of rounds; a band too full to keep it ends the rounds as close as they got
  const rounds = opts.rounds ?? 24, min = opts.minAngle ?? 12;
  for (let r = 0; r < rounds; r++) {
    let moved = false;
    for (let i = 0; i < kept.length; i++) {
      for (let j = i + 1; j < kept.length; j++) {
        const a = kept[i], b = kept[j];
        if (a.kind !== b.kind) continue;
        const pa = globeDir(a.lat, a.lon), pb = globeDir(b.lat, b.lon);
        const angle = Math.acos(Math.max(-1, Math.min(1, dot(pa, pb)))) / DEG;
        if (angle >= min) continue;
        let dlon = ((b.lon - a.lon + 540) % 360) - 180;
        if (dlon === 0) dlon = 1e-3;
        const push = (min - angle) / 2 + 0.01, sign = Math.sign(dlon);
        a.lon = ((a.lon - sign * push + 540) % 360) - 180;
        b.lon = ((b.lon + sign * push + 540) % 360) - 180;
        moved = true;
      }
    }
    if (!moved) break;
  }
  for (const a of kept) { a.pos = globeDir(a.lat, a.lon); delete a.lat; delete a.lon; }
  return kept;
}

// a point on the sphere at angle `angle` (radians) from `centre`, in direction `bearing` (radians) of its tangent plane
export function globeOffset(centre, angle, bearing) {
  const c = norm(centre), ref = Math.abs(c[1]) > 0.95 ? [1, 0, 0] : [0, 1, 0];
  const e1 = norm(cross(ref, c)), e2 = cross(c, e1);
  const t = add(scale(e1, Math.cos(bearing)), scale(e2, Math.sin(bearing)));
  return norm(add(scale(c, Math.cos(angle)), scale(t, Math.sin(angle))));
}

// views: [{key, label, anchors: [anchor keys], ...}] -> [{..., pos, anchors (the known ones)}]; a view with no known anchor is left out
export function globeViews(views, anchors, opts = {}) {
  const at = new Map(anchors.map((a) => [a.key, a]));
  const groups = new Map();
  const out = [];
  for (const v of views || []) {
    if (!v || typeof v.key !== 'string') continue;
    const own = [...new Set((v.anchors || []).filter((k) => at.has(k)))];
    if (!own.length) continue;
    const centre = norm(own.reduce((s, k) => add(s, at.get(k).pos), [0, 0, 0]));
    const gk = own.slice().sort().join('|');
    if (!groups.has(gk)) groups.set(gk, []);
    const item = { ...v, anchors: own, centre };
    groups.get(gk).push(item);
    out.push(item);
    if (out.length >= (opts.capacity ?? GLOBE_CAPACITY.views)) break;
  }
  const spread = (opts.spread ?? 7.5) * DEG;
  for (const [gk, items] of groups) {
    const start = unit(globeHash(gk)) * 2 * Math.PI;
    items.forEach((v, k) => { v.pos = globeOffset(v.centre, spread * (1 + 0.35 * Math.floor(k / 8)), start + (2 * Math.PI * (k % 8)) / Math.min(8, items.length)); delete v.centre; });
  }
  return out;
}

// the great circle from a to b (unit vectors) as segments [[p, q], ...] at radius r; short arcs get fewer segments
export function globeArc(a, b, r = 1.004, step = 4 * DEG, max = 12) {
  const angle = Math.acos(Math.max(-1, Math.min(1, dot(norm(a), norm(b)))));
  if (angle < 1e-6) return [];
  const n = Math.max(1, Math.min(max, Math.ceil(angle / step)));
  const s = Math.sin(angle), pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, wa = Math.sin((1 - t) * angle) / s, wb = Math.sin(t * angle) / s;
    pts.push(scale(norm(add(scale(a, wa), scale(b, wb))), r));
  }
  const segs = [];
  for (let i = 0; i < n; i++) segs.push([pts[i], pts[i + 1]]);
  return segs;
}

// every link of every view: [{view, anchor, seg: [p, q]}]
export function globeLinks(views, anchors, opts = {}) {
  const at = new Map(anchors.map((a) => [a.key, a])), out = [];
  for (const v of views) {
    for (const k of v.anchors) {
      for (const seg of globeArc(v.pos, at.get(k).pos)) {
        if (out.length >= (opts.capacity ?? GLOBE_CAPACITY.segments)) return out;
        out.push({ view: v.key, anchor: k, seg });
      }
    }
  }
  return out;
}

// the ring: the newest first; its plane is tilted by `tilt` degrees about x, so the camera sees it as an ellipse
export function globeRing(items, ring = {}) {
  const radius = ring.radius ?? 1.45, max = Math.min(ring.max ?? 24, GLOBE_CAPACITY.ring), tilt = (ring.tilt ?? 16) * DEG;
  const list = (items || []).filter((x) => x && typeof x.key === 'string').slice(0, max);
  const step = (2 * Math.PI) / Math.max(12, list.length);
  return list.map((x, i) => {
    const a = -Math.PI / 2 + i * step, flat = [Math.cos(a) * radius, 0, Math.sin(a) * radius];
    return { ...x, pos: [flat[0], flat[1] * Math.cos(tilt) - flat[2] * Math.sin(tilt), flat[1] * Math.sin(tilt) + flat[2] * Math.cos(tilt)] };
  });
}

// column-major 4×4 matrices (the contract's Float32Array(16))
export function globeScaleAt(pos, s) { return [s, 0, 0, 0, 0, s, 0, 0, 0, 0, s, 0, pos[0], pos[1], pos[2], 1]; }
// a unit box stretched from p to q, `w` thick
export function globeBar(p, q, w) {
  const d = sub(q, p), l = len(d), z = l > 1e-9 ? scale(d, 1 / l) : [0, 0, 1];
  const ref = Math.abs(z[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0];
  const x = norm(cross(ref, z)), y = cross(z, x), m = scale(add(p, q), 0.5);
  return [x[0] * w, x[1] * w, x[2] * w, 0, y[0] * w, y[1] * w, y[2] * w, 0, z[0] * l, z[1] * l, z[2] * l, 0, m[0], m[1], m[2], 1];
}
// matrices of `items` into a Float32Array of `capacity` instances; the unused ones are scaled to nothing
export function globeMatrices(items, capacity, make) {
  const out = new Float32Array(16 * capacity);
  for (let i = 0; i < capacity; i++) out.set(i < items.length ? make(items[i], i) : [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1], 16 * i);
  return out;
}

// the orbit camera's world matrix (camera at `distance` from `target`, looking at it), column-major
export function globeOrbit({ yaw = 0, pitch = 0.35, distance = 3.6, target = [0, 0, 0] } = {}) {
  const p = add(target, [distance * Math.cos(pitch) * Math.sin(yaw), distance * Math.sin(pitch), distance * Math.cos(pitch) * Math.cos(yaw)]);
  const z = norm(sub(p, target)), x = norm(cross([0, 1, 0], z)), y = cross(z, x);
  return { matrix: [x[0], x[1], x[2], 0, y[0], y[1], y[2], 0, z[0], z[1], z[2], 0, p[0], p[1], p[2], 1], eye: p, x, y, z };
}
// a world point to CSS pixels of a w×h canvas; front: on the camera's side of the sphere (a point of the globe) and before the camera
export function globeProject(cam, fovDeg, w, h, pos, onSphere = true) {
  const d = sub(pos, cam.eye), vx = dot(d, cam.x), vy = dot(d, cam.y), vz = dot(d, cam.z);
  if (vz >= -1e-6) return { x: NaN, y: NaN, front: false };
  const t = Math.tan((fovDeg * DEG) / 2), aspect = w / h;
  const nx = vx / -vz / (t * aspect), ny = vy / -vz / t;
  const front = onSphere ? dot(pos, sub(cam.eye, pos)) > 0 : true;
  return { x: ((nx + 1) / 2) * w, y: ((1 - ny) / 2) * h, front };
}

export { latOf as globeLat, lonOf as globeLon };
