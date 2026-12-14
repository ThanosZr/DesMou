import * as THREE from '/scene-lib/three/build/three.module.js';
import { GLTFLoader } from '/scene-lib/three/examples/jsm/loaders/GLTFLoader.js';
import { SKY_FRAGMENT, SKY_VERTEX } from '../scene/rb/three-glsl.js';
import { VEHICLE_BODY } from '../scene/vehicle-motion.js';
import { makeMotor, lookout, passBy } from './pass.js';
import { IBIZA, follow, progress, sprint, tangent } from './route.js';
import { DRIVE as MIAMI, buildOceanWorld } from './world.js';
import { signedTravel } from './motion.js';
import { startVehicleWorker } from './physics-client.js';

const clamp = (x, min, max) => Math.min(max, Math.max(min, x));

const DAY = {
  direction: new THREE.Vector3(.83, .67, .27).normalize(),
  sun: 0xffedcd, intensity: 2.92, skyIntensity: .79, environment: .97,
  fill: .48, ground: 0xaaa18e, fog: 0xa3b6c8, density: .00345, exposure: .98,
};
const DUSK = {
  direction:new THREE.Vector3(-.69,.195,-.67).normalize(),
  sun:0xffae6a,intensity:2.13,skyIntensity:.57,environment:.78,
  fill:.64,ground:0xd19a81,fog:0xe6a286,density:.0049,exposure:1.17,
};
const NIGHT = {
  direction: new THREE.Vector3(-.62, .53, -.58).normalize(),
  sun: 0xa4b8dd, intensity: .16, skyIntensity: .165, environment: .98,
  fill: .245, ground: 0x8e8179, fog: 0x253049, density: .0048, exposure: 1.20,
};
const ISLAND_DAY={...DAY,direction:new THREE.Vector3(.69,1.04,.24).normalize(),intensity:3.32,
  fill:.85,environment:.97,skyIntensity:.82,exposure:.97};
const ISLAND_SUNSET={...DUSK,direction:new THREE.Vector3(.89,.106,-.44).normalize(),intensity:3.64,fill:.45,skyIntensity:.84};
const NIGHT_SUN = new THREE.Vector3(-.7,-.58,.4).normalize();

