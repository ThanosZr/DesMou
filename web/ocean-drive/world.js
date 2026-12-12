import { WET_HOOK } from '../scene/rb/three-glsl.js';
import { facadeRelief } from './facades.js';
import { createStreetTraffic } from './traffic.js';
import { palmWind, roadLighting } from './street-light.js';
import { vehicleFactory } from './vehicles.js';

// North is negative Z, east is positive X, and distances are in metres.
export const DRIVE = { start: 4, end: 129, lane: [-2.4, .25], laneCenter: -1.23, initialX: 0.25 };
export const MEDIA = '/ocean-drive/media/';
const ASSETS = '/ocean-drive/assets/';
const ROAD = { first: -42, last: 160, west: -6.5, east: 4.4, bikeWest: 1.15 };
const HOTELS = [
  { start: -39, width: 23, height: 10, depth: 16, paint: 0xe7d2ab, photo: 'neighbor', awning: 0x7d241c },
  { start: 5, width: 25, height: 11.6, depth: 16, paint: 0xf0f0df, photo: 'avalon', awning: 0xdbd9be },
  { start: 33, width: 26, height: 13.4, depth: 17, paint: 0xe6ddc9, photo: 'beacon', awning: 0x337488 },
  { start: 62, width: 18, height: 12.2, depth: 15, paint: 0xcde1df, photo: 'colony', awning: 0xf3ddad },
  { start: 82, width: 19, height: 11.2, depth: 15, paint: 0xeacdac, photo: 'boulevard', awning: 0xc36d58 },
  { start: 104, width: 21, height: 10.1, depth: 19, paint: 0xf3e7d4, photo: 'neighbor', awning: 0x558887 },
  { start: 128, width: 27, height: 13.5, depth: 21, paint: 0xe3e6dc, photo: 'avalon', awning: 0xced6cc },
];

