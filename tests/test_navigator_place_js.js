'use strict';
// D365: where the Navigator pop-up sits (web/navigator.js), without a browser: a stored place is made safe, a head let go near the content's edge
// docks it, the box and the page are told about it (html[data-nav-dock], the box's data-place and its measured position), a docked one dragged away
// floats, a narrow window never docks, the width keeps inside its limits and follows the arrows, and a broken stored value reads as the default.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/navigator.js'), 'utf8');
let checks = 0;
const norm = (v) => (v === undefined ? null : JSON.parse(JSON.stringify(v))); // values made inside the vm context have their own prototypes; undefined and null read the same here
const eq = (a, b, m) => { assert.deepEqual(norm(a), norm(b), m); checks++; };

const storage = new Map();
const root = { dataset: {}, style: { props: {}, setProperty(k, v) { this.props[k] = v; }, getPropertyValue(k) { return this.props[k] || ''; } } };
// The content: 1000 px wide with nothing beside it; a docked box takes its width (the page's margin) from the left or the right.
const boxRem = () => parseFloat(root.style.props['--k-nav-w'] || '27');
const main = { base: { left: 300, right: 1300, top: 60, height: 700 },
  getBoundingClientRect() {
    const b = this.base, d = root.dataset.navDock, w = boxRem() * 16;
    const left = b.left + (d === 'left' ? w : 0), right = b.right - (d === 'right' ? w : 0);
    return { left, right, top: b.top, height: b.height, width: right - left };
  } };
const buttons = ['left', 'float', 'right'].map((m) => ({ dataset: { navPlace: m }, pressed: null, setAttribute(k, v) { if (k === 'aria-pressed') this.pressed = v; } }));
const grip = { hidden: true, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } };
const box = { hidden: false, dataset: {}, style: {}, get offsetWidth() { return this.dataset.place === 'left' || this.dataset.place === 'right' ? boxRem() * 16 : 432; }, offsetHeight: 640, classes: new Set(),
  classList: { add: (c) => box.classes.add(c), remove: (c) => box.classes.delete(c) },
  querySelectorAll: (s) => (s === '[data-nav-place]' ? buttons : []), querySelector: (s) => (s === '.navigator-pop-grip' ? grip : null),
  getBoundingClientRect() { return { left: parseFloat(this.style.left) || 0, top: parseFloat(this.style.top) || 0, right: 0, width: this.offsetWidth }; } };
const win = { innerWidth: 1400, innerHeight: 900 };
const context = vm.createContext({ console, setInterval: () => 1, clearInterval() {}, lang: 'en', childNonce: null, connected: true, data: { courses: [], exams: [], folders: [], artifacts: [] },
  dockTabs: () => [], groups: [], dockMounts: new Map(), workspaceOpen() {}, dockOpen() {}, dockResetPositions() {}, settingsOpen() {}, api: async () => ({}),
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, encodeURIComponent, structuredClone, parseFloat, isFinite: Number.isFinite,
  window: win, get innerWidth() { return win.innerWidth; }, get innerHeight() { return win.innerHeight; },
  document: { documentElement: root, querySelector: (s) => (s === '.layout>main' ? main : null) },
  getComputedStyle: () => ({ fontSize: '16px' }),
  localStorage: { getItem: (k) => (storage.has(k) ? storage.get(k) : null), setItem: (k, v) => storage.set(k, String(v)) } });
vm.runInContext(source, context);
const run = (code) => vm.runInContext(code, context);
context.__box = box;
run('navPop.box=__box');

// --- a place made safe
eq(run('navPlaceClean(null)'), { mode: 'float', x: null, y: null, w: 27 }, 'nothing stored: the corner, the default width');
eq(run('navPlaceClean("left")'), { mode: 'float', x: null, y: null, w: 27 }, 'a string is not a place');
eq(run('navPlaceClean({mode:"left",x:5,y:5,w:30})'), { mode: 'left', x: null, y: null, w: 30 }, 'a docked place has no position');
eq(run('navPlaceClean({mode:"bottom",w:30})').mode, 'float', 'an unknown mode floats');
eq(run('navPlaceClean({mode:"right",w:5})').w, 20, 'the width has a floor');
eq(run('navPlaceClean({mode:"right",w:99})').w, 44, 'and a ceiling');
eq(run('navPlaceClean({mode:"right",w:"30"})').w, 27, 'a width that is not a number is the default');
eq(run('navPlaceClean({mode:"right",w:NaN})').w, 27, 'NaN too');
eq(run('navPlaceClean({mode:"float",x:100,y:200})'), { mode: 'float', x: 100, y: 200, w: 27 }, 'a floating place without a window to check stays');
eq(run('navPlaceClean({mode:"float",x:-50,y:-9,w:27},{vw:1400,vh:900,bw:432,bh:640})'), { mode: 'float', x: 0, y: 0, w: 27 }, 'never left or above the window');
eq(run('navPlaceClean({mode:"float",x:5000,y:5000,w:27},{vw:1400,vh:900,bw:432,bh:640})'), { mode: 'float', x: 968, y: 260, w: 27 }, 'nor beyond its right and bottom edges');
eq(run('navPlaceClean({mode:"float",x:10,y:null,w:27})'), { mode: 'float', x: null, y: null, w: 27 }, 'half a position is none');
eq(run('navPlaceClean({mode:"float",x:100,y:100,w:27},{vw:300,vh:200,bw:432,bh:640})'), { mode: 'float', x: 0, y: 0, w: 27 }, 'a window smaller than the box: the corner');

