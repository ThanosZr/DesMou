'use strict';
// Synthetic DOM contract test for the v4 placement model and the D064 aux-window
// lifecycle. Not browser or end-to-end acceptance (see tools/aux_windows_e2e.py).
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8');
const nativeOpen=()=>null;
const split={value:'50'};
const context=vm.createContext({open:nativeOpen,location:{hash:'#synthetic:el',pathname:'/'},history:{replaceState(){}},
  document:{getElementById:id=>id==='split'?split:null,documentElement:{style:{setProperty(){}}}},
  console,crypto:globalThis.crypto,performance,setTimeout,clearTimeout,
  screen:{availLeft:0,availTop:0,availWidth:1920,availHeight:1080},screenX:10,screenY:10,outerWidth:1200,outerHeight:900,innerWidth:1200,innerHeight:844});
context.window=context;
for(const file of ['docking.js','windows.js','settings.js','forum.js','navigator.js'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../web',file),'utf8'),context);
vm.runInContext(source.slice(0,source.indexOf("document.addEventListener('keydown'")),context);
const run=code=>vm.runInContext(code,context);
let checks=0;const plain=v=>v===undefined?v:JSON.parse(JSON.stringify(v));const eq=(a,b,m)=>{assert.deepEqual(typeof a==="function"?a:plain(a),typeof b==="function"?b:plain(b),m);checks++;};
eq(context.open,nativeOpen,'workspace must not shadow browser window.open');
eq(run("norm('Συνθέσεις')"),'συνθεσεισ');
eq(run("tr('courses')"),'Μαθήματα');
run("lang='en'");eq(run("tr('courses')"),'Courses');
// This contract covers the placement model as it was before USER D249: "by hand", where a course
// opened twice gives two independent views. Grouping by course or kind: tests/test_grouping_js.js.
run("settingsValue.workspace.grouping='manual'");
run("render=()=>{};connected=true;workspaceOpen('home');workspaceOpen('course','synthetic');workspaceOpen('course','synthetic');");
eq(run('groups.map(g=>g.id)'),['left','right','bottom'],'three docked areas are always groups 0-2');
eq(run('groups[0].tabs.length'),3);
eq(run('groups[0].tabs[1].id!==groups[0].tabs[2].id'),true);
run("groups[0].tabs[1].year='2026'");eq(run('groups[0].tabs[2].year'),'');
run("dockMove(groups[0].tabs[1].id,1)");eq(run('groups[1].tabs.length'),1);
eq(run('groups[1].tabs[0].year'),'2026');
eq(run('dockSnapshot().groups[1].active===groups[1].tabs[0].id'),true);
run("workspaceOpen('planner');dockToggle('planner');");eq(run("dockTabs().find(t=>t.kind==='planner').visible"),false);
run("dockToggle('planner')");eq(run("dockTabs().find(t=>t.kind==='planner').visible"),true);
const snap=run('dockSnapshot()');
eq(snap.schema_version,4);eq(snap.views.length,4);eq(snap.groups.map(g=>g.id),['left','right','bottom']);
eq(snap.views.every(v=>v.anchor==='left'),true,'new views return to where they open');
eq(snap.bottom,35);
// Placements: bottom, default, side, anchor, tab with, in-app float and reset of all positions.
run("var c1=groups[0].tabs.find(t=>t.kind==='course'),c2=groups[1].tabs[0];dockPlace(c1.id,'bottom')");
eq(run("dockGroupOf(c1.id).id"),'bottom');
run("dockPlace(c1.id,'anchor')");eq(run('c1.anchor'),'bottom');
run("dockPlace(c1.id,'left')");run("dockPlace(c1.id,'default')");eq(run("dockGroupOf(c1.id).id"),'bottom','default position follows the anchor');
run("dockPlace(c2.id,'side')");eq(run("dockGroupOf(c2.id).id"),'left');
run("dockPlace(c2.id,'tab',{group:'bottom',before:c1.id})");eq(run("groups[2].tabs.map(t=>t.id)"),run("[c2.id,c1.id]"));
run("dockPlace(c2.id,'float',{x:100,y:90,width:500,height:300})");
eq(run("dockGroupOf(c2.id).place"),'float');eq(run("dockGroupOf(c2.id).geometry"),{x:100,y:90,width:500,height:300});
run("dockPlace(c2.id,'float',{x:5000,y:-50,width:20,height:20})");
const moved=run("dockGroupOf(c2.id).geometry");eq(moved.width>=260&&moved.height>=180&&moved.x+moved.width<=1200&&moved.y>=0,true,'float clamps to the viewport');
eq(run("groups.filter(g=>g.place==='float').length"),1,'moving a lone floating view moves its frame');
run("maximized=dockGroupOf(c2.id).id;dockFocus=c2.id");eq(run('dockSnapshot().maximized'),run('dockGroupOf(c2.id).id'));
run("dockResetPositions()");
eq(run("groups.length"),3,'reset of positions removes in-app windows');
eq(run("[dockGroupOf(c1.id).id,dockGroupOf(c2.id).id,maximized]"),['bottom','left',null]);
// Migration v2/v3 -> v4 and exact restore round trip, including a saved separate window.
const legacy={schema_version:3,name:'Legacy',split:60,maximized:1,active_view:'c',sidebar_visible:false,
  views:[{id:'h',kind:'home',ref:null,visible:true,year:'',period:'',page:1,zoom:100},{id:'c',kind:'course',ref:'x:1',visible:true,year:'2026',period:'',page:1,zoom:100}],
  groups:[{tabs:['h'],active:'h'},{tabs:['c'],active:'c'}],floating:[{id:'c',x:-900,y:20,width:800,height:600}]};
const migrated=run('dockMigrate')(legacy);
eq([migrated.schema_version,migrated.bottom,migrated.maximized,migrated.groups[2].tabs],[4,35,'right',[]]);
eq(migrated.views.map(v=>v.anchor),['left','left']);
run('dockRestore')(legacy);eq(run("windowHints.get('c')"),{x:-900,y:20,width:800,height:600},'v3 hints stay runtime hints');
const v4=JSON.parse(JSON.stringify(snap));
v4.views.push({id:'w1',kind:'course',ref:'x:2',visible:true,year:'',period:'',page:1,zoom:100,anchor:'right'});
v4.groups.push({id:'window-7',place:'window',tabs:['w1'],active:'w1',geometry:{x:-1500,y:30,width:1000,height:700}});
run('dockRestore')(v4);
eq(run('dockSnapshot()'),v4,'restore -> snapshot is lossless for v4');
eq(run("windowsState(dockGroup('window-7'))"),'pending','a saved window restores as an explicit reopen action');
// Separate windows: popup denied keeps the view docked; an opened window carries no credential.
run("session='SECRET-SESSION'");
const homeId=run("dockTabs().find(t=>t.kind==='home').id");
eq(run(`windowsOpenView(dockTabs().find(t=>t.id==='${homeId}'))`),false);
eq(run(`dockGroupOf('${homeId}').id`),'left','denied popup leaves the view in place');
eq(run('[auxFailures.blocked,auxFailures.load_timeout,auxFailures.last.reason]'),[1,0,'blocked'],'a denied popup is recorded as blocked');
const opened=[];
const listeners={};
const fakeDoc={title:'',documentElement:{lang:''},root:null,addEventListener(){},getElementById(id){return id==='aux-root'?this.root:null},createElement(){return {className:'',dataset:{}}}};
fakeDoc.root={replaceChildren(x){this.child=x}};
const fakeWin={document:fakeDoc,closed:false,screenX:300,screenY:200,outerWidth:1000,outerHeight:756,innerWidth:1000,innerHeight:700,
  addEventListener(type,fn){listeners[type]=fn},close(){this.closed=true},focus(){},moveTo(){},resizeTo(){},screen:context.screen};
context.open=(url,name,features)=>{opened.push([url,name,features]);return fakeWin};
run(`windowsOpenView(dockTabs().find(t=>t.id==='${homeId}'),{x:300,y:200})`);
eq(opened.length,1);eq(opened[0][0],'/viewhost.html','fixed aux page');
eq(opened.flat().join(' ').includes('SECRET'),false,'no credential in URL, name or features');
eq(/^popup=yes,width=\d+,height=\d+,left=300,top=200$/.test(opened[0][2]),true,opened[0][2]);
const wgroup=run(`dockGroupOf('${homeId}').id`);eq(run(`windowsState(dockGroup('${wgroup}'))`),'opening');
run('desmouAuxReady')(fakeWin);eq(run(`windowsState(dockGroup('${wgroup}'))`),'open');
eq(run(`windowsGeometry(dockGroup('${wgroup}'))`),{x:300,y:200,width:1000,height:756});
run('desmouAuxReady')({close(){this.closed=true}});// unknown window is ignored/closed, nothing changes
eq(run(`dockGroupOf('${homeId}').id`),wgroup);
listeners.pagehide();// user closes the OS window: views return to their default position
eq(run(`dockGroupOf('${homeId}').id`),'left');eq(run(`dockGroup('${wgroup}')`),undefined);
eq(run('auxHosts.size'),0);
// A window that is created but never reports ready is a load timeout, not popup blocking.
const stuck={document:{URL:'about:blank',readyState:'complete',visibilityState:'hidden',location:{pathname:'blank'},getElementById:()=>null},closed:false,close(){this.closed=true}};
context.open=()=>stuck;
run(`windowsOpenView(dockTabs().find(t=>t.id==='${homeId}'))`);
const stuckGroup=run(`dockGroupOf('${homeId}').id`);eq(run(`windowsState(dockGroup('${stuckGroup}'))`),'opening');
run(`auxTimeout(auxHosts.get('${stuckGroup}'))`);
eq(run(`dockGroupOf('${homeId}').id`),'left','a window that never loads returns its views to their default position');
eq(stuck.closed,true,'the unloaded window is closed');
eq(run('[auxFailures.blocked,auxFailures.load_timeout,auxHosts.size]'),[1,1,0]);
eq(run('auxFailures.last'),{reason:'load_timeout',open_windows:0,page:'initial',ready:'complete',visibility:'hidden',root:false,script:'none',resources:0,styles:null,waiting:null});
// A loaded viewhost document whose ping never arrived is attached by the main realm itself.
const lateRoot={replaceChildren(x){this.child=x}};
const late={document:{URL:'http://127.0.0.1/viewhost.html',readyState:'complete',visibilityState:'visible',location:{pathname:'/viewhost.html'},
  documentElement:{lang:''},styleSheets:{length:5},getElementById:id=>id==='aux-root'?lateRoot:null,createElement(){return {className:'',dataset:{}}},addEventListener(){}},
  performance:{getEntriesByType:()=>[{name:'http://127.0.0.1/viewhost.js',responseStatus:200}]},
  closed:false,screenX:300,screenY:200,outerWidth:1000,outerHeight:756,innerWidth:1000,innerHeight:700,addEventListener(){},close(){this.closed=true},focus(){}};
context.open=()=>late;
run(`windowsOpenView(dockTabs().find(t=>t.id==='${homeId}'))`);
const lateGroup=run(`dockGroupOf('${homeId}').id`);
run(`auxCheck(auxHosts.get('${lateGroup}'))`);
eq(run(`windowsState(dockGroup('${lateGroup}'))`),'open','a loaded window is attached without its ping');
eq(run('[auxFailures.ready_fallback,auxFailures.last_fallback.script,auxFailures.last_fallback.styles,auxFailures.load_timeout]'),[1,200,5,1]);
eq(lateRoot.child.dataset.group,lateGroup);
run(`dockPlace('${homeId}','default')`);eq(run('auxHosts.size'),0);
eq(run('auxProbe({get closed(){throw Error("cross-origin")}})').page,'inaccessible','a foreign document is reported without its address');
// Clamping: saved geometry on an unplugged monitor returns to the current screen.
eq(run("windowsClamp({x:-3000,y:5000,width:9000,height:400})"),{x:0,y:680,width:1920,height:400});
eq(run("windowsClamp({x:-1500,y:40,width:800,height:600},{availLeft:-1920,availTop:0,availWidth:1920,availHeight:1080})"),{x:-1500,y:40,width:800,height:600});
// USER D257: DesMou's own window (pywebview) opens no other windows; an app window and a tab may.
for (const [host, can] of [['app', true], ['tab', true], ['window', false]]) {
  run(`appHost=${JSON.stringify(host)}`);
  assert.equal(run("windowsCanOpen(dockTabs().find(t=>t.kind==='course'))"), can, 'separate windows in host ' + host);
}
run("appHost='app'");
console.log(checks+' workspace JS contract assertions passed');
