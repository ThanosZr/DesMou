// DesMou scene engine · the three.js render backend (D441; docs/DESMOU_SCENE_BACKEND_DESIGN.md §3).
//
// The only file of the engine that imports three.js (0.187.0) and postprocessing (6.39.6), both from DesMou itself
// (/scene-lib/, installed on a press and checked, D440). It implements the contract of ./contract.js on WebGL2.
// Today it draws the kinds pbr (with v2's wet asphalt and detail), unlit, emissive, foliage (alpha cut-out; its wind with
// P5), line, point, sky and water (D449), instanced models (D446), the lights sun (cascaded with three's CSM when it casts
// shadows), point, spot, ambient and sky (the environment of a sky material or an HDRI, prefiltered with PMREM), fog, and every
// pass of the contract (D451, P3: ./three-post.js; caps says so); sprite comes later. Every program is built in compile() with
// compileAsync, for the target the frames draw into (the composer's buffer), which does not hold the page (D435).
import { RB_PASSES, RB_PASS_ORDER, RB_VERSION, RbError, rbCamera, rbDrawn, rbFog, rbFogParam, rbGeometry, rbLight, rbLightParam, rbLut,
         rbMatrix, rbMaterialParam, rbMaterialParams, rbPassParam, rbPassParams } from './contract.js';
import { hdrHalf, hdrRead } from './hdr.js';
import { postChain } from './three-post.js';
import { SKY_FRAGMENT, SKY_VERTEX, WATER_HOOK, WET_HOOK } from './three-glsl.js';

const KINDS = ['pbr', 'unlit', 'emissive', 'foliage', 'line', 'point', 'sky', 'water'];
const PASSES = RB_PASS_ORDER.slice();
const LIGHTS = ['sun', 'point', 'spot', 'ambient', 'sky'];
// an HDRI's lamps reach 10^5, past a half float: clipped, as web/ocean.js did (D433)
const HDR_CLIP = 64;
// the sky kind's uniforms (contract name -> uniform) and the water's
const SKY_UNIFORMS = { sunElevation: 'uSunEl', sunAzimuth: 'uSunAz', moonElevation: 'uMoonEl', moonAzimuth: 'uMoonAz', turbidity: 'uTurbidity',
  rayleigh: 'uRayleigh', mie: 'uMie', mieG: 'uMieG', intensity: 'uIntensity', stars: 'uStars', moon: 'uMoonI', mix: 'uMix',
  mapWeight: 'uMapWeight', mapIntensity: 'uMapIntensity', mapFrom: 'uMapFrom' };