// --- the edge a head is let go at
eq(run('navZoneAt(310,300,1300,80)'), 'left', 'near the content’s left');
eq(run('navZoneAt(100,300,1300,80)'), 'left', 'over the sidebar, left of the content: the left');
eq(run('navZoneAt(1290,300,1300,80)'), 'right', 'near the right');
eq(run('navZoneAt(1390,300,1300,80)'), 'right', 'beyond the right');
eq(run('navZoneAt(700,300,1300,80)'), '', 'the middle docks nothing');
eq(run('navZoneAt(380,300,1300,80)'), 'left', 'the edge itself counts (80 px)');
eq(run('navZoneAt(381,300,1300,80)'), '', 'one pixel inside does not');
eq(run('navZoneAt(500,300,640,200)'), 'right', 'a narrow content: the nearer edge wins (140 px from the right, 200 from the left)');

// --- the box follows the place
eq(run('navPop.place'), { mode: 'float', x: null, y: null, w: 27 }, 'starts at the corner');
run('navPopApply()');
eq([box.dataset.place, root.dataset.navDock, box.style.left, box.style.right, grip.hidden], ['float', undefined, '', '', true], 'floating at the corner: nothing set, no grip');
eq(root.style.props['--k-nav-w'], '27rem', 'the width is in rem, so the text size scales it');
run('navPop.place=navPlaceClean({mode:"left",w:30});navPopApply()');
eq([box.dataset.place, root.dataset.navDock, grip.hidden, box.style.top, box.style.height], ['left', 'left', false, '60px', '700px'], 'docked left: the page makes room, the box takes the content’s height');
eq(box.style.left, '300px', 'where the content began (the content’s left edge is after the margin, the box 30 rem = 480 px before it)');
eq(buttons.map((b) => b.pressed), ['true', 'false', 'false'], 'the left button is pressed');
run('navPop.place=navPlaceClean({mode:"right",w:30});navPopApply()');
eq([box.dataset.place, root.dataset.navDock, box.style.left], ['right', 'right', '820px'], 'docked right: beside the content’s right edge (the content ends at 820, the box 480 px wide ends at 1300)');
eq(buttons.map((b) => b.pressed), ['false', 'false', 'true'], 'the right button is pressed');
win.innerWidth = 600;
run('navPopApply()');
eq([box.dataset.place, root.dataset.navDock, grip.hidden], ['float', undefined, true], 'a narrow window never docks: it floats and the page keeps its room');
win.innerWidth = 1400;
// a content that the box would leave narrower than 22 rem (352 px) has no room for it, however wide the window: the box floats and the page keeps its room
main.base = { left: 300, right: 800, top: 60, height: 700 };
run('navPop.place=navPlaceClean({mode:"right",w:30});navPopApply()');
eq([run('navPopWide()'), box.dataset.place, root.dataset.navDock], [false, 'float', undefined], 'a 500 px content cannot have a 480 px box beside it');
main.base = { left: 300, right: 1000, top: 60, height: 700 };
for (const [w, fits] of [[20, true], [21, true], [22, false], [30, false]]) {
  run(`navPop.place=navPlaceClean({mode:"right",w:${w}});navPopApply()`);
  eq([w, box.dataset.place], [w, fits ? 'right' : 'float'], `a 700 px content with a ${w} rem box: ${fits ? 'docks (at least 352 px stay)' : 'floats'}`);
}
main.base = { left: 300, right: 1300, top: 60, height: 700 };
box.hidden = true;
run('navPopApply()');
eq(root.dataset.navDock, undefined, 'closed: the content has its room back');
box.hidden = false;

// --- setting a place by the buttons is stored and read back
run('navPopSet("left")');
eq(JSON.parse(storage.get('desmou.navigator.place')), { mode: 'left', x: null, y: null, w: 30 }, 'the place is kept in this browser, the width the box had');
eq(run('navPlaceLoad()'), { mode: 'left', x: null, y: null, w: 30 }, 'and read back');
storage.set('desmou.navigator.place', '{not json');
eq(run('navPlaceLoad()'), null, 'a broken value reads as nothing');
eq(run('navPlaceClean(navPlaceLoad())'), { mode: 'float', x: null, y: null, w: 27 }, 'that is the default place');

