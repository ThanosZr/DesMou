import { animateAxles, suspension } from './motion.js';
import { buildCockpit } from './cockpit.js';
import { streetEffects } from './street-light.js';

const VEHICLES = {
  coupe: { length:4.53, width:1.96, axles:[-1.61,1.30] },
  roadster: { driver:true, length:3.84, width:1.66, wheel:.33, axles:[-1.25,1.25],
    deck:.82, belt:.84, hood:.75, roof:1.26, glass:[-.98,-.65,.32,.80] },
  sedan: { length:4.70, width:1.86, wheel:.325, axles:[-1.40,1.41],
    deck:.88, belt:.96, hood:.83, roof:1.43, glass:[-1.58,-.80,.46,1.11] },
  crossover: { length:4.57, width:1.94, wheel:.37, axles:[-1.37,1.38],
    deck:1.06, belt:1.13, hood:1.01, roof:1.72, glass:[-1.87,-1.47,.45,1.12] },
};

function pair(THREE, geometry, material, x, y, z) {
  const mesh = new THREE.InstancedMesh(geometry,material,2);
  const position = new THREE.Matrix4().makeTranslation(-x,y,z);
  mesh.setMatrixAt(0,position);
  position.setPosition(x,y,z);
  mesh.setMatrixAt(1,position);
  mesh.computeBoundingSphere();
  return mesh;
}

