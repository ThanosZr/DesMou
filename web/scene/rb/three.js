// DesMou scene engine · the three.js render backend (D441; docs/DESMOU_SCENE_BACKEND_DESIGN.md §3).
//
// The only file of the engine that imports three.js (0.187.0) and postprocessing (6.39.6), both from DesMou itself
// (/scene-lib/, installed on a press and checked, D440). It implements the contract of ./contract.js on WebGL2.
// Today it draws the kinds pbr, unlit, emissive, foliage (alpha cut-out; its wind with P5), line and point, instanced
// models (D446), and the passes exposure, bloom, tonemap, lens, smaa and fxaa (caps says so); water, sprite, lut3d, taa,
// cascaded shadows and environments come with their phases (P2, P3). Every program is built in compile() with compileAsync, which does not hold the page (D435).
import { RB_PASS_ORDER, RB_VERSION, RbError, rbCamera, rbGeometry, rbLight, rbLightParam, rbMatrix, rbMaterialParam,
         rbMaterialParams, rbPassParams } from './contract.js';

const KINDS = ['pbr', 'unlit', 'emissive', 'foliage', 'line', 'point'];
const PASSES = ['exposure', 'bloom', 'tonemap', 'lens', 'smaa', 'fxaa'];

// SMAA's two lookup tables ship as data: URLs, which the page's img-src refuses; they become blob: images (D440)
async function blobImage(dataUrl) {
  const bin = atob(dataUrl.slice(dataUrl.indexOf(',') + 1)), bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const url = URL.createObjectURL(new Blob([bytes], { type: 'image/png' }));
  try { const img = new Image(); img.src = url; await img.decode(); return img; } finally { URL.revokeObjectURL(url); }
}

