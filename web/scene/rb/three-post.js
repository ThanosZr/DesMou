// DesMou scene engine · the three backend's final image (P3, D451; plan §2.2 `post` and `aa`; contract v3).
//
// The passes of the contract on pmndrs/postprocessing's composer (6.39.6), with five pieces of our own where the library has none
// or one that cannot be switched without building a program again:
//   taa       a pass: the frame jittered by the backend (Halton 2, 3), the history reprojected by the depth and the camera's last
//             view, clamped to the pixel's 3×3 neighbourhood in YCoCg and weighted by 1/(1+luma) (Karis 2014), kept by `feedback`;
//   exposure  an effect of its own pass (before the bloom, which reads its pass's input): × 2^value, and with `adapt` the eye's
//             adaptation, the image's geometric mean luminance measured on the card (64×64 log luminance, its last mip) and
//             followed over time, towards middle grey within ± `range` stops; nothing is read back;
//   lut3d     an effect: two 3D tables blended by `mix`, sampled in sRGB-encoded space after the tone mapping, by `strength`;
//   lens      an effect of its own pass (it samples its input): vignette, film grain, chromatic aberration;
//   bloom, tonemap, smaa, fxaa: the library's, blended NORMAL so `on` is an opacity (SRC ignores it), never a new program.
// Every parameter is a uniform, so set(pass, …) after compile() builds nothing; bloom.levels, tonemap.mode and smaa.preset are
// a program's own (the contract's RB_PASS_FIXED).
import { RB_PASS_ORDER } from './contract.js';

const FULL_VERTEX = 'varying vec2 vUv;\nvoid main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';

// the Halton sequence of base b at index i (1-based), within (0, 1)
export function postHalton(i, b) {
  let f = 1, r = 0;
  for (let n = i; n > 0; n = Math.floor(n / b)) { f /= b; r += f * (n % b); }
  return r;
}
// the jitter of frame n in pixels (−0.5…0.5), 8 positions
export const postJitter = (n) => [postHalton((n % 8) + 1, 2) - 0.5, postHalton((n % 8) + 1, 3) - 0.5];

const TAA_FRAGMENT = `
uniform sampler2D tCurrent, tHistory, tDepth;
uniform mat4 uInvVP, uPrevVP;
uniform vec2 uTexel;
uniform float uFeedback, uReset;
varying vec2 vUv;
vec3 dmYCoCg(vec3 c) { return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 dmRGB(vec3 c) { return vec3(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z); }
vec3 dmTone(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b))); }
vec3 dmUntone(vec3 c) { return c / max(1e-4, 1.0 - max(c.r, max(c.g, c.b))); }
void main() {
  vec3 cur = dmTone(max(texture2D(tCurrent, vUv).rgb, 0.0));
  vec3 lo = vec3(1e9), hi = vec3(-1e9), m1 = vec3(0.0), m2 = vec3(0.0);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec3 s = dmYCoCg(dmTone(max(texture2D(tCurrent, vUv + vec2(float(i), float(j)) * uTexel).rgb, 0.0)));
    lo = min(lo, s); hi = max(hi, s); m1 += s; m2 += s * s;
  }
  // the variance clip (Salvi 2016) inside the min/max box
  vec3 mu = m1 / 9.0, sigma = sqrt(max(m2 / 9.0 - mu * mu, 0.0));
  lo = max(lo, mu - 1.25 * sigma); hi = min(hi, mu + 1.25 * sigma);
  float depth = min(texture2D(tDepth, vUv).r, 0.99999);
  vec4 world = uInvVP * vec4(vUv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
  world /= world.w;
  vec4 prev = uPrevVP * world;
  vec2 puv = prev.xy / prev.w * 0.5 + 0.5;
  vec3 hist = dmYCoCg(texture2D(tHistory, puv).rgb);
  hist = dmRGB(clamp(hist, lo, hi));
  float keep = uFeedback;
  if (uReset > 0.5 || any(lessThan(puv, vec2(0.0))) || any(greaterThan(puv, vec2(1.0)))) keep = 0.0;
  // within the tone-mapped range, so the inverse stays finite (a value near 1 would come back as 10^4, a firefly the bloom spreads
  // and the history keeps), at most 99 in HDR
  gl_FragColor = vec4(dmUntone(clamp(mix(cur, hist, keep), 0.0, 0.99)), 1.0);
}`;
const COPY_FRAGMENT = 'uniform sampler2D tInput;\nvarying vec2 vUv;\nvoid main(){ gl_FragColor = texture2D(tInput, vUv); }';
const LOG_LUMA_FRAGMENT = `uniform sampler2D tInput;
varying vec2 vUv;
void main(){ vec3 c = texture2D(tInput, vUv).rgb; gl_FragColor = vec4(log2(max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 1e-4)), 0.0, 0.0, 1.0); }`;
const ADAPT_FRAGMENT = `uniform sampler2D tLum, tPrev;
uniform float uRate, uReset, uLod;
varying vec2 vUv;
void main(){ float cur = textureLod(tLum, vec2(0.5), uLod).r; float prev = texture2D(tPrev, vec2(0.5)).r;
  gl_FragColor = vec4(uReset > 0.5 ? cur : prev + (cur - prev) * uRate, 0.0, 0.0, 1.0); }`;
