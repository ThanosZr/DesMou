// DesMou scene engine · the day's cycle of the Ocean Drive scene (P2, D449; plan §2.2 `sky` and `lighting`, §6.2).
//
// Pure functions, no backend, so Node tests them: the hour at a moment of the drive (the world's `day`: one cycle in `minutes`,
// starting at `start`), the two keys of the timecycle around an hour and how far between them (wrapping round midnight), the
// sun and the moon over the street (the sea to the east, +x; north along -z) and the look of each kind of sky. The same hour
// gives the same light on every computer.

export const CYCLE_SKIES = Object.freeze({
  // turbidity, Rayleigh and Mie of the analytic sky; the fog's colour (linear) at an exposure of 0; the sun's colour
  dawn: { turbidity: 4.5, rayleigh: 2.0, mie: 0.006, mieG: 0.82, fog: [0.60, 0.50, 0.50], sun: [1.0, 0.72, 0.52] },
  day: { turbidity: 2.6, rayleigh: 1.1, mie: 0.004, mieG: 0.80, fog: [0.62, 0.72, 0.84], sun: [1.0, 0.96, 0.90] },
  dusk: { turbidity: 6.0, rayleigh: 2.6, mie: 0.008, mieG: 0.86, fog: [0.58, 0.40, 0.32], sun: [1.0, 0.62, 0.38] },
  night: { turbidity: 2.0, rayleigh: 1.0, mie: 0.003, mieG: 0.75, fog: [0.020, 0.026, 0.045], sun: [1.0, 0.62, 0.38] },
});

const wrap24 = (h) => ((h % 24) + 24) % 24;
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const cycleSmooth = smooth;

// the hour of the drive at `t` seconds
export function cycleHour(day, t) {
  return wrap24(day.start + (t * 24) / (day.minutes * 60));
}

// the keys a (at or before the hour) and b (after it) and the smoothed weight w of b; the blended values
export function cycleAt(keys, hour) {
  const h = wrap24(hour), n = keys.length;
  let i = keys.findIndex((k) => k.hour > h);
  if (i === -1) i = 0;
  const a = keys[(i - 1 + n) % n], b = keys[i];
  const span = wrap24(b.hour - a.hour) || 24, w = smooth(0, 1, wrap24(h - a.hour) / span);
  const lerp = (x, y) => x + (y - x) * w;
  return { a, b, w, exposure: lerp(a.exposure, b.exposure), fog: lerp(a.fog, b.fog), wind: lerp(a.wind, b.wind), lamps: lerp(a.lamps, b.lamps),
           bloom: lerp(a.bloom ?? 1, b.bloom ?? 1) };
}

// the sun: rises at 06:24 over the sea (east, 90°), 70° high at 13:09 in the south, sets at 19:54 behind the city (west);
// at night it goes on below the horizon, so the twilight is continuous. Degrees: elevation, azimuth from north towards east.
export const CYCLE_SUN = Object.freeze({ rise: 6.4, set: 19.9, top: 70 });
export function sunAt(hour) {
  const noon = (CYCLE_SUN.rise + CYCLE_SUN.set) / 2, half = (CYCLE_SUN.set - CYCLE_SUN.rise) / 2;
  let x = (wrap24(hour) - noon) / half;
  if (x < -12 / half) x += 24 / half;
  return { elevation: CYCLE_SUN.top * Math.cos((x * Math.PI) / 2), azimuth: 180 + 90 * x };
}
// the moon, one phase all year: rises at 19:30 in the east, 55° high at 01:30, sets at 07:30 in the west
export function moonAt(hour) {
  const m = wrap24(hour - 19.5), x = (m - 6) / 6;
  return { elevation: 55 * Math.cos((Math.min(Math.abs(x), 2) * Math.PI) / 2), azimuth: 180 + 90 * x };
}
// a direction towards a body (elevation, azimuth in degrees): x east, y up, z south
export function cycleDirection(elevation, azimuth) {
  const e = (elevation * Math.PI) / 180, a = (azimuth * Math.PI) / 180;
  return [Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)];
}

// everything the sky and the light need at an hour: the keys' blend, the bodies, how much of each lights the street, the
// stars, the exposure as a factor, the sky's look and the fog, and the HDRIs of the two keys (their weights over the sky)
export function cycleState(world, hour) {
  const key = cycleAt(world.timecycle, hour), sun = sunAt(hour), moon = moonAt(hour);
  const sa = CYCLE_SKIES[key.a.sky], sb = CYCLE_SKIES[key.b.sky], w = key.w;
  const mix = (x, y) => x + (y - x) * w, mix3 = (x, y) => x.map((v, i) => mix(v, y[i]));
  const exposure = Math.pow(2, key.exposure);
  const day = smooth(-4, 8, sun.elevation); // 0 by night, 1 once the sun is up
  const sunLight = day * (0.55 + 0.45 * smooth(4, 40, sun.elevation));
  const moonLight = (1 - day) * smooth(-2, 10, moon.elevation);
  const stars = smooth(-3, -12, sun.elevation);
  // the HDRIs: a's weight falls as b's rises; a key without one leaves the analytic sky
  const ea = key.a.hdri, eb = key.b.hdri;
  const hdri = { a: ea || null, b: eb || null, weightA: ea ? 1 - w : 0, weightB: eb ? w : 0,
                 intensity: ea && eb ? mix(key.a.hdriIntensity, key.b.hdriIntensity) : (ea ? key.a.hdriIntensity : eb ? key.b.hdriIntensity : 0),
                 from: ea && eb ? mix(key.a.hdriFrom, key.b.hdriFrom) : (ea ? key.a.hdriFrom : eb ? key.b.hdriFrom : 90) };
  return { hour: wrap24(hour), key, sun, moon, day, sunLight, moonLight, stars, exposure, hdri, bloom: key.bloom,
           sky: { turbidity: mix(sa.turbidity, sb.turbidity), rayleigh: mix(sa.rayleigh, sb.rayleigh), mie: mix(sa.mie, sb.mie), mieG: mix(sa.mieG, sb.mieG) },
           fog: { color: mix3(sa.fog, sb.fog), density: key.fog }, sunColor: mix3(sa.sun, sb.sun) };
}

// an [r, g, b] of 0..1 (linear) as the contract's 0xrrggbb, clipped
export function cycleColour(rgb) {
  const c = (v) => Math.max(0, Math.min(255, Math.round(v * 255)));
  return (c(rgb[0]) << 16) | (c(rgb[1]) << 8) | c(rgb[2]);
}