export async function rbOpen(canvas, opts = {}) {
  const lib = opts.lib || '/scene-lib/';
  const THREE = await import(lib + 'three/build/three.module.js');
  const PP = await import(lib + 'postprocessing/build/index.js');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, stencil: false, powerPreference: 'high-performance',
                                             preserveDrawingBuffer: !!opts.preserve });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.info.autoReset = false;
  const gl = renderer.getContext();
  const debug = gl.getExtension('WEBGL_debug_renderer_info');
  const scene = new THREE.Scene();
  if (opts.background !== undefined) scene.background = new THREE.Color(opts.background);
  const made = new Map(); // handle -> {what, kind?, obj, extra?}
  const byObject = new WeakMap();
  const passes = [];
  let next = 1, composer = null, lastCamera = null, disposed = false, compiled = false;
  const size = { w: canvas.width || 300, h: canvas.height || 150, scale: 1 };

  const live = () => { if (disposed) throw new RbError('disposed'); };
  const add = (what, obj, kind, extra) => { live(); const h = next++; made.set(h, { what, kind, obj, extra }); if (obj && typeof obj === 'object') byObject.set(obj, h); return h; };
  const get = (h, ...whats) => {
    const r = made.get(h);
    if (!r || (whats.length && !whats.includes(r.what))) throw new RbError('bad-handle', String(h));
    return r;
  };
  const colour = (c) => new THREE.Color(c);
  const tex = (h) => get(h, 'texture').obj;

  function applyMaterial(m, kind, name, value) {
    if (name === 'color' || name === 'emissive') { (kind === 'emissive' ? m.emissive : m[name]).set(value); return; }
    if (name === 'map' || name === 'normalMap') { m[name] = tex(value); m.needsUpdate = true; return; }
    if (name === 'translucency' || name === 'bend' || name === 'flutter') { m.userData[name] = value; return; } // foliage: wind and translucency come with P2 and P5
    if (name === 'armMap') { const t = tex(value); m.aoMap = m.roughnessMap = m.metalnessMap = t; m.needsUpdate = true; return; }
    if (name === 'opacity') { m.opacity = value; m.transparent = value < 1; return; }
    if (name === 'intensity') { m.emissiveIntensity = value; return; }
    if (name === 'shadows') return;
    m[name] = value;
  }

  const rb = {
    id: 'three-webgl2', version: RB_VERSION,
    caps: { webgl2: true, halfFloat: !!gl.getExtension('EXT_color_buffer_float'), parallelCompile: !!gl.getExtension('KHR_parallel_shader_compile'),
            timerQuery: !!gl.getExtension('EXT_disjoint_timer_query_webgl2'), maxTexture: gl.getParameter(gl.MAX_TEXTURE_SIZE),
            maxAniso: renderer.capabilities.getMaxAnisotropy(), renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : 'n/a',
            kinds: KINDS.slice(), passes: PASSES.slice(), environment: false, revision: THREE.REVISION },

    geometry(desc) {
      const d = rbGeometry(desc);
      let g;
      if (d.shape === 'sphere') g = new THREE.SphereGeometry(d.size, d.detail, Math.max(2, d.detail >> 1));
      else if (d.shape === 'box') g = new THREE.BoxGeometry(d.size, d.size, d.size);
      else if (d.shape === 'plane') g = new THREE.PlaneGeometry(d.size, d.size).rotateX(-Math.PI / 2);
      else if (d.shape === 'ring') g = new THREE.RingGeometry(d.size * 0.8, d.size, d.detail).rotateX(-Math.PI / 2);
      else {
        g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(d.positions, 3));
        if (d.normals) g.setAttribute('normal', new THREE.BufferAttribute(d.normals, 3));
        if (d.uvs) g.setAttribute('uv', new THREE.BufferAttribute(d.uvs, 2));
        if (d.colors) g.setAttribute('color', new THREE.BufferAttribute(d.colors, 3));
        if (d.indices) g.setIndex(new THREE.BufferAttribute(d.indices, 1));
        if (!d.normals && d.indices) g.computeVertexNormals();
        g.computeBoundingSphere();
      }
      return add('geometry', g);
    },
    async model(bytes) {
      live();
      const { GLTFLoader } = await import(lib + 'three/examples/jsm/loaders/GLTFLoader.js');
      const buffer = bytes instanceof ArrayBuffer ? bytes : bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
      if (buffer.byteLength < 12 || String.fromCharCode(...new Uint8Array(buffer, 0, 4)) !== 'glTF') throw new RbError('bad-model', 'not a GLB');
      const gltf = await new Promise((ok, fail) => new GLTFLoader().parse(buffer, '', ok, () => fail(new RbError('bad-model'))));
      return add('model', gltf.scene);
    },
    texture(desc) {
      if (!desc || !['srgb', 'linear'].includes(desc.space || 'srgb') || !(desc.image || desc.bytes)
          || (desc.flipY !== undefined && typeof desc.flipY !== 'boolean')) throw new RbError('bad-texture');
      const flip = desc.flipY !== false;
      const t = new THREE.Texture();
      t.colorSpace = (desc.space || 'srgb') === 'srgb' ? THREE.SRGBColorSpace : THREE.LinearSRGBColorSpace;
      t.anisotropy = Math.min(desc.aniso || 4, rb.caps.maxAniso);
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.generateMipmaps = desc.mips !== false;
      if (desc.image) { t.image = desc.image; t.flipY = flip; t.needsUpdate = true; }
      else {
        // an ImageBitmap ignores flipY at upload: the rows are turned while decoding instead (D446: none for glTF's UVs)
        t.flipY = false;
        t.userData.ready = createImageBitmap(new Blob([desc.bytes]), { imageOrientation: flip ? 'flipY' : 'none' })
          .then((img) => { t.image = img; t.needsUpdate = true; }, () => {});
      }
      return add('texture', t);
    },
    environment() { throw new RbError('unsupported', 'environment (P2)'); },
    material(kind, params) {
      const p = rbMaterialParams(kind, params);
      if (!KINDS.includes(kind)) throw new RbError('unsupported', kind);
      let m;
      if (kind === 'pbr') m = new THREE.MeshStandardMaterial({ roughness: 0.7, metalness: 0 });
      else if (kind === 'unlit') m = new THREE.MeshBasicMaterial();
      else if (kind === 'emissive') m = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xffffff, emissiveIntensity: 1 });
      // D446 (P1): leaves and fronds cut out by their texture's alpha, both faces lit
      else if (kind === 'foliage') m = new THREE.MeshStandardMaterial({ roughness: 0.8, metalness: 0, alphaTest: 0.5, side: THREE.DoubleSide });
      else if (kind === 'line') m = new THREE.LineBasicMaterial();
      else m = new THREE.PointsMaterial({ size: 4, sizeAttenuation: false });
      for (const [name, value] of Object.entries(p)) applyMaterial(m, kind, name, value);
      return add('material', m, kind, { shadows: p.shadows !== false && (kind === 'pbr' || kind === 'foliage') });
    },
    set(handle, name, value) {
      live();
      const r = get(handle, 'material', 'light', 'pass');
      if (r.what === 'material') return applyMaterial(r.obj, r.kind, name, rbMaterialParam(r.kind, name, value));
      if (r.what === 'light') {
        const v = rbLightParam(name, value), l = r.obj;
        if (name === 'direction') { l.position.set(-v[0], -v[1], -v[2]).normalize().multiplyScalar(100); l.target.position.set(0, 0, 0); }
        else if (name === 'position') l.position.set(...v);
        else if (name === 'color') l.color.set(v);
        else l.intensity = v;
        return;
      }
      r.extra[name] = rbPassParams(r.kind, { [name]: value })[name];
      if (compiled) throw new RbError('unsupported', 'pass parameters after compile (P3)');
    },
    node(geo, mat, m4) {
      const g = get(geo, 'geometry', 'model'); rbMatrix(m4);
      let obj;
      if (g.what === 'model') {
        obj = g.obj.clone(true);
        if (mat !== 0) { const m = get(mat, 'material').obj; obj.traverse((o) => { if (o.isMesh) o.material = m; }); }
      } else {
        const r = get(mat, 'material');
        obj = r.kind === 'line' ? new THREE.LineSegments(g.obj, r.obj) : r.kind === 'point' ? new THREE.Points(g.obj, r.obj) : new THREE.Mesh(g.obj, r.obj);
        obj.castShadow = obj.receiveShadow = !!r.extra.shadows;
      }
      obj.matrixAutoUpdate = false;
      obj.matrix.fromArray(m4);
      obj.matrixWorldNeedsUpdate = true;
      scene.add(obj);
      const h = add('node', obj);
      obj.traverse((o) => byObject.set(o, h));
      return h;
    },
    instances(geo, mat, count) {
      const g = get(geo, 'geometry', 'model');
      if (!Number.isInteger(count) || count < 1 || count > 1 << 20) throw new RbError('bad-count');
      if (g.what === 'model') {
        // D446 (P1): a model instanced as a whole: one InstancedMesh per mesh of it, each at instance matrix × the mesh's own
        const r = mat === 0 ? null : get(mat, 'material'), group = new THREE.Group(), subs = [];
        g.obj.updateMatrixWorld(true);
        g.obj.traverse((o) => {
          if (!o.isMesh) return;
          const im = new THREE.InstancedMesh(o.geometry, r ? r.obj : o.material, count);
          im.castShadow = im.receiveShadow = r ? !!r.extra.shadows : true;
          subs.push({ im, local: o.matrixWorld.clone() });
          group.add(im);
        });
        if (!subs.length) throw new RbError('bad-model', 'no mesh');
        scene.add(group);
        const h = add('instances', group, undefined, { count, subs });
        group.traverse((o) => byObject.set(o, h));
        return h;
      }
      const r = get(mat, 'material');
      if (r.kind === 'line' || r.kind === 'point') throw new RbError('unsupported', 'instanced ' + r.kind);
      const obj = new THREE.InstancedMesh(g.obj, r.obj, count);
      obj.castShadow = obj.receiveShadow = !!r.extra.shadows;
      scene.add(obj);
      return add('instances', obj, undefined, { count });
    },
    transforms(handle, matrices, from, to) {
      live();
      const r = get(handle, 'instances');
      if (!(matrices instanceof Float32Array) || !Number.isInteger(from) || !Number.isInteger(to) || from < 0 || to > r.extra.count
          || to <= from || matrices.length !== 16 * (to - from)) throw new RbError('bad-transforms');
      if (r.extra.subs) {
        const m = new THREE.Matrix4(), out = new THREE.Matrix4();
        for (const { im, local } of r.extra.subs) {
          for (let i = 0; i < to - from; i++) { m.fromArray(matrices, 16 * i); im.setMatrixAt(from + i, out.multiplyMatrices(m, local)); }
          im.instanceMatrix.needsUpdate = true;
          im.computeBoundingSphere();
        }
        return;
      }
      r.obj.instanceMatrix.array.set(matrices, 16 * from);
      r.obj.instanceMatrix.needsUpdate = true;
      r.obj.computeBoundingSphere();
    },
    visible(handle, on) {
      live();
      if (typeof on !== 'boolean') throw new RbError('bad-param', 'visible');
      get(handle, 'node', 'instances').obj.visible = on;
    },
    light(desc) {
      const d = rbLight(desc);
      let l;
      if (d.type === 'sun') {
        l = new THREE.DirectionalLight(d.color, d.intensity);
        l.position.set(30, 60, 20);
        scene.add(l.target);
        if (d.shadow) {
          l.castShadow = true; l.shadow.mapSize.set(d.shadowSize, d.shadowSize);
          Object.assign(l.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 250 });
          l.shadow.bias = -0.0004; l.shadow.normalBias = 0.02;
        }
      } else if (d.type === 'point') { l = new THREE.PointLight(d.color, d.intensity, 0, 2); l.castShadow = d.shadow; }
      else if (d.type === 'spot') { l = new THREE.SpotLight(d.color, d.intensity, 0, Math.PI / 5, 0.4, 2); l.castShadow = d.shadow; scene.add(l.target); }
      else l = new THREE.AmbientLight(d.color, d.intensity);
      scene.add(l);
      return add('light', l);
    },
    camera(desc) {
      const d = rbCamera(desc);
      const c = new THREE.PerspectiveCamera(d.fov, size.w / size.h, d.near, d.far);
      c.matrixAutoUpdate = false;
      lastCamera = c;
      return add('camera', c);
    },
    view(cam, m4) {
      live();
      const c = get(cam, 'camera').obj;
      c.matrix.fromArray(rbMatrix(m4));
      c.matrix.decompose(c.position, c.quaternion, c.scale);
      c.updateMatrixWorld(true);
    },
    jitter(x, y) {
      live();
      if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 1 || Math.abs(y) > 1) throw new RbError('bad-jitter');
      if (lastCamera) { if (x || y) lastCamera.setViewOffset(size.w, size.h, x, y, size.w, size.h); else lastCamera.clearViewOffset(); }
    },
    target(desc) {
      if (!desc || !Number.isInteger(desc.w) || !Number.isInteger(desc.h) || desc.w < 1 || desc.h < 1 || desc.w > 16384 || desc.h > 16384
          || !['rgba8', 'rgba16f'].includes(desc.format || 'rgba8')) throw new RbError('bad-target');
      return add('target', new THREE.WebGLRenderTarget(desc.w, desc.h, { type: desc.format === 'rgba16f' ? THREE.HalfFloatType : THREE.UnsignedByteType }));
    },
    pass(kind, params) {
      const p = rbPassParams(kind, params);
      if (!PASSES.includes(kind)) throw new RbError('unsupported', kind);
      if (compiled) throw new RbError('unsupported', 'a pass after compile (P3)');
      const h = add('pass', null, kind, p);
      passes.push(h);
      return h;
    },
    async compile() {
      live();
      if (!lastCamera) throw new RbError('no-camera');
      const t0 = performance.now();
      if (passes.length && !composer) {
        const want = new Map(passes.map((h) => [made.get(h).kind, made.get(h).extra]));
        composer = new PP.EffectComposer(renderer, { frameBufferType: rb.caps.halfFloat ? THREE.HalfFloatType : THREE.UnsignedByteType });
        composer.addPass(new PP.RenderPass(scene, lastCamera));
        const image = [];
        if (want.has('exposure')) renderer.toneMappingExposure = Math.pow(2, want.get('exposure').value ?? 0);
        if (want.has('bloom')) { const b = want.get('bloom'); image.push(new PP.BloomEffect({ intensity: b.intensity ?? 1, luminanceThreshold: b.threshold ?? 1, luminanceSmoothing: b.smoothing ?? 0.1, mipmapBlur: true, levels: b.levels ?? 6 })); }
        if (want.has('tonemap')) { const mode = { agx: 'AGX', aces: 'ACES_FILMIC', neutral: 'NEUTRAL', reinhard: 'REINHARD', linear: 'LINEAR' }[want.get('tonemap').mode || 'agx']; image.push(new PP.ToneMappingEffect({ mode: PP.ToneMappingMode[mode] })); }
        if (want.has('lens')) { const l = want.get('lens'); image.push(new PP.VignetteEffect({ darkness: l.vignette ?? 0.4 })); if (l.grain) { const n = new PP.NoiseEffect({ premultiply: true }); n.blendMode.opacity.value = l.grain; image.push(n); } }
        if (image.length) composer.addPass(new PP.EffectPass(lastCamera, ...image));
        if (want.has('smaa')) {
          const [search, area] = await Promise.all([blobImage(PP.SMAAEffect.searchImageDataURL), blobImage(PP.SMAAEffect.areaImageDataURL)]);
          const preset = { low: 'LOW', medium: 'MEDIUM', high: 'HIGH', ultra: 'ULTRA' }[want.get('smaa').preset || 'medium'];
          composer.addPass(new PP.EffectPass(lastCamera, new PP.SMAAEffect(search, area, PP.SMAAPreset[preset], PP.EdgeDetectionMode.COLOR)));
        } else if (want.has('fxaa')) composer.addPass(new PP.EffectPass(lastCamera, new PP.FXAAEffect()));
        composer.setSize(size.w, size.h, false);
      }
      await Promise.all([...made.values()].filter((x) => x.what === 'texture' && x.obj.userData.ready).map((x) => x.obj.userData.ready));
      await renderer.compileAsync(scene, lastCamera);
      compiled = true;
      return { ms: Math.round(performance.now() - t0) };
    },
    frame(desc) {
      live();
      if (!desc) throw new RbError('bad-frame');
      const c = get(desc.camera, 'camera').obj;
      if (!compiled) throw new RbError('not-compiled');
      if (c.aspect !== size.w / size.h) { c.aspect = size.w / size.h; c.updateProjectionMatrix(); }
      renderer.info.reset();
      if (composer) composer.render(desc.delta ?? 1 / 60); else renderer.render(scene, c);
    },
    pick(x, y) {
      live();
      if (!Number.isFinite(x) || !Number.isFinite(y)) throw new RbError('bad-pick');
      if (!lastCamera || x < 0 || y < 0 || x > size.w || y > size.h) return null;
      const ray = new THREE.Raycaster();
      ray.params.Points.threshold = 0.2;
      ray.params.Line.threshold = 0.004; // three's default is 1 world unit: a grid of lines would catch every pick (D443)
      ray.setFromCamera(new THREE.Vector2(x / size.w * 2 - 1, -(y / size.h) * 2 + 1), lastCamera);
      for (const hit of ray.intersectObjects(scene.children, true)) {
        let o = hit.object;
        while (o && !byObject.has(o)) o = o.parent;
        if (!o || !o.visible) continue;
        return { id: byObject.get(o), instance: hit.instanceId ?? null };
      }
      return null;
    },
    stats() {
      const i = renderer.info;
      return { draws: i.render.calls, triangles: i.render.triangles, programs: i.programs ? i.programs.length : 0,
               textures: i.memory.textures, geometries: i.memory.geometries, passes: passes.map((h) => made.get(h).kind) };
    },
    resize(w, h, scale = 1) {
      live();
      if (!Number.isInteger(w) || !Number.isInteger(h) || w < 1 || h < 1 || !(scale > 0 && scale <= 2)) throw new RbError('bad-size');
      Object.assign(size, { w, h, scale });
      renderer.setPixelRatio(scale);
      renderer.setSize(w, h, false);
      if (composer) composer.setSize(w, h, false);
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      for (const r of made.values()) if (r.obj && typeof r.obj.dispose === 'function') r.obj.dispose();
      if (composer) composer.dispose();
      renderer.dispose();
      made.clear();
    },
    on(event, fn) {
      if (!['lost', 'restored'].includes(event) || typeof fn !== 'function') throw new RbError('bad-event');
      canvas.addEventListener(event === 'lost' ? 'webglcontextlost' : 'webglcontextrestored', (e) => { if (event === 'lost') e.preventDefault(); fn(); });
    },
    gl: () => gl,
  };
  rb.resize(Math.max(1, canvas.width || 300), Math.max(1, canvas.height || 150), 1);
  return rb;
}
