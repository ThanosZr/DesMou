'use strict';
// D386: the shared piece of «image → equation» (web/imgtex.js), without a browser: the model's pixels are what the PDF box sent before (the same
// arithmetic, byte for byte, on a fake canvas), the picture files of a drop or a paste are filtered, the screenshot key follows the system, the
// equation is written as the solution's format writes it, and «Insert» goes back to the solution the picture came from. Not end-to-end acceptance
// (tools/imgtex_e2e.py is, with the MOCK model).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/imgtex.js'), 'utf8');
let checks = 0;
const plain = (x) => (x && typeof x === 'object' ? JSON.parse(JSON.stringify(x)) : x);  // the box's arrays come from another realm (vm)
const eq = (a, b, m) => { assert.deepEqual(plain(a), plain(b), m); checks++; };

// A canvas whose pixels depend only on what was drawn and how, so two ways of drawing the same thing give the same bytes.
function fakeDocument(log) {
  return {
    createElement: (tag) => {
      if (tag !== 'canvas') return { tag };
      const canvas = { width: 0, height: 0 };
      canvas.getContext = () => ({
        set fillStyle(v) { log.push(['fill', v]); }, fillRect: (...a) => log.push(['rect', ...a]), set imageSmoothingEnabled(v) { log.push(['smooth', v]); },
        drawImage: (img, ...a) => log.push(['draw', img.id, ...a.map((x) => Math.round(x * 1000) / 1000)]),
        getImageData: (x, y, w, h) => {
          const data = new Uint8ClampedArray(w * h * 4), seed = JSON.stringify(log).length;
          for (let i = 0; i < data.length; i++) data[i] = (i * 31 + seed) % 256;
          return { data };
        }
      });
      return canvas;
    }
  };
}
const context = vm.createContext({ document: fakeDocument([]), navigator: { platform: 'Linux x86_64' }, btoa: (s) => Buffer.from(s, 'binary').toString('base64'), lang: 'el' });
vm.runInContext(source, context);
const C = (name) => vm.runInContext(name, context);

// The PDF box's former function (D243), kept here as the reference.
function ocrPixelsBefore(img, a, b, S, doc) {
  const W = img.naturalWidth, H = img.naturalHeight;
  const x0 = Math.min(a[0], b[0]) / 10000 * W, y0 = Math.min(a[1], b[1]) / 10000 * H, w = Math.abs(b[0] - a[0]) / 10000 * W, h = Math.abs(b[1] - a[1]) / 10000 * H;
  if (w < 4 || h < 4) return null;
  const canvas = doc.createElement('canvas'); canvas.width = canvas.height = S; const c = canvas.getContext('2d');
  c.fillStyle = '#fff'; c.fillRect(0, 0, S, S); c.imageSmoothingEnabled = true; c.drawImage(img, x0, y0, w, h, 0, 0, S, S);
  const rgba = c.getImageData(0, 0, S, S).data, rgb = new Uint8Array(S * S * 3);
  for (let i = 0, j = 0; i < rgba.length; i += 4, j += 3) { rgb[j] = rgba[i]; rgb[j + 1] = rgba[i + 1]; rgb[j + 2] = rgba[i + 2]; }
  let bin = ''; for (let i = 0; i < rgb.length; i += 32768) bin += String.fromCharCode(...rgb.subarray(i, i + 32768));
  return Buffer.from(bin, 'binary').toString('base64');
}
const page = { id: 'page', naturalWidth: 1700, naturalHeight: 2200 };
for (const [a, b] of [[[1200, 800], [4300, 1500]], [[9000, 9000], [100, 50]], [[0, 0], [10000, 10000]]]) {
  const before = [], after = [];
  const ref = ocrPixelsBefore(page, a, b, 384, fakeDocument(before));
  const W = page.naturalWidth, H = page.naturalHeight;
  const now = C('imgtexPixels')(page, { x: Math.min(a[0], b[0]) / 10000 * W, y: Math.min(a[1], b[1]) / 10000 * H, w: Math.abs(b[0] - a[0]) / 10000 * W, h: Math.abs(b[1] - a[1]) / 10000 * H }, 384, fakeDocument(after));
  eq(now, ref, 'the same bytes as the PDF box sent before, box ' + JSON.stringify([a, b]));
  eq(after, before, 'the same drawing calls');
}
eq(Buffer.from(C('imgtexPixels')(page, null, 384, fakeDocument([])), 'base64').length, 384 * 384 * 3, 'the whole picture: RGB of the model size');
const whole = []; C('imgtexPixels')({ id: 'shot', width: 640, height: 200 }, null, 384, fakeDocument(whole));
eq(whole.find((x) => x[0] === 'draw'), ['draw', 'shot', 0, 0, 640, 200, 0, 0, 384, 384], 'an ImageBitmap (width/height) is drawn whole');
eq(C('imgtexPixels')(page, { x: 10, y: 10, w: 3, h: 50 }, 384, fakeDocument([])), null, 'a box under 4 px reads nothing');

