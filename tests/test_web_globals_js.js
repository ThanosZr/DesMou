'use strict';
// Regression for the R49 report "a new tab with a truncated loopback /#popout URL": a
// top-level `function open()` in a classic script replaced the browser's window.open, so
// a detach created a workspace tab instead of a window. Classic scripts share one global
// scope, so ANY top-level function/var/let/const/class with the name of a Window member
// silently shadows it. This loads every script exactly as index.html / viewhost.html
// order them into a bare V8 context in which each Window member below is a sentinel, and
// fails if a script declaration replaces or shadows one. Declarations are hoisted (or put
// in the global lexical scope) before the first statement runs, so scripts that stop
// early on the missing DOM are still fully checked.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const WEB = path.join(__dirname, '..', 'web');
const WINDOW_MEMBERS = [
  'open', 'close', 'closed', 'stop', 'focus', 'blur', 'print', 'alert', 'confirm', 'prompt', 'find', 'postMessage',
  'name', 'status', 'length', 'parent', 'top', 'opener', 'frames', 'self', 'window', 'document', 'location', 'history',
  'navigator', 'screen', 'origin', 'event', 'external', 'menubar', 'toolbar', 'statusbar', 'scrollbars', 'personalbar',
  'locationbar', 'frameElement', 'scroll', 'scrollTo', 'scrollBy', 'moveTo', 'moveBy', 'resizeTo', 'resizeBy',
  'getComputedStyle', 'getSelection', 'matchMedia', 'requestAnimationFrame', 'cancelAnimationFrame',
  'requestIdleCallback', 'cancelIdleCallback', 'setTimeout', 'clearTimeout', 'setInterval', 'clearInterval',
  'queueMicrotask', 'fetch', 'atob', 'btoa', 'createImageBitmap', 'structuredClone', 'reportError', 'crypto',
  'performance', 'indexedDB', 'caches', 'localStorage', 'sessionStorage', 'customElements', 'visualViewport',
  'devicePixelRatio', 'innerWidth', 'innerHeight', 'outerWidth', 'outerHeight', 'screenX', 'screenY', 'screenLeft',
  'screenTop', 'scrollX', 'scrollY', 'pageXOffset', 'pageYOffset', 'addEventListener', 'removeEventListener',
  'dispatchEvent', 'onload', 'onerror', 'onmessage', 'onkeydown', 'onpagehide', 'onbeforeunload', 'getScreenDetails',
  'Image', 'Option', 'Audio', 'URL', 'URLSearchParams', 'Blob', 'File', 'FileReader', 'Event', 'CustomEvent', 'Node',
  'Element', 'HTMLElement', 'Request', 'Response', 'Headers', 'Worker', 'WebSocket', 'XMLHttpRequest', 'FormData',
  'AbortController', 'TextEncoder', 'TextDecoder', 'DOMParser', 'MutationObserver', 'ResizeObserver',
  'IntersectionObserver', 'PerformanceObserver', 'BroadcastChannel', 'MessageChannel',
];
// The server serves fixed asset names; map the URL path to the repository file.
const FILES = { '/pdf-viewer.js': 'pdf_viewer.js', '/file-viewer.js': 'file_viewer.js' };
const scriptsOf = (html) => [...fs.readFileSync(path.join(WEB, html), 'utf8').matchAll(/<script[^>]*\bsrc="([^"]+)"/g)].map((m) => m[1]);
let checks = 0;