// Render the same atmosphere into the background and the PBR environment.
function sky(scene, renderer, quality) {
  const night = { value: 0 };
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uSun: { value: DAY.direction.clone() }, uMoon: { value: NIGHT.direction },
      uTurbidity: { value: 2.4 }, uRayleigh: { value: 2.25 }, uMie: { value: .009 },
      uMieG: { value: .8 }, uIntensity: { value: DAY.skyIntensity },
      uStars: { value: 0 }, uMoonI: { value: 0 }, uDisc: { value: 1 }, uTime: { value: 0 },
      uMapWeight: { value: 0 }, uHasA: { value: 0 }, uHasB: { value: 0 }, uNight: night,
      uMapIntensity: { value: 0 }, uMix: { value: 0 }, uMapFrom: { value: 0 },
      uMapA: { value: null }, uMapB: { value: null },
    },
    vertexShader: SKY_VERTEX,
    fragmentShader: `uniform float uNight;
      float odHash(vec2 p) { return fract(sin(dot(p,vec2(121.71,289.13)))*43758.5453); }
      float odNoise(vec2 p) {
        vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
        return mix(mix(odHash(i),odHash(i+vec2(1,0)),f.x),mix(odHash(i+vec2(0,1)),odHash(i+1.),f.x),f.y);
      }
      ${SKY_FRAGMENT.replace('  gl_FragColor =', `
        vec2 p=dir.xz/(max(.025,dir.y)+.15)*3.7;
        float c=odNoise(p)*.56+odNoise(p*2.3)*.26+odNoise(p*4.5)*.12+odNoise(p*9.3)*.06;
        c=.89*c+.075*odNoise(p*16.)+.035*odNoise(p*32.);
        float clouds=smoothstep(.495,.73,c)*smoothstep(.012,.19,dir.y);
        // Reduce the high-altitude white veil while preserving low haze and the twilight gradient.
        vec3 clear=col*mix(vec3(.32,.54,1.01),vec3(.079,.236,.74),smoothstep(.0,.37,dir.y));
        vec3 day=mix(clear,vec3(1.,.98,.96)*(.84+.51*smoothstep(.5,.71,c)),clouds*.71);
        float haze=exp(-max(0.,dir.y)*5.5);
        vec3 citySky=mix(vec3(.012,.028,.078),vec3(.082,.106,.167),haze);
        citySky+=vec3(.09,.062,.047)*clouds;
        float twilight=4.*uNight*(1.-uNight);
        day=mix(day,mix(vec3(.25,.33,.62),vec3(1.,.47,.24),pow(haze,.68)),twilight);
        col=mix(day,col+citySky,uNight*uNight);
        float angle=max(dot(dir,uSun),0.);
        float halo=pow(angle,26.)*.24+pow(angle,161.)*.41+pow(angle,1300.)*.83;
        col+=vec3(1.,.51,.19)*twilight*halo;
        col+=vec3(11.,6.,2.8)*twilight*smoothstep(.99993,.999965,angle)*uDisc;
        col=mix(mix(vec3(.20,.22,.24),vec3(.038,.031,.028),uNight),col,smoothstep(-.30,.025,dir.y));
        // The broad skylight includes neutral fill from the buildings and pavement.
        if (uDisc < 0.5 && uNight < 0.5) {
          float luminance=dot(col,vec3(.2126,.7152,.0722));
          col=mix(col,vec3(luminance),.79)*vec3(1.06,1.01,.92);
        }
        gl_FragColor =`)}`,
  });
  const geometry = new THREE.SphereGeometry(1,32,18);
  const dome = new THREE.Mesh(geometry,material);
  dome.renderOrder = -10;
  dome.frustumCulled = false;
  scene.add(dome);
  const environmentScene = new THREE.Scene();
  const environmentDome = new THREE.Mesh(geometry,material);
  environmentDome.frustumCulled = false;
  environmentScene.add(environmentDome);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const maps = new Map(), street = new Map();
  return {
    set(isNight, key) {
      const { uSun, uMoonI, uIntensity, uDisc } = material.uniforms;
      night.value = (key===DUSK||key===ISLAND_SUNSET) ? .39 : Number(isNight);
      uSun.value.copy(isNight ? NIGHT_SUN : key.direction);
      uMoonI.value = isNight ? .23 : 0;
      uIntensity.value = key.skyIntensity;
      if (!maps.has(key)) {
        uDisc.value = 0;
        try { maps.set(key, pmrem.fromScene(environmentScene, 0, .1, 10, { size: 64 })); }
        finally { uDisc.value = 1; }
      }
      scene.environment = maps.get(key).texture;
      scene.environmentIntensity = key.environment;
    },
    reflectStreet(world,isNight,north,east) {
      // Refresh by 40 m route cells. Retain at most one probe for each light preset.
      // The old GPU target is released only after all consumers use the replacement.
      const zone=world.island?Math.floor(north/40):0,previous=street.get(isNight);
      if (!previous||previous.zone!==zone) {
        const auto=renderer.shadowMap.autoUpdate;
        const visible=world.vehicles.visible;
        world.vehicles.visible=false;
        renderer.shadowMap.autoUpdate=false;
        try {
          const position=new THREE.Vector3(east,1.32,-north-(world.island?0:12));
          const target=pmrem.fromScene(scene,0,.25,95,{position,size:world.island&&quality>=2?128:64});
          street.set(isNight,{zone,target});
        } finally {
          world.vehicles.visible=visible;
          renderer.shadowMap.autoUpdate=auto;
        }
        for (const paint of world.paintwork) {
          const first=!paint.envMap;
          paint.envMap=street.get(isNight).target.texture;
          paint.envMapIntensity=isNight===true ? 1.55 : .98;
          if(first)paint.needsUpdate=true;
        }
        previous?.target.dispose();
      }else for(const paint of world.paintwork){
        paint.envMap=previous.target.texture;
        paint.envMapIntensity=isNight===true?1.55:.98;
      }
    },
    dispose() {
      for (const map of street.values()) map.target.dispose();
      for (const map of maps.values()) map.dispose();
      pmrem.dispose();
    },
  };
}