const EXPOSURE_FRAGMENT = `uniform sampler2D dmAdapted;
uniform float dmExposure, dmAdapt, dmRange, dmExposureOn;
void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
  float k = dmExposure;
  if (dmAdapt > 0.5) { float avg = exp2(texture2D(dmAdapted, vec2(0.5)).r); k *= clamp(0.18 / max(avg, 1e-4), exp2(-dmRange), exp2(dmRange)); }
  outputColor = vec4(inputColor.rgb * mix(1.0, k, dmExposureOn), inputColor.a);
}`;
const GRADE_FRAGMENT = `uniform mediump sampler3D dmLutA;
uniform mediump sampler3D dmLutB;
uniform float dmGradeMix, dmGradeStrength, dmLutScale, dmLutOffset;
vec3 dmEncode(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c)); }
vec3 dmDecode(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)); }
void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
  vec3 p = dmEncode(clamp(inputColor.rgb, 0.0, 1.0)) * dmLutScale + dmLutOffset;
  vec3 g = mix(texture(dmLutA, p).rgb, texture(dmLutB, p).rgb, dmGradeMix);
  outputColor = vec4(mix(inputColor.rgb, dmDecode(g), dmGradeStrength), inputColor.a);
}`;
const LENS_FRAGMENT = `uniform float dmVignette, dmGrain, dmAberration, dmLensOn;
void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
  vec3 c = inputColor.rgb;
  vec2 d = uv - 0.5;
  if (dmAberration > 0.0) {
    vec2 o = d * dmAberration * 2.0;
    c.r = texture2D(inputBuffer, uv - o).r;
    c.b = texture2D(inputBuffer, uv + o).b;
  }
  float r = length(d * vec2(aspect, 1.0)) / length(vec2(aspect, 1.0) * 0.5);
  c *= mix(1.0, 1.0 - smoothstep(0.35, 1.05, r) * 0.85, dmVignette);
  float n = fract(sin(dot(floor(uv * resolution) + fract(time * 7.13) * 97.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
  c += n * dmGrain * 0.12 * sqrt(max(c, 0.0));
  outputColor = vec4(mix(inputColor.rgb, max(c, 0.0), dmLensOn), inputColor.a);
}`;