// Picture files of a drop or a paste.
const file = (name, type, size) => ({ name, type, size });
let r = C('imgtexFiles')({ files: [file('a.png', 'image/png', 1000), file('b.pdf', 'application/pdf', 1000), file('c.jpg', 'image/jpeg', 17 * 1024 * 1024), file('d.webp', 'image/webp', 5)] });
eq([r.files.map((f) => f.name), r.refused], [['a.png', 'd.webp'], 2], 'pictures kept, a PDF and a file over 16 MB refused');
r = C('imgtexFiles')({ files: [], items: [{ kind: 'string' }, { kind: 'file', getAsFile: () => file('image.png', 'image/png', 99) }] });
eq(r.files.map((f) => f.name), ['image.png'], 'a pasted screenshot comes as an item');
eq(C('imgtexFiles')(null), { files: [], refused: 0 }, 'nothing');
eq(C('imgtexHasFiles')({ dataTransfer: { types: ['text/plain', 'Files'] } }), true, 'a drag with files');
eq(C('imgtexHasFiles')({ dataTransfer: { types: ['text/plain'] } }), false, 'a drag of text');

// The screenshot key named by the system.
eq([C('imgtexScreenshotKey')('Win32'), C('imgtexScreenshotKey')('MacIntel'), C('imgtexScreenshotKey')('Linux x86_64')],
  ['Win+Shift+S', '⌘ Control Shift 4', 'Shift+Print Screen (εξαρτάται από το περιβάλλον)'], 'Windows, macOS, Linux');

// The equation as the format writes it; «Insert» goes back to the solution the picture came from.
eq([C('imgtexBlock')('x^2', 'markdown'), C('imgtexBlock')('x^2', 'latex')], ['$$\nx^2\n$$\n', '\\[\nx^2\n\\]\n'], 'Markdown $$…$$, LaTeX \\[…\\]');
const put = [];
context.docsInsert = (st, text) => put.push([st.id, text]);
context.dockTabs = () => [{ kind: 'editor', ref: 'from' }, { kind: 'editor', ref: 'last' }];  // D396: the picture's own solution is kept while its tab is open
context.docsEditors = new Map([['last', { id: 'last', meta: { format: 'markdown' }, ui: { ta: { isConnected: true } } }]]);
context.workspaceOpen = () => {};
eq(C('imgtexInsert')('a+b'), true, 'into the last open solution');
const source2 = { id: 'from', meta: { format: 'latex' }, ui: { ta: { isConnected: true } } };
C('imgtexOpenWith')([], source2);
C('imgtexInsert')('c');
eq(put, [['last', '$$\na+b\n$$\n'], ['from', '\\[\nc\n\\]\n']], 'then into the solution the picture came from');
// D396: with the box as a tab the solution is not on screen, but its tab is open: the insertion still goes to it, not to the last one opened.
context.dockTabs = () => [{ kind: 'editor', ref: 'last' }];
C('imgtexInsert')('d');
eq(put.at(-1), ['last', '$$\nd\n$$\n'], 'a picture whose solution was closed goes to the last open one');
source2.ui.ta.isConnected = false;
C('imgtexInsert')('d');
eq(put.at(-1), ['last', '$$\nd\n$$\n'], 'that solution closed: the last open one');
context.docsEditors = new Map(); context.dockTabs = () => [];
eq(C('imgtexInsert')('e'), false, 'no solution open: nothing, said by the box');
eq(C('imgtexToBuilder')('e'), false, 'no builder without a solution');

// The queue of pictures waiting for the box is bounded.
C('imgtexOpenWith')(Array.from({ length: 20 }, (_, i) => file(i + '.png', 'image/png', 9)));
eq(C('imgtexPending').length, 12, 'at most 12 pictures wait');
console.log('test_imgtex_js: %d checks passed', checks);