export async function buildOceanWorld(THREE, GLTFLoader, scene, renderer, onAsset) {
  const loader = new THREE.TextureLoader(), models = new GLTFLoader(), bank = {};
  const textures = ['asphalt', 'asphalt-normal', 'paving', 'sand', 'grass', 'palm', 'avalon', 'beacon', 'beacon-wing',
    'colony', 'colony-night', 'boulevard', 'neighbor', 'shop-avalon', 'shop-day', 'shop-night'];
  const modelNames = ['palm_straight', 'palm_bend', 'car'];
  const total = textures.length + modelNames.length;
  let loaded = 0;
  const track = promise => promise.then(asset => {
    onAsset?.(++loaded, total);
    return asset;
  });
  const [images, palmStraight, palmBend, car] = await Promise.all([
    Promise.all(textures.map(name => track(loader.loadAsync(ASSETS + name + '.webp')))),
    ...modelNames.map(name => track(models.loadAsync(ASSETS + name + '.glb'))),
  ]);
  images.forEach((tex, idx) => {
    const name = textures[idx];
    if (name !== 'asphalt-normal') tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    bank[name] = tex;
  });

  const terrain = new THREE.Group();
  scene.add(terrain);
  const surface = (color, options = {}) => new THREE.MeshStandardMaterial({ color, roughness: .87, ...options });
  const cube = new THREE.BoxGeometry(1, 1, 1);
  const blockSets = [new Map(), new Map()];
  function put(geometry, material, x, y, north, parent = terrain) {
    const item = new THREE.Mesh(geometry, material);
    item.position.set(x, y, -north);
    item.receiveShadow = true;
    parent.add(item);
    return item;
  }
  function block(x, y, north, width, height, depth, material, casts = false) {
    const set = blockSets[Number(casts)];
    if (!set.has(material)) set.set(material, []);
    const matrix = new THREE.Matrix4().makeScale(width,height,depth);
    matrix.setPosition(x,y,-north);
    set.get(material).push(matrix);
  }
  function batchBlocks() {
    for (const [casts, set] of blockSets.entries()) {
      for (const [material, transforms] of set) {
        const batch = new THREE.InstancedMesh(cube,material,transforms.length);
        transforms.forEach((transform, index) => batch.setMatrixAt(index,transform));
        batch.instanceMatrix.needsUpdate = true;
        batch.castShadow = !!casts;
        batch.receiveShadow = true;
        batch.computeBoundingSphere();
        terrain.add(batch);
      }
    }
  }
  function plane(width, length, material, x, y, north) {
    const mesh = put(new THREE.PlaneGeometry(width, length), material, x, y, north);
    mesh.rotation.x = -Math.PI / 2;
    return mesh;
  }
  const span = ROAD.last - ROAD.first, mid = (ROAD.last + ROAD.first) / 2;
  const roadMeshes = [];
  const wetness = { value: 0 }, puddles = { value: 0 };
  const roadMirror = { value: null }, mirrorVP = { value: new THREE.Matrix4() };
  let runningLights;
  function roadFinish(shader) {
    Object.assign(shader.uniforms, {
      uWetness: wetness, uPuddles: puddles, uDetail: { value: 0 },
      uRoadMirror: roadMirror, uRoadMirrorVP: mirrorVP,
    });
    WET_HOOK(shader);
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>
      uniform sampler2D uRoadMirror;
      uniform mat4 uRoadMirrorVP;`).replace('#include <opaque_fragment>', `
      if (uWetness > 0.0) {
        vec4 mirrorClip = uRoadMirrorVP * vec4(vDmWorld, 1.0);
        vec2 st = mirrorClip.xy / mirrorClip.w * 0.5 + 0.5;
        if (mirrorClip.w > 0.0 && all(greaterThan(st, vec2(0.0))) && all(lessThan(st, vec2(1.0)))) {
          vec2 pos = vDmWorld.xz;
          vec2 ripple = vec2(dmNoise(pos * 4.7), dmNoise(pos * 4.7 + 31.7)) - 0.5;
          float facing = clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0);
          float fresnel = 0.025 + 0.975 * pow(1.0 - facing, 5.0);
          float gloss = 1.0 - smoothstep(0.13, 0.70, roughnessFactor);
          vec3 reflected = textureLod(uRoadMirror, st + ripple * (0.008 + roughnessFactor * 0.015),
                                      0.4 + roughnessFactor * 4.0).rgb;
          outgoingLight = mix(outgoingLight, reflected, 0.66 * gloss * fresnel);
        }
      }
      #include <opaque_fragment>`);
    runningLights.shader(shader);
  }
  function repeat(name, width, depth, size) {
    const source = bank[name], clone = source.clone();
    clone.wrapS = clone.wrapT = THREE.RepeatWrapping;
    clone.repeat.set(width / size, depth / size);
    clone.needsUpdate = true;
    return clone;
  }
  function materialStrip(x0, x1, y, color, name, metres, isRoad = false) {
    const w = x1 - x0;
    const para = { map: repeat(name,w,span,metres) };
    if (isRoad) {
      para.normalMap = repeat('asphalt-normal',w,span,metres);
      para.normalScale = new THREE.Vector2(.39,.39);
      para.roughness = .79;
    }
    const center = (x0 + x1) / 2;
    const material = surface(color, para);
    if (isRoad) material.onBeforeCompile = roadFinish;
    const mesh = plane(w, span, material, center, y, mid);
    if (isRoad) roadMeshes.push(mesh);
  }
  materialStrip(ROAD.west, ROAD.east, 0, 0xb5b3b0, 'asphalt', 5.2, true);
  materialStrip(ROAD.bikeWest, ROAD.east, .012, 0x94a798, 'asphalt', 5.2, true);
  materialStrip(-12.2, ROAD.west, .143, 0xd4bbb1, 'paving', 3.2);
  materialStrip(4.4, 8.8, .15, 0xe6c6bf, 'paving', 3.7);
  materialStrip(8.7, 37, .095, 0xd4e2bf, 'grass', 3.8);
  materialStrip(36.8, 39.2, .117, 0xcac1ab, 'paving', 3.8);
  materialStrip(39.1, 75.5, .052, 0xffe6bf, 'sand', 7);
  plane(440, 590, surface(0x447f8d, { roughness: .27, metalness: .1 }), 294, -.14, mid);
  const curb = surface(0xcbc3b9), roadPaint = surface(0xdcd9c8), yellowPaint = surface(0xd1ad45);
  block(4.43, .079, mid, .18, .16, span, curb);
  block(-6.47, .07, mid, .16, .14, span, curb);
  block(1.13,.021,mid,.10,.018,span,roadPaint);
  block(4.25,.021,mid,.09,.018,span,roadPaint);
  for (let north = -38; north < ROAD.last; north += 5.6) {
    block(2.62,.023,north,.105,.017,2.7,yellowPaint);
    if (north > 2) block(-3.92,.025,north,.11,.015,2.15,roadPaint);
  }
  // The crossing remains backed by terrain when looking sideways from the chase camera.
  plane(84, 95, surface(0x958d81,{map:repeat('paving',84,95,4)}),-54,.125,3);
  plane(82, 8.2, surface(0xb5b3b0, { map: repeat('asphalt',82,8.2,5.2) }), -50, .169, 0);
  for (let x = -6.1; x < 4.25; x += 1.13) block(x,.035,-1.7,.56,.017,3.8,roadPaint);

  // The park, pavement, bike lane and actual façade rhythm are visible from road level.
  function markings() {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 256;
    const d = canvas.getContext('2d');
    d.strokeStyle = '#e5e3d3'; d.fillStyle = d.strokeStyle; d.lineWidth = 9;
    for (const x of [70,183]) { d.beginPath(); d.arc(x,153,36,0,Math.PI*2); d.stroke(); }
    d.beginPath(); d.moveTo(70,153); d.lineTo(99,93); d.lineTo(139,153); d.closePath();
    d.moveTo(139,153); d.lineTo(164,86); d.lineTo(183,153);
    d.moveTo(153,89); d.lineTo(180,89); d.moveTo(81,88); d.lineTo(111,88); d.stroke();
    d.beginPath(); d.moveTo(128,12); d.lineTo(145,38); d.lineTo(111,38); d.fill();
    const tex = new THREE.CanvasTexture(canvas); tex.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshStandardMaterial({ map: tex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 });
  }
  const symbol = markings();
  for (const north of [12,47,83,121]) plane(1.22,2.25,symbol,1.9,.05,north);

  const nightMaterials = [], seasonalMaps = [];
  function front(material, x, y, north, width, height, relief, wall) {
    const mesh = put(relief ?? new THREE.PlaneGeometry(width,height), relief ? [material,wall] : material, x,y,north);
    mesh.rotation.y = Math.PI / 2;
    mesh.castShadow = Boolean(relief);
    return mesh;
  }
  const ivory = surface(0xe4ddca), windowGlass = surface(0x677979, { roughness: .21, metalness: .31 });
  const blueNeon = surface(0x8fc4f2, { emissive: 0x389be2, emissiveIntensity: 0 });
  const goldNeon = surface(0xe4c18b, { emissive: 0xff9951, emissiveIntensity: 0 });
  nightMaterials.push([blueNeon, 2.4], [goldNeon, 1.6]);
  const doors = surface(0x80786c), chair = surface(0x423e38);
  const fabricGeometry = new THREE.ConeGeometry(1, .32, 8, 1, true);
  const poleGeometry = new THREE.CylinderGeometry(.026, .035, 2.15, 9);
  const tableGeometry = new THREE.CylinderGeometry(.38, .36, .05, 14);
  function umbrellas(start, width, fabric) {
    for (let north = start + 2.1; north < start + width - 1; north += 4.05) {
      const x = -8.45 + .22 * Math.sin(north);
      const canvas = put(fabricGeometry, fabric, x, 2.43, north); canvas.castShadow = true;
      canvas.scale.setScalar(1.45);
      put(poleGeometry, chair, x,1.24,north);
      put(tableGeometry, doors, x,.94,north);
      for (const [dx,dn] of [[-.43,.31],[.45,-.29]]) {
        block(x+dx,.61,north+dn,.41,.075,.36,chair);
        block(x+dx-.16,.85,north+dn,.045,.45,.36,chair);
        block(x+dx,.38,north+dn,.038,.45,.035,chair);
      }
    }
  }

  // Side elevations carry real reveals, frames and intermittent warm room light.
  const room = surface(0x89969b,{roughness:.22,metalness:.27,emissive:0xffb974});
  nightMaterials.push([room,1.05]);
  const frame = surface(0x364650,{metalness:.34});
  const sunshade = surface(0xefe9d7);
  const strip = surface(0xffefd7,{emissive:0xffc682,emissiveIntensity:0});
  nightMaterials.push([strip,2.1]);
  const storefrontTop = 3.45;
  for (const hotel of HOTELS) {
    const { start, width, height, depth, paint, photo } = hotel;
    const center = start + width/2, face = -11.1;
    const body = surface(paint);
    const facade = surface(0xffffff,{ map:bank[photo],roughness:.93 });
    const hasWing = photo === 'beacon';
    const mainWidth = hasWing ? width*.62 : width;
    const mainCenter = start + width - mainWidth/2;
    const relief = facadeRelief(THREE,photo,mainWidth-.12,height-storefrontTop);
    const backing = relief ? .42 : 0;
    block(face-(depth+backing)/2,height/2,mainCenter,depth-backing,height,mainWidth,body,true);
    block(face-.14,height-.12,mainCenter,.42,.29,mainWidth+.10,ivory,true);
    front(facade,face+.015,(height+storefrontTop)/2,mainCenter,mainWidth-.12,height-storefrontTop,relief,body);
    if (relief) {
      for (const sign of [-1,1]) {
        block(face-.16,(height+storefrontTop)/2,mainCenter+sign*(mainWidth/2-.035),
          .42,height-storefrontTop,.13,body,true);
      }
    }

    let cornerFace = face, cornerHeight = height;
    if (hasWing) {
      cornerFace = face-.63;
      cornerHeight = 9.66;
      const wingWidth = width-mainWidth, wingCenter = start+wingWidth/2;
      const wingDepth = depth-.63, wingPanelHeight = cornerHeight-storefrontTop;
      const wing = surface(0xf6f1e7,{ map:bank['beacon-wing'] });
      block(cornerFace-(wingDepth+.42)/2,cornerHeight/2,wingCenter,wingDepth-.42,cornerHeight,wingWidth,body,true);
      block(cornerFace-.16,cornerHeight-.06,wingCenter,.52,.27,wingWidth+.08,ivory,true);
      front(wing,cornerFace+.015,storefrontTop+wingPanelHeight/2,wingCenter,wingWidth,wingPanelHeight,
        facadeRelief(THREE,'beacon-wing',wingWidth,wingPanelHeight),body);
      block(face-3.8,height+.73,mainCenter,7.5,1.46,mainWidth-.88,body,true);
    }
    // Side windows and their ledges stay behind each street-facing wall.
    const sideDepth = depth + cornerFace-face;
    for (let y=5; y<cornerHeight-1; y+=2.68) {
      block(cornerFace-sideDepth*.47,y-1.08,start-.12,sideDepth*.94,.13,.31,ivory,true);
      for (let dx=2.1; dx<sideDepth; dx+=2.92) {
        const pane = Math.sin(dx*18.31+y*11.31+start)>.34 ? room : windowGlass;
        block(cornerFace-dx,y,start-.017,1.46,1.31,.043,pane);
        block(cornerFace-dx,y+.68,start-.11,1.68,.083,.32,sunshade,true);
        block(cornerFace-dx,y-.68,start-.09,1.60,.07,.27,sunshade,true);
        block(cornerFace-dx,y+.24,start-.054,1.46,.045,.054,frame);
        block(cornerFace-dx,y,start-.077,.045,1.32,.035,ivory);
      }
    }
    if (photo === 'colony') {
      seasonalMaps.push((night) => {
        facade.emissiveMap = night ? bank['colony-night'] : null;
        facade.emissive.setHex(night ? 0x9dc6ef : 0x000000);
        facade.emissiveIntensity = night ? .58 : 0;
        facade.needsUpdate = true;
      });
      // Leave the raised vertical sign clear between the two runs of neon.
      const photoWidth = mainWidth-.12;
      for (const [imageY,offset] of [[121,.24],[302,.27],[427,.19]]) {
        const y = height-(height-storefrontTop)*imageY/560;
        for (const [left,right] of [[0,312],[425,768]]) {
          const length = photoWidth*(right-left)/768;
          const north = mainCenter + photoWidth*((left+right)/1536-.5);
          block(face+offset+.042,y,north,.026,.034,length,blueNeon);
        }
      }
    }
    if (photo === 'boulevard') seasonalMaps.push((night) => {
      facade.map = bank[night ? photo : 'neighbor'];
      facade.emissiveMap = night ? bank[photo] : null;
      facade.emissive.setHex(night ? 0xfb805c : 0x000000);
      facade.emissiveIntensity = night ? .69 : 0;
      facade.needsUpdate = true;
    });
    const storefront = surface(0xfdf6e9,{map:bank[photo === 'avalon' ? 'shop-avalon' : 'shop-day'],roughness:.65});
    const dayfront = storefront.map;
    front(storefront,relief ? face-.22 : face+.033,1.8,center,width-.23,2.77);
    seasonalMaps.push((night) => {
      storefront.map = night ? bank['shop-night'] : dayfront;
      storefront.emissiveMap = night ? bank['shop-night'] : null;
      storefront.emissive.setHex(night ? 0xf5c9a0 : 0x000000);
      storefront.emissiveIntensity = night ? .52 : 0;
      storefront.needsUpdate = true;
    });
    // Recessed entries, lit soffits, jambs and rails under each canopy.
    const inset = relief ? face-.186 : face+.07;

    block(face+1.31,3.32,center,.095,.044,width-.45,strip);
    for (let n=start+1.34; n<start+width-.5; n+=2.68) {
      block(inset,1.79,n,.085,2.79,.058,frame);
      block(inset,2.52,n,.091,.053,2.67,frame);
      block(face+.81,3.29,n,.37,.056,.17,strip);
    }
    block(face+.12,.225,center,.78,.158,width-.35,sunshade,true);
    const bays = Math.round(width / 3.15);
    for (let i=0; i<bays; i++) {
      const north = start + (i+.5)*width/bays;
      block(face+.19,1.75,north-width/bays/2+.18,.41,3.18,.24,ivory);
      block(face+.082,.46,north,.17,.22,width/bays-.20,body);
      block(face+.062,2.77,north,.14,.075,width/bays-.20,doors);
    }
    block(face+.3,3.43,center,1.5,.165,width-.52,ivory,true);
    const fabric = surface(hotel.awning, { side: THREE.DoubleSide });
    umbrellas(start,width,fabric);
    if (photo === 'avalon' || photo === 'beacon') block(face+.54,3.4,center,.027,.049,width-.83,goldNeon);
    if (photo === 'boulevard') block(face+.11,8.1,start+width-.58,.12,7.7,.08,goldNeon);
  }

  const palmMaterial = surface(0xf8ffe9,{ map: bank.palm, emissive:0x5d782d, emissiveMap:bank.palm, alphaTest:.43, side:THREE.DoubleSide });
  bank.palm.flipY = false; bank.palm.needsUpdate = true;
  const wind = palmWind(THREE,palmMaterial,bank.palm);
  function plant(template,x,north,height,spin) {
    const root = template.scene.clone(true);
    root.traverse(obj => {
      if (obj.isMesh) { obj.material = palmMaterial; obj.customDepthMaterial = wind.depth; obj.castShadow = obj.receiveShadow = true; }
    });
    const bounds = new THREE.Box3().setFromObject(root);
    const scale = height / (bounds.max.y - bounds.min.y);
    root.scale.set(scale*.84,scale,scale*.84);
    root.rotation.y = spin;
    root.position.set(x,.16-bounds.min.y*scale,-north);
    terrain.add(root);
  }
  for (const [i,north] of [-32,-18,-6,9,21,34,49,60,74,89,101,117,129,145].entries()) {
    plant(i%2 === 0 ? palmStraight : palmBend,9.45 + 1.36*Math.sin(i*1.6),north,7.1 + ((i*11)%7)*.53,i*1.3);
    if (i%2 === 0) plant(palmStraight,17 + (i%5)*2.1,north+7,7.4+(i%3)*1.3,i*2.35);
    if (i%3 === 0) plant(palmBend,-8.7,north+5,7.1+(i%4)*.79,i*.67);
  }

  // The park falls away towards the beach. Low planted beds, rail posts
  // and a second distant tree line break up the bare horizon.
  const dune = surface(0xbdaa77), bush = surface(0x536030), shrub = surface(0x738049);
  const clump = new THREE.IcosahedronGeometry(1,1);
  const leaves = [bush,shrub].map(m=>new THREE.InstancedMesh(clump,m,126));
  const matrix = new THREE.Matrix4();
  for (let i=0;i<126;i++) {
    const n=-33+i*1.52;
    const h=.37+.21*Math.sin(i*1.37);
    matrix.makeScale(1.8,h,1.61).setPosition(34+Math.sin(i*.4),.14,-n);
    leaves[0].setMatrixAt(i,matrix);
    matrix.makeScale(.81,h*.88,.87).setPosition(12.9+Math.sin(i*.43)*1.31,.1,-n-.31);
    leaves[1].setMatrixAt(i,matrix);
  }
  for (const bed of leaves) { bed.receiveShadow=bed.castShadow=true; terrain.add(bed); }
  for (let n=-32;n<157;n+=8) {
    block(37.2,.53,n,.093,.88,.093,dune,true);
    block(37.2,.76,n+4,.08,.08,8,dune);
  }
  for (let n=0;n<150;n+=19) {
    plant(palmStraight,29+Math.sin(n)*2.5,n,5.6+Math.sin(n*.4),n);
  }
  const crossingWall=surface(0xdacdb9);
  for (const side of [-1,1]) for (let i=0;i<4;i++) {
    const x=-39-i*14, h=7+(i%3)*2.8;
    block(x,h*.5,side*13,13,h,14,crossingWall,true);
    for(let y=2.1;y<h;y+=2.9) for(let j=-2;j<=2;j++) {
      block(x+j*2.35,y,side*5.96,1.31,1.47,.1,windowGlass);
      block(x+j*2.35,y+.81,side*5.90,1.59,.094,.36,sunshade,true);
    }
  }

  const darkMetal = surface(0x53544e, {metalness:.6});
  const lampMat = surface(0xffeee0, {emissive:0xffdeba,emissiveIntensity:0});
  nightMaterials.push([lampMat,4.0]);
  const stem = new THREE.CylinderGeometry(.058,.096,3.75,12);
  const haloCanvas = document.createElement('canvas');
  haloCanvas.width=haloCanvas.height=64;
  const haloContext=haloCanvas.getContext('2d');
  const halo=haloContext.createRadialGradient(32,32,1,32,32,31);
  halo.addColorStop(0,'rgba(255,244,218,.88)');
  halo.addColorStop(.24,'rgba(255,207,147,.24)');
  halo.addColorStop(1,'rgba(255,184,105,0)');
  haloContext.fillStyle=halo; haloContext.fillRect(0,0,64,64);
  const haze = new THREE.SpriteMaterial({map:new THREE.CanvasTexture(haloCanvas),
    blending:THREE.AdditiveBlending,depthWrite:false,transparent:true});
  seasonalMaps.push(night=>{ haze.visible=night; });
  const parkLamps = [-27,-10,8,24,41,57,74,91,109,127,145];
  for (const north of parkLamps) {
    const bloom = new THREE.Sprite(haze);
    bloom.scale.set(1.7,1.7,1);
    bloom.position.set(7.84,3.75,-north+.08); terrain.add(bloom);
    put(stem,darkMetal,8.24,2.02,north); block(8.12,3.91,north,.63,.1,.18,darkMetal);
    block(7.87,3.82,north,.26,.085,.19,lampMat);
  }

  const sign = surface(0xdad7ca), post = surface(0x858780,{metalness:.65}), red = surface(0xa7342d);
  for (const n of [18,67,113]) {
    put(new THREE.CylinderGeometry(.032,.032,2.1,10),post,4.73,1.22,n);
    block(4.73,2.05,n,.31,.43,.037,sign);
    block(4.73,2.16,n-.025,.22,.031,.027,red);
  }
  for (const n of [24,51,70,95,125]) {
    block(7.87,.56,n,1.6,.068,.40,chair,true);
    block(7.88,.80,n+.18,1.65,.27,.078,chair,true);
    for (const dx of [-.65,.65]) block(7.87+dx,.35,n,.066,.38,.35,darkMetal);
  }
  // Bollards protect the bike lane. The café lights spill over the curb.
  // Thin drain covers and regularly spaced joints provide road-scale cues.
  for (let n=-35;n<ROAD.last;n+=7.5) {
    block(-6.19,.011,n,.35,.019,.54,darkMetal);
    for(let i=0;i<5;i++) block(-6.19,.024,n-.20+.10*i,.29,.012,.024,curb);
    block(6.6,.151,n,4.23,.006,.02,chair);
  }
  const divider = surface(0x5c5b52);
  for (const n of [23,45,68,92,115]) {
    const side = put(new THREE.CylinderGeometry(.046,.052,.57,9),divider,1.35,.285,n);
    side.castShadow = true;
    put(new THREE.CylinderGeometry(.048,.048,.067,9),roadPaint,1.01,.47,n);
  }
  const coneBody = new THREE.CylinderGeometry(.038,.155,.61,16), coneBand = new THREE.CylinderGeometry(.081,.095,.086,16);
  const coneOrange = surface(0xcd4b21, { roughness: .48 });
  for (const [x,north] of [[1.39,7.8],[1.40,24.8],[1.39,44.2]]) {
    block(x,.038,north,.37,.045,.36,darkMetal);
    put(coneBody,coneOrange,x,.36,north).castShadow = true;
    put(coneBand,roadPaint,x,.415,north);
  }
  // Keep the spotlight count fixed. Only sources within the visible block need direct illumination.
  const cafeColors = { avalon: 0xffd2a3, beacon: 0xf3d9aa, colony: 0x69beff, boulevard: 0xff997c, neighbor: 0xffd5a5 };
  const cafeLamps = HOTELS.flatMap(({ start, width, photo }) => [0.24,0.72].map(t => ({
    north: start + width*t, x: -9.93, y: 3.14, targetX: -4.5, targetY: 0, color: cafeColors[photo], intensity: 80,
  })));
  const facadeColors = { avalon: 0x55dfaa, beacon: 0xffdfbd, colony: 0x63acff, boulevard: 0xfd8272, neighbor: 0xf4cfaa };
  const facadeLamps = HOTELS.flatMap(({ start, width, photo }) => [.23,.73].map(t => ({
    north: start + width*t, x: -8.67, y: 4.77, targetX: -11.15, targetY: 7.72, color: facadeColors[photo], intensity: 82,
  })));
  const parkSources = parkLamps.map(north => ({ north, x: 7.72, y: 3.69, targetX: 3.28, targetY: 0, color: 0xffe6c6, intensity: 235 }));
  function spotlightPool(sources, count, angle, reach) {
    const lights = Array.from({ length: count }, () => {
      const light = new THREE.SpotLight(0xffffff, 0, reach, angle, .64, 2);
      terrain.add(light,light.target);
      return light;
    });
    return (north, active) => {
      const center = north + 17;
      const nearby = active && sources.slice().sort((a,b) => Math.abs(a.north-center)-Math.abs(b.north-center));
      lights.forEach((light,i) => {
        const source = nearby && nearby[i];
        light.intensity = source ? source.intensity : 0;
        if (!source) return;
        light.color.setHex(source.color);
        light.position.set(source.x,source.y,-source.north);
        light.target.position.set(source.targetX,source.targetY,-source.north);
      });
    };
  }
  // A low reflected light from the promenade picks out nearby fronds at night.
  const setPalmLights = spotlightPool(parkLamps.map(north=>({
    north,x:8.1,y:3.71,targetX:10,targetY:8,color:0xffd5aa,intensity:96,
  })),2,1.21,17);
  const setParkLights = spotlightPool(parkSources,4,.79,25);
  const setHotelLights = spotlightPool(cafeLamps,4,.95,23);
  const setFacadeLights = spotlightPool(facadeLamps,4,.92,18);

  const { dimensions,makeVehicle } = vehicleFactory(THREE,car.scene);
  const vehicles = new THREE.Group(), paintwork = new Set();
  terrain.add(vehicles);
  function placeVehicle(type,color,x,north,cruise) {
    const vehicle = makeVehicle(type,color,cruise);
    const {root} = vehicle;
    root.position.set(x,0,-north);
    root.rotation.y = Math.PI;
    root.traverse(obj => {
      if (obj.material?.isMeshPhysicalMaterial || obj.material?.name==='Glazing' ||
          obj.material?.name==='Window glass') paintwork.add(obj.material);
    });
    vehicles.add(root);
    return vehicle;
  }
  const parked = [
    ['sedan',0x72838a,-17], ['crossover',0xb7af9c,17], ['sedan',0x3f454e,28],
    ['coupe',0xe8e8df,44], ['crossover',0x384c54,74], ['sedan',0x663935,96],
    ['coupe',0x727d7b,127],
  ];
  for (const [type,color,north] of parked) placeVehicle(type,color,-5.17,north);

  const trafficLane = DRIVE.laneCenter;
  const traffic = createStreetTraffic(trafficLane,ROAD.first+4,ROAD.last-4,[
    ['sedan',0x7d4237,-16,5.35], ['coupe',0xc6beb4,21,5.9],
    ['crossover',0x273b4d,55,4.85], ['sedan',0xd1d2c7,96,5.25],
    ['crossover',0x6a4940,134,5.6],
  ].map(([type,color,start,cruise]) => {
    const { length,width } = dimensions[type];
    return { type,color,start,cruise,length,width };
  }));
  const moving = traffic.cars.map(({ type,color,north,cruise }) => placeVehicle(type,color,trafficLane,north,cruise));
  const player = placeVehicle('roadster',0x116c78,DRIVE.initialX,DRIVE.start,0);
  runningLights = roadLighting(THREE,moving.length+1);
  batchBlocks();

  let litNorth = NaN;
  let nightDrive = false;
  return {
    roadMeshes, player, vehicles, paintwork,
    mirror(texture, viewProjection) { roadMirror.value = texture; mirrorVP.value.copy(viewProjection); },
    advanceTraffic: traffic.advance,
    limitDriver: traffic.limitDriver,
    resetTraffic() {
      traffic.reset();
      player.reset();
      for (const car of moving) car.reset();
    },
    updateView(north,dt,pose,view,ambient) {
      if (ambient) wind.advance(dt);
      traffic.cars.forEach((vehicle,i) => {
        const car = moving[i];
        car.root.position.z = -vehicle.north;
        car.update(dt,vehicle,nightDrive);
        runningLights.set(i,car.root,car.spec,vehicle.braking,false);
      });
      player.root.position.set(pose.x,0,-north);
      player.root.rotation.y = Math.PI-pose.heading;
      player.body.visible = view!=='road';
      player.cockpit.driver.visible = view==='chase';
      for (const {hub} of player.wheels) hub.visible=player.body.visible;
      player.update(dt,pose,nightDrive);
      runningLights.set(moving.length,player.root,player.spec,pose.braking,pose.speed<-.03);
      if (!(Math.abs(north-litNorth) < 3)) {
        litNorth = north;
        setParkLights(north,nightDrive);
        setPalmLights(north,nightDrive);
        setHotelLights(north,nightDrive);
        setFacadeLights(north,nightDrive);
      }
    },
    light(night) {
      nightDrive = night;
      litNorth = NaN;
      // The reference daytime view is dry and the nighttime view is after rain.
      wetness.value = night ? .78 : 0;
      puddles.value = night ? .64 : 0;
      for (const [material, strength] of nightMaterials) material.emissiveIntensity = night ? strength : 0;
      palmMaterial.emissiveIntensity = night ? .061 : .064;
      for (const update of seasonalMaps) update(night);
    },
  };
}
