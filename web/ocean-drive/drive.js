import * as THREE from '/scene-lib/three/build/three.module.js';
import { GLTFLoader } from '/scene-lib/three/examples/jsm/loaders/GLTFLoader.js';
import { SKY_FRAGMENT, SKY_VERTEX } from '../scene/rb/three-glsl.js';
import { VEHICLE_BODY } from '../scene/vehicle-motion.js';
import { DRIVE, buildOceanWorld } from './world.js';
import { signedTravel } from './motion.js';
import { startVehicleWorker } from './physics-client.js';

const clamp = (x, min, max) => Math.min(max, Math.max(min, x));

const DAY = {
  direction: new THREE.Vector3(.59, .71, .39).normalize(),
  sun: 0xffedcd, intensity: 2.92, skyIntensity: .79, environment: .97,
  fill: .48, ground: 0xaaa18e, fog: 0xa3b6c8, density: .00235, exposure: .98,
};
const NIGHT = {
  direction: new THREE.Vector3(-.62, .53, -.58).normalize(),
  sun: 0xa4b8dd, intensity: .16, skyIntensity: .165, environment: .98,
  fill: .245, ground: 0x8e8179, fog: 0x253049, density: .0048, exposure: 1.20,
};
const NIGHT_SUN = new THREE.Vector3(-.7,-.58,.4).normalize();