function roadReflection(renderer, scene, camera, world) {
  const reflection = new THREE.WebGLRenderTarget(512,256,{
    type: renderer.extensions.has('EXT_color_buffer_float') ? THREE.HalfFloatType : THREE.UnsignedByteType,
    minFilter: THREE.LinearMipmapLinearFilter,
    generateMipmaps: true,
  });
  const mirror = new THREE.PerspectiveCamera();
  const heading = new THREE.Vector3();
  const viewProjection = new THREE.Matrix4();
  return {
    draw() {
      camera.updateMatrixWorld();
      camera.getWorldDirection(heading);
      mirror.position.copy(camera.position);
      mirror.position.y *= -1;
      heading.y *= -1;
      mirror.up.set(0,-1,0);
      mirror.lookAt(heading.add(mirror.position));
      mirror.updateMatrixWorld();
      mirror.projectionMatrix.copy(camera.projectionMatrix);
      mirror.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
      viewProjection.multiplyMatrices(mirror.projectionMatrix, mirror.matrixWorldInverse);
      const previous = renderer.getRenderTarget();
      const autoShadows = renderer.shadowMap.autoUpdate;
      for (const mesh of world.roadMeshes) mesh.visible = false;
      renderer.shadowMap.autoUpdate = false;
      try {
        renderer.setRenderTarget(reflection);
        renderer.render(scene,mirror);
      } finally {
        renderer.setRenderTarget(previous);
        renderer.shadowMap.autoUpdate = autoShadows;
        for (const mesh of world.roadMeshes) mesh.visible = true;
      }
      world.mirror(reflection.texture,viewProjection);
    },
    dispose() { reflection.dispose(); },
  };
}

function disposeScene(scene) {
  const geometries = new Set(), materials = new Set(), textures = new Set(), skeletons = new Set();
  scene.traverse(obj => {
    if (obj.isInstancedMesh) obj.dispose();
    if (obj.skeleton) skeletons.add(obj.skeleton);
    if (obj.geometry) geometries.add(obj.geometry);
    if (obj.customDepthMaterial) materials.add(obj.customDepthMaterial);
    if (!obj.material) return;
    for (const material of [].concat(obj.material)) {
      materials.add(material);
      for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
    }
  });
  for (const geometry of geometries) geometry.dispose();
  for (const material of materials) material.dispose();
  for (const texture of textures) texture.dispose();
  for (const skeleton of skeletons) skeleton.dispose();
}

