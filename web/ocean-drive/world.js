import { coast } from './coast.js';
import { ROAD_JOINT,roadLift } from '../scene/vehicle-motion.js';
import { WET_HOOK } from '../scene/rb/three-glsl.js';
import { facadeRelief } from './facades.js';
import { createStreetTraffic } from './traffic.js';
import { palmWind, roadLighting } from './street-light.js';
import { vehicleFactory } from './vehicles.js';
import { assemble,instanceModel,distantGeometry,BENCH } from './assembly.js';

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

export async function buildOceanWorld(THREE, GLTFLoader, scene, renderer, onAsset, quality=2) {
  const detailScale=[.53,.76,1,1.35][quality];
  const {bank,palmStraight,palmBend,car,humanHead}=await loadModels(THREE,GLTFLoader,renderer,onAsset);

  const terrain = new THREE.Group();
  terrain.name='7th-street';
  const detailLevels=[],allVehicles=[];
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
    if(!isRoad && quality>=1) {
      para.bumpMap=para.map;
      para.bumpScale=name==='paving'?.0018:.00065;
      para.roughness=name==='sand'?.96:.85;
    }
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
  materialStrip(ROAD.bikeWest, ROAD.east, .012, 0x78a692, 'asphalt', 5.2, true);
  materialStrip(-12.2, ROAD.west, .143, 0xd4bbb1, 'paving', 3.2);
  materialStrip(4.4, 8.8, .15, 0xe6c6bf, 'paving', 3.7);
  materialStrip(8.7, 37, .095, 0xd4e2bf, 'grass', 3.8);
  materialStrip(36.8, 39.2, .117, 0xcac1ab, 'paving', 3.8);
  materialStrip(39.1, 75.5, .052, 0xffe6bf, 'sand', 7);
  // The driveable corridor ends before the scenery. Extend it on both ends so the
  // mirror and the reverse-facing driver camera never show a hard cut into the sky.
  const approach=surface(0xb3b4b1,{map:repeat('asphalt',10.9,190,5.2)});
  const park=surface(0xc5d5a5,{map:repeat('grass',33,190,4.6)});
  const shore=surface(0xffe6bf,{map:repeat('sand',37,190,7)});
  const setback=surface(0xdcd2c2,{map:repeat('paving',50,190,3.8)});
  for(const north of [ROAD.first-95,ROAD.last+95]){
    plane(10.9,190,approach,-1.05,-.001,north);
    plane(33,190,park,20.9,.091,north);
    plane(38,190,shore,56.4,.046,north);
    plane(50,190,setback,-31.5,.098,north);
  }
  const ocean=coast(THREE,terrain,mid,quality);
  const joint=surface(0x454542,{roughness:.89});
  const {north:jointNorth,halfWidth,lanes}=ROAD_JOINT;
  for(let i=-11;i<=11;i++){
    const n=jointNorth+i*halfWidth/12;
    block((lanes[0]+lanes[1])/2,roadLift(n,0)-.02,n,lanes[1]-lanes[0],.04,halfWidth/12,joint);
  }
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
    if(relief){
      const low=put(new THREE.PlaneGeometry(width,height),material,x,y,north);
      low.rotation.y=mesh.rotation.y;low.visible=false;
      detailLevels.push(distance=>{mesh.visible=distance(north)<75;low.visible=!mesh.visible;});
    }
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
      block(x,.182,north,.39,.066,.39,chair);
      for(const s of [-1,1]){
        block(x+s*1.29,2.151,north,.024,.122,1.057,fabric,true);
        block(x,2.151,north+s*1.29,1.057,.122,.024,fabric,true);
      }
      put(tableGeometry, doors, x,.94,north);
      for (const [dx,dn] of [[-.43,.31],[.45,-.29]]) {
        block(x+dx,.61,north+dn,.41,.075,.36,chair);
        block(x+dx-.16,.85,north+dn,.045,.45,.36,chair);
        for(const leg of [-1,1])for(const side of [-1,1])
          block(x+dx+leg*.158,.38,north+dn+side*.142,.029,.45,.029,chair,true);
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
  const distantWalls=[ivory,sunshade,surface(0xc3b9ab),surface(0xc7d4d7)];
  for(const side of [-1,1]){
    for(let i=0;i<8;i++){
      const n=(side>0?ROAD.last:ROAD.first)+side*(12+23*i);
      const h=10+((i*7+6)%12)*1.69,face=-12-((i*7)%4);
      block(face-8,h*.5,n,16,h,20,distantWalls[i%4],true);
      block(face-7,h+.44,n-1.6,10,.88,13,sunshade);
      for(let y=2;y<h-1;y+=2.9){
        block(face+.05,y,n,.16,1.35,18,windowGlass);
        block(face+.27,y-.74,n,.65,.16,19,ivory,true);
      }
      for(let j=-8;j<=8;j+=3)block(face+.16,h*.5,n+j,.22,h,.36,sunshade);
    }
    const n=side>0?183:-60;
    for(const x of [-4,2.4]){
      block(x,3.3,n,.085,6.6,.085,frame);
      block(x,6.45,n,.46,.99,.33,chair);
      block(x,6.76,n-.18*side,.22,.21,.067,goldNeon);
    }
    block(-.8,6.02,n,6.48,.082,.08,frame);
  }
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

  const palmMaterial = surface(0xf8ffe9,{ map: bank.palm, emissive:0x9ca85a, emissiveMap:bank.palm, alphaTest:.43, side:THREE.DoubleSide });
  bank.palm.flipY = false; bank.palm.needsUpdate = true;
  const wind = palmWind(THREE,palmMaterial,bank.palm);
  const palmPlacements=new Map([[palmStraight,[]],[palmBend,[]]]);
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
    root.updateMatrix();palmPlacements.get(template).push({matrix:root.matrix.clone(),north});
  }
  for (const [i,north] of [-32,-18,-6,9,21,34,49,60,74,89,101,117,129,145].entries()) {
    plant(i%2 === 0 ? palmStraight : palmBend,9.45 + 1.36*Math.sin(i*1.6),north,7.1 + ((i*11)%7)*.53,i*1.3);
    if (i%2 === 0) plant(palmStraight,17 + (i%5)*2.1,north+7,7.4+(i%3)*1.3,i*2.35);
    if (i%3 === 0) plant(palmBend,-8.7,north+5,7.1+(i%4)*.79,i*.67);
  }

  for(let i=0;i<24;i++){
    const n=-124+i*15.3;
    plant(i%2?palmBend:palmStraight,23+Math.sin(i*2.7)*7.4,n,8.48+2.7*Math.sin(i*1.9),i*2.21);
    if(n<-44||n>160)plant(palmStraight,7.58,n,7.9+Math.cos(i)*2,i*.88);
    else if(i%2)plant(palmBend,13.43,n+.74,6.6+.77*Math.sin(i),i*3.3);
  }
  // The park falls away towards the beach. Low planted beds, rail posts
  // and a second distant tree line break up the bare horizon.
  const dune = surface(0xbdaa77), bush = surface(0x536030), shrub = surface(0x738049);
  const blades=[],tints=[];
  for(let k=0;k<[32,64,100,154][quality];k++){
    const a=2.39996*k,r=.18+.86*(k*.618034%1),dx=Math.sin(a),dz=Math.cos(a);
    const y=.43+.42*Math.cos(r*1.4)+.24*Math.sin(a*7);
    const point=(rad,h,w)=>[rad*dx+w*dz,h,rad*dz-w*dx];
    const start=point(.36*r,-.14,0),tip=point(r,y,0);
    for(const sign of [-1,1]){
      const mid=point(.65*r,y*.67,sign*.109);
      const vein=point(.76*r,y*.52,0);
      blades.push(...start,...mid,...vein,...vein,...mid,...tip);
      for(const shade of [.19,.76,.53,.53,.76,1.28])tints.push(shade,shade,shade*.82);
    }
  }
  const clump=new THREE.BufferGeometry();
  clump.setAttribute('position',new THREE.Float32BufferAttribute(blades,3));
  clump.setAttribute('color',new THREE.Float32BufferAttribute(tints,3));
  clump.computeVertexNormals();
  for(const mat of [bush,shrub]){mat.vertexColors=true;mat.side=THREE.DoubleSide;}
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
  // One instanced draw per mesh and detail level, with the same wind in the
  // colour and depth passes. Hidden slots are not submitted at scale zero.
  for(const [template,placements] of palmPlacements) {
    const source=template.scene.clone(true);source.name='palm';
    source.traverse(o=>{if(o.isMesh){o.material=palmMaterial;o.customDepthMaterial=wind.depth;o.castShadow=o.receiveShadow=true;}});
    const far=source.clone(true);far.traverse(o=>{if(o.isMesh)o.geometry=distantGeometry(THREE,o.geometry);});
    const nearMeshes=instanceModel(THREE,source,placements.map(p=>p.matrix),terrain);
    const farMeshes=instanceModel(THREE,far,placements.map(p=>p.matrix),terrain);
    const local=[];source.updateMatrixWorld(true);source.traverse(o=>{if(o.isMesh)local.push(o.matrixWorld.clone());});
    const transform=new THREE.Matrix4();
    detailLevels.push(distance=>{
      const groups=[placements.filter(p=>distance(p.north)<70),placements.filter(p=>distance(p.north)>=70)];
      [nearMeshes,farMeshes].forEach((meshes,l)=>meshes.forEach((mesh,j)=>{
        groups[l].forEach((p,i)=>mesh.setMatrixAt(i,transform.multiplyMatrices(p.matrix,local[j])));
        mesh.count=groups[l].length;mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();
      }));
    });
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
  const benches=assemble(THREE,BENCH,{wood:chair,metal:darkMetal});
  instanceModel(THREE,benches,[24,51,70,95,125].map(n=>new THREE.Matrix4().makeTranslation(7.87,0,-n)),terrain);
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

  const { dimensions,makeVehicle } = vehicleFactory(THREE,car.scene,humanHead.scene);
  const vehicles = new THREE.Group(), paintwork = new Set();
  terrain.add(vehicles);
  function placeVehicle(type,color,x,north,cruise) {
    const vehicle = makeVehicle(type,color,cruise);
    const {root} = vehicle;
    root.position.set(x,0,-north);
    root.rotation.y = Math.PI;
    root.traverse(obj => {
      if (obj.material?.name==='Coach finish' || obj.material?.name==='Glazing' ||
          obj.material?.name==='Window glass') paintwork.add(obj.material);
    });
    vehicles.add(root);
    allVehicles.push(vehicle);
    return vehicle;
  }
  const parked = [
    ['gt',0x72838a,-17], ['track',0xb9180b,17], ['gt',0x3f454e,28],
    ['coupe',0xe8e8df,44], ['track',0x384c54,74], ['gt',0x663935,96],
    ['coupe',0x727d7b,127],
  ];
  for (const [type,color,north] of parked) placeVehicle(type,color,-5.17,north);

  const trafficLane = DRIVE.laneCenter;
  const traffic = createStreetTraffic(trafficLane,ROAD.first+4,ROAD.last-4,[
    ['gt',0xb85210,-16,5.35], ['coupe',0xc6beb4,21,5.9],
    ['track',0x193b82,55,4.85], ['gt',0xd1d2c7,96,5.25],
    ['track',0x6a4940,134,5.6],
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
  let detailNorth=NaN;
  return {
    roadMeshes, player, vehicles, paintwork,terrain,
    mirror(texture, viewProjection) { roadMirror.value = texture; mirrorVP.value.copy(viewProjection); },
    advanceTraffic: traffic.advance,
    limitDriver: traffic.limitDriver,
    resetTraffic() {
      traffic.reset();ocean.reset();
      player.reset();
      for (const car of moving) car.reset();
    },
    updateView(north,dt,pose,view,ambient) {
      if(!(Math.abs(north-detailNorth)<2)) {
        detailNorth=north;
        for(const update of detailLevels)update(n=>Math.abs(n-north)/detailScale);
      }
      for(const car of allVehicles)car.detail(Math.hypot(car.root.position.x-pose.x,car.root.position.z+north)/detailScale);
      if (ambient) {wind.advance(dt);ocean.update(dt);}
      traffic.cars.forEach((vehicle,i) => {
        const car = moving[i];
        car.root.position.z = -vehicle.north;
        car.update(dt,vehicle,nightDrive);
        runningLights.set(i,car.root,car.spec,vehicle.braking,false);
      });
      player.root.position.set(pose.x,0,-north);
      player.root.rotation.y = Math.PI-pose.heading;
      player.body.visible = view!=='road';
      player.cockpit.setView(view);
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
    light(night,dusk=false) {
      nightDrive = night;
      litNorth = NaN;
      // The reference daytime view is dry and the nighttime view is after rain.
      wetness.value = night ? .78 : 0;
      puddles.value = night ? .64 : 0;
      for (const [material, strength] of nightMaterials) material.emissiveIntensity = night ? strength : dusk ? strength*.46 : 0;
      palmMaterial.emissiveIntensity = night ? .032 : dusk ? .088 : .31;
      for (const update of seasonalMaps) update(night);
    },
  };
}

export async function loadModels(THREE,GLTFLoader,renderer,onAsset,island=false) {
  const loader = new THREE.TextureLoader(), models = new GLTFLoader(), bank = {};
  // The host permits blob: images but deliberately disallows blob: fetches.
  // Three's default ImageBitmapLoader fetches embedded GLB images. Decode via
  // HTMLImageElement instead and leave GLTFLoader in charge of URL revocation.
  models.register(parser=>({
    name:'DesMouEmbeddedImages',
    beforeRoot(){parser.textureLoader=new THREE.TextureLoader(parser.options.manager);},
  }));
  const textures = island ? ['asphalt','asphalt-normal','paving','sand','grass','palm'] : ['asphalt', 'asphalt-normal', 'paving', 'sand', 'grass', 'palm', 'avalon', 'beacon', 'beacon-wing',
    'colony', 'colony-night', 'boulevard', 'neighbor', 'shop-avalon', 'shop-day', 'shop-night'];
  const modelNames = ['palm_straight', 'palm_bend', 'car', 'human-head'];
  const total = textures.length + modelNames.length;
  let loaded = 0;
  const track = promise => promise.then(asset => {
    onAsset?.(++loaded, total);
    return asset;
  });
  const [images, palmStraight, palmBend, car, humanHead] = await Promise.all([
    Promise.all(textures.map(name => track(loader.loadAsync(ASSETS + name + '.webp')))),
    ...modelNames.map(name => track(models.loadAsync(ASSETS + name + '.glb'))),
  ]);
  for(const name of ['anatomical-head','short-hair']){
    const part=humanHead.scene.getObjectByName(name);
    if(part&&!part.material.map)throw Error('Missing embedded texture for '+name);
  }
  images.forEach((tex, idx) => {
    const name = textures[idx];
    if (name !== 'asphalt-normal') tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    bank[name] = tex;
  });

  return {bank,palmStraight,palmBend,car,humanHead};
}
