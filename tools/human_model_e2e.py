"""Full driver, contact guards and controlled model/scene captures on software WebGL.

--legacy runs the same cameras and timing harness against a 0.43 worktree.
Frame times include a gl.finish barrier and are comparative software-render costs,
not a claim about a physical GPU or interactive frames per second.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from tools.browser_e2e import running_server
from tools.e2e_engine import launch, chromium
from tools.synthetic_cache import seed, offline_public_sources

HTML = '''<html><head><style>body{margin:0}</style><script type="importmap">{"imports":{"three":"/scene-lib/three/build/three.module.js"}}</script></head><body></body></html>'''
SETUP = r'''async ({legacy,sceneMode})=>{
 const T=await import('/scene-lib/three/build/three.module.js');
 const {GLTFLoader}=await import('/scene-lib/three/examples/jsm/loaders/GLTFLoader.js');
 const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(1);renderer.setSize(sceneMode?960:1000,sceneMode?540:1000);
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.35;
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;document.body.append(renderer.domElement);
 const scene=new T.Scene();scene.background=new T.Color(0x26343e);
 const camera=new T.PerspectiveCamera(sceneMode?58:36,sceneMode?960/540:1,.03,350);
 const sky=new T.HemisphereLight(0xe4f0ff,0x64594b,2.1);scene.add(sky);
 const sun=new T.DirectionalLight(0xffead5,4);sun.position.set(-2,3,4);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);
 sun.shadow.camera.near=.1;sun.shadow.camera.far=120;scene.add(sun,sun.target);
 const fill=new T.DirectionalLight(0xc0e5ff,1.3);fill.position.set(3,2,-2);scene.add(fill);
 const modelStats=root=>{
  let meshes=0,bones=0,parts=0,bytes=0,resident_vertices=0,vertices=0,triangles=0,draws=0,texture_bytes=0;
  const geometries=new Set(),textures=new Set();
  root.traverse(o=>{
   parts+=o.userData.authoredParts??0;bones+=Number(!!o.isBone);if(!o.isMesh)return;meshes++;
   if(!geometries.has(o.geometry)){const g=o.geometry;geometries.add(g);resident_vertices+=g.attributes.position.count;
    for(const a of Object.values(g.attributes))bytes+=a.array.byteLength;if(g.index)bytes+=g.index.array.byteLength;}
   for(const m of [].concat(o.material))for(const value of Object.values(m))if(value?.isTexture&&!textures.has(value)){
    textures.add(value);const image=value.image;texture_bytes+=(image?.width??0)*(image?.height??0)*4*(value.generateMipmaps?4/3:1);
   }
  });
  root.traverseVisible(o=>{if(!o.isMesh||o.material?.visible===false)return;const g=o.geometry,c=o.isInstancedMesh?o.count:1;
   vertices+=g.attributes.position.count*c;triangles+=(g.index?.count??g.attributes.position.count)/3*c;
   if(c)draws+=Array.isArray(o.material)?g.groups.length:1;
  });
  return {parts:legacy?null:parts,meshes,bones,vertices,triangles,potential_draws:draws,geometry_bytes:bytes,
   resident_vertices,unique_geometries:geometries.size,texture_rgba_mipmap_estimate:Math.round(texture_bytes)};
 };
 const render=(position,target)=>{if(position){camera.position.set(...position);camera.lookAt(...target);}renderer.render(scene,camera);renderer.getContext().finish();};
 const light=night=>{scene.background.setHex(night?0x101925:0x26343e);sky.intensity=night?.45:2.1;
  sun.intensity=night?.55:4;sun.color.setHex(night?0x87a9df:0xffead5);fill.intensity=night?.4:1.3;};
 const time=async()=>{
  const values=[];for(let i=0;i<15;i++){await new Promise(requestAnimationFrame);const t=performance.now();render();if(i>=5)values.push(performance.now()-t);}
  values.sort((a,b)=>a-b);const gl=renderer.getContext(),debug=gl.getExtension('WEBGL_debug_renderer_info');
  return {samples:values.length,median_ms:values[Math.floor(values.length/2)],p95_ms:values.at(-1),
   calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,gpu_objects:{...renderer.info.memory},
   js_heap:performance.memory?.usedJSHeapSize??null,renderer:debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)};
 };
 window.review={T,scene,camera,renderer,render,light,time,modelStats};
 if(sceneMode){
  const {buildOceanWorld}=await import('/ocean-drive/world.js');const world=await buildOceanWorld(T,GLTFLoader,scene,renderer);
  scene.background.setHex(0xb7d2e8);sun.position.set(-30,60,30);sun.target.position.set(-3,0,-36);
  Object.assign(sun.shadow.camera,{left:-48,right:48,top:48,bottom:-48});sun.shadow.camera.updateProjectionMatrix();
  if(!legacy){
    const materials=world.player.cockpit.human.materials;
    if(!materials.skin.map?.image)throw Error('Missing decoded skin texture');
  }
  const pose={x:.25,heading:0,steering:0,speed:0,distance:0,braking:false};world.light(false);world.updateView(4,0,pose,'road',false);
  render([.25,1.64,-4],[.25,1.64,-29]);review.world=world;review.pose=pose;
  return {scene:modelStats(scene),player:modelStats(world.player.root)};
 }
 const floor=new T.Mesh(new T.PlaneGeometry(10,10),new T.MeshStandardMaterial({color:0x39464d,roughness:.9}));
 floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
 const {vehicleFactory}=await import('/ocean-drive/vehicles.js');
 const loader=new GLTFLoader();
 loader.register(parser=>({name:'TestEmbeddedImages',
   beforeRoot(){parser.textureLoader=new T.TextureLoader(parser.options.manager);}}));
 const car=await loader.loadAsync('/ocean-drive/assets/car.glb');
 let head;if(!legacy)head=(await loader.loadAsync('/ocean-drive/assets/human-head.glb')).scene;
 const factory=vehicleFactory(T,car.scene,head),rig=factory.makeVehicle('roadster',0x397d7b,0);
 const body=new T.Group(),column=new T.Group(),wheel=new T.Group();body.add(column);column.add(wheel);
 column.position.set(.34,legacy?.99:1.035,legacy?.238:.218);column.rotation.x=.32;
 const {buildDriver}=await import('/ocean-drive/driver.js');
 const human=buildDriver(T,body,column,wheel,legacy?new T.MeshStandardMaterial({color:0x9ca5ae}):head);
 human.update(0,false);scene.add(body);
 if(!legacy)human.stand();render([1.7,1.3,3.8],[0,.88,0]);
 const vehicles={},vehicleModels={};for(const type of ['coupe','sedan','crossover']){
  vehicleModels[type]=factory.makeVehicle(type,0x397d7b,0);vehicles[type]=modelStats(vehicleModels[type].root);
 }
 Object.assign(review,{rig,body,column,wheel,human,legacy,vehicleModels,head});
 const bounds=new T.Box3().setFromObject(body,true),dimensions=bounds.getSize(new T.Vector3()).toArray();
 return {human:{...modelStats(body),dimensions_m:dimensions},roadster:modelStats(rig.root),vehicles};
}'''

CONTACTS = r'''()=>{
 const {T,rig}=review,{human,wheel}=rig.cockpit;
 const fail=(ok,message)=>{if(!ok)throw Error(message);},V=()=>new T.Vector3();
 const pose=(steering=0,speed=0,braking=false,dt=0)=>{rig.update(dt,{steering,speed,braking,distance:0},false);rig.root.updateMatrixWorld(true);};
 rig.reset();pose();const rest=human.skeleton.bones.map(b=>b.matrixWorld.clone());
 let fingerClearance=Infinity,maxFingerGap=0;
 let gap=0,foot=0,wheelClearance=Infinity,dashPenetration=0,seatPenetration=0,poses=0;
 let wheelWorst=null;let skinWeights=0;human.root.traverse(o=>{if(!o.isSkinnedMesh)return;fail(o.skeleton===human.skeleton,'one skeleton');
  const w=o.geometry.attributes.skinWeight,idx=o.geometry.attributes.skinIndex;
  for(let i=0;i<w.count;i++){let sum=0;for(let k=0;k<4;k++){sum+=w.getComponent(i,k);fail(idx.getComponent(i,k)<human.skeleton.bones.length,'skin bone index');}
   fail(Math.abs(sum-1)<1e-6,'normalized weights');skinWeights++;}
 });
 const free=review.human;
 for(let j=0;j<=120;j++){
   for(const action of ['walk','sit']){
     free[action](j/120);
     for(const l of free.legs){
       fail(l.reachable&&l.foot.y>=.065,'independent '+action);
       fail(Math.abs(l.hip.distanceTo(l.knee)-.43)<1e-6&&Math.abs(l.knee.distanceTo(l.foot)-.42)<1e-6,'leg lengths');
     }
   }
 }
 for(const name of free.joints)free.pose({joints:{[name]:[.07,.03,.04]}});
 free.stand();fail(free.reach(1,[.31,1.28,.49]),'independent arm IK');
 free.stand();
 const skin=human.root.children.filter(o=>o.isSkinnedMesh&&o.name!=='head-skin');
 const p=V(),world=V(),wp=V();
 for(const braking of [false,true])for(let k=-17;k<=17;k++){
  const steer=k*.02;pose(steer,8,braking);poses++;
  for(const a of human.arms){fail(a.reachable,'reachable shoulder '+k);const anchor=a.hand.localToWorld(V().set(.021,-.006,-.104));
   gap=Math.max(gap,anchor.distanceTo(a.lower.localToWorld(V().set(0,.285,0))));
   fail(Math.abs(a.shoulder.distanceTo(a.elbow)-.315)<1e-6,'humerus length');
   fail(Math.abs(a.elbow.distanceTo(a.wrist)-.285)<1e-6,'forearm length');}
  for(const leg of human.legs){fail(leg.reachable,'reachable foot');leg.toe.getWorldPosition(p);rig.body.worldToLocal(p);
   foot=Math.max(foot,Math.abs(p.y-.6095));fail(Math.abs(leg.hip.distanceTo(leg.knee)-.43)<1e-6,'femur');
   fail(Math.abs(leg.knee.distanceTo(leg.foot)-.42)<1e-6,'shin');
   const wanted=leg.side>0?.46:braking?.328:.235;fail(Math.abs(p.x-wanted)<1e-6,'correct pedal');}
  // Sample the deformed cloth, not just bone anchors, against known cockpit envelopes.
  for(const mesh of skin){let contact=Infinity;const count=mesh.geometry.attributes.position.count;
   for(let i=0;i<count;i++){
    mesh.getVertexPosition(i,p);mesh.localToWorld(p);world.copy(p);rig.body.worldToLocal(p);
    if(Math.abs(p.x)<.735&&p.z>=.375&&p.z<=.625&&p.y>.841&&p.y<.905)
      dashPenetration=Math.max(dashPenetration,Math.min(p.y-.841,.905-p.y,p.z-.375,.625-p.z));
    if((mesh.name==='pelvis'||mesh.name.includes('trouser'))&&((p.x-.34)/.17)**2+((p.z+.32)/.22)**2<1)
      seatPenetration=Math.max(seatPenetration,.627-p.y);
    if(mesh.name.endsWith('-hand')){
      wp.copy(world);wheel.worldToLocal(wp);
      contact=Math.min(contact,Math.hypot(Math.hypot(wp.x,wp.y)-.177,wp.z)-.018);
    }
    if(mesh.name==='jacket'||mesh.name==='pelvis'||mesh.name.includes('trouser')){
      wp.copy(world);wheel.worldToLocal(wp);const clearance=Math.hypot(Math.hypot(wp.x,wp.y)-.177,wp.z)-.018;
      if(clearance<wheelClearance){wheelClearance=clearance;wheelWorst={mesh:mesh.name,k,braking,body:p.toArray(),wheel:wp.toArray()};}
    }
   }
   if(mesh.name.endsWith('-hand')){fingerClearance=Math.min(fingerClearance,contact);maxFingerGap=Math.max(maxFingerGap,contact);}
  }
 }
 fail(fingerClearance>-.0008&&maxFingerGap<.0008&&Number.isFinite(fingerClearance),'hand surface '+fingerClearance+' '+maxFingerGap);
 fail(gap<1e-6,'continuous grip '+gap);fail(foot<1e-6,'sole/pedal contact '+foot);
 fail(wheelClearance>-.002,'cloth through steering wheel '+wheelClearance+' '+JSON.stringify(wheelWorst));
 fail(dashPenetration<.002,'cloth through dashboard '+dashPenetration);
 fail(seatPenetration<.002,'pelvis through cushion '+seatPenetration);
 rig.reset();pose();const hips=human.skeleton.bones.find(b=>b.name==='chest');const neutral=hips.quaternion.clone();
 for(let i=1;i<=30;i++)pose(.12,i*.16,false,1/60);const acceleration=neutral.angleTo(hips.quaternion);
 for(let i=1;i<=30;i++)pose(.12,4.8-i*.16,true,1/60);const deceleration=neutral.angleTo(hips.quaternion);
 fail(acceleration>.004&&deceleration>.004,'dynamic torso response');
 const before=human.skeleton.bones.map(b=>b.matrixWorld.clone());rig.cockpit.setView('cockpit');
 fail(human.root.visible,'body retained in cockpit');fail(human.root.children.some(o=>o.isSkinnedMesh&&o.name==='jacket'&&o.visible),'torso retained');
 rig.cockpit.setView('chase');human.skeleton.bones.forEach((b,i)=>fail(b.matrixWorld.equals(before[i]),'camera changed pose'));
 rig.reset();pose();human.skeleton.bones.forEach((b,i)=>fail(b.matrixWorld.elements.every((v,k)=>Math.abs(v-rest[i].elements[k])<1e-7),'reset all bones '+b.name));
 return {poses,finger_clearance_min_m:fingerClearance,finger_clearance_max_m:maxFingerGap,skin_vertices:skinWeights,grip_gap_m:gap,sole_gap_m:foot,wheel_cloth_clearance_m:wheelClearance,
  dashboard_penetration_m:dashPenetration,cushion_penetration_m:seatPenetration,acceleration_response_rad:acceleration,braking_response_rad:deceleration};
}'''


def page_for(browser, server):
    page = browser.new_page(viewport={'width': 1000, 'height': 1000})
    page.route('**/human-review', lambda r: r.fulfill(body=HTML, content_type='text/html'))
    page.goto(server.origin + '/human-review')
    return page


def run(browser, server, output, legacy=False, whole_scene=False):
    page = page_for(browser, server)
    report = {'environment': 'software WebGL (SwiftShader)', 'legacy': legacy}
    report['models'] = page.evaluate(SETUP, {'legacy': legacy, 'sceneMode': False})

    def shot(name):
        if output:
            page.screenshot(path=output / (name + '.png'))

    shot('isolated-standing' if not legacy else 'isolated-upper-body')
    page.evaluate('''()=>{const r=review;r.human.update(0,false);r.render([1.45,1.3,1.7],[.34,.97,0]);}''')
    shot('isolated-seated')
    page.evaluate('''()=>{const r=review;r.render([.68,1.50,.40],[.34,1.31,-.33]);}''')
    shot('face')
    page.evaluate('()=>review.render([.92,1.28,.49],[.48,1.03,.22])')
    shot('hands')
    page.evaluate('''()=>{const r=review;r.scene.remove(r.body);r.scene.add(r.rig.root);r.rig.reset();r.rig.update(0,{steering:0,speed:0,distance:0},false);r.render([2.5,2.2,2.6],[.2,.9,0]);}''')
    if not legacy:
        report['contacts'] = page.evaluate(CONTACTS)
    for night in (False, True):
        for name, steer, braking in [('rest', 0, False), ('turn', .32, False), ('brake', .18, True)]:
            page.evaluate('''({night,steer,braking})=>{const r=review;r.light(night);r.rig.reset();
             for(let i=0;i<30;i++)r.rig.update(1/60,{steering:steer,speed:braking?8-i*.16:i*.16,braking,distance:0},night);
             r.render([2.5,2.2,2.6],[.2,.9,0]);}''', {'night': night, 'steer': steer, 'braking': braking})
            shot(('night-' if night else 'day-') + name)
    page.evaluate('review.light(false);review.rig.reset();review.rig.update(0,{steering:0,speed:0,distance:0},false)')
    report['studio_timing'] = page.evaluate('review.time()')
    report['model_timing'] = page.evaluate('''async()=>{
        const r=review,result={};r.scene.remove(r.rig.root);r.scene.add(r.body);
        if(!r.legacy)r.human.stand();r.render([1.7,1.3,3.8],[0,.88,0]);result.human=await r.time();r.scene.remove(r.body);
        for(const [name,model] of Object.entries(r.vehicleModels)){
            r.scene.add(model.root);r.render([2.5,2.2,2.6],[.2,.9,0]);result[name]=await r.time();r.scene.remove(model.root);
        }return result;
    }''')
    if not legacy:
        report['cafe'] = page.evaluate('''async()=>{
            const r=review,{T}=r,{buildCafe}=await import('/ocean-drive/village.js');
            const cafe=buildCafe(T,r.scene,r.head,2),fail=(ok,why)=>{if(!ok)throw Error(why);};
            fail(cafe.people.length===4,'High quality cafe population');
            cafe.update(0,cafe.station);cafe.root.updateMatrixWorld(true);
            const anchors=cafe.people.map(h=>h.skeleton.bones.filter(b=>/ankle|pelvis/.test(b.name)).map(b=>b.matrixWorld.clone()));
            const heads=cafe.people.map(h=>h.skeleton.bones.find(b=>b.name==='head').quaternion.clone());
            let drift=0;
            for(let frame=0;frame<120;frame++){
                cafe.update(1/24,cafe.station);cafe.root.updateMatrixWorld(true);
                cafe.people.forEach((h,i)=>h.skeleton.bones.filter(b=>/ankle|pelvis/.test(b.name)).forEach((b,j)=>{
                    b.matrixWorld.elements.forEach((v,k)=>{drift=Math.max(drift,Math.abs(v-anchors[i][j].elements[k]));});
                }));
            }
            fail(drift<1e-8,'cafe feet and seat anchors drift');
            fail(cafe.people.every((h,i)=>!h.skeleton.bones.find(b=>b.name==='head').quaternion.equals(heads[i])),'conversation motion');
            cafe.update(0,cafe.station+150);fail(cafe.people.every(h=>!h.root.visible),'distant actors retained');
            const paused=cafe.people.map(h=>h.skeleton.bones.map(b=>b.quaternion.clone()));
            for(let j=0;j<20;j++)cafe.update(0,cafe.station);
            fail(cafe.people.every((h,i)=>h.skeleton.bones.every((b,j)=>b.quaternion.equals(paused[i][j]))),'reduced motion moves actors');
            const c=cafe.root.position;
            const sun=r.scene.children.find(o=>o.isDirectionalLight&&o.castShadow);
            sun.target.position.copy(c);sun.position.copy(c).add(new T.Vector3(7,12,8));
            Object.assign(sun.shadow.camera,{left:-14,right:14,top:14,bottom:-14});sun.shadow.camera.updateProjectionMatrix();
            r.render([c.x+11,3.8,c.z+11],[c.x-1,1.3,c.z]);
            return {actors:cafe.people.length,conversation_samples:120,anchor_drift_m:drift,distant_culling:true,reduced_motion:true};
        }''')
        shot('cafe-seated')
    page.close()
    if whole_scene:
        page = page_for(browser, server)
        page.set_viewport_size({'width': 960, 'height': 540})
        report['whole_scene'] = page.evaluate(SETUP, {'legacy': legacy, 'sceneMode': True})
        shot('world-controlled')
        report['scene_timing'] = page.evaluate('review.time()')
        if not legacy:
            report['whole_scene']['far'] = page.evaluate('''()=>{const r=review;r.world.updateView(130,0,r.pose,'road',false);return r.modelStats(r.scene);}''')
        page.close()
    return report


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser')
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--core', type=Path, help='Previously installed scene-engine-v1 directory')
    parser.add_argument('--legacy', action='store_true')
    parser.add_argument('--scene', action='store_true')
    args = parser.parse_args()
    if not chromium():
        print(json.dumps({'human_model_e2e': 'not run', 'reason': 'Chromium required for SwiftShader'}));return
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw, offline_public_sources():
        root = Path(tmp);seed(root)
        if args.core:
            shutil.copytree(args.core, root / 'cache' / 'assets' / 'scene-engine-v1', dirs_exist_ok=True)
        with running_server(root) as server:
            assert server.scene_engine.install(['core'])['groups']['core']['installed']
            flags = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info']
            browser = launch(pw, args=flags, **({'executable_path': args.browser} if args.browser else {}))
            try:
                result = run(browser, server, args.screenshots, args.legacy, args.scene)
            finally:
                browser.close()
    if args.screenshots:
        (args.screenshots / 'metrics.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({'human_model_e2e': 'passed', **result}))


if __name__ == '__main__':
    main()