function buildVehicle(THREE, spec, material) {
  const root = new THREE.Group();
  const half = spec.length/2, halfWidth = spec.width/2;
  const [rear,roofRear,roofFront,front] = spec.glass;
  const sill = spec.wheel*.77, arch = spec.wheel+.119;
  const panel = new THREE.Shape();
  panel.moveTo(-half+.11,sill);
  panel.quadraticCurveTo(-half,sill+.04,-half,spec.deck-.23);
  panel.quadraticCurveTo(-half,spec.deck-.06,-half+.25,spec.deck);
  panel.lineTo(rear,spec.deck);
  if (spec.driver) {
    panel.lineTo(-.72,.80);
    panel.lineTo(-.56,.42);
    panel.lineTo(.41,.42);
    panel.lineTo(.59,.73);
  } else {
    panel.lineTo(roofRear,spec.belt);
    panel.lineTo(roofFront,spec.belt);
  }
  panel.lineTo(front,spec.hood);
  panel.quadraticCurveTo(half-.16,spec.hood-.02,half-.035,spec.hood-.16);
  panel.quadraticCurveTo(half,sill+.12,half-.086,sill);
  for (const axle of spec.axles.slice().reverse()) {
    panel.lineTo(axle+arch,sill);
    panel.bezierCurveTo(axle+arch,spec.wheel+arch*.67,
      axle+arch*.58,spec.wheel+arch,axle,spec.wheel+arch);
    panel.bezierCurveTo(axle-arch*.58,spec.wheel+arch,
      axle-arch,spec.wheel+arch*.67,axle-arch,sill);
  }
  panel.closePath();
  const bevel = .067, bodyWidth = spec.width-2*bevel;
  const body = new THREE.ExtrudeGeometry(panel,{
    depth:bodyWidth, bevelEnabled:true, bevelThickness:bevel, bevelSize:bevel, bevelSegments:6, curveSegments:8,
  });
  body.translate(0,0,-bodyWidth/2);
  body.rotateY(-Math.PI/2);
  // Average the normals only across shallow creases. The extrusion emits
  // separate triangle corners even on a continuous curved wheel arch.
  const {position,normal}=body.attributes;
  const seams=new Map(), sample=new THREE.Vector3(), sum=new THREE.Vector3();
  for (let i=0;i<position.count;i++) {
    sample.fromBufferAttribute(position,i);
    const key=[sample.x,sample.y,sample.z].map(x=>Math.round(x*1e4)).join(',');
    if (!seams.has(key)) seams.set(key,[]);
    seams.get(key).push([i,new THREE.Vector3().fromBufferAttribute(normal,i)]);
  }
  for (const seam of seams.values()) for (const [i,n] of seam) {
    sum.set(0,0,0);
    for (const [,v] of seam) if (n.dot(v)>.72) sum.add(v);
    sum.normalize();
    normal.setXYZ(i,sum.x,sum.y,sum.z);
  }
  root.add(new THREE.Mesh(body,material.paint));

  const greenhouse = [[],[]];
  const shoulder = halfWidth-.19, roofWidth = halfWidth-.34;
  const corners = (side) => [
    [side*shoulder,spec.deck-.012,rear], [side*roofWidth,spec.roof,roofRear],
    [side*roofWidth,spec.roof,roofFront], [side*shoulder,spec.hood-.012,front],
  ];
  const left = corners(-1), right = corners(1);
  function face(target, ...points) {
    for (const i of [0,1,2,0,2,3]) target.push(...points[i]);
  }
  const along = (a,b,t) => a.map((v,i) => v+(b[i]-v)*t);
  face(greenhouse[0],left[1],right[1],right[2],left[2]);
  face(greenhouse[1],right[0],left[0],left[1],right[1]);
  face(greenhouse[1],left[3],right[3],right[2],left[2]);
  for (const [a,b,c,d] of [left,right]) {
    const upperRear = along(b,c,.47), upperFront = along(b,c,.54);
    const lowerRear = along(a,d,.53), lowerFront = along(a,d,.60);
    face(greenhouse[1],a,b,upperRear,lowerRear);
    face(greenhouse[0],lowerRear,upperRear,upperFront,lowerFront);
    face(greenhouse[1],lowerFront,upperFront,c,d);
    face(greenhouse[0],a,d,[d[0],d[1]-.12,d[2]],[a[0],a[1]-.12,a[2]]);
  }
  if (spec !== VEHICLES.roadster) greenhouse.forEach((positions,i) => {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
    geometry.computeVertexNormals();
    root.add(new THREE.Mesh(geometry,i===0 ? material.paintTwoSided : material.glass));
  });

  const frontLens = new THREE.BoxGeometry(.37,.105,.055);
  const rearLens = new THREE.BoxGeometry(.35,.113,.053);
  root.add(
    pair(THREE,frontLens,material.front,halfWidth-.28,spec.hood-.24,half+.028),
    pair(THREE,rearLens,material.rear,halfWidth-.29,spec.deck-.22,-half-.05),
    pair(THREE,new THREE.BoxGeometry(.18,.10,.24),material.trim,halfWidth+.016,spec.belt+.024,front-.22),
  );
  const grille = new THREE.Mesh(new THREE.BoxGeometry(.89,.18,.052),material.trim);
  grille.position.set(0,spec.hood-.33,half+.033);
  root.add(grille);
  const bumper = new THREE.Mesh(new THREE.BoxGeometry(spec.width*.83,.105,.055),material.trim);
  bumper.position.set(0,.29,-half-.047);
  const lip = new THREE.Mesh(new THREE.BoxGeometry(spec.width*.85,.028,.04),material.rim);
  lip.position.set(0,.34,-half-.064);
  const plate = new THREE.Mesh(new THREE.BoxGeometry(.37,.14,.032),material.plate);
  plate.position.set(0,spec.deck-.4,-half-.061);
  const pod = new THREE.BoxGeometry(.417,.164,.044);
  const dark = new THREE.BoxGeometry(spec.width*.77,.126,.04);
  const strip = new THREE.Mesh(dark,material.trim);
  strip.position.set(0,spec.deck-.22,-half-.045);
  root.add(strip,pair(THREE,pod,material.trim,halfWidth-.29,spec.deck-.22,-half-.041));
  const tailpipe = new THREE.CylinderGeometry(.048,.05,.106,20,1,true).rotateX(Math.PI/2);
  root.add(pair(THREE,tailpipe,material.rim,halfWidth-.32,.264,-half-.093));
  if (spec.driver) {
    const door = new THREE.BoxGeometry(.10,.50,1.415);
    root.add(pair(THREE,door,material.paint,halfWidth-.05,.58,-.025),
      pair(THREE,new THREE.BoxGeometry(.03,.036,.145),material.rim,halfWidth+.009,.733,-.524));
    const back = new THREE.Mesh(new THREE.BoxGeometry(1.32,.018,.104),material.trim);
    back.position.set(0,.881,-.985);
    root.add(back);
    for (let k=0;k<4;k++) root.add(pair(THREE,new THREE.BoxGeometry(.268,.011,.029),material.trim,.48,.893,-1.15-k*.071));
    const spoiler = new THREE.Mesh(new THREE.BoxGeometry(1.48,.038,.105),material.paint);
    spoiler.position.set(0,.889,-1.69);
    root.add(spoiler);
  }
  root.add(bumper,lip,plate,
    pair(THREE,new THREE.BoxGeometry(.15,.06,.042),material.reverse,.39,spec.deck-.22,-half-.047),
    pair(THREE,new THREE.BoxGeometry(.033,.035,spec.length*.44),material.rim,halfWidth,spec.belt-.043,0),
    pair(THREE,new THREE.BoxGeometry(.022,.025,1.45),material.trim,halfWidth,.24,0));
  return root;
}