// the chain: { composer, set(kind, name, value), on(kind), frame(camera) → [jx, jy] | null, done(camera), resize(w, h), passes }
export async function postChain(THREE, PP, renderer, { scene, camera, halfFloat, want, blobImage, luts }) {
  const type = halfFloat ? THREE.HalfFloatType : THREE.UnsignedByteType;
  const composer = new PP.EffectComposer(renderer, { frameBufferType: type });
  composer.addPass(new PP.RenderPass(scene, camera));
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  quad.frustumCulled = false;
  const flat = new THREE.Scene();
  flat.add(quad);
  const run = (material, target) => { quad.material = material; renderer.setRenderTarget(target); renderer.render(flat, ortho); };
  const shader = (fragmentShader, uniforms) => new THREE.ShaderMaterial({ vertexShader: FULL_VERTEX, fragmentShader, uniforms, depthTest: false, depthWrite: false });
  const ctl = {}; // kind -> { params, apply(name, value) }
  const p = (kind) => want.get(kind) || {};
  const opacity = (effect, on) => { effect.blendMode.opacity.value = on ? 1 : 0; };
  // an anti-aliasing pass off costs nothing (skipped), unless it is the one that draws to the screen (then it lets its input through)
  const toggle = (pass, effect, on) => { if (pass.renderToScreen) { pass.enabled = true; opacity(effect, on); } else pass.enabled = on; };
  const owned = []; // targets and materials to dispose

  // the anti-aliasing in time, on the HDR image
  let taa = null, frameNo = 0;
  if (want.has('taa')) {
    const rt = () => new THREE.WebGLRenderTarget(1, 1, { type, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    const history = [rt(), rt()];
    const resolve = shader(TAA_FRAGMENT, { tCurrent: { value: null }, tHistory: { value: null }, tDepth: { value: null }, uInvVP: { value: new THREE.Matrix4() },
      uPrevVP: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2(1, 1) }, uFeedback: { value: p('taa').feedback ?? 0.9 }, uReset: { value: 1 } });
    const copy = shader(COPY_FRAGMENT, { tInput: { value: null } });
    owned.push(...history, resolve, copy);
    const pass = new PP.Pass('DesMouTAA');
    pass.needsDepthTexture = true;
    pass.needsSwap = true;
    pass.setDepthTexture = (t) => { resolve.uniforms.tDepth.value = t; };
    pass.getDepthTexture = () => resolve.uniforms.tDepth.value;
    let read = 0;
    pass.setSize = (w, h) => { for (const t of history) t.setSize(w, h); resolve.uniforms.uTexel.value.set(1 / w, 1 / h); resolve.uniforms.uReset.value = 1; };
    pass.render = (r, input, output) => {
      const u = resolve.uniforms;
      u.tCurrent.value = input.texture; u.tHistory.value = history[read].texture;
      run(resolve, history[1 - read]);
      u.uReset.value = 0;
      copy.uniforms.tInput.value = history[1 - read].texture;
      run(copy, pass.renderToScreen ? null : output);
      read = 1 - read;
    };
    composer.addPass(pass);
    const prevVP = new THREE.Matrix4(), view = new THREE.Matrix4(), proj0 = new THREE.Matrix4();
    taa = { pass, resolve, prevVP, view, proj0, first: true };
    ctl.taa = { params: { on: true, ...p('taa') }, apply(name, v) {
      if (name === 'feedback') resolve.uniforms.uFeedback.value = v;
      if (name === 'on') { pass.enabled = v; resolve.uniforms.uReset.value = 1; }
    } };
  }

  // layer 1: the exposure (its own pass, so the bloom sees the exposed image), measured for the eye's adaptation
  if (want.has('exposure')) {
    const LOG2_SIZE = 6;
    const lum = new THREE.WebGLRenderTarget(1 << LOG2_SIZE, 1 << LOG2_SIZE, { type: THREE.HalfFloatType, depthBuffer: false,
      minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true });
    const adapted = [0, 1].map(() => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }));
    const logLuma = shader(LOG_LUMA_FRAGMENT, { tInput: { value: null } });
    const adapt = shader(ADAPT_FRAGMENT, { tLum: { value: lum.texture }, tPrev: { value: null }, uRate: { value: 1 }, uReset: { value: 1 }, uLod: { value: LOG2_SIZE } });
    owned.push(lum, ...adapted, logLuma, adapt);
    const e = p('exposure');
    const effect = new PP.Effect('DesMouExposure', EXPOSURE_FRAGMENT, { blendFunction: PP.BlendFunction.SRC, uniforms: new Map([
      ['dmAdapted', new THREE.Uniform(adapted[0].texture)], ['dmExposure', new THREE.Uniform(Math.pow(2, e.value ?? 0))],
      ['dmAdapt', new THREE.Uniform(e.adapt ? 1 : 0)], ['dmRange', new THREE.Uniform(e.range ?? 1)], ['dmExposureOn', new THREE.Uniform(1)]]) });
    let speed = e.speed ?? 1.5, side = 0;
    effect.update = (r, input, dt) => {
      logLuma.uniforms.tInput.value = input.texture;
      const was = r.getRenderTarget();
      run(logLuma, lum);
      adapt.uniforms.tPrev.value = adapted[side].texture;
      adapt.uniforms.uRate.value = 1 - Math.exp(-Math.max(0, dt || 0) * speed);
      run(adapt, adapted[1 - side]);
      adapt.uniforms.uReset.value = 0;
      side = 1 - side;
      effect.uniforms.get('dmAdapted').value = adapted[side].texture;
      r.setRenderTarget(was);
    };
    composer.addPass(new PP.EffectPass(camera, effect));
    ctl.exposure = { params: { on: true, ...e }, apply(name, v) {
      const u = effect.uniforms;
      if (name === 'value') u.get('dmExposure').value = Math.pow(2, v);
      else if (name === 'adapt') { u.get('dmAdapt').value = v ? 1 : 0; adapt.uniforms.uReset.value = 1; } // set again: from the picture as it is
      else if (name === 'range') u.get('dmRange').value = v;
      else if (name === 'speed') speed = v;
      else if (name === 'on') { u.get('dmExposureOn').value = v ? 1 : 0; adapt.uniforms.uReset.value = 1; }
    } };
  }

  // layers 1 and 2 in one pass: the bloom (added in HDR), the tone mapping, the grade
  const image = [];
  if (want.has('bloom')) {
    const b = p('bloom');
    const effect = new PP.BloomEffect({ blendFunction: PP.BlendFunction.ADD, intensity: b.intensity ?? 1, luminanceThreshold: b.threshold ?? 1,
      luminanceSmoothing: b.smoothing ?? 0.1, mipmapBlur: true, levels: b.levels ?? 6, radius: b.radius ?? 0.7 });
    image.push(effect);
    ctl.bloom = { params: { on: true, ...b }, apply(name, v) {
      if (name === 'intensity') effect.uniforms.get('intensity').value = v;
      else if (name === 'threshold') effect.luminanceMaterial.threshold = v;
      else if (name === 'smoothing') effect.luminanceMaterial.smoothing = v;
      else if (name === 'radius') effect.mipmapBlurPass.radius = v;
      else if (name === 'on') opacity(effect, v);
    } };
  }
  if (want.has('tonemap')) {
    const t = p('tonemap');
    const mode = { agx: 'AGX', aces: 'ACES_FILMIC', neutral: 'NEUTRAL', reinhard: 'REINHARD', linear: 'LINEAR' }[t.mode || 'agx'];
    const effect = new PP.ToneMappingEffect({ blendFunction: PP.BlendFunction.NORMAL, mode: PP.ToneMappingMode[mode] });
    image.push(effect);
    ctl.tonemap = { params: { on: true, ...t }, apply(name, v) { if (name === 'on') opacity(effect, v); } };
  }
  if (want.has('lut3d')) {
    const g = p('lut3d');
    const lutOf = (h) => (h ? luts(h) : null);
    const neutral = (() => { const d = new Uint8Array(8 * 4); for (let i = 0; i < 8; i++) d.set([(i & 1) * 255, ((i >> 1) & 1) * 255, ((i >> 2) & 1) * 255, 255], 4 * i); return d; })();
    const identity = new THREE.Data3DTexture(neutral, 2, 2, 2);
    for (const k of ['minFilter', 'magFilter']) identity[k] = THREE.LinearFilter;
    identity.wrapS = identity.wrapT = identity.wrapR = THREE.ClampToEdgeWrapping; identity.unpackAlignment = 1; identity.needsUpdate = true;
    owned.push(identity);
    const a = lutOf(g.lut) || identity;
    const effect = new PP.Effect('DesMouGrade', GRADE_FRAGMENT, { blendFunction: PP.BlendFunction.SRC, uniforms: new Map([
      ['dmLutA', new THREE.Uniform(a)], ['dmLutB', new THREE.Uniform(lutOf(g.lutB) || a)], ['dmGradeMix', new THREE.Uniform(g.mix ?? 0)],
      ['dmGradeStrength', new THREE.Uniform(g.strength ?? 1)],
      ['dmLutScale', new THREE.Uniform(1)], ['dmLutOffset', new THREE.Uniform(0)]]) });
    const scale = (t) => { const n = t.image.width; effect.uniforms.get('dmLutScale').value = (n - 1) / n; effect.uniforms.get('dmLutOffset').value = 0.5 / n; };
    scale(a);
    image.push(effect);
    const state = { strength: g.strength ?? 1, on: true };
    ctl.lut3d = { params: { on: true, ...g }, apply(name, v) {
      const u = effect.uniforms;
      if (name === 'lut') { const t = lutOf(v); u.get('dmLutA').value = t; scale(t); }
      else if (name === 'lutB') u.get('dmLutB').value = lutOf(v);
      else if (name === 'mix') u.get('dmGradeMix').value = v;
      else if (name === 'strength' || name === 'on') { state[name] = v; u.get('dmGradeStrength').value = state.on ? state.strength : 0; }
    } };
  }
  if (image.length) composer.addPass(new PP.EffectPass(camera, ...image));

  // the anti-aliasing of the finished image
  if (want.has('smaa')) {
    const s = p('smaa');
    const [search, area] = await Promise.all([blobImage(PP.SMAAEffect.searchImageDataURL), blobImage(PP.SMAAEffect.areaImageDataURL)]);
    const preset = { low: 'LOW', medium: 'MEDIUM', high: 'HIGH', ultra: 'ULTRA' }[s.preset || 'medium'];
    const effect = new PP.SMAAEffect(search, area, PP.SMAAPreset[preset], PP.EdgeDetectionMode.COLOR);
    effect.blendMode.blendFunction = PP.BlendFunction.NORMAL;
    const pass = new PP.EffectPass(camera, effect);
    composer.addPass(pass);
    ctl.smaa = { params: { on: true, ...s }, apply(name, v) { if (name === 'on') toggle(pass, effect, v); } };
  }
  if (want.has('fxaa')) {
    const f = p('fxaa');
    const effect = new PP.FXAAEffect({ blendFunction: PP.BlendFunction.NORMAL });
    const pass = new PP.EffectPass(camera, effect);
    composer.addPass(pass);
    ctl.fxaa = { params: { on: true, ...f }, apply(name, v) { if (name === 'on') toggle(pass, effect, v); } };
  }
  // layer 3: the lens and the screen, last (its own pass: the aberration samples its input; the grain is not smoothed away)
  if (want.has('lens')) {
    const l = p('lens');
    const effect = new PP.Effect('DesMouLens', LENS_FRAGMENT, { blendFunction: PP.BlendFunction.SRC, attributes: PP.EffectAttribute.CONVOLUTION,
      uniforms: new Map([['dmVignette', new THREE.Uniform(l.vignette ?? 0.4)], ['dmGrain', new THREE.Uniform(l.grain ?? 0)],
        ['dmAberration', new THREE.Uniform(l.aberration ?? 0)], ['dmLensOn', new THREE.Uniform(1)]]) });
    composer.addPass(new PP.EffectPass(camera, effect));
    ctl.lens = { params: { on: true, ...l }, apply(name, v) {
      const u = effect.uniforms;
      if (name === 'on') u.get('dmLensOn').value = v ? 1 : 0;
      else u.get({ vignette: 'dmVignette', grain: 'dmGrain', aberration: 'dmAberration' }[name]).value = v;
    } };
  }


  return {
    composer, passes: RB_PASS_ORDER.filter((k) => ctl[k]),
    // after compile()'s own frame, drawn with every pass on (so every program is built): the passes asked to start off
    settle() { for (const c of Object.values(ctl)) if (c.params.on === false) c.apply('on', false); },
    set(kind, name, value) { const c = ctl[kind]; if (!c) return; c.params[name] = value; c.apply(name, value); },
    on: (kind) => !!(ctl[kind] && ctl[kind].params.on !== false),
    // before the frame: the camera jittered for the TAA (the projection without it kept for the reprojection)
    frame(c, w, h) {
      if (!taa || !taa.pass.enabled) { if (taa) taa.first = true; return null; }
      const [jx, jy] = postJitter(frameNo++);
      taa.proj0.copy(c.projectionMatrix);
      const e = c.projectionMatrix.elements;
      e[8] += (2 * jx) / w; e[9] += (2 * jy) / h;
      c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
      const u = taa.resolve.uniforms;
      u.uInvVP.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).invert();
      if (taa.first) { u.uReset.value = 1; taa.first = false; }
      u.uPrevVP.value.copy(taa.prevVP);
      taa.prevVP.multiplyMatrices(taa.proj0, c.matrixWorldInverse);
      return [jx, jy];
    },
    done(c) {
      if (!taa || !taa.pass.enabled) return;
      c.projectionMatrix.copy(taa.proj0);
      c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    },
    // a cut (a new tier, a jump of the hour): the history and the adaptation start again
    reset() { if (taa) taa.resolve.uniforms.uReset.value = 1; },
    dispose() { for (const x of owned) x.dispose(); quad.geometry.dispose(); },
  };
}
