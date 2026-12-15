'use strict';
/* Synthetic contract: browser lifecycle covered by the existing intro_e2e and sky_e2e, with full visual/audio human acceptance separate. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/sirtaki.js'), 'utf8');
const calls = [];
const root = { dataset: { sceneEngine:'poster',flightPhoto:'toast',flightSound:'on',flightMusic:'on',flightEffects:'off',flightLoop:'off' } };
const doc = { documentElement:root, dispatchEvent:(e)=>calls.push(['event',e.type]) };
const ctx = vm.createContext({document:doc, Event:class {constructor(type){this.type=type;}},
  settingsValue:{workspace:{scene_engine:'ibiza-poster',home_photo:'toast',flight_sound:true,flight_music:true,flight_effects:false,flight_loop:false}},
  settingsWorkspaceSave:(p)=>{calls.push(['save',p]); return Promise.resolve(true);},
  oceanApplyPresentation:(w)=>{calls.push(['apply',w]); root.dataset.sceneEngine = w.scene_engine==='ibiza-poster'?'poster':'street';
     root.dataset.flightPhoto=w.home_photo;root.dataset.flightSound=w.flight_sound?'on':'off';root.dataset.flightMusic=w.flight_music?'on':'off';
     root.dataset.flightEffects=w.flight_effects?'on':'off';root.dataset.flightLoop=w.flight_loop?'on':'off';},
});
vm.runInContext(source,ctx);
const read=()=>JSON.parse(JSON.stringify(vm.runInContext('sirtakiCurrent(document)',ctx)));
assert.deepEqual(read(),{mode:'photo',photo:'toast',sound:true,music:true,effects:false,loop:false});
vm.runInContext("sirtakiApplyChoice({scene_engine:'street',scene:true})",ctx);
assert.equal(read().mode,'video');
assert.equal(read().photo,'toast','saved image choice survives video selection');
vm.runInContext("sirtakiApplyChoice({flight_music:false})",ctx);
assert.equal(read().music,false);
assert.equal(calls.filter(x=>x[0]==='save').length,2);
assert.deepEqual(JSON.parse(JSON.stringify(calls.find(x=>x[0]==='save')[1])),{scene_engine:'street',scene:true});
assert.equal(vm.runInContext('SIRTAKI_MEDIA',ctx),'/ocean-drive/media/');
assert.equal(vm.runInContext('SIRTAKI_PHOTOS.toast',ctx),'/ocean-drive/media/sirtaki-frame-0719.webp');
assert.ok(!/(fetch\(\s*['"]https?:\/\/|new WebSocket|sendBeacon|localStorage)/.test(source),'runtime must not call out or use unversioned localStorage');
for(const key of ['flight_sound','flight_music','flight_effects','flight_loop','home_photo','scene_engine'])
  assert.ok(source.includes(key),'UI must persist '+key);
assert.ok(source.includes("'sirtaki-final.'") && source.includes("'sirtaki-' + track"));
assert.ok(source.includes("'sirtaki-final.webm'") && source.includes("'mp4'"));
console.log('sirtaki: mode, sound, persistence, offline media contract passed');