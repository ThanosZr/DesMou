// DesMou scene engine · the three backend's own shader code for the v2 kinds (D449, P2): the sky dome, the water and the
// wet or sandy ground. GLSL for WebGL2 (a later WebGPU backend writes its WGSL); no library is imported here.
//
// The sky is the analytic daylight of A. J. Preetham, P. Shirley and B. Smits, "A Practical Analytic Model for Daylight"
// (SIGGRAPH 1999), with the constants and the single-scattering form that three.js's examples/jsm/objects/Sky.js uses (MIT,
// the three.js authors), written again here as the `sky` kind, with the moon, the stars and the timecycle's HDRIs. The water
// is a sum of Gerstner waves (J. Tessendorf, "Simulating Ocean Water", 2001; M. Finch, GPU Gems ch. 1, 2004): the long ones
// move the vertices, every one tilts the normal, the short ones fading with distance so they do not alias.

const NOISE = `
float dmHash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float dmNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(dmHash(i), dmHash(i + vec2(1.0, 0.0)), u.x), mix(dmHash(i + vec2(0.0, 1.0)), dmHash(i + vec2(1.0, 1.0)), u.x), u.y);
}`;

// the world position of a vertex (instanced or not), for the hooks' fragment code
const WORLD_VERTEX = `#include <project_vertex>
{ vec4 dmW = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
  dmW = instanceMatrix * dmW;
#endif
  vDmWorld = (modelMatrix * dmW).xyz; }`;

function inject(src, anchor, code, before = false) {
  if (!src.includes(anchor)) throw new Error('shader anchor missing: ' + anchor);
  return src.replace(anchor, before ? code + '\n' + anchor : anchor + '\n' + code);
}

export const SKY_VERTEX = `
varying vec3 vDir;
void main() {
  vDir = position;
  vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
  gl_Position = p.xyww;   // at the far plane: behind everything, wherever the camera is
}`;