export async function mountOceanDrive(view, {
  signal, onFrame, onPosition, onPhysicsFailure, onAsset, onFirstFrame, onFailure,
  route='miami', night: initialNight = false, background = false, isPaused = () => false, quality=background?1:2,
}) {
  const island=route==='ibiza', DRIVE=island?IBIZA:MIAMI, race=island?sprint():null;
  const startHeading=DRIVE.heading??0, roadYaw=island ? .135 : -.21;
  let edge=false,motor=null;
  if(!Number.isInteger(quality)||quality<0||quality>3)quality=2;
  const renderer = new THREE.WebGLRenderer({ antialias: !background && quality>0, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, background ? 1 : [.76,1,1.5,2][quality]));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xb9c9d1,.00392);
  const camera = new THREE.PerspectiveCamera(island?54:57,1,.14,island?2000:450);
  const fill = new THREE.HemisphereLight(0xdce9fc);
  const sun = new THREE.DirectionalLight();
  sun.castShadow = true;
  const shadowSize = Math.min(renderer.capabilities.maxTextureSize,background?1024:[512,1024,2048,4096][quality]);
  sun.shadow.mapSize.set(shadowSize,shadowSize);
  sun.shadow.camera.left = -48;
  sun.shadow.camera.right = 48;
  sun.shadow.camera.top = 48;
  sun.shadow.camera.bottom = -48;
  sun.shadow.camera.near = 12;
  sun.shadow.camera.far = 160;
  sun.shadow.normalBias = .045;
  sun.shadow.bias = -.00012;
  scene.add(fill,sun,sun.target);
  let rearView, rearTime=-Infinity;
  const rearCamera = new THREE.PerspectiveCamera(26,448/72,.15,165);
  function mirror(now) {
    if (cameraMode!=='cockpit' || now-rearTime<120) return;
    if (!rearView) {
      rearView = new THREE.WebGLRenderTarget(448,72);
      const material=world.player.cockpit.mirror;
      material.map=rearView.texture;
      material.map.repeat.x=-1;
      material.map.offset.x=1;
      material.needsUpdate=true;
    }
    const previous=renderer.getRenderTarget(), auto=renderer.shadowMap.autoUpdate;
    rearCamera.position.set(x,1.45,-north);
    rearCamera.lookAt(x-Math.sin(heading)*18,1.08,-north+Math.cos(heading)*18);
    world.player.root.visible=false;
    renderer.shadowMap.autoUpdate=false;
    try {
      renderer.setRenderTarget(rearView);
      renderer.render(scene,rearCamera);
    } finally {
      world.player.root.visible=true;
      renderer.setRenderTarget(previous);
      renderer.shadowMap.autoUpdate=auto;
    }
    rearTime=now;
  }
  let atmosphere;
  let asphaltReflection;
  let world, released = false;
  function release() {
    if (released) return;
    released = true;
    try {
      world?.player?.cockpit?.mirror?.dispose();
      rearView?.dispose();
      sun.shadow.dispose();
      world?.dispose?.();
      disposeScene(scene);
      atmosphere?.dispose();
      asphaltReflection?.dispose();
    } finally {
      // Synchronous context loss can stall the route change in software WebGL.
      renderer.dispose();
      renderer.domElement.remove();
    }
  }
  try {
    const build=island?(await import('./island.js')).buildIsland:buildOceanWorld;
    world = await build(THREE,GLTFLoader,scene,renderer,onAsset,quality);
    if (signal.aborted) { release(); return null; }
    atmosphere = sky(scene, renderer, quality);

    if(!island)asphaltReflection = roadReflection(renderer,scene,camera,world);
  } catch (error) {
    release();
    throw error;
  }
  let north=DRIVE.start,x=DRIVE.initialX,speed=0,heading=startHeading,yaw=roadYaw,pitch=island?-.075:-.02,automatic=background,night=initialNight;
  let frame=0, prev=null, drag=null, redraw=true, shadowOrigin=NaN, mirrorTime=-Infinity, lastDraw=-Infinity;
  let lastHud, reflectedNight, dusk=false, pendingTime=0;
  let paused=isPaused(), closed=false, painted=false;
  let cameraMode = island&&!background?'chase':'road', travel=0, steering=0, previousSpeed=0;
  if(cameraMode==='chase')yaw=0;
  let physics = null, physicalPose = null;
  const head = { heave:0, pitch:0, roll:0 }, headVelocity = { heave:0, pitch:0, roll:0 };
  const currentPose = () => ({ x,north,heading,speed,street:!island,island });
  const physicalDriver = () => ({ x,north,...VEHICLE_BODY });
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const input = new Set();
  const canvas = renderer.domElement;
  canvas.className = 'od-live';
  view.append(canvas);
  view.classList.add('od-ready');

  function resize() {
    const { width,height } = view.getBoundingClientRect();
    if (width <= 0 || height <= 0) return;
    camera.aspect=width/height;
    camera.updateProjectionMatrix();
    renderer.setSize(width,height,false);
    mirrorTime = -Infinity;
    redraw=true;
  }
  const observer = new ResizeObserver(resize);
  observer.observe(view);
  resize();

  const skyKey=()=>night?NIGHT:dusk?(island?ISLAND_SUNSET:DUSK):(island?ISLAND_DAY:DAY);
  function lighting() {
    const key=skyKey();
    fill.groundColor.setHex(key.ground);
    fill.intensity = key.fill;
    sun.color.setHex(key.sun);
    sun.intensity = key.intensity;
    scene.fog.color.setHex(key.fog);
    scene.fog.density = island ? (night ? .0035 : dusk ? .00265 : .00227) : key.density;
    if(island&&!night&&!dusk)scene.fog.color.setHex(0xb9d7e3);
    renderer.toneMappingExposure = key.exposure;
    atmosphere.set(night, key);
    world.light(night,dusk,key.direction);
    shadowOrigin = NaN; rearTime=-Infinity;
    mirrorTime = -Infinity;
    redraw=true;
  }
  lighting();

  function applyPhysicalPose(pose) {
    const next = world.limitDriver(physicalDriver(),{
      x:island?pose.x:clamp(pose.x,DRIVE.lane[0],DRIVE.lane[1]), north:clamp(pose.north,DRIVE.start,DRIVE.end),
    });
    const stopX = next.x !== pose.x, stopNorth = next.north !== pose.north;
    edge=stopX;
    if (stopX || stopNorth) physics?.correct({...next,stopX,stopNorth,alignment:island?tangent(next.north):undefined});
    travel += signedTravel({x,north},next,pose.heading);
    steering = pose.steering;
    ({x,north} = next);
    heading = island&&(stopX||stopNorth)?tangent(north):pose.heading;
    speed = stopNorth ? 0 : pose.speed;
    if (automatic && north >= DRIVE.end-.1 && Math.abs(speed)<.13) automatic=false;
    physicalPose = pose;
    redraw = true;
  }

  function moveHead(dt) {
    for (const key of ['heave','pitch','roll']) {
      const inertial=key==='pitch'?(physicalPose?.longitudinal??0)*.002:
        key==='roll'?-(physicalPose?.lateral??0)*.003:0;
      const target = clamp((physicalPose?.[key] ?? 0)+inertial,-.12,.12);
      const offset = target-head[key];
      if (Math.abs(offset)<1e-4 && Math.abs(headVelocity[key])<1e-3) {
        head[key]=target; headVelocity[key]=0;
        continue;
      }
      headVelocity[key] += (80*offset-16*headVelocity[key])*dt;
      const step = headVelocity[key]*dt;
      head[key] += step;
      redraw = true;
    }
  }

  function disablePhysics() {
    physics?.close();
    physics = physicalPose = null;
    redraw = true;
  }

  function schedule() {
    if (!frame && !paused && !closed && !document.hidden) frame=requestAnimationFrame(loop);
  }

  function loop(now) {
    frame=0;
    schedule();
    if (paused || closed || document.hidden || (background && now-lastDraw<1000/30)) return;
    const dt = prev === null ? 0 : Math.min(.08,(now-prev)/1000);
    prev = now;
    const power = Number(input.has('forward') || automatic)-Number(input.has('back'));
    const steer = Number(input.has('right')) - Number(input.has('left'));
    const moving = !!(power || steer || Math.abs(steering)>.001 || Math.abs(speed)>.01 ||
      (physics && (input.has('brake') || physicalPose?.braking)));
    if (!physics) {
      let demand=steer*.34;
      if(island && automatic){
        const goal=follow(north,speed),dx=goal.x-x,dz=goal.north-north;
        demand=clamp(Math.atan2(5*Math.sin(Math.atan2(dx,dz)-heading),Math.hypot(dx,dz)),-.34,.34);
      }
      steering += (demand-steering)*(1-Math.exp(-dt*9));
      if (!demand && Math.abs(steering)<.001) steering=0;
    }
    const ambient = !reducedMotion.matches;
    const driver = physicalDriver();
    if (moving || ambient) world.advanceTraffic(dt,driver);
    if (physics && (moving || ambient)) {
      const headroom = island?DRIVE.end-north:world.limitDriver(driver,{x,north:DRIVE.end}).north-north;
      physics.step(dt,{ power,steer,headroom,automatic,wet:night,brake:input.has('brake'),
        goal:island&&automatic?follow(north,speed):null });
    } else if (moving) {
      const target = input.has('brake') ? 0 : power * (power<0 ? 2.8 : island ? (automatic ? 14 : 22) : 7);
      if(island){
        const accel=target ? 4.6 : input.has('brake') ? 10 : 2.8;
        speed+=clamp(target-speed,-dt*accel,dt*accel);
      }else speed += (target-speed)*(1-Math.exp(-dt*(target ? 1.8 : 4.65)));
      // A bicycle model turns only while travelling, with the opposite
      // heading change in reverse. Assist recentering on the straight street.
      const turn = Math.tan(steering)*speed/2.5;
      if(island){
        const h=tangent(north);
        heading=clamp(heading+turn*dt,h-.51,h+.51);
      }else {
        heading = clamp(heading+turn*dt,-.45,.45);
        if (!steer) heading *= Math.exp(-Math.abs(speed)*dt*.64);
      }
      const advance = Math.cos(heading)*dt;
      const desired = {
        north:clamp(north+speed*advance,DRIVE.start,DRIVE.end),
        x:island?x+Math.sin(heading)*speed*dt:clamp(x+Math.sin(heading)*speed*dt,DRIVE.lane[0],DRIVE.lane[1]),
      };
      const next = world.limitDriver(driver,desired);
      edge=next.x!==desired.x;
      if(island&&edge){
        const sign=Math.sign(next.x-desired.x)*Math.sign(speed);
        heading=tangent(next.north)+sign*.1;
        speed*=.75;
      }
      if (advance > 0 && next.north !== desired.north) speed = (next.north-north)/advance;
      redraw ||= next.north!==north || next.x!==x || !!steer;
      travel += signedTravel(driver,next,heading);
      ({ x,north } = next);
      if (background && north === DRIVE.end) {
        north=DRIVE.start;
        travel=0; x=DRIVE.initialX;heading=startHeading;steering=0;
        pendingTime=0; input.clear();world.resetTraffic();
      } else if ((north === DRIVE.end && speed>0)||(north===DRIVE.start && speed<0)) { speed=0; automatic=false; }
    }
    race?.advance(dt,north,power>0,automatic,edge);
    if (!physics && !moving && speed!==0) { speed=0; redraw=true; }
    if (physics || head.heave || head.pitch || head.roll) moveHead(dt);
    pendingTime+=dt;
    if (race && lastHud?.sprint?.active && !lastHud.sprint.finish && now-lastDraw>96)redraw=true;
    if (!redraw && !moving && (!ambient || now-lastDraw < 42)) return;
    redraw=false;
    lastDraw=now;
    // Match the directional shadow texel size to the subjects of the two close shots.
    const pearlView=island&&cameraMode==='pearl'&&automatic;
    const cafeShot=pearlView&&north>=117&&north<154;
    const span=cafeShot?4.6:pearlView&&north<86?9:48;
    const shadow=sun.shadow.camera;
    if(shadow.right!==span){
      shadow.left=shadow.bottom=-span;shadow.right=shadow.top=span;
      shadow.updateProjectionMatrix();shadowOrigin=NaN;
      sun.shadow.normalBias=.045*span/48;sun.shadow.bias=-.00012*span/48;
    }
    if (!(Math.abs(north-shadowOrigin)<(span===48?6:1))) {
      shadowOrigin=north;
      if(cafeShot)sun.target.position.copy(world.cafe.focus);
      else sun.target.position.set(island?x:-5,0,-north-(span<48?0:island?10:23));
      sun.position.copy(sun.target.position).addScaledVector(skyKey().direction, 76);
    }
    const direction=heading+yaw;
    const eyeHeight=1.64+head.heave, roll=Math.sin(head.roll);
    const sn=Math.sin(heading), cs=Math.cos(heading);
    camera.up.set(Math.cos(direction)*roll,Math.cos(head.roll),Math.sin(direction)*roll);
    const point=island&&cameraMode==='pass'?passBy(x,north,heading,speed,now*.001,reducedMotion.matches):null;
    motor?.update(dt,speed,power!==0,point);
    const pearl=pearlView;
    const portrait=pearl&&north<86;
    const lens=portrait?31:pearl&&north<154?(north<117?44:38):island?54:57;
    if(camera.fov!==lens){camera.fov=lens;camera.updateProjectionMatrix();}
    if(portrait){
      const u=clamp((north-19)/49,0,1),t=reducedMotion.matches?.36:u*u*(3-2*u);
      const gap=(5.32-3.23*t)*Math.max(1,1.52/camera.aspect),back=1.09-1.82*t;
      camera.position.set(x-gap*cs-back*sn,1.46,-north+back*cs-gap*sn);
      camera.lookAt(x-.31*cs, .77+.306*t, -north-.31*sn);
    }else if(pearl&&north>=117&&north<154){
      world.cafe.frame(camera,reducedMotion.matches?.36:(north-117)/37);
    }else if(point){
      camera.up.set(0,1,0);
      const lift=reducedMotion.matches?0:point.lift;
      camera.position.set(lookout.x+11.7*lift,lookout.y+5.25*lift+point.shake,-lookout.north-3*lift);
      camera.lookAt(camera.position.x+Math.sin(point.yaw),camera.position.y+Math.sin(point.pitch+point.shake),
        camera.position.z-Math.cos(point.yaw));
    }else if(island&&cameraMode==='coast'){
      camera.position.set(x+4,10,-north+9);
      const coastAngle=1.008+yaw,tilt=dusk?-.179:-.308;
      camera.lookAt(camera.position.x+Math.sin(coastAngle)*60,
        camera.position.y+60*Math.sin(tilt+pitch+.075),camera.position.z-Math.cos(coastAngle)*60);
    }else if(cameraMode==='coast'){
      camera.position.set(87.5,1.37,-3);
      camera.lookAt(92,.63,-9);
    }else if(cameraMode==='driver'){
      camera.position.set(x-1.42*cs+1.04*sn,1.61,-north-1.04*cs-1.42*sn);
      camera.lookAt(x-.34*cs,1.037,-north-.34*sn);
    }else if (cameraMode==='chase'||cameraMode==='pearl') {
      const orbit=pearl&&north<154?heading-.13:island?direction+.185:direction-.62;
      const back=(pearl&&north<117?7.34:island?6.46:5.34)*Math.max(1,1.45/camera.aspect);
      camera.position.set(x-Math.sin(orbit)*back,(island?2.89:2.02)+head.heave-pitch*2.7,-north+Math.cos(orbit)*back);
      if(pearl&&north<117)camera.lookAt(x+sn*2-1.6*cs,1.02,-north-cs*2-1.6*sn);
      else if(island)camera.lookAt(x+sn*3,1.12,-north-cs*3);
      else camera.lookAt(x+sn*.5,.92,-north-cs*.5);
    } else {
      const cabin=cameraMode==='cockpit';
      camera.position.set(x-(cabin ? .34*cs+.428*sn : 0),cabin ? 1.303+head.heave : eyeHeight,
        -north+(cabin ? .428*cs-.34*sn : 0));
      camera.lookAt(camera.position.x+Math.sin(direction)*25,
        camera.position.y+Math.sin(pitch+head.pitch-(cabin ? .133 : 0))*25,camera.position.z-Math.cos(direction)*25);
    }
    const braking=input.has('brake') || !!physicalPose?.braking || Math.abs(speed)<Math.abs(previousSpeed)-.025;
    previousSpeed=speed;
    world.updateView(north,pendingTime,{x,heading,speed,steering,braking,distance:travel,physics:physicalPose},cameraMode,ambient);
    pendingTime=0;
    const distance = island?progress(north):north-DRIVE.start, kmh = Math.abs(speed)*3.6;
    const split=race?.read(),tenths=Math.floor((split?.time??0)*10);
    if ((race && (lastHud?.tenths !== tenths || lastHud?.sprint?.active !== split.active)) || lastHud?.distance !== distance || lastHud.speed !== kmh || lastHud.automatic !== automatic) {
      lastHud = { distance, speed:kmh, automatic, total:island?progress(DRIVE.end):125, sprint:split, tenths };
      onPosition?.(lastHud);
    }
    try {
      const preset=dusk?"dusk":night;
      const probeKey=String(preset)+':'+(island?Math.floor(north/40):0);
      if (reflectedNight!==probeKey) {
        atmosphere.reflectStreet(world,preset,north,island?x:-1);
        reflectedNight=probeKey;
      }
      world.reflectCar?.(now,x,north,heading,cameraMode==='pearl'&&!automatic?'chase':cameraMode,preset);
      mirror(now);
      if (!island && night && now-mirrorTime >= (moving || drag ? 100 : 200)) {
        asphaltReflection.draw();
        mirrorTime = now;
      }
      world.reflect?.(camera,now);
      renderer.render(scene,camera);
      onFrame?.({renderer,world,camera,physicalPose,speed,north,x,heading,steering,travel,braking});
    } catch (error) {
      if (!onFailure) throw error;
      close();
      onFailure(error);
      return;
    }
    if (!painted) {
      painted=true;
      onFirstFrame?.();
    }
  }
  schedule();
  document.addEventListener('visibilitychange',() => {
    prev=null;
    if(document.hidden)motor?.mute();
    if (document.hidden && physics) {
      input.clear();
      physics.reset(currentPose());
    }
    schedule();
  },{ signal });

  if (onFailure) canvas.addEventListener('webglcontextlost', () => {
    if (closed) return;
    close();
    onFailure();
  }, { signal });

  canvas.addEventListener('pointerdown', event => {
    if (event.button !== 0) return;
    drag=[event.clientX,event.clientY];
    canvas.setPointerCapture(event.pointerId);
  }, { signal });
  canvas.addEventListener('pointermove', event => {
    if (!drag) return;
    yaw=clamp(yaw-(event.clientX-drag[0])*.0041,-1.45,1.45);
    pitch=clamp(pitch+(event.clientY-drag[1])*.0036,-.46,.46);
    drag=[event.clientX,event.clientY]; redraw=true;
  }, { signal });
  for (const name of ['pointerup','pointercancel','lostpointercapture']) canvas.addEventListener(name, () => { drag=null; }, { signal });

  function close() {
    if (closed) return;
    closed=true;
    motor?.close();motor=null;
    disablePhysics();
    cancelAnimationFrame(frame); observer.disconnect();
    view.classList.remove('od-ready'); canvas.remove();
    world.player.cockpit.setView('road');
    release();
  }

  return {
    sound(on){
      if(on)motor??=makeMotor();
      else{motor?.close();motor=null;}
      redraw=true;
    },
    pause(on) {
      if (on === paused || closed) return;
      paused=on;
      prev=null;
      if (paused) { motor?.mute();input.clear();cancelAnimationFrame(frame);frame=0; }
      else schedule();
    },
    input(key,on) {
      redraw=true;
      if (on) {
        if (key === 'brake' || key === 'back' || (island && (key==='left'||key==='right'))) automatic = false;
        input.add(key);
      } else input.delete(key);
    },
    clear() { input.clear(); redraw=true; },
    ride(on) { if (on && north >= DRIVE.end-(physics ? .1 : 0)) this.reset(); automatic=on; redraw=true; },
    setCamera(mode) {
      cameraMode=mode;
      yaw=mode==='road' ? roadYaw : 0; pitch=island?-.075:-.02;
      rearTime=mirrorTime=-Infinity; redraw=true;
    },
    setNight(on) { dusk=false; night=on; lighting(); },
    setDusk(on) { dusk=on;night=false;lighting(); },
    async setPhysics(on) {
      if (!on) { disablePhysics(); return; }
      const client = await startVehicleWorker(currentPose(),DRIVE.laneCenter,signal,applyPhysicalPose,() => {
        disablePhysics();
        onPhysicsFailure?.();
      });
      if (signal.aborted) { client.close(); return; }
      // The viewpoint may have moved during package startup.
      physics = client;
      physics.reset(currentPose());
    },
    reset() {
      north=DRIVE.start; x=DRIVE.initialX; yaw=cameraMode==='road' ? roadYaw : 0; pitch=island?-.075:-.02;
      heading=startHeading;edge=false;race?.reset();speed=travel=steering=previousSpeed=0; automatic=false;
      physicalPose = null;
      head.heave = head.pitch = head.roll = headVelocity.heave = headVelocity.pitch = headVelocity.roll = 0;
      physics?.reset(currentPose());
      pendingTime=0; input.clear();world.resetTraffic();
      rearTime=mirrorTime=-Infinity;
      redraw=true;
    },
    close,
  };
}
