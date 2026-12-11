// DesMou scene engine · the recording render backend (D441; docs/DESMOU_SCENE_BACKEND_DESIGN.md §3.1 (5)).
//
// It draws nothing: every call is checked against the contract exactly as a drawing backend checks it, and recorded,
// so the engine's parts, the core and the globe can be tested in Node (the CI's JavaScript list), without a browser or
// a GPU. caps lists every kind and pass of the contract.
import { RB_LIGHTS, RB_MATERIALS, RB_PASSES, RB_VERSION, RbError, rbCamera, rbFog, rbFogParam, rbGeometry, rbLight, rbLightParam,
         rbDrawn, rbLut, rbMatrix, rbMaterialParam, rbMaterialParams, rbPassParam, rbPassParams } from './contract.js';

export async function rbOpen(canvas, opts = {}) {
  let next = 1, disposed = false;
  const made = new Map(); // handle -> {what, kind?, desc}
  const calls = [];
  const listeners = { lost: [], restored: [] };
  const width = { w: (canvas && canvas.width) || 300, h: (canvas && canvas.height) || 150, scale: 1 };
  const passes = [];
  let frames = 0, compiled = false;

  const live = () => { if (disposed) throw new RbError('disposed'); };
  const add = (what, desc, kind) => { live(); const h = next++; made.set(h, { what, kind, desc }); calls.push([what, h]); return h; };
  const get = (h, ...whats) => {
    const r = made.get(h);
    if (!r || (whats.length && !whats.includes(r.what))) throw new RbError('bad-handle', String(h));
    return r;
  };

  const rb = {
    id: 'record', version: RB_VERSION,
    caps: { webgl2: false, halfFloat: false, parallelCompile: false, timerQuery: false, maxTexture: 16384, maxAniso: 16,
            renderer: 'record', kinds: Object.keys(RB_MATERIALS), passes: Object.keys(RB_PASSES), environment: true,
            lights: RB_LIGHTS.slice(), fog: true },
    calls,
    geometry(desc) { return add('geometry', rbGeometry(desc)); },
    async model(bytes) {
      if (!(bytes instanceof ArrayBuffer || ArrayBuffer.isView(bytes)) || bytes.byteLength < 12) throw new RbError('bad-model');
      const view = new Uint8Array(bytes.buffer || bytes, bytes.byteOffset || 0, 4);
      if (String.fromCharCode(...view) !== 'glTF') throw new RbError('bad-model', 'not a GLB');
      return add('model', { bytes: bytes.byteLength });
    },
    texture(desc) {
      if (!desc || !['srgb', 'linear'].includes(desc.space || 'srgb') || !(desc.image || desc.bytes)
          || (desc.flipY !== undefined && typeof desc.flipY !== 'boolean')) throw new RbError('bad-texture');
      return add('texture', { space: desc.space || 'srgb', flipY: desc.flipY !== false });
    },
    environment(bytes) {
      if (!(bytes instanceof ArrayBuffer || ArrayBuffer.isView(bytes))) throw new RbError('bad-environment');
      return add('environment', { bytes: bytes.byteLength });
    },
    // v3: a 3D colour table, a texture of the lut3d pass
    lut(desc) { const d = rbLut(desc); return add('texture', { lut: d.size }); },
    material(kind, params) {
      const checked = rbMaterialParams(kind, params);
      for (const [name, value] of Object.entries(checked)) {
        if (RB_MATERIALS[kind][name].type === 'texture') get(value, 'texture', 'environment');
      }
      return add('material', checked, kind);
    },
    set(handle, name, value) {
      live();
      const r = get(handle, 'material', 'light', 'pass', 'fog');
      if (r.what === 'material') r.desc[name] = rbMaterialParam(r.kind, name, value);
      else if (r.what === 'fog') r.desc[name] = rbFogParam(name, value);
      else if (r.what === 'light') {
        r.desc[name] = rbLightParam(name, value);
        if ((name === 'shadowFar' && !(r.desc.type === 'sun' && r.desc.shadow)) || (name === 'refresh' && r.desc.type !== 'sky')) throw new RbError('unknown-param', 'light.' + name);
      }
      else {
        const v = rbPassParam(r.kind, name, value, compiled);
        if (RB_PASSES[r.kind][name].type === 'texture') get(v, 'texture');
        r.desc[name] = v;
      }
      calls.push(['set', handle, name]);
    },
    node(geo, mat, m4) {
      const g = get(geo, 'geometry', 'model');
      if (!(mat === 0 && g.what === 'model')) get(mat, 'material');
      rbMatrix(m4);
      return add('node', { geo, mat, visible: true });
    },
    instances(geo, mat, count) {
      const g = get(geo, 'geometry', 'model');
      if (!(mat === 0 && g.what === 'model')) get(mat, 'material');
      if (!Number.isInteger(count) || count < 1 || count > 1 << 20) throw new RbError('bad-count');
      return add('instances', { geo, mat, count, set: 0, visible: true });
    },
    transforms(handle, matrices, from, to) {
      live();
      const r = get(handle, 'instances');
      if (!(matrices instanceof Float32Array) || !Number.isInteger(from) || !Number.isInteger(to) || from < 0 || to > r.desc.count
          || to <= from || matrices.length !== 16 * (to - from)) throw new RbError('bad-transforms');
      r.desc.set = Math.max(r.desc.set, to);
      calls.push(['transforms', handle, from, to]);
    },
    // v3: only the first n instances drawn
    drawn(handle, n) { live(); const r = get(handle, 'instances'); r.desc.drawn = rbDrawn(n, r.desc.count); },
    visible(handle, on) {
      live();
      const r = get(handle, 'node', 'instances');
      if (typeof on !== 'boolean') throw new RbError('bad-param', 'visible');
      r.desc.visible = on;
    },
    light(desc) {
      const d = rbLight(desc);
      // a sky light reads a `sky` material or an environment
      if (d.type === 'sky') { const s = get(d.source, 'material', 'environment'); if (s.what === 'material' && s.kind !== 'sky') throw new RbError('bad-handle', String(d.source)); }
      return add('light', d);
    },
    fog(desc) { if ([...made.values()].some((r) => r.what === 'fog')) throw new RbError('unsupported', 'one fog'); if (compiled) throw new RbError('unsupported', 'fog after compile'); return add('fog', rbFog(desc)); },
    camera(desc) { return add('camera', rbCamera(desc)); },
    view(cam, m4) { live(); get(cam, 'camera'); rbMatrix(m4); calls.push(['view', cam]); },
    jitter(x, y) { live(); if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 1 || Math.abs(y) > 1) throw new RbError('bad-jitter'); },
    target(desc) {
      if (!desc || !Number.isInteger(desc.w) || !Number.isInteger(desc.h) || desc.w < 1 || desc.h < 1 || desc.w > 16384 || desc.h > 16384
          || !['rgba8', 'rgba16f'].includes(desc.format || 'rgba8')) throw new RbError('bad-target');
      return add('target', { w: desc.w, h: desc.h, format: desc.format || 'rgba8' });
    },
    pass(kind, params) {
      const checked = rbPassParams(kind, params);
      for (const [name, value] of Object.entries(checked)) if (RB_PASSES[kind][name].type === 'texture') get(value, 'texture');
      if (passes.includes(kind)) throw new RbError('unsupported', 'one ' + kind + ' pass');
      const h = add('pass', checked, kind);
      passes.push(kind);
      return h;
    },
    async compile() { live(); compiled = true; calls.push(['compile']); return { ms: 0 }; },
    frame(desc) {
      live();
      if (!desc) throw new RbError('bad-frame');
      get(desc.camera, 'camera');
      if (!compiled) throw new RbError('not-compiled');
      frames++;
      calls.push(['frame']);
    },
    // v3: what a pass holds now (the tests read it)
    passOf(handle) { const r = get(handle, 'pass'); return { kind: r.kind, ...r.desc }; },
    pick(x, y) { live(); if (!Number.isFinite(x) || !Number.isFinite(y)) throw new RbError('bad-pick'); return null; },
    stats() {
      let draws = 0;
      for (const r of made.values()) if ((r.what === 'node' || r.what === 'instances') && r.desc.visible) draws++;
      return { draws, triangles: 0, programs: 0, textures: [...made.values()].filter((r) => r.what === 'texture').length,
               frames, passes: passes.slice(), passesOn: [...made.values()].filter((r) => r.what === 'pass' && r.desc.on !== false).map((r) => r.kind) };
    },
    resize(w, h, scale = 1) {
      live();
      if (!Number.isInteger(w) || !Number.isInteger(h) || w < 1 || h < 1 || !(scale > 0 && scale <= 2)) throw new RbError('bad-size');
      Object.assign(width, { w, h, scale });
    },
    dispose() { disposed = true; made.clear(); },
    on(event, fn) { if (!listeners[event] || typeof fn !== 'function') throw new RbError('bad-event'); listeners[event].push(fn); },
    size: () => ({ ...width }),
    opts,
  };
  return rb;
}