function check(page) {
  const scripts = scriptsOf(page);
  assert.ok(scripts.length >= 1, page + ' loads no script');
  const sentinels = {}, sandbox = {};
  for (const name of WINDOW_MEMBERS) sandbox[name] = sentinels[name] = { sentinel: name };
  sandbox.__sentinels = sentinels;
  const context = vm.createContext(sandbox);
  const shadowed = [];
  for (const src of scripts) {
    const file = FILES[src] || src.replace(/^\//, '');
    const code = fs.readFileSync(path.join(WEB, file), 'utf8');
    try {
      vm.runInContext(code, context, { filename: file });
    } catch (error) {
      if (error instanceof SyntaxError) throw error; // a real parse error, not the missing DOM
    }
    for (const name of WINDOW_MEMBERS) {
      let state;
      try {
        state = vm.runInContext(`${name} === __sentinels.${name} ? 'intact' : 'replaced'`, context);
      } catch {
        state = 'shadowed (lexical binding)';
      }
      if (state !== 'intact') shadowed.push(`${file}: ${name} ${state}`);
      checks++;
    }
  }
  assert.deepEqual(shadowed, [], page + ': script declarations must not shadow Window members');
}

check('index.html');
check('viewhost.html');
check('solutions.html');
assert.deepEqual(scriptsOf('solutions.html'), ['/markdown.js','/pdf-viewer.js','/workflow.js','/study.js','/solutions.js','/online.js']);
// The order that index.html uses must still include every application script.
assert.deepEqual(scriptsOf('index.html'), ['/ocean.js', '/scene-gate.js', '/ocean-presentation.js', '/firefly.js', '/brand.js', '/planner.js', '/docking.js', '/pdf-viewer.js', '/file-viewer.js', '/windows.js', '/sky.js', '/ocean-drive/dialog.js', '/discovery.js', '/settings.js', '/forum.js', '/coursemap.js', '/organize.js', '/annotations.js', '/imgtex.js', '/pdftools.js', '/workflow.js', '/navigator.js', '/globe.js', '/inbox.js', '/markdown.js', '/study.js', '/docs.js', '/doctools.js', '/findbar.js', '/mdtex.js', '/srcsync.js', '/chat.js', '/pm.js', '/pmgroups.js', '/features.js', '/connections.js', '/feed.js', '/people.js', '/threads.js', '/spaces.js', '/navmodel.js', '/shell.js', '/navhistory.js', '/app.js', '/online.js', '/focus.js']); // connections.js: D7; features.js: USER D216; navmodel.js: D222; pdftools.js: D231; shell.js: D3b–D3e; people.js: D413; globe.js: D443; scene-gate.js: D446
assert.deepEqual(scriptsOf('viewhost.html'), ['/viewhost.js']);
// The removed child-realm protocol must not come back in any served script.
for (const file of fs.readdirSync(WEB).filter((f) => f.endsWith('.js')))
  assert.ok(!/popout/i.test(fs.readFileSync(path.join(WEB, file), 'utf8')), file + ' must not contain the removed #popout path');
checks += 4;
console.log(`web globals: ${checks} checks passed`);

// Exercise the real readCache body without launching a browser for each fault.
async function catalogueProfile(){
  const source=fs.readFileSync(path.join(WEB,'app.js'),'utf8');
  const read=source.slice(source.indexOf('async function readCache('),source.indexOf('async function runJob('));
  for(const [fault,expected] of [['busy','busy'],[429,'429'],[503,'503'],[403,'http'],['decode','decode'],
                                ['fetch','fetch'],['apply','apply'],['render','render'],['views','views'],
                                ['finish','finish'],[null,null]]){
    const stages=[];
    const fail=()=>{throw Error('private test detail');};
    let renders=0;
    const c=vm.createContext({
      reading:fault==='busy',notice:'waiting',SyntaxError,
      appStatus:s=>{c.notice=s;},$:()=>null,
      bootstrapAPI:async()=>{
        if(typeof fault==='number')throw Object.assign(Error('private test detail'),{status:fault});
        if(fault==='decode')throw SyntaxError('private test detail');
        if(fault==='fetch')fail();
        return {snapshot:null};
      },
      orgApplyData:()=>{if(fault==='apply')fail();},browse:()=>{if(fault==='render')fail();},
      render:()=>{if(++renders===2&&fault==='finish')fail();},
      feedChanged:()=>{if(fault==='views')fail();}
    });
    vm.runInContext(read,c);
    const pending=c.readCache(true,s=>stages.push(s));
    if(fault==='finish')await assert.rejects(pending,/private test detail/);
    else await pending;
    assert.deepEqual(stages,expected?['catalogue_'+expected]:[]);
    if(!fault)assert.equal(c.notice,'empty');
    else if(!['finish','busy'].includes(fault))assert.equal(c.notice,'error');
  }
  console.log('Catalogue startup fault categories and successful empty catalogue passed.');
}
catalogueProfile().catch(error=>{console.error(error);process.exitCode=1;});
