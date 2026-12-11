// DesMou scene engine · Radiance pictures (.hdr, RGBE) for the render backends' environment() (D449, contract v2).
//
// Pure functions, no library and no GPU, so Node tests them: hdrRead parses the file (its scanlines run-length encoded or
// flat; the reader of web/ocean.js, D433, moved here), hdrHalf turns it into RGBA half floats for an RGBA16F texture, each
// channel scaled and clipped (an HDRI's lamps reach 10^5, past a half float's range).

// bytes (ArrayBuffer or a typed array) -> {w, h, rgbe: Uint8Array w*h*4}; null for anything that is not a Radiance picture
export function hdrRead(bytes) {
  const b = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes.buffer || bytes, bytes.byteOffset || 0, bytes.byteLength);
  let i = 0;
  const line = () => { let s = ''; while (i < b.length && b[i] !== 10 && s.length < 256) s += String.fromCharCode(b[i++]); i++; return s; };
  if (!line().startsWith('#?')) return null;
  let format = '';
  for (let s = line(), n = 0; s !== ''; s = line(), n++) { if (i >= b.length || n > 64) return null; if (s.startsWith('FORMAT=')) format = s.slice(7); }
  if (format && format !== '32-bit_rle_rgbe') return null;
  const m = /^-Y (\d+) \+X (\d+)$/.exec(line());
  if (!m) return null;
  const h = +m[1], w = +m[2];
  if (!(w > 0 && h > 0 && w <= 16384 && h <= 16384)) return null;
  const out = new Uint8Array(w * h * 4), row = new Uint8Array(w * 4);
  for (let y = 0; y < h; y++) {
    if (i + 4 > b.length) return null;
    if (w >= 8 && w < 32768 && b[i] === 2 && b[i + 1] === 2 && ((b[i + 2] << 8) | b[i + 3]) === w) {
      i += 4;
      for (let c = 0; c < 4; c++) for (let x = 0; x < w;) {
        if (i >= b.length) return null;
        let n = b[i++];
        if (n > 128) { n -= 128; if (x + n > w || i >= b.length) return null; const v = b[i++]; while (n--) row[(x++) * 4 + c] = v; }
        else { if (n === 0 || x + n > w || i + n > b.length) return null; while (n--) row[(x++) * 4 + c] = b[i++]; }
      }
      out.set(row, y * w * 4);
    } else { if (i + w * 4 > b.length) return null; out.set(b.subarray(i, i + w * 4), y * w * 4); i += w * 4; }
  }
  return { w, h, rgbe: out };
}

// a float's half-float bits (round to nearest even; overflow to infinity, tiny values to a subnormal or zero)
const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
export function hdrToHalf(value) {
  f32[0] = value;
  const x = u32[0], sign = (x >>> 16) & 0x8000, e = (x >>> 23) & 0xff;
  let mant = x & 0x7fffff;
  if (e === 0xff) return sign | 0x7c00 | (mant ? 0x200 : 0);
  const he = e - 127 + 15;
  if (he >= 0x1f) return sign | 0x7c00;
  if (he <= 0) {
    if (he < -10) return sign;
    mant |= 0x800000;
    const shift = 14 - he, half = mant >>> shift, rest = mant & ((1 << shift) - 1), mid = 1 << (shift - 1);
    return sign | (half + (rest > mid || (rest === mid && (half & 1)) ? 1 : 0));
  }
  const half = (he << 10) | (mant >>> 13), rest = mant & 0x1fff;
  return sign | (half + (rest > 0x1000 || (rest === 0x1000 && (half & 1)) ? 1 : 0));
}

// {w, h, rgbe} -> Uint16Array w*h*4 of half floats (alpha 1), each channel × scale, clipped at clip; a table per exponent
export function hdrHalf(img, { scale = 1, clip = 64 } = {}) {
  const n = img.w * img.h, out = new Uint16Array(n * 4), one = hdrToHalf(1), rgbe = img.rgbe;
  // a channel's value is m × 2^(e-136) × scale: at most 256 × 256 of them, each converted once
  const table = new Uint16Array(65536), done = new Uint8Array(65536);
  const conv = (m, e) => {
    const k = (e << 8) | m;
    if (!done[k]) { const v = e ? m * Math.pow(2, e - 136) * scale : 0; table[k] = hdrToHalf(v > clip ? clip : v); done[k] = 1; }
    return table[k];
  };
  for (let k = 0, j = 0; k < n; k++, j += 4) {
    const e = rgbe[j + 3];
    out[j] = conv(rgbe[j], e); out[j + 1] = conv(rgbe[j + 1], e); out[j + 2] = conv(rgbe[j + 2], e); out[j + 3] = one;
  }
  return out;
}
