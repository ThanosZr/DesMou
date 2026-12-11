import * as THREE from '/scene-lib/three/build/three.module.js';
import { GLTFLoader } from '/scene-lib/three/examples/jsm/loaders/GLTFLoader.js';
import { DRIVE, buildOceanWorld } from './world.js';

const clamp = (x, min, max) => Math.min(max, Math.max(min, x));

function sky(scene) {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    toneMapped: false,
    uniforms: { night: { value: 0 } },
    vertexShader: `
      varying vec3 direction;
      void main() {
        direction = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }
    `,
    fragmentShader: `
      varying vec3 direction;
      uniform float night;
      float hash(vec2 p) { return fract(sin(dot(p,vec2(121.71,289.13)))*43758.5453); }
      float noise(vec2 p) {
        vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
        return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
      }
      void main() {
        vec3 ray=normalize(direction);
        float h=pow(max(0.,ray.y),.52);
        vec3 dusk=mix(vec3(.035,.044,.061),vec3(.005,.010,.023),h);
        vec3 daylight=mix(vec3(.52,.67,.81),vec3(.038,.19,.52),h);
        vec2 p=ray.xz/(max(.05,ray.y)+.17)*3.3;
        float cloud=noise(p)*.55+noise(p*2.15)*.27+noise(p*4.5)*.11+noise(p*9.1)*.07;
        cloud=smoothstep(.54,.77,cloud)*smoothstep(.035,.18,ray.y);
        daylight=mix(daylight,vec3(.87,.90,.93),cloud*.7);
        dusk=mix(dusk,vec3(.075,.067,.053),cloud*.42);
        gl_FragColor=vec4(mix(daylight,dusk,night),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(350,32,18),material);
  dome.renderOrder = -10;
  scene.add(dome);
  return dome;
}

function reflection(renderer) {
  const width=256,height=128;
  const data = new Uint8Array(width*height*4);
  for (let y=0;y<height;y++) {
    for (let x=0;x<width;x++) {
      const row = y/height;
      const front = Math.max(0,Math.cos((x/width-.18)*Math.PI*2));
      const horizon = 1-Math.min(1,Math.abs(row-.49)*2.1);
      const bright = Math.max(0, 1 - Math.hypot((x/width-.23)*3.6,(row-.3)*2.8));
      const at = (y*width+x)*4;
      data[at] = 46 + 123*horizon + 71*bright + 12*front;
      data[at+1] = 52 + 126*horizon + 61*bright;
      data[at+2] = 63 + 138*horizon + 38*bright;
      data[at+3] = 255;
    }
  }
  const tex = new THREE.DataTexture(data,width,height);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.needsUpdate = true;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const target = pmrem.fromEquirectangular(tex);
  tex.dispose();
  pmrem.dispose();
  return target;
}

function disposeScene(scene) {
  const geometries = new Set(), materials = new Set(), textures = new Set();
  scene.traverse(obj => {
    if (obj.geometry) geometries.add(obj.geometry);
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

export async function mountOceanDrive(view, { signal, onPosition, night: initialNight = false }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xb9c9d1,.00392);
  const camera = new THREE.PerspectiveCamera(57,1,.14,450);
  const fill = new THREE.HemisphereLight(0xefefff,0x8e8380,1.76);
  const sun = new THREE.DirectionalLight(0xfff0d7,2.38);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.camera.left = -48;
  sun.shadow.camera.right = 48;
  sun.shadow.camera.top = 48;
  sun.shadow.camera.bottom = -48;
  sun.shadow.camera.near = 12;
  sun.shadow.camera.far = 160;
  sun.shadow.normalBias = .045;
  sun.shadow.bias = -.00012;
  scene.add(fill,sun,sun.target);
  const dome = sky(scene);
  let environment;
  let world;
  try {
    world = await buildOceanWorld(THREE,GLTFLoader,scene,renderer);
    if (signal.aborted) { disposeScene(scene); renderer.dispose(); return null; }
    environment = reflection(renderer);
  } catch (error) {
    disposeScene(scene); renderer.dispose();
    throw error;
  }
  scene.environment = environment.texture;
  let north=DRIVE.start,x=DRIVE.initialX,speed=0,heading=0,yaw=-.21,pitch=-.02,automatic=false,night=initialNight;
  let frame=0, prev=null, drag=null, redraw=true, shadowOrigin=NaN;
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
    redraw=true;
  }
  const observer = new ResizeObserver(resize);
  observer.observe(view);
  resize();

  function lighting() {
    fill.color.setHex(night ? 0x879fc2 : 0xecf3ff);
    fill.groundColor.setHex(night ? 0x5d5347 : 0x9a8b77);
    fill.intensity = night ? .47 : 1.95;
    sun.color.setHex(night ? 0xabbad8 : 0xfff0d9);
    sun.intensity = night ? .24 : 2.26;
    scene.environmentIntensity = night ? .16 : .67;
    scene.fog.color.setHex(night ? 0x252a35 : 0xb9c9d1);
    renderer.toneMappingExposure = night ? 1.03 : 1.1;
    dome.material.uniforms.night.value = Number(night);
    world.light(night);
    redraw=true;
  }
  lighting();

  function loop(now) {
    frame = requestAnimationFrame(loop);
    const dt = prev === null ? 0 : Math.min(.08,(now-prev)/1000);
    prev = now;
    if (document.hidden) return;
    const power = Number(input.has('forward') || automatic)-Number(input.has('back'));
    const steer = Number(input.has('right')) - Number(input.has('left'));
    const moving = !!(power || steer || Math.abs(speed)>.01);
    if (moving) {
      const target = input.has('brake') ? 0 : power * (power<0 ? 2.8 : 7);
      speed += (target-speed)*Math.min(1,dt*(target ? 1.8 : 4.65));
      heading += (steer*.36-heading)*Math.min(1,dt*4.8);
      const previous=north;
      north=clamp(north+Math.cos(heading)*speed*dt,DRIVE.start,DRIVE.end);
      x=clamp(x+Math.sin(heading)*speed*dt,DRIVE.lane[0],DRIVE.lane[1]);
      if ((north === DRIVE.end && speed>0)||(north===DRIVE.start && speed<0)) { speed=0; automatic=false; }
      redraw ||= north!==previous || !!steer;
    }
    if (!redraw) return;
    redraw=false;
    if (!(Math.abs(north-shadowOrigin)<6)) {
      shadowOrigin=north;
      sun.position.set(45,64,-north-26);
      sun.target.position.set(-5,0,-north-23);
    }
    const direction=heading+yaw;
    camera.position.set(x,1.64,-north);
    camera.lookAt(x+Math.sin(direction)*25,1.64+Math.sin(pitch)*25,-north-Math.cos(direction)*25);
    dome.position.copy(camera.position);
    world.moveTraffic(north);
    onPosition({ distance: north-DRIVE.start, speed: Math.abs(speed)*3.6, automatic });
    renderer.render(scene,camera);
  }
  frame = requestAnimationFrame(loop);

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
  return {
    input(key,on) {
      if (on) {
        if (key === 'brake' || key === 'back') automatic = false;
        input.add(key);
      } else input.delete(key);
    },
    clear() { input.clear(); },
    ride(on) { if (on && north === DRIVE.end) this.reset(); automatic=on; redraw=true; },
    setNight(on) { night=on; lighting(); },
    reset() { north=DRIVE.start; x=DRIVE.initialX; yaw=-.21; pitch=-.02; speed=heading=0; automatic=false; redraw=true; },
    close() {
      cancelAnimationFrame(frame); observer.disconnect();
      view.classList.remove('od-ready'); canvas.remove();
      sun.shadow.dispose(); disposeScene(scene); environment.dispose(); renderer.dispose(); renderer.forceContextLoss();
    },
  };
}
