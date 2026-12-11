// DesMou scene engine · the colour grade of the final image (P3, D451; plan §2.2 `post`, layer 2: hue).
//
// Pure functions, no backend, so Node tests them: a grade of the world file (`grades`: white balance, lift/gamma/gain, contrast,
// hue, saturation, as GTA V's timecycle keeps one per key) baked into a 3D table of size³ RGBA8 texels (red fastest), over
// sRGB-encoded colour, the contract's lut(). The same grade gives the same bytes on every computer.

export const GRADE_DEFAULT = Object.freeze({ temperature: 0, tint: 0, saturation: 1, contrast: 1, hue: 0,
  lift: Object.freeze([0, 0, 0]), gamma: Object.freeze([1, 1, 1]), gain: Object.freeze([1, 1, 1]) });

const decode = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
const encode = (c) => (c <= 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);
const clamp01 = (v) => Math.min(1, Math.max(0, v));

// one colour (sRGB-encoded, 0..1) through a grade
export function gradeColour(grade, rgb) {
  const g = { ...GRADE_DEFAULT, ...(grade || {}) };
  // white balance on light (linear): warm is more red and less blue; a positive tint is magenta (less green)
  let c = rgb.map(decode);
  c = [c[0] * (1 + 0.18 * g.temperature), c[1] * (1 - 0.12 * g.tint), c[2] * (1 - 0.18 * g.temperature)];
  c = c.map((v) => encode(clamp01(v)));
  // lift, gamma, gain per channel (on the encoded value, as a colourist's wheels)
  c = c.map((v, i) => Math.pow(Math.max(0, g.gain[i] * v + g.lift[i] * (1 - v)), 1 / g.gamma[i]));
  // contrast about the middle
  c = c.map((v) => (v - 0.5) * g.contrast + 0.5);
  // hue: a rotation about the grey axis (Rodrigues)
  if (g.hue) {
    const a = (g.hue * Math.PI) / 180, k = 1 / Math.sqrt(3), cos = Math.cos(a), sin = Math.sin(a), t = (1 - cos) / 3;
    const [r, gg, b] = c;
    c = [r * (cos + t) + gg * (t - k * sin) + b * (t + k * sin), r * (t + k * sin) + gg * (cos + t) + b * (t - k * sin),
         r * (t - k * sin) + gg * (t + k * sin) + b * (cos + t)];
  }
  // saturation about the colour's own luma
  const y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  return c.map((v) => clamp01(y + (v - y) * g.saturation));
}

// the table of a grade: size³ RGBA8, red fastest, then green, then blue
export function gradeLut(grade, size = 32) {
  const data = new Uint8Array(size * size * size * 4), n = size - 1;
  for (let b = 0, i = 0; b < size; b++) {
    for (let g = 0; g < size; g++) {
      for (let r = 0; r < size; r++, i += 4) {
        const out = gradeColour(grade, [r / n, g / n, b / n]);
        data[i] = Math.round(out[0] * 255); data[i + 1] = Math.round(out[1] * 255); data[i + 2] = Math.round(out[2] * 255); data[i + 3] = 255;
      }
    }
  }
  return data;
}

// a table's colour at an sRGB-encoded colour (trilinear, as the card samples it): for the tests
export function gradeSample(data, size, rgb) {
  const n = size - 1, p = rgb.map((v) => clamp01(v) * n), i0 = p.map(Math.floor), f = p.map((v, k) => v - i0[k]);
  const at = (r, g, b) => { const j = ((Math.min(n, b) * size + Math.min(n, g)) * size + Math.min(n, r)) * 4; return [data[j], data[j + 1], data[j + 2]].map((v) => v / 255); };
  const out = [0, 0, 0];
  for (let dz = 0; dz < 2; dz++) for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) {
    const w = (dx ? f[0] : 1 - f[0]) * (dy ? f[1] : 1 - f[1]) * (dz ? f[2] : 1 - f[2]);
    const c = at(i0[0] + dx, i0[1] + dy, i0[2] + dz);
    for (let k = 0; k < 3; k++) out[k] += w * c[k];
  }
  return out;
}