// Render the same atmosphere into the background and the PBR environment.
function sky(scene, renderer) {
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
        float clouds=smoothstep(.58,.78,c)*smoothstep(.012,.13,dir.y);
        vec3 clear=col*vec3(.36,.57,1.04);
        vec3 day=mix(clear,vec3(.91,.94,.97),clouds*.88);
        float haze=exp(-max(0.,dir.y)*5.5);
        vec3 citySky=mix(vec3(.012,.028,.078),vec3(.082,.106,.167),haze);
        citySky+=vec3(.09,.062,.047)*clouds;
        col=mix(day,col+citySky,uNight);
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
      night.value = Number(isNight);
      uSun.value.copy(isNight ? NIGHT_SUN : DAY.direction);
      uMoonI.value = isNight ? .23 : 0;
      uIntensity.value = key.skyIntensity;
      if (!maps.has(isNight)) {
        uDisc.value = 0;
        try { maps.set(isNight, pmrem.fromScene(environmentScene, 0, .1, 10, { size: 64 })); }
        finally { uDisc.value = 1; }
      }
      scene.environment = maps.get(isNight).texture;
      scene.environmentIntensity = key.environment;
    },
    reflectStreet(world,isNight,north) {
      // One filtered street probe per lighting preset. Exclude the cars
      // themselves and reuse the map for all bodywork and windows.
      if (!street.has(isNight)) {
        const auto=renderer.shadowMap.autoUpdate;
        world.vehicles.visible=false;
        renderer.shadowMap.autoUpdate=false;
        try {
          const position=new THREE.Vector3(-1,1.32,-north-12);
          street.set(isNight,pmrem.fromScene(scene,0,.25,95,{position,size:64}));
        } finally {
          world.vehicles.visible=true;
          renderer.shadowMap.autoUpdate=auto;
        }
      }
      for (const paint of world.paintwork) {
        paint.envMap=street.get(isNight).texture;
        paint.envMapIntensity=isNight ? 1.55 : .86;
        paint.needsUpdate=true;
      }
    },
    dispose() {
      for (const map of street.values()) map.dispose();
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
  const geometries = new Set(), materials = new Set(), textures = new Set();
  scene.traverse(obj => {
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
}

export async function mountOceanDrive(view, {
  signal, onPosition, onPhysicsFailure, onAsset, onFirstFrame, onFailure,
  night: initialNight = false, background = false, isPaused = () => false,
}) {
  const renderer = new THREE.WebGLRenderer({ antialias: !background, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, background ? 1 : 1.5));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xb9c9d1,.00392);
  const camera = new THREE.PerspectiveCamera(57,1,.14,450);
  const fill = new THREE.HemisphereLight(0xdce9fc);
  const sun = new THREE.DirectionalLight();
  sun.castShadow = true;
  const shadowSize = background ? 1024 : 2048;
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
  let world;
  try {
    world = await buildOceanWorld(THREE,GLTFLoader,scene,renderer,onAsset);
    if (signal.aborted) { disposeScene(scene); renderer.dispose(); renderer.forceContextLoss(); return null; }
    atmosphere = sky(scene, renderer);
    atmosphere.set(initialNight, initialNight ? NIGHT : DAY);
    asphaltReflection = roadReflection(renderer,scene,camera,world);
  } catch (error) {
    atmosphere?.dispose();
    asphaltReflection?.dispose();
    disposeScene(scene); renderer.dispose(); renderer.forceContextLoss();
    throw error;
  }
  let north=DRIVE.start,x=DRIVE.initialX,speed=0,heading=0,yaw=-.21,pitch=-.02,automatic=background,night=initialNight;
  let frame=0, prev=null, drag=null, redraw=true, shadowOrigin=NaN, mirrorTime=-Infinity, lastDraw=-Infinity;
  let lastHud, reflectedNight;
  let paused=isPaused(), closed=false, painted=false;
  let cameraMode = 'road', travel=0, steering=0, previousSpeed=0;
  let physics = null, physicalPose = null;
  const head = { heave:0, pitch:0, roll:0 }, headVelocity = { heave:0, pitch:0, roll:0 };
  const currentPose = () => ({ x,north,heading,speed });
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

  function lighting() {
    const key = night ? NIGHT : DAY;
    fill.groundColor.setHex(key.ground);
    fill.intensity = key.fill;
    sun.color.setHex(key.sun);
    sun.intensity = key.intensity;
    scene.fog.color.setHex(key.fog);
    scene.fog.density = key.density;
    renderer.toneMappingExposure = key.exposure;
    atmosphere.set(night, key);
    world.light(night);
    shadowOrigin = NaN; rearTime=-Infinity;
    mirrorTime = -Infinity;
    redraw=true;
  }
  lighting();

  function applyPhysicalPose(pose) {
    const next = world.limitDriver(physicalDriver(),{
      x:clamp(pose.x,DRIVE.lane[0],DRIVE.lane[1]), north:clamp(pose.north,DRIVE.start,DRIVE.end),
    });
    const stopX = next.x !== pose.x, stopNorth = next.north !== pose.north;
    if (stopX || stopNorth) physics?.correct({...next,stopX,stopNorth});
    travel += signedTravel({x,north},next,pose.heading);
    steering = pose.steering;
    ({x,north} = next);
    heading = pose.heading;
    speed = stopNorth ? 0 : pose.speed;
    if (automatic && north >= DRIVE.end-.1 && Math.abs(speed)<.13) automatic=false;
    physicalPose = pose;
    redraw = true;
  }

  function moveHead(dt) {
    for (const key of ['heave','pitch','roll']) {
      const target = clamp(physicalPose?.[key] ?? 0,-.12,.12);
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
      steering += (steer*.34-steering)*(1-Math.exp(-dt*9));
      if (!steer && Math.abs(steering)<.001) steering=0;
    }
    const ambient = !reducedMotion.matches;
    const driver = physicalDriver();
    if (moving || ambient) world.advanceTraffic(dt,driver);
    if (moving && physics) {
      const headroom = world.limitDriver(driver,{x,north:DRIVE.end}).north-north;
      physics.step(dt,{ power,steer,headroom,automatic,brake:input.has('brake') });
    } else if (moving) {
      const target = input.has('brake') ? 0 : power * (power<0 ? 2.8 : 7);
      speed += (target-speed)*Math.min(1,dt*(target ? 1.8 : 4.65));
      // A bicycle model turns only while travelling, with the opposite
      // heading change in reverse. Assist recentering on the straight street.
      const turn = Math.tan(steering)*speed/2.5;
      heading = clamp(heading+turn*dt,-.45,.45);
      if (!steer) heading *= Math.exp(-Math.abs(speed)*dt*.64);
      const advance = Math.cos(heading)*dt;
      const desired = {
        north:clamp(north+speed*advance,DRIVE.start,DRIVE.end),
        x:clamp(x+Math.sin(heading)*speed*dt,DRIVE.lane[0],DRIVE.lane[1]),
      };
      const next = world.limitDriver(driver,desired);
      if (advance > 0 && next.north !== desired.north) speed = (next.north-north)/advance;
      redraw ||= next.north!==north || next.x!==x || !!steer;
      travel += signedTravel(driver,next,heading);
      ({ x,north } = next);
      if (background && north === DRIVE.end) {
        north=DRIVE.start;
        travel=0; x=DRIVE.initialX;
        world.resetTraffic();
      } else if ((north === DRIVE.end && speed>0)||(north===DRIVE.start && speed<0)) { speed=0; automatic=false; }
    }
    if (!physics && !moving && speed!==0) { speed=0; redraw=true; }
    if (physics || head.heave || head.pitch || head.roll) moveHead(dt);
    if (!redraw && !moving && (!ambient || now-lastDraw < 42)) return;
    redraw=false;
    lastDraw=now;
    if (!(Math.abs(north-shadowOrigin)<6)) {
      shadowOrigin=north;
      sun.target.position.set(-5,0,-north-23);
      sun.position.copy(sun.target.position).addScaledVector((night ? NIGHT : DAY).direction, 76);
    }
    const direction=heading+yaw;
    const eyeHeight=1.64+head.heave, roll=Math.sin(head.roll);
    const sn=Math.sin(heading), cs=Math.cos(heading);
    camera.up.set(Math.cos(direction)*roll,Math.cos(head.roll),Math.sin(direction)*roll);
    if (cameraMode==='chase') {
      const orbit=direction-.62;
      const back=5.34*Math.max(1,1.45/camera.aspect);
      camera.position.set(x-Math.sin(orbit)*back,2.02+head.heave-pitch*2.7,-north+Math.cos(orbit)*back);
      camera.lookAt(x+sn*.5,.92,-north-cs*.5);
    } else {
      const cabin=cameraMode==='cockpit';
      camera.position.set(x-(cabin ? .34*cs+.428*sn : 0),cabin ? 1.275+head.heave : eyeHeight,
        -north+(cabin ? .428*cs-.34*sn : 0));
      camera.lookAt(camera.position.x+Math.sin(direction)*25,
        camera.position.y+Math.sin(pitch+head.pitch-(cabin ? .133 : 0))*25,camera.position.z-Math.cos(direction)*25);
    }
    const braking=input.has('brake') || !!physicalPose?.braking || Math.abs(speed)<Math.abs(previousSpeed)-.025;
    previousSpeed=speed;
    world.updateView(north,dt,{x,heading,speed,steering,braking,distance:travel,physics:physicalPose},cameraMode,ambient);
    const distance = north-DRIVE.start, kmh = Math.abs(speed)*3.6;
    if (lastHud?.distance !== distance || lastHud.speed !== kmh || lastHud.automatic !== automatic) {
      lastHud = { distance, speed:kmh, automatic };
      onPosition?.(lastHud);
    }
    try {
      if (reflectedNight!==night) {
        atmosphere.reflectStreet(world,night,north);
        reflectedNight=night;
      }
      mirror(now);
      if (night && now-mirrorTime >= (moving || drag ? 100 : 200)) {
        asphaltReflection.draw();
        mirrorTime = now;
      }
      renderer.render(scene,camera);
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
    disablePhysics();
    cancelAnimationFrame(frame); observer.disconnect();
    view.classList.remove('od-ready'); canvas.remove();
    world.player.cockpit.setView('road');
    world.player.cockpit.mirror.dispose();
    rearView?.dispose(); sun.shadow.dispose(); disposeScene(scene); atmosphere.dispose(); asphaltReflection.dispose();
    renderer.dispose(); renderer.forceContextLoss();
  }

  return {
    pause(on) {
      if (on === paused || closed) return;
      paused=on;
      prev=null;
      if (paused) { cancelAnimationFrame(frame); frame=0; }
      else schedule();
    },
    input(key,on) {
      redraw=true;
      if (on) {
        if (key === 'brake' || key === 'back') automatic = false;
        input.add(key);
      } else input.delete(key);
    },
    clear() { input.clear(); redraw=true; },
    ride(on) { if (on && north >= DRIVE.end-(physics ? .1 : 0)) this.reset(); automatic=on; redraw=true; },
    setCamera(mode) {
      cameraMode=mode;
      yaw=mode==='road' ? -.21 : 0; pitch=-.02;
      rearTime=mirrorTime=-Infinity; redraw=true;
    },
    setNight(on) { night=on; lighting(); },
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
      north=DRIVE.start; x=DRIVE.initialX; yaw=cameraMode==='road' ? -.21 : 0; pitch=-.02; speed=heading=travel=steering=previousSpeed=0; automatic=false;
      physicalPose = null;
      head.heave = head.pitch = head.roll = headVelocity.heave = headVelocity.pitch = headVelocity.roll = 0;
      physics?.reset(currentPose());
      world.resetTraffic();
      rearTime=mirrorTime=-Infinity;
      redraw=true;
    },
    close,
  };
}
