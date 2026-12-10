// DesMou scene engine · the Navigator's globe: its parts (D443; docs/DESMOU_SCENE_BACKEND_DESIGN.md §5).
//
// globe-sphere (the sphere and a faint grid), globe-anchors (one instanced set per kind of anchor, in its colour),
// globe-views (the open views), globe-links (great-circle links as thin instanced boxes), globe-ring (the closed and
// recent places) and globe-mark (the chosen item). They call only the render-backend contract; they read the laid-out
// globe from ctx.data.layout (globe-layout.js) and redraw their instances when ctx.data.version changes. Light by design:
// two material kinds (unlit, line), no lights, no shadows, no assets. Each set is made once at its capacity; what is
// not used is scaled to nothing, so a change of the open views never makes or loses a backend resource.
import { GLOBE_CAPACITY, GLOBE_KINDS, globeBar, globeMatrices, globeScaleAt } from './globe-layout.js';

const I = () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
export const globeColour = (hex) => {
  if (typeof hex !== 'string' || !/^#[0-9a-fA-F]{6}$/.test(hex)) throw new Error('bad colour: ' + hex);
  return parseInt(hex.slice(1), 16);
};
const noop = () => {};
const at = (p, r) => [p[0] * r, p[1] * r, p[2] * r];

// latitude and longitude circles of the grid, as line segments (pairs of points)
export function globeGrid(lines, radius = 1.002, steps = 96) {
  const pos = [];
  const push = (a, b) => pos.push(a[0], a[1], a[2], b[0], b[1], b[2]);
  for (let i = 1; i < lines; i++) {
    const lat = -Math.PI / 2 + (Math.PI * i) / lines, y = Math.sin(lat) * radius, r = Math.cos(lat) * radius;
    for (let k = 0; k < steps; k++) {
      const a = (2 * Math.PI * k) / steps, b = (2 * Math.PI * (k + 1)) / steps;
      push([Math.cos(a) * r, y, Math.sin(a) * r], [Math.cos(b) * r, y, Math.sin(b) * r]);
    }
  }
  for (let j = 0; j < lines; j++) {
    const lon = (2 * Math.PI * j) / lines;
    for (let k = 0; k < steps / 2; k++) {
      const a = -Math.PI / 2 + (Math.PI * k) / (steps / 2), b = -Math.PI / 2 + (Math.PI * (k + 1)) / (steps / 2);
      push([Math.cos(a) * Math.cos(lon) * radius, Math.sin(a) * radius, Math.cos(a) * Math.sin(lon) * radius],
           [Math.cos(b) * Math.cos(lon) * radius, Math.sin(b) * radius, Math.cos(b) * Math.sin(lon) * radius]);
    }
  }
  return new Float32Array(pos);
}

function partOf(id, extra) { return { id, update: noop, setQuality: noop, resize: noop, dispose: noop, ...extra }; }

export function globeSphere() {
  return partOf('globe-sphere', {
    init(ctx) {
      const s = ctx.world.globe.sphere, rb = ctx.rb;
      this.sphere = rb.node(rb.geometry({ shape: 'sphere', size: s.radius, detail: 48 }), rb.material('unlit', { color: globeColour(s.color) }), I());
      const grid = globeGrid(s.grid, s.radius * 1.002);
      this.grid = rb.node(rb.geometry({ positions: grid }), rb.material('line', { color: globeColour(s.gridColor || '#3a5280'), opacity: 0.55 }), I());
    },
  });
}

// one set of instances per kind of anchor
export function globeAnchors() {
  return partOf('globe-anchors', {
    init(ctx) {
      const rb = ctx.rb, kinds = ctx.world.globe.anchors;
      this.geo = rb.geometry({ shape: 'sphere', size: 1, detail: 16 });
      this.sets = {};
      for (const kind of GLOBE_KINDS) {
        this.sets[kind] = rb.instances(this.geo, rb.material('unlit', { color: globeColour(kinds[kind].color) }), GLOBE_CAPACITY.anchors);
      }
      this.seen = -1;
    },
    update(dt, ctx) {
      if (this.seen === ctx.data.version) return;
      this.seen = ctx.data.version;
      const kinds = ctx.world.globe.anchors, rb = ctx.rb;
      this.byKind = {};
      for (const kind of GLOBE_KINDS) {
        const items = ctx.data.layout.anchors.filter((a) => a.kind === kind);
        this.byKind[kind] = items;
        const r = kinds[kind].size * 0.0036;
        rb.transforms(this.sets[kind], globeMatrices(items, GLOBE_CAPACITY.anchors, (a) => globeScaleAt(a.pos, r)), 0, GLOBE_CAPACITY.anchors);
        rb.visible(this.sets[kind], items.length > 0);
      }
    },
    owns(hit) {
      for (const kind of GLOBE_KINDS) if (hit.id === this.sets[kind]) return (this.byKind[kind] || [])[hit.instance] || null;
      return null;
    },
  });
}

export function globeViewsPart() {
  return partOf('globe-views', {
    init(ctx) {
      const rb = ctx.rb;
      this.set = rb.instances(rb.geometry({ shape: 'sphere', size: 1, detail: 12 }), rb.material('unlit', { color: globeColour(ctx.world.globe.views?.color || '#e8eefc') }), GLOBE_CAPACITY.views);
      this.seen = -1;
    },
    update(dt, ctx) {
      if (this.seen === ctx.data.version) return;
      this.seen = ctx.data.version;
      const items = ctx.data.layout.views;
      ctx.rb.transforms(this.set, globeMatrices(items, GLOBE_CAPACITY.views, (v) => globeScaleAt(at(v.pos, 1.012), 0.022)), 0, GLOBE_CAPACITY.views);
      ctx.rb.visible(this.set, items.length > 0);
    },
    owns(hit, ctx) { return hit.id === this.set ? ctx.data.layout.views[hit.instance] || null : null; },
  });
}

export function globeLinksPart() {
  return partOf('globe-links', {
    init(ctx) {
      const rb = ctx.rb, l = ctx.world.globe.links;
      this.set = rb.instances(rb.geometry({ shape: 'box', size: 1 }), rb.material('unlit', { color: globeColour(l.color), opacity: l.opacity }), GLOBE_CAPACITY.segments);
      this.seen = -1;
    },
    update(dt, ctx) {
      if (this.seen === ctx.data.version) return;
      this.seen = ctx.data.version;
      const items = ctx.data.layout.links;
      ctx.rb.transforms(this.set, globeMatrices(items, GLOBE_CAPACITY.segments, (k) => globeBar(k.seg[0], k.seg[1], 0.0045)), 0, GLOBE_CAPACITY.segments);
      ctx.rb.visible(this.set, items.length > 0);
    },
    // a link leads to its view
    owns(hit, ctx) {
      if (hit.id !== this.set) return null;
      const link = ctx.data.layout.links[hit.instance];
      return link ? ctx.data.layout.views.find((v) => v.key === link.view) || null : null;
    },
  });
}

export function globeRingPart() {
  return partOf('globe-ring', {
    init(ctx) {
      const rb = ctx.rb;
      this.set = rb.instances(rb.geometry({ shape: 'sphere', size: 1, detail: 12 }), rb.material('unlit', { color: globeColour(ctx.world.globe.ring.color || '#9aa8c4') }), GLOBE_CAPACITY.ring);
      this.seen = -1;
    },
    update(dt, ctx) {
      if (this.seen === ctx.data.version) return;
      this.seen = ctx.data.version;
      const items = ctx.data.ringShown === false ? [] : ctx.data.layout.ring;
      this.items = items;
      ctx.rb.transforms(this.set, globeMatrices(items, GLOBE_CAPACITY.ring, (x) => globeScaleAt(x.pos, 0.026)), 0, GLOBE_CAPACITY.ring);
      ctx.rb.visible(this.set, items.length > 0);
    },
    owns(hit) { return hit.id === this.set ? (this.items || [])[hit.instance] || null : null; },
  });
}

// the chosen item: one translucent sphere round it
export function globeMark() {
  return partOf('globe-mark', {
    init(ctx) {
      const rb = ctx.rb;
      this.set = rb.instances(rb.geometry({ shape: 'sphere', size: 1, detail: 24 }), rb.material('unlit', { color: 0xffffff, opacity: 0.35 }), 1);
      this.seen = undefined; // a new set of instances starts as identity matrices (a unit sphere): placed, or hidden, at the first frame
    },
    update(dt, ctx) {
      const m = ctx.data.mark || null, key = m ? m.key + '@' + ctx.data.version : null;
      if (key === this.seen) return;
      this.seen = key;
      ctx.rb.transforms(this.set, new Float32Array(m ? globeScaleAt(m.pos, m.r || 0.06) : [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]), 0, 1);
      ctx.rb.visible(this.set, !!m);
    },
    // the mark is over its item, so a click on it is a click on that item
    owns(hit, ctx) { return hit.id === this.set ? ctx.data.mark || null : null; },
  });
}

export function globeParts() {
  return [globeSphere(), globeLinksPart(), globeAnchors(), globeViewsPart(), globeRingPart(), globeMark()];
}