export const SKY_FRAGMENT = `
uniform vec3 uSun, uMoon;
uniform float uTurbidity, uRayleigh, uMie, uMieG, uIntensity, uStars, uMoonI, uMix, uMapWeight, uMapIntensity, uMapFrom, uDisc, uTime, uHasA, uHasB;
uniform sampler2D uMapA, uMapB;
varying vec3 vDir;
const float DM_PI = 3.141592653589793;
const vec3 DM_RAYLEIGH = vec3(5.804542996261093E-6, 1.3562911419845635E-5, 3.0265902468824876E-5);
const vec3 DM_MIE = vec3(1.8399918514433978E14, 2.7798023919660528E14, 4.0790479543861094E14);
float dmSunE(float c) { return 1000.0 * max(0.0, 1.0 - exp(-((1.6110731556870734 - acos(clamp(c, -1.0, 1.0))) / 1.5))); }
vec3 dmAtmosphere(vec3 dir, vec3 sun) {
  float sunE = dmSunE(sun.y);
  vec3 bR = DM_RAYLEIGH * uRayleigh;
  vec3 bM = 0.434 * (0.2 * uTurbidity) * 10E-18 * DM_MIE * uMie;
  float zen = acos(max(0.0, dir.y));
  float inv = 1.0 / (cos(zen) + 0.15 * pow(93.885 - zen * 180.0 / DM_PI, -1.253));
  vec3 fex = exp(-(bR * 8.4E3 + bM * 1.25E3) * inv);
  float ct = dot(dir, sun);
  float rPh = 0.05968310365946075 * (1.0 + pow(ct * 0.5 + 0.5, 2.0));
  float g2 = uMieG * uMieG;
  float mPh = 0.07957747154594767 * (1.0 - g2) / pow(1.0 - 2.0 * uMieG * ct + g2, 1.5);
  vec3 ratio = (bR * rPh + bM * mPh) / (bR + bM);
  vec3 lin = pow(sunE * ratio * (1.0 - fex), vec3(1.5));
  lin *= mix(vec3(1.0), pow(sunE * ratio * fex, vec3(0.5)), clamp(pow(1.0 - sun.y, 5.0), 0.0, 1.0));
  vec3 l0 = 0.1 * fex + sunE * 19000.0 * fex * smoothstep(0.999956677, 0.999976677, ct) * uDisc;
  return pow((lin + l0) * 0.04 + vec3(0.0, 0.0003, 0.00075), vec3(1.0 / 2.4));
}
float dmHash3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
vec3 dmStars(vec3 dir) {
  vec3 p = dir * 180.0, c = floor(p), f = fract(p) - 0.5;
  float h = dmHash3(c);
  if (h < 0.986) return vec3(0.0);
  vec3 o = vec3(dmHash3(c + 3.1), dmHash3(c + 7.7), dmHash3(c + 1.3)) - 0.5;
  float b = smoothstep(0.14, 0.0, length(f - o * 0.6)) * (0.35 + 0.65 * fract(h * 91.7));
  b *= 0.8 + 0.2 * sin(uTime * (1.5 + 3.0 * fract(h * 13.1)) + h * 40.0);
  return b * mix(vec3(0.8, 0.86, 1.0), vec3(1.0, 0.9, 0.76), fract(h * 57.3));
}
void main() {
  vec3 dir = normalize(vDir);
  vec3 col = dmAtmosphere(dir, normalize(uSun));
  float above = smoothstep(-0.02, 0.06, dir.y);
  col += dmStars(dir) * uStars * above * 2.0;
  vec3 mo = normalize(uMoon);
  float mc = max(dot(dir, mo), 0.0);
  col += vec3(0.86, 0.9, 1.0) * uMoonI * above * (smoothstep(0.99994, 0.99996, mc) * 6.0 * uDisc + pow(mc, 300.0) * 0.12 + pow(mc, 12.0) * 0.015);
  if (uMapWeight > 0.0 && (uHasA > 0.5 || uHasB > 0.5)) {
    vec2 uv = vec2(atan(dir.z, dir.x) / (2.0 * DM_PI) + 0.5, 0.5 - asin(clamp(dir.y, -1.0, 1.0)) / DM_PI);
    vec3 a = uHasA > 0.5 ? texture2D(uMapA, uv).rgb * uMapIntensity : col;
    vec3 b = uHasB > 0.5 ? texture2D(uMapB, uv).rgb * uMapIntensity : col;
    float from = sin(radians(uMapFrom));
    col = mix(col, mix(a, b, uMix), uMapWeight * smoothstep(from, from + 0.12, dir.y));
  }
  gl_FragColor = vec4(col * uIntensity, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// v2's pbr: wet asphalt (darker and smoother; standing water where a fixed world-space mask says) and a fine relief (sand)
export function WET_HOOK(s) {
  s.vertexShader = inject(inject(s.vertexShader, '#include <common>', 'varying vec3 vDmWorld;'), '#include <project_vertex>', WORLD_VERTEX.replace('#include <project_vertex>\n', ''));
  s.fragmentShader = inject(s.fragmentShader, '#include <common>', 'varying vec3 vDmWorld;\nuniform float uWetness, uPuddles, uDetail;' + NOISE + `
