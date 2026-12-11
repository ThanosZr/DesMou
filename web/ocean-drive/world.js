import { WET_HOOK } from '../scene/rb/three-glsl.js';

// North is negative Z, east is positive X, and distances are in metres.
export const DRIVE = { start: 4, end: 129, lane: [-2.4, 0.6], initialX: 0.25 };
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

export async function buildOceanWorld(THREE, GLTFLoader, scene, renderer) {
  const loader = new THREE.TextureLoader(), models = new GLTFLoader(), bank = {};
  const textures = ['asphalt', 'asphalt-normal', 'paving', 'sand', 'grass', 'palm', 'avalon', 'beacon', 'beacon-wing',
    'colony', 'colony-night', 'boulevard', 'neighbor', 'shop-avalon', 'shop-day', 'shop-night'];
  const [images, palmStraight, palmBend, car] = await Promise.all([
    Promise.all(textures.map(name => loader.loadAsync(ASSETS + name + '.webp'))),
    ...['palm_straight', 'palm_bend', 'car'].map(name => models.loadAsync(ASSETS + name + '.glb')),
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
  plane(28, 8.2, surface(0xb5b3b0, { map: repeat('asphalt',28,8.2,5.2) }), -23, .169, 0);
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
  function front(material, x, y, north, width, height) {
    const mesh = put(new THREE.PlaneGeometry(width, height), material, x,y,north);
    mesh.rotation.y = Math.PI / 2;
    return mesh;
  }
  const ivory = surface(0xe4ddca), windowGlass = surface(0x677979, { roughness: .21, metalness: .31 });
  const blueNeon = surface(0x8fc4f2, { emissive: 0x389be2, emissiveIntensity: 0 });
  const goldNeon = surface(0xe4c18b, { emissive: 0xff9951, emissiveIntensity: 0 });
  nightMaterials.push([blueNeon, 2.4], [goldNeon, 1.6]);
  const fin = surface(0xb9cbd0), doors = surface(0x80786c), chair = surface(0x423e38);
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

  for (const hotel of HOTELS) {
    const { start, width, height, depth, paint, photo } = hotel;
    const center = start + width / 2, face = -11.1;
    const body = surface(paint);
    const nightOnly = photo === 'boulevard';
    const facade = surface(0xffffff, { map: bank[photo], roughness: .93 });
    const mainWidth = photo === 'beacon' ? width * .62 : width;
    const mainCenter = center + (width-mainWidth) / 2 - .33;
    block(face-depth/2, height/2, center, depth, height, width, body, true);
    block(face-.12,height-.12,center,.35,.29,width+.10,ivory,true);
    front(facade,face+.015,(height+3.45)/2,mainCenter,mainWidth-.24,height-3.45);
    // Setback and side windows keep the oblique view dimensional at each cross street.
    for (let y=5; y<height-1; y+=2.68) {
      block(face-depth*.47,y-1.08,start-.12,depth*.94,.13,.31,ivory,true);
      for (let dx=2.1; dx<depth; dx+=2.92) {
        block(face-dx,y,start-.017,1.46,1.31,.043,windowGlass);
        block(face-dx,y,start-.077,.045,1.32,.035,ivory);
      }
    }
    if (photo === 'beacon') {
      const wingWidth = width-mainWidth;
      const wing = surface(0xf6f1e7, { map: bank['beacon-wing'] });
      front(wing,face+.017,6.45,start+wingWidth/2,wingWidth-.24,5.95);
      block(face+.24,9.66,start+wingWidth/2,.53,.27,wingWidth,ivory,true);
      // A setback crown and raised central piers give the Beacon's tower its silhouette.
      block(face-3.8,height+.73,mainCenter,7.5,1.46,mainWidth-.88,body,true);
      for (const dn of [-4.6,-2.8,2.75,4.52]) block(face+.12,9.19,mainCenter+dn,.25,7.55,.16,ivory,true);
    }
    if (photo === 'colony') {
      seasonalMaps.push((night) => {
        facade.emissiveMap = night ? bank['colony-night'] : null;
        facade.emissive.setHex(night ? 0x9dc6ef : 0x000000);
        facade.emissiveIntensity = night ? .58 : 0;
        facade.needsUpdate = true;
      });
      block(face+.27,8.0,center-.38,.46,9.3,.52,fin,true);
      block(face+.58,3.95,center-.38,.74,.66,6.1,ivory,true);
    }
    if (nightOnly) seasonalMaps.push((night) => {
      facade.map = bank[night ? photo : 'neighbor'];
      facade.emissiveMap = night ? bank[photo] : null;
      facade.emissive.setHex(night ? 0xfb805c : 0x000000);
      facade.emissiveIntensity = night ? .69 : 0;
      facade.needsUpdate = true;
    });
    if (photo === 'beacon' || photo === 'colony' || photo === 'avalon') {
      for (const y of (photo === 'beacon' ? [3.8] : [3.8,6.65,9.2])) {
        block(face+.26,y,center,.55,.13,width+.15,ivory,true);
        if (photo === 'colony') block(face+.55,y+.011,center,.021,.027,width-.51,blueNeon);
      }
    }
    const storefront = surface(0xfdf6e9,{map:bank[photo === 'avalon' ? 'shop-avalon' : 'shop-day'],roughness:.65});
    const dayfront = storefront.map;
    front(storefront,face+.033,1.8,center,width-.23,2.77);
    seasonalMaps.push((night) => {
      storefront.map = night ? bank['shop-night'] : dayfront;
      storefront.emissiveMap = night ? bank['shop-night'] : null;
      storefront.emissive.setHex(night ? 0xf5c9a0 : 0x000000);
      storefront.emissiveIntensity = night ? .52 : 0;
      storefront.needsUpdate = true;
    });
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
  function plant(template,x,north,height,spin) {
    const root = template.scene.clone(true);
    root.traverse(obj => {
      if (obj.isMesh) { obj.material = palmMaterial; obj.castShadow = obj.receiveShadow = true; }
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

  const darkMetal = surface(0x53544e, {metalness:.6});
  const lampMat = surface(0xffeee0, {emissive:0xffdeba,emissiveIntensity:0});
  nightMaterials.push([lampMat,4.0]);
  const stem = new THREE.CylinderGeometry(.058,.096,3.75,12);
  const parkLamps = [-27,-10,8,24,41,57,74,91,109,127,145];
  for (const north of parkLamps) {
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
  const divider = surface(0x5c5b52);
  for (const n of [23,45,68,92,115]) {
    const side = put(new THREE.CylinderGeometry(.046,.052,.57,9),divider,1.01,.285,n);
    side.castShadow = true;
    put(new THREE.CylinderGeometry(.048,.048,.067,9),roadPaint,1.01,.47,n);
  }
  const coneBody = new THREE.CylinderGeometry(.038,.155,.61,16), coneBand = new THREE.CylinderGeometry(.081,.095,.086,16);
  const coneOrange = surface(0xcd4b21, { roughness: .48 });
  for (const [x,north] of [[.98,7.8],[1.02,24.8],[.99,44.2]]) {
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
  const setParkLights = spotlightPool(parkSources,4,.79,25);
  const setHotelLights = spotlightPool(cafeLamps,4,.95,23);
  const setFacadeLights = spotlightPool(facadeLamps,4,.92,18);

  function placeCar(x,north,paint,yaw) {
    const root = car.scene.clone(true);
    root.traverse(mesh => {
      if (!mesh.isMesh) return;
      mesh.castShadow = mesh.receiveShadow = true;
      if (mesh.material.name === 'Body paint') {
        mesh.material = new THREE.MeshPhysicalMaterial({
          color: paint, roughness: .34, metalness: .46, clearcoat: .77, clearcoatRoughness: .22,
        });
      }
    });
    const bounds = new THREE.Box3().setFromObject(root);
    const scale = 4.53 / (bounds.max.z - bounds.min.z);
    const center = bounds.getCenter(new THREE.Vector3());
    root.position.set(-center.x*scale,-bounds.min.y*scale,-center.z*scale);
    root.scale.setScalar(scale);
    const parent = new THREE.Group();
    parent.position.set(x,.032,-north);
    parent.rotation.y = yaw;
    parent.add(root); terrain.add(parent);
    return parent;
  }
  car.scene.traverse(obj => {
    if (obj.isMesh && obj.material.name === 'Brake lens') {
      obj.material.emissive.setHex(0xf12313);
      nightMaterials.push([obj.material,.38]);
    }
  });
  for (const [i,north] of [-17,17,28,44,74,96,127].entries()) {
    placeCar(-5.09,north,[0x72838a,0xc0ad8e,0x26373d,0xe5e8e2,0x384c54][i%5],Math.PI);
  }
  const moving = placeCar(-1.1,28,0x7d4237,Math.PI);
  batchBlocks();

  let litNorth = NaN;
  let nightDrive = false;
  return {
    roadMeshes,
    mirror(texture, viewProjection) { roadMirror.value = texture; mirrorVP.value.copy(viewProjection); },
    moveTraffic(north) {
      moving.position.z = -Math.min(DRIVE.end + 6,north + 24);
      if (!(Math.abs(north-litNorth) < 3)) {
        litNorth = north;
        setParkLights(north,nightDrive);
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
      palmMaterial.emissiveIntensity = night ? .011 : .047;
      for (const update of seasonalMaps) update(night);
    },
  };
}