// --- dragging the head: a click is not a drag; a drag floats it; the edge docks it
const ev = (type, x, y, extra = {}) => ({ type, pointerId: 7, pointerType: 'mouse', button: 0, clientX: x, clientY: y, target: { closest: () => null }, currentTarget: { setPointerCapture() {} }, ...extra });
context.__ev = ev;
run('navPop.place=navPlaceClean({mode:"float"});navPopApply()');
box.style.left = '700px'; box.style.top = '100px';
context.__e = ev('pointerdown', 720, 120); run('navPopDragStart(__e)');
context.__e = ev('pointermove', 722, 121); run('navPopDragMove(__e)');
eq(run('navPop.drag.moved'), false, 'two pixels are a click, not a drag');
context.__e = ev('pointermove', 800, 220); run('navPopDragMove(__e)');
eq([run('navPop.drag.moved'), box.style.left, box.style.top, root.dataset.navZone], [true, '780px', '200px', undefined], 'past the threshold the box follows the pointer, nothing docks in the middle');
context.__e = ev('pointermove', 1295, 300); run('navPopDragMove(__e)');
eq([root.dataset.navZone, root.style.props['--k-nav-zx'], root.style.props['--k-nav-zw']], ['right', String(1300 - 27 * 16) + 'px', String(27 * 16) + 'px'], 'near the content’s right edge the landing frame shows where it would stand');
context.__e = ev('pointerup', 1295, 300); run('navPopDragEnd(__e)');
eq([run('navPop.place.mode'), root.dataset.navDock, root.dataset.navZone, box.dataset.place], ['right', 'right', undefined, 'right'], 'let go there, it docks right and the frame is gone');
eq(JSON.parse(storage.get('desmou.navigator.place')).mode, 'right', 'and the place is kept');
context.__e = ev('pointerdown', 1000, 80); run('navPopDragStart(__e)');
context.__e = ev('pointermove', 900, 200); run('navPopDragMove(__e)');
eq([run('navPop.place.mode'), root.dataset.navDock, box.dataset.place], ['float', undefined, 'float'], 'dragged away from the dock it floats and the content has its room back');
context.__e = ev('pointerup', 900, 200); run('navPopDragEnd(__e)');
eq(JSON.parse(storage.get('desmou.navigator.place')).mode, 'float', 'a floating place is kept too');
context.__e = ev('pointerdown', 900, 200, { target: { closest: (s) => (s === 'button' ? {} : null) } }); run('navPopDragStart(__e)');
eq(run('navPop.drag'), null, 'a press on a button in the head is no drag');
context.__e = ev('pointerdown', 900, 200, { button: 2 }); run('navPopDragStart(__e)');
eq(run('navPop.drag'), null, 'nor the right button');
context.__e = ev('pointerdown', 900, 200); run('navPopDragStart(__e)');
context.__e = ev('pointermove', 1200, 400); run('navPopDragMove(__e)');
context.__e = ev('pointercancel', 1295, 400); run('navPopDragEnd(__e)');
eq(run('navPop.place.mode'), 'float', 'a cancelled drag docks nothing');
win.innerWidth = 600;
context.__e = ev('pointerdown', 900, 200); run('navPopDragStart(__e)');
context.__e = ev('pointermove', 590, 400); run('navPopDragMove(__e)');
eq(root.dataset.navZone, undefined, 'in a narrow window there is no landing frame');
context.__e = ev('pointerup', 590, 400); run('navPopDragEnd(__e)');
eq(run('navPop.place.mode'), 'float', 'and no docking');
win.innerWidth = 1400;

// --- the width of a docked box
run('navPop.place=navPlaceClean({mode:"left",w:27});navPopApply()');
context.__e = { key: 'ArrowRight', preventDefault() {} }; run('navGripKey(__e)');
eq(run('navPop.place.w'), 28, 'the right arrow widens a left-docked box');
context.__e = { key: 'ArrowLeft', preventDefault() {} }; run('navGripKey(__e)'); run('navGripKey(__e)');
eq(run('navPop.place.w'), 26, 'the left arrow narrows it');
run('navPop.place=navPlaceClean({mode:"right",w:27});navPopApply()');
context.__e = { key: 'ArrowLeft', preventDefault() {} }; run('navGripKey(__e)');
eq(run('navPop.place.w'), 28, 'a right-docked box widens to the left');
for (let i = 0; i < 40; i++) run('navGripKey(__e)');
eq(run('navPop.place.w'), 40.5, 'never so wide that the content keeps less than 22 rem (1000 px − 352 px = 40.5 rem)');
context.__e = { key: 'a', preventDefault() { throw new Error('other keys are left alone'); } }; run('navGripKey(__e)');
eq(grip.attrs['aria-valuenow'], '41', 'the grip says its value');
// the width is measured in rem, so a text size that changes the root changes the pixels but not the stored value
context.getComputedStyle = () => ({ fontSize: '24px' });
eq(run('navPopRem()'), 24, 'the root’s size, at the largest text');
eq(run('navPlaceClean({mode:"left",w:(300)/navPopRem()}).w'), 20, '300 px at 24 px per rem is 12.5 rem: the floor, 20');

console.log(`navigator place JS contract: ${checks} checks passed`);