float dmRelief(vec2 q) { return 0.010 * sin(q.x * 2.4 + q.y * 0.35 + dmNoise(q * 0.35) * 5.0) + 0.004 * dmNoise(q * 11.0); }`);
  s.fragmentShader = inject(s.fragmentShader, '#include <lights_physical_fragment>', `{
  vec2 q = vDmWorld.xz;
  float n = dmNoise(q * 0.11) * 0.65 + dmNoise(q * 0.37) * 0.35;
  float pud = smoothstep(0.60, 0.68, n) * uPuddles;
  float wet = clamp(uWetness * (0.75 + 0.5 * dmNoise(q * 0.9)) + pud, 0.0, 1.0);
  diffuseColor.rgb *= mix(1.0, 0.42, wet);
  roughnessFactor = mix(roughnessFactor, 0.10, wet * 0.8);
  roughnessFactor = mix(roughnessFactor, 0.02, pud);
  normal = normalize(mix(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz), pud));
  if (uDetail > 0.0) {
    float e = 0.04, h0 = dmRelief(q);
    vec3 g = vec3(-(dmRelief(q + vec2(e, 0.0)) - h0) / e, 0.0, -(dmRelief(q + vec2(0.0, e)) - h0) / e) * uDetail * 4.0;
    normal = normalize(normal + (viewMatrix * vec4(g, 0.0)).xyz);
    diffuseColor.rgb *= 0.9 + 0.2 * dmNoise(q * 2.3) * uDetail;
  }
}`, true);
}

// the water: Gerstner waves towards the shore (-x), the long ones displacing the vertices, all of them in the normal
const WAVES = `
const int DM_WAVES = 8;
const float DM_L[8] = float[8](60.0, 38.0, 22.0, 13.0, 7.5, 4.2, 2.6, 1.6);
const float DM_A[8] = float[8](0.50, 0.30, 0.16, 0.08, 0.040, 0.025, 0.015, 0.010);
const float DM_D[8] = float[8](190.0, 198.0, 172.0, 207.0, 160.0, 222.0, 141.0, 251.0);
const float DM_Q[8] = float[8](0.35, 0.40, 0.45, 0.50, 0.50, 0.50, 0.50, 0.50);
uniform float uTime, uWaves, uSpeed, uHeight;
vec2 dmDir(int i) { float a = radians(DM_D[i]); return vec2(cos(a), sin(a)); }
float dmPhase(int i, vec2 p) { float k = 6.2831853 / DM_L[i]; return k * dot(dmDir(i), p) - sqrt(9.81 * k) * uTime * uSpeed; }`;

export function WATER_HOOK(s) {
  s.vertexShader = inject(s.vertexShader, '#include <common>', 'varying vec3 vDmWorld;' + WAVES);
  s.vertexShader = inject(s.vertexShader, '#include <begin_vertex>', `{
  vec2 p = (modelMatrix * vec4(transformed, 1.0)).xz;
  for (int i = 0; i < 3; i++) {
    if (float(i) >= uWaves) break;
    float a = DM_A[i] * uHeight, ph = dmPhase(i, p);
    vec2 d = dmDir(i);
    transformed += vec3(d.x * DM_Q[i] * a * cos(ph), a * sin(ph), d.y * DM_Q[i] * a * cos(ph));
  }
}`);
  s.vertexShader = inject(s.vertexShader, '#include <project_vertex>', WORLD_VERTEX.replace('#include <project_vertex>\n', ''));
  s.fragmentShader = inject(s.fragmentShader, '#include <common>', 'varying vec3 vDmWorld;' + WAVES + `
uniform sampler2D uPlanarMap; uniform float uPlanarOn; uniform mat4 uMirrorVP;
vec3 dmWaveNormal(vec2 p, float dist) {
  vec3 n = vec3(0.0, 1.0, 0.0);
  for (int i = 0; i < DM_WAVES; i++) {
    if (float(i) >= uWaves) break;
    float k = 6.2831853 / DM_L[i], wa = k * DM_A[i] * uHeight * exp(-dist / (DM_L[i] * 30.0)), ph = dmPhase(i, p);
    vec2 d = dmDir(i);
    n += vec3(-d.x * wa * cos(ph), -DM_Q[i] * wa * sin(ph), -d.y * wa * cos(ph));
  }
  return normalize(n);
}`);
  s.fragmentShader = inject(s.fragmentShader, '#include <emissivemap_fragment>', `
vec3 dmWn = dmWaveNormal(vDmWorld.xz, length(vDmWorld - cameraPosition));
normal = normalize((viewMatrix * vec4(dmWn, 0.0)).xyz);`, true);
  s.fragmentShader = inject(s.fragmentShader, '#include <opaque_fragment>', `
if (uPlanarOn > 0.5) {
  vec4 c = uMirrorVP * vec4(vDmWorld.x + dmWn.x * 0.8, vDmWorld.y, vDmWorld.z + dmWn.z * 0.8, 1.0);
  vec3 r = texture2D(uPlanarMap, clamp(c.xy / c.w * 0.5 + 0.5, 0.001, 0.999)).rgb;
  float f = 0.02 + 0.98 * pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 5.0);
  outgoingLight = mix(outgoingLight, r, f);
}`, true);
}