const WATER_UNIFORMS = { waves: 'uWaves', speed: 'uSpeed', height: 'uHeight' };
const WET_UNIFORMS = { wetness: 'uWetness', puddles: 'uPuddles', detail: 'uDetail' };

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
  renderer.shadowMap.type = THREE.PCFShadowMap; // 0.187: PCFSoftShadowMap is gone (it became this, with a warning)
  renderer.info.autoReset = false;
  const gl = renderer.getContext();
  const debug = gl.getExtension('WEBGL_debug_renderer_info');
  const scene = new THREE.Scene();
  if (opts.background !== undefined) scene.background = new THREE.Color(opts.background);
  const made = new Map(); // handle -> {what, kind?, obj, extra?}
  const byObject = new WeakMap();
  const passes = [];
  let next = 1, composer = null, post = null, lastCamera = null, disposed = false, compiled = false, csm = null, pmrem = null;
  const timed = [];        // materials whose uniforms follow frame({time}) (sky, water)
  const skyLights = [];    // {rec, target, pending}
  const planar = [];       // water nodes with a planar reflection: {obj, mat, rt, scale}
  const size = { w: canvas.width || 300, h: canvas.height || 150, scale: 1 };

  const live = () => { if (disposed) throw new RbError('disposed'); };
  const add = (what, obj, kind, extra) => { live(); const h = next++; made.set(h, { what, kind, obj, extra }); if (obj && typeof obj === 'object') byObject.set(obj, h); return h; };
  const get = (h, ...whats) => {
    const r = made.get(h);
    if (!r || (whats.length && !whats.includes(r.what))) throw new RbError('bad-handle', String(h));
    return r;
  };
  const colour = (c) => new THREE.Color(c);
  const tex = (h) => get(h, 'texture', 'environment').obj;
  const lutTex = (h) => { const r = get(h, 'texture'); if (!r.obj.isData3DTexture) throw new RbError('bad-handle', 'not a lut: ' + h); return r.obj; };
  // a shader hook on a built-in material (v2's wet ground, the water): its own uniforms, its own program key; chained after
  // CSM's own hook when the cascades are set up in compile()
  const hook = (m, key, fn, uniforms) => {
    m.userData.dm = { key, fn, uniforms };
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, uniforms); fn(s); };
    m.customProgramCacheKey = () => 'dm:' + key;
  };
  const dirOf = (el, az) => { const e = el * Math.PI / 180, a = az * Math.PI / 180; return new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)); };

  function applyMaterial(m, kind, name, value) {
    if (kind === 'sky') {
      const u = m.uniforms;
      if (name === 'map' || name === 'mapB') { u[name === 'map' ? 'uMapA' : 'uMapB'].value = tex(value); u[name === 'map' ? 'uHasA' : 'uHasB'].value = 1; return; }
      u[SKY_UNIFORMS[name]].value = value;
      if (name === 'sunElevation' || name === 'sunAzimuth') u.uSun.value.copy(dirOf(u.uSunEl.value, u.uSunAz.value));
      if (name === 'moonElevation' || name === 'moonAzimuth') u.uMoon.value.copy(dirOf(u.uMoonEl.value, u.uMoonAz.value));
      return;
    }
    if (kind === 'water' && WATER_UNIFORMS[name]) { m.userData.dm.uniforms[WATER_UNIFORMS[name]].value = value; return; }
    if (kind === 'water' && name === 'planar') { m.userData.planar = value; return; }
    if (kind === 'pbr' && WET_UNIFORMS[name]) {
      if (!m.userData.dm) throw new RbError('unsupported', name + ' on a pbr made without it'); // a define: set at creation
      m.userData.dm.uniforms[WET_UNIFORMS[name]].value = value; return;
    }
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
            kinds: KINDS.slice(), passes: PASSES.slice(), environment: true, lights: LIGHTS.slice(), fog: true, revision: THREE.REVISION },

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
      // D449: a model's own pictures (the street lamp's) are blob: URLs; three's ImageBitmapLoader fetch()es them, which the page's
      // connect-src refuses, so they are decoded as images (img-src allows blob:), as the TextureLoader does
      const loader = new GLTFLoader().register((parser) => { parser.textureLoader = new THREE.TextureLoader(parser.options.manager); return { name: 'desmou_images' }; });
      const gltf = await new Promise((ok, fail) => loader.parse(buffer, '', ok, () => fail(new RbError('bad-model'))));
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
    // v2: a Radiance picture as an equirectangular RGBA16F texture (no mipmaps: it is the sky's, seen large)
    environment(bytes) {
      live();
      if (!(bytes instanceof ArrayBuffer || ArrayBuffer.isView(bytes))) throw new RbError('bad-environment');
      const img = hdrRead(bytes);
      if (!img) throw new RbError('bad-environment', 'not a Radiance picture');
      const t = new THREE.DataTexture(hdrHalf(img, { clip: HDR_CLIP }), img.w, img.h, THREE.RGBAFormat, THREE.HalfFloatType);
      t.colorSpace = THREE.LinearSRGBColorSpace; t.mapping = THREE.EquirectangularReflectionMapping;
      t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping;
      t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.flipY = false; t.needsUpdate = true;
      return add('environment', t);
    },
    // v3 (D451): a 3D colour table (size³ RGBA8, red fastest) for the lut3d pass, read in sRGB-encoded space
    lut(desc) {
      live();
      const d = rbLut(desc);
      const t = new THREE.Data3DTexture(d.data.slice(), d.size, d.size, d.size);
      t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = THREE.NoColorSpace;
      t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping;
      t.generateMipmaps = false; t.unpackAlignment = 1; t.needsUpdate = true;
      return add('texture', t);
    },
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
      else if (kind === 'point') m = new THREE.PointsMaterial({ size: 4, sizeAttenuation: false });
      else if (kind === 'sky') {
        // D449: the dome behind everything; it follows the camera in its vertex shader and is drawn last, where nothing covers it
        m = new THREE.ShaderMaterial({ vertexShader: SKY_VERTEX, fragmentShader: SKY_FRAGMENT, side: THREE.BackSide, depthWrite: false, fog: false,
          uniforms: { uSun: { value: dirOf(30, 120) }, uMoon: { value: dirOf(-30, 300) }, uSunEl: { value: 30 }, uSunAz: { value: 120 },
            uMoonEl: { value: -30 }, uMoonAz: { value: 300 }, uTurbidity: { value: 2.5 }, uRayleigh: { value: 1.2 }, uMie: { value: 0.005 },
            uMieG: { value: 0.8 }, uIntensity: { value: 1 }, uStars: { value: 0 }, uMoonI: { value: 0 }, uMapA: { value: null }, uMapB: { value: null },
            uHasA: { value: 0 }, uHasB: { value: 0 }, uMix: { value: 0 }, uMapWeight: { value: 0 }, uMapIntensity: { value: 1 }, uMapFrom: { value: 3 },
            uDisc: { value: 1 }, uTime: { value: 0 } } });
        timed.push(m);
      } else if (kind === 'water') {
        // D449: Gerstner waves (the swell moves the vertices, every wave the normal), the environment's reflection; a planar one by tier
        m = new THREE.MeshStandardMaterial({ color: 0x16465f, roughness: 0.04, metalness: 0 });
        hook(m, 'water', WATER_HOOK, { uTime: { value: 0 }, uWaves: { value: 4 }, uSpeed: { value: 1 }, uHeight: { value: 0.4 },
          uPlanarMap: { value: null }, uPlanarOn: { value: 0 }, uMirrorVP: { value: new THREE.Matrix4() } });
        m.userData.planar = 0;
        timed.push(m);
      } else m = null;
      if (kind === 'pbr' && (p.wetness !== undefined || p.puddles !== undefined || p.detail !== undefined)) {
        hook(m, 'wet', WET_HOOK, { uWetness: { value: 0 }, uPuddles: { value: 0 }, uDetail: { value: 0 } });
      }
      for (const [name, value] of Object.entries(p)) applyMaterial(m, kind, name, value);
      return add('material', m, kind, { shadows: p.shadows !== false && (kind === 'pbr' || kind === 'foliage' || kind === 'water') });
    },
    set(handle, name, value) {
      live();
      const r = get(handle, 'material', 'light', 'pass', 'fog');
      if (r.what === 'material') return applyMaterial(r.obj, r.kind, name, rbMaterialParam(r.kind, name, value));
      if (r.what === 'fog') { const v = rbFogParam(name, value); if (name === 'color') r.obj.color.set(v); else r.obj.density = v; return; }
      if (r.what === 'light' && r.kind === 'csm') {
        // the cascaded sun: its desc until compile() makes the cascades, then the cascades themselves
        const v = rbLightParam(name, value), d = r.extra;
        if (name === 'refresh' || name === 'position') throw new RbError('unknown-param', 'light.' + name);
        d[name] = v;
        if (csm) applySun(d);
        return;
      }
      if (r.what === 'light' && r.kind === 'sky') {
        const v = rbLightParam(name, value);
        if (name === 'intensity') { r.extra.intensity = v; if (r.extra.applied) scene.environmentIntensity = v; }
        else if (name === 'refresh') r.extra.pending = r.extra.pending || v;
        else throw new RbError('unknown-param', 'light.' + name);
        return;
      }
      if (r.what === 'light') {
        const v = rbLightParam(name, value), l = r.obj;
        if (name === 'shadowFar' || name === 'refresh') throw new RbError('unknown-param', 'light.' + name);
        if (name === 'direction' && l.isSpotLight) { l.userData.dir = v; l.target.position.set(l.position.x + v[0], l.position.y + v[1], l.position.z + v[2]); }
        else if (name === 'direction') { l.position.set(-v[0], -v[1], -v[2]).normalize().multiplyScalar(100); l.target.position.set(0, 0, 0); }
        else if (name === 'position') {
          l.position.set(...v);
          if (l.isSpotLight) { const d = l.userData.dir || [0, -1, 0]; l.target.position.set(v[0] + d[0], v[1] + d[1], v[2] + d[2]); }
        }
        else if (name === 'color') l.color.set(v);
        else l.intensity = v;
        return;
      }
      // v3 (D451): a pass's parameters at any time (but a program's own after compile()); a table must be a lut's
      const v = rbPassParam(r.kind, name, value, compiled);
      if (RB_PASSES[r.kind][name].type === 'texture') lutTex(v);
      r.extra[name] = v;
      if (post) post.set(r.kind, name, v);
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
        if (r.kind === 'sky') { obj.castShadow = obj.receiveShadow = false; obj.frustumCulled = false; obj.renderOrder = 1e6; obj.raycast = () => {}; }
        if (r.kind === 'water') { obj.castShadow = false; if (r.obj.userData.planar > 0) planar.push({ obj, mat: r.obj, rt: null, scale: r.obj.userData.planar }); }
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
    // v3 (D451): only the first n instances drawn (InstancedMesh.count); the bounds again over those
    drawn(handle, n) {
      live();
      const r = get(handle, 'instances'), k = rbDrawn(n, r.extra.count);
      for (const im of r.extra.subs ? r.extra.subs.map((x) => x.im) : [r.obj]) { im.count = k; if (k) im.computeBoundingSphere(); }
    },
    visible(handle, on) {
      live();
      if (typeof on !== 'boolean') throw new RbError('bad-param', 'visible');
      get(handle, 'node', 'instances').obj.visible = on;
    },
    light(desc) {
      const d = rbLight(desc);
      let l;
      if (d.type === 'sun' && d.shadow) {
        // D449: a shadowed sun is cascaded (three's CSM, made in compile() once the camera is known); one per scene
        if ([...made.values()].some((x) => x.what === 'light' && x.kind === 'csm')) throw new RbError('unsupported', 'one shadowed sun');
        if (compiled) throw new RbError('unsupported', 'a shadowed sun after compile');
        return add('light', null, 'csm', { ...d, direction: [-0.4, -1, -0.3] });
      }
      if (d.type === 'sky') {
        const s = get(d.source, 'material', 'environment');
        if (s.what === 'material' && s.kind !== 'sky') throw new RbError('bad-handle', String(d.source));
        const rec = { source: s, size: d.size, intensity: d.intensity, pending: true, target: null, applied: false };
        skyLights.push(rec);
        return add('light', null, 'sky', rec);
      }
      if (d.type === 'sun') {
        l = new THREE.DirectionalLight(d.color, d.intensity);
        l.position.set(30, 60, 20);
        scene.add(l.target);
        if (d.shadow) {
          l.castShadow = true; l.shadow.mapSize.set(d.shadowSize, d.shadowSize);
          Object.assign(l.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 250 });
          l.shadow.bias = -0.0004; l.shadow.normalBias = 0.02;
        }
      } else if (d.type === 'point') { l = new THREE.PointLight(d.color, d.intensity, 0, 2); l.castShadow = d.shadow; if (d.shadow) l.shadow.mapSize.set(d.shadowSize, d.shadowSize); }
      else if (d.type === 'spot') {
        l = new THREE.SpotLight(d.color, d.intensity, 0, Math.PI / 4, 0.5, 2); l.castShadow = d.shadow; scene.add(l.target);
        if (d.shadow) { l.shadow.mapSize.set(d.shadowSize, d.shadowSize); l.shadow.bias = -0.0005; l.shadow.camera.near = 0.2; l.shadow.camera.far = 30; }
      }
      else l = new THREE.AmbientLight(d.color, d.intensity);
      scene.add(l);
      return add('light', l);
    },
    fog(desc) {
      const d = rbFog(desc);
      if (scene.fog) throw new RbError('unsupported', 'one fog');
      if (compiled) throw new RbError('unsupported', 'fog after compile');
      scene.fog = new THREE.FogExp2(d.color, d.density);
      return add('fog', scene.fog);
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
      if (compiled) throw new RbError('unsupported', 'a pass after compile');
      if (passes.some((h) => made.get(h).kind === kind)) throw new RbError('unsupported', 'one ' + kind + ' pass');
      for (const [name, value] of Object.entries(p)) if (RB_PASSES[kind][name].type === 'texture') lutTex(value);
      const h = add('pass', null, kind, p);
      passes.push(h);
      return h;
    },
    async compile() {
      live();
      if (!lastCamera) throw new RbError('no-camera');
      const t0 = performance.now();
      if (passes.length && !composer) {
        // D451 (P3): the final image's chain, in the contract's order (./three-post.js)
        const want = new Map(passes.map((h) => [made.get(h).kind, made.get(h).extra]));
        post = await postChain(THREE, PP, renderer, { scene, camera: lastCamera, halfFloat: rb.caps.halfFloat, want, blobImage, luts: lutTex });
        composer = post.composer;
        composer.setSize(size.w, size.h, false);
      }
      await Promise.all([...made.values()].filter((x) => x.what === 'texture' && x.obj.userData.ready).map((x) => x.obj.userData.ready));
      const sun = [...made.values()].find((x) => x.what === 'light' && x.kind === 'csm');
      if (sun) {
        const { CSM } = await import(lib + 'three/examples/jsm/csm/CSM.js');
        const d = sun.extra;
        csm = new CSM({ camera: lastCamera, parent: scene, cascades: d.cascades, maxFar: d.shadowFar, shadowMapSize: d.shadowSize,
                        lightDirection: new THREE.Vector3(...d.direction).normalize(), lightIntensity: d.intensity, lightNear: 1, lightFar: 900,
                        lightMargin: 150, shadowBias: -0.00015, mode: 'practical' });
        csm.fade = true;
        applySun(d);
        // every lit material takes the cascades (a lit one left out would add every cascade's light); a hook of ours runs after CSM's
        const seen = new Set();
        scene.traverse((o) => {
          for (const m of [].concat(o.material || [])) {
            if (!m || seen.has(m) || !(m.isMeshStandardMaterial || m.isMeshPhysicalMaterial || m.isMeshLambertMaterial || m.isMeshPhongMaterial)) continue;
            seen.add(m);
            const dm = m.userData.dm;
            csm.setupMaterial(m);
            const csmHook = m.onBeforeCompile;
            m.onBeforeCompile = (s, r) => { csmHook(s, r); if (dm) { Object.assign(s.uniforms, dm.uniforms); dm.fn(s); } };
            m.customProgramCacheKey = () => 'csm' + d.cascades + ':' + (dm ? dm.key : '');
          }
        });
      }
      if (skyLights.length) {
        pmrem = new THREE.PMREMGenerator(renderer);
        for (const s of skyLights) refreshSky(s);
      }
      for (const w of planar) {
        w.rt = new THREE.WebGLRenderTarget(4, 4, { type: rb.caps.halfFloat ? THREE.HalfFloatType : THREE.UnsignedByteType });
        w.mat.userData.dm.uniforms.uPlanarMap.value = w.rt.texture; w.mat.userData.dm.uniforms.uPlanarOn.value = 1;
        sizePlanar(w);
      }
      // the programs for the target the frames draw into: the composer's buffer (linear, no tone mapping) when there are passes,
      // built in parallel where the card can (compileAsync); then one frame drawn here, which builds the few programs compileAsync
      // does not know (the shadow maps' depth and the image passes' quads), so the first frame the page asks for builds none (D449)
      const was = renderer.getRenderTarget();
      renderer.setRenderTarget(composer ? composer.inputBuffer : null);
      try { await renderer.compileAsync(scene, lastCamera); } finally { renderer.setRenderTarget(was); }
      compiled = true;
      draw(lastCamera, 0, 0);
      if (post) post.settle();
      return { ms: Math.round(performance.now() - t0) };
    },
    frame(desc) {
      live();
      if (!desc) throw new RbError('bad-frame');
      const c = get(desc.camera, 'camera').obj;
      if (!compiled) throw new RbError('not-compiled');
      if (c.aspect !== size.w / size.h) { c.aspect = size.w / size.h; c.updateProjectionMatrix(); if (csm) csm.updateFrustums(); }
      draw(c, Number.isFinite(desc.time) ? desc.time : 0, desc.delta ?? 1 / 60);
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
               programNames: i.programs ? i.programs.map((x) => x.name) : [],
               textures: i.memory.textures, geometries: i.memory.geometries, passes: passes.map((h) => made.get(h).kind),
               passesOn: post ? post.passes.filter((k) => post.on(k)) : [] };
    },
    resize(w, h, scale = 1) {
      live();
      if (!Number.isInteger(w) || !Number.isInteger(h) || w < 1 || h < 1 || !(scale > 0 && scale <= 2)) throw new RbError('bad-size');
      Object.assign(size, { w, h, scale });
      renderer.setPixelRatio(scale);
      renderer.setSize(w, h, false);
      if (composer) composer.setSize(w, h, false);
      for (const p of planar) if (p.rt) sizePlanar(p);
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      for (const r of made.values()) if (r.obj && typeof r.obj.dispose === 'function') r.obj.dispose();
      if (csm) { csm.remove(); csm.dispose(); }
      for (const s of skyLights) if (s.target) s.target.dispose();
      for (const w of planar) if (w.rt) w.rt.dispose();
      if (pmrem) pmrem.dispose();
      if (post) post.dispose();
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
  function draw(c, time, delta) {
    for (const m of timed) (m.uniforms || m.userData.dm.uniforms).uTime.value = time;
    renderer.info.reset();
    for (const s of skyLights) if (s.pending) refreshSky(s);
    if (csm) csm.update();
    for (const w of planar) if (w.obj.visible) reflect(w, c);
    if (!composer) { renderer.render(scene, c); return; }
    // D451: the TAA's jitter on this frame's projection only (pick() and the next frame see the camera as it was)
    const buf = renderer.getDrawingBufferSize(drawSize);
    post.frame(c, buf.x, buf.y);
    try { composer.render(delta); } finally { post.done(c); }
  }
  const drawSize = new THREE.Vector2();
  // the cascaded sun's direction, colour, intensity and reach, on every cascade
  function applySun(d) {
    csm.lightDirection.set(...d.direction).normalize();
    for (const l of csm.lights) { l.color.set(d.color); l.intensity = d.intensity; l.shadow.normalBias = 0.04; }
    if (csm.maxFar !== d.shadowFar) { csm.maxFar = d.shadowFar; csm.updateFrustums(); }
  }
  // a sky light: its source prefiltered (PMREM) into the scene's environment; the sky's own sun disc is left out (the sun
  // light gives the highlights)
  function refreshSky(s) {
    s.pending = false;
    let target;
    if (s.source.what === 'environment') target = pmrem.fromEquirectangular(s.source.obj);
    else {
      if (!s.scene) { s.scene = new THREE.Scene(); const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), s.source.obj); dome.frustumCulled = false; s.scene.add(dome); }
      const u = s.source.obj.uniforms;
      u.uDisc.value = 0;
      try { target = pmrem.fromScene(s.scene, 0, 0.1, 10, { size: s.size }); } finally { u.uDisc.value = 1; }
    }
    if (s.target) s.target.dispose();
    s.target = target;
    scene.environment = target.texture;
    scene.environmentIntensity = s.intensity;
    s.applied = true;
  }
  function sizePlanar(w) {
    const k = w.scale * size.scale, rw = Math.max(16, Math.round(size.w * k)), rh = Math.max(16, Math.round(size.h * k));
    if (w.rt.width !== rw || w.rt.height !== rh) w.rt.setSize(rw, rh);
  }
  // the planar reflection: the scene seen from the camera mirrored in the water's plane, into the water's target; the shadow
  // maps of the frame are not drawn again
  const mirror = new THREE.PerspectiveCamera();
  function reflect(w, c) {
    const h = w.obj.matrixWorld.elements[13];
    const eye = new THREE.Vector3().setFromMatrixPosition(c.matrixWorld);
    const ahead = new THREE.Vector3(0, 0, -1).applyMatrix4(c.matrixWorld);
    const up = new THREE.Vector3(0, 1, 0).transformDirection(c.matrixWorld);
    mirror.copy(c);
    mirror.matrixAutoUpdate = true;
    mirror.position.set(eye.x, 2 * h - eye.y, eye.z);
    mirror.up.set(up.x, -up.y, up.z);
    mirror.lookAt(ahead.x, 2 * h - ahead.y, ahead.z);
    mirror.updateMatrixWorld(true);
    mirror.projectionMatrix.copy(c.projectionMatrix);
    mirror.projectionMatrixInverse.copy(c.projectionMatrixInverse);
    w.mat.userData.dm.uniforms.uMirrorVP.value.multiplyMatrices(mirror.projectionMatrix, mirror.matrixWorldInverse);
    const was = renderer.getRenderTarget(), auto = renderer.shadowMap.autoUpdate;
    w.obj.visible = false;
    renderer.shadowMap.autoUpdate = false;
    try { renderer.setRenderTarget(w.rt); renderer.clear(); renderer.render(scene, mirror); }
    finally { renderer.setRenderTarget(was); renderer.shadowMap.autoUpdate = auto; w.obj.visible = true; }
  }

  rb.resize(Math.max(1, canvas.width || 300), Math.max(1, canvas.height || 150), 1);
  return rb;
}