export function vehicleFactory(THREE, coupe) {
  const material = {
    paint: new THREE.MeshStandardMaterial({ name:'Body paint' }),
    paintTwoSided: new THREE.MeshStandardMaterial({ name:'Roof paint', side:THREE.DoubleSide }),
    plate: new THREE.MeshStandardMaterial({color:0xd9d8cb}),
    reverse: new THREE.MeshStandardMaterial({color:0xbab3ae,emissive:0xfff1de,emissiveIntensity:0}),
    rim: new THREE.MeshStandardMaterial({ color:0x9ca5ae, roughness:.32, metalness:.71 }),
    glass: new THREE.MeshStandardMaterial({ name:'Window glass', color:0x303b42, roughness:.19, metalness:.48, side:THREE.DoubleSide }),
    trim: new THREE.MeshStandardMaterial({ color:0x303134, roughness:.53 }),
    front: new THREE.MeshStandardMaterial({ color:0xd9e4ed, emissive:0xffe6c1, emissiveIntensity:0, roughness:.25 }),
    rear: new THREE.MeshStandardMaterial({ color:0x811916, emissive:0xff1709, emissiveIntensity:0, roughness:.30 }),
  };
  const bounds = new THREE.Box3().setFromObject(coupe);
  const scale = VEHICLES.coupe.length / (bounds.max.z-bounds.min.z);
  const center = bounds.getCenter(new THREE.Vector3());
  coupe.position.set(-center.x*scale,-bounds.min.y*scale,-center.z*scale);
  coupe.scale.setScalar(scale);

  const coupeWheels = splitCoupe(THREE,coupe);
  const tire = wheelSurface(THREE);
  const effects = streetEffects(THREE);
  const templates = { coupe };
  const dimensions = {};
  for (const [type,spec] of Object.entries(VEHICLES)) {
    const body = templates[type] ??= buildVehicle(THREE,spec,material);
    const size = new THREE.Box3().setFromObject(body).getSize(new THREE.Vector3());
    dimensions[type] = {width:size.x,length:size.z};
  }

  function makeVehicle(type,color,cruise=null) {
    const spec = VEHICLES[type], root = new THREE.Group(), body = new THREE.Group();
    const shell = templates[type].clone(true);
    body.add(shell);
    root.add(body);
    const paint = new THREE.MeshPhysicalMaterial({
      color, roughness:.26, metalness:.53, clearcoat:.88, clearcoatRoughness:.16,
    });
    let roof, tail, front, reverse;
    const lamps = (source,emission) => {
      const lens = source.clone();
      lens.emissive.setHex(emission);
      return lens;
    };
    shell.traverse(obj => {
      if (!obj.isMesh) return;
      const m = obj.material;
      if (m.name === 'Body paint') obj.material = paint;
      if (m.name === 'Roof paint') {
        roof ??= paint.clone();
        roof.side = THREE.DoubleSide;
        obj.material = roof;
      }
      if (m === material.rear || m.name==='Brake lens') obj.material = tail ??= lamps(m,0xff1306);
      if (m === material.front || m.name==='Headlamp glass') obj.material = front ??= lamps(m,0xffefd7);
      if (m === material.reverse) obj.material = reverse ??= lamps(m,0xffead9);
      obj.castShadow = m !== material.glass;
      obj.receiveShadow = true;
    });

    // Retain a red signal under ACES, even when the camera exposes for night.
    tail.toneMapped=false;
    const wheels = [];
    function mount(x,z,radius,rotor) {
      const hub = new THREE.Group();
      hub.position.set(x,radius,z);
      hub.add(rotor);
      root.add(hub);
      wheels.push({hub,rotor,radius,front:z>0});
    }
    if (type==='coupe') {
      for (const {x,z,radius,mesh} of coupeWheels) mount(x,z,radius,mesh.clone());
    } else {
      for (const axle of spec.axles) for (const side of [-1,1]) {
        const wheel = tire.clone();
        wheel.scale.set(.205,spec.wheel,spec.wheel);
        mount((spec.width/2-.103)*side,axle,spec.wheel,wheel);
      }
    }

    const cockpit = type==='roadster' ? buildCockpit(THREE,body,material,paint) : null;
    const lights = effects(root,spec,wheels,cruise!==null);
    const spring = suspension(cruise ?? 0);
    function update(dt,pose,night) {
      const { steering=0,braking=false,speed=0,distance=0 } = pose;
      const backing = speed<-.03;
      animateAxles(wheels,distance,steering);
      const {rise,tilt,lean} = spring.step(dt,pose);
      body.rotation.set(-tilt,0,lean);
      body.position.y = rise;
      const on = cruise!==null;
      tail.emissiveIntensity = !on ? 0 : braking ? 1.45 : night ? .64 : .086;
      front.emissiveIntensity = on ? night ? 3.2 : .35 : 0;
      if (reverse) reverse.emissiveIntensity = backing ? 3.6 : 0;
      lights(night,braking,backing);
      cockpit?.update(steering,speed,night);
    }
    update(0,{},false);
    return { root,body,wheels,spec,cockpit,update,reset:spring.reset };
  }

  return { dimensions, makeVehicle };
}

// The pinned GLB packs four wheels into two indexed meshes, with the front
// tyres already turned 30 degrees. Split once in car space, then share buffers.
function splitCoupe(T,source) {
  source.updateMatrixWorld(true);
  const parts = [];
  source.traverse(o => {
    if (o.isMesh && ['Rubber','Alloy'].includes(o.material.name)) parts.push(o);
  });
  const result = [];
  for (const front of [false,true]) for (const left of [false,true]) {
    const mesh = new T.Group();
    const box = new T.Box3();
    for (const part of parts) {
      const geo = part.geometry, index = geo.index.array;
      const points = geo.attributes.position, normals = geo.attributes.normal;
      const pos = [], norm = [], indices = [], ids = new Map(), p = new T.Vector3();
      for (let i=0;i<index.length;i+=3) {
        p.fromBufferAttribute(points,index[i]).applyMatrix4(part.matrixWorld);
        if ((p.z>0)!==front || (p.x>0)!==left) continue;
        for (let k=i;k<i+3;k++) {
          const id = index[k];
          if (!ids.has(id)) {
            ids.set(id,ids.size);
            p.fromBufferAttribute(points,id).applyMatrix4(part.matrixWorld);
            if (part.material.name==='Rubber') box.expandByPoint(p);
            pos.push(p.x,p.y,p.z);
            p.fromBufferAttribute(normals,id).transformDirection(part.matrixWorld);
            norm.push(p.x,p.y,p.z);
          }
          indices.push(ids.get(id));
        }
      }
      const g = new T.BufferGeometry();
      g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
      g.setAttribute('normal',new T.Float32BufferAttribute(norm,3));
      g.setIndex(indices);
      const m = new T.Mesh(g,part.material);
      m.castShadow = m.receiveShadow = true;
      mesh.add(m);
    }
    const c = box.getCenter(new T.Vector3());
    for (const part of mesh.children) {
      part.geometry.translate(-c.x,-c.y,-c.z);
      if (front) part.geometry.rotateY(Math.PI/6);
    }
    result.push({ x:c.x,z:c.z,radius:(box.max.y-box.min.y)/2,mesh });
  }
  for (const part of parts) part.removeFromParent();
  return result;
}

// Sidewall, machined spokes and a single brass valve give even a small wheel
// a visible rotation cue. The outer tread samples the dark edge of the atlas.
function wheelSurface(T) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 256;
  const d = canvas.getContext('2d');
  d.translate(128,128);
  function circle(r,color) {
    d.fillStyle = color; d.beginPath(); d.arc(0,0,r,0,Math.PI*2); d.fill();
  }
  d.fillStyle = '#181a1d'; d.fillRect(-128,-128,256,256);
  for (const [r,c] of [[121,'#2c3034'],[118,'#1c1e22'],[100,'#282a2d'],[95,'#111419'],
    [90,'#acb7bd'],[85,'#39404a'],[80,'#11161b'],[65,'#586069'],[59,'#343c42']]) circle(r,c);
  for (let i=0;i<5;i++) {
    d.rotate(2*Math.PI/5);
    d.fillStyle='#d8dee1'; d.beginPath(); d.moveTo(-14,-16); d.lineTo(-8,-86);
    d.lineTo(10,-85); d.lineTo(16,-17); d.fill();
    d.fillStyle='#76818b'; d.fillRect(4,-83,5,64);
    d.fillStyle='#141619'; d.fillRect(-3,-34,6,9);
  }
  circle(22,'#acb5bd'); circle(14,'#2f3641');
  d.fillStyle='#ce9947'; d.fillRect(31,-78,7,10);
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  const g = new T.CylinderGeometry(1,1,1,36).rotateZ(Math.PI/2);
  for (let i=0;i<g.groups[0].count;i++) g.attributes.uv.setXY(g.index.getX(i),0,0);
  const m = new T.Mesh(g,new T.MeshStandardMaterial({map,roughness:.48,metalness:.25}));
  m.castShadow = m.receiveShadow = true;
  return m;
}
