import { roadLift } from '../scene/vehicle-motion.js';
import { workshop } from './coachwork.js';
import { buildVehicle } from './bodywork.js';
import { animateAxles, suspension } from './motion.js';
import { buildCockpit } from './cockpit.js';
import { streetEffects } from './street-light.js';
import { farVehicle } from './assembly.js';

const VEHICLES = {
  coupe: { length:4.53, width:1.96, axles:[-1.61,1.30] },
  roadster: { driver:true, length:3.84, width:1.66, wheel:.33, axles:[-1.25,1.25],
    deck:.82, belt:.84, hood:.75, roof:1.26, glass:[-.98,-.65,.32,.80] },
  gt: { length:4.54, width:1.93, wheel:.344, axles:[-1.36,1.34],
    deck:.892, belt:.864, hood:.736, roof:1.255, glass:[-1.96,-1.03,.026,.87] },
  track: { length:4.41, width:1.98, wheel:.35, axles:[-1.32,1.33],wing:true,
    deck:.873, belt:.862, hood:.716, roof:1.163, glass:[-1.82,-.79,.215,1.19] },
};

export function vehicleFactory(THREE, coupe, headTemplate) {
  const material = {
    paint: new THREE.MeshStandardMaterial({ name:'Body paint' }),
    slat: new THREE.MeshStandardMaterial({color:0x555960,metalness:.4,roughness:.48}),
    well: new THREE.MeshStandardMaterial({color:0x101115,side:THREE.DoubleSide}),
    plate: new THREE.MeshStandardMaterial({color:0xd9d8cb}),
    reverse: new THREE.MeshStandardMaterial({color:0xbab3ae,emissive:0xfff1de,emissiveIntensity:0}),
    rim: new THREE.MeshStandardMaterial({ color:0x9ca5ae, roughness:.32, metalness:.71 }),
    glass: new THREE.MeshStandardMaterial({ name:'Window glass', color:0x18272e, roughness:.1, metalness:.54, side:THREE.DoubleSide }),
    trim: new THREE.MeshStandardMaterial({ color:0x171b21, roughness:.53 }),
    front: new THREE.MeshStandardMaterial({ color:0xd9e4ed, emissive:0xffe6c1, emissiveIntensity:0, roughness:.25 }),
    rear: new THREE.MeshStandardMaterial({ color:0x811916, emissive:0xff1709, emissiveIntensity:0, roughness:.30 }),
  };
  const bounds = new THREE.Box3().setFromObject(coupe);
  const scale = VEHICLES.coupe.length / (bounds.max.z-bounds.min.z);
  const center = bounds.getCenter(new THREE.Vector3());
  coupe.position.set(-center.x*scale,-bounds.min.y*scale,-center.z*scale);
  coupe.scale.setScalar(scale);

  const coupeWheels = splitCoupe(THREE,coupe);
  const alloy = wheelSurface(THREE,{...material,rim:new THREE.MeshStandardMaterial({
    name:'Graphite alloy',color:0x454954,metalness:.76,roughness:.27,
  })},true);
  const trafficWheel = wheelSurface(THREE,material,false);
  const caliper = new THREE.Mesh(new THREE.BoxGeometry(.015,.142,.046),
    new THREE.MeshStandardMaterial({color:0xed7221,roughness:.43}));
  const effects = streetEffects(THREE);
  const templates = { coupe };
  const distant = {};
  const dimensions = {};
  for (const [type,spec] of Object.entries(VEHICLES)) {
    const body = templates[type] ??= buildVehicle(THREE,spec,material);
    const size = new THREE.Box3().setFromObject(body).getSize(new THREE.Vector3());
    dimensions[type] = {width:size.x,length:size.z};
    if(!spec.driver)distant[type]=farVehicle(THREE,spec,material);
  }

  function makeVehicle(type,color,cruise=null) {
    type=({sedan:'gt',crossover:'track'})[type]??type;
    const spec = VEHICLES[type], root = new THREE.Group(), body = new THREE.Group();
    const shell = templates[type].clone(true);
    body.add(shell);
    const low=distant[type]?.clone(true);
    if(low){low.visible=false;body.add(low);}
    root.add(body);
    const paint = new THREE.MeshPhysicalMaterial({
      name:"Coach finish", color, roughness:.22, metalness:.62, clearcoat:.99, clearcoatRoughness:.095,
    });
    let tail, front, reverse;
    const lamps = (source,emission) => {
      const lens = source.clone();
      lens.emissive.setHex(emission);
      return lens;
    };
    body.traverse(obj => {
      if (!obj.isMesh) return;
      const m = obj.material;
      if (m.name === 'Body paint') obj.material = paint;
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
        const wheel = (spec.driver?alloy:trafficWheel).clone();
        wheel.scale.set(.315*side*spec.wheel,spec.wheel,spec.wheel);
        mount((spec.width/2-.315*spec.wheel)*side,axle,spec.wheel,wheel);
        if (spec.driver) {
          const brake=caliper.clone();
          brake.position.set(side*.081,.019,-.154);
          wheels.at(-1).hub.add(brake);
        }
      }
    }

    const cockpit = type==='roadster' ? buildCockpit(THREE,body,material,headTemplate) : null;
    const lights = effects(root,spec,wheels,cruise!==null);
    const doors=[-1,1].map(side=>shell.getObjectByName(side>0?'door-left':'door-right'));
    function openDoor(side,amount){
      if(!spec.driver||![1,-1].includes(side)||!Number.isFinite(amount))throw Error('Invalid door');
      doors[side>0?1:0].rotation.y=-side*1.14*Math.min(1,Math.max(0,amount));
    }
    const spring = suspension(cruise ?? 0);
    function update(dt,pose,night) {
      const { steering=0,braking=false,speed=0,distance=0 } = pose;
      const backing = speed<-.03;
      animateAxles(wheels,distance,steering);
      let ground=0;
      for(const {hub,front,radius} of wheels){
        const index=(front?0:2)+(hub.position.x<0?1:0);
        const sample=pose.physics?.wheels?.[index];
        const dy=sample?.height??(pose.flat?0:roadLift(-root.position.z+hub.position.z,root.position.x-hub.position.x));
        hub.position.y=radius+dy;ground+=dy*.25;
      }
      const {rise,tilt,lean} = spring.step(dt,pose);
      body.rotation.set(-tilt,0,lean);
      body.position.y = rise+(pose.physics?.wheels?0:ground);
      const on = cruise!==null;
      tail.emissiveIntensity = !on ? 0 : braking ? 1.45 : night ? .64 : .086;
      front.emissiveIntensity = on ? night ? 3.2 : .35 : 0;
      if (reverse) reverse.emissiveIntensity = backing ? 3.6 : 0;
      lights(night,braking,backing);
      if (body.visible) cockpit?.update(steering,speed,night,dt,pose);
    }
    update(0,{},false);
    return { root,body,wheels,spec,cockpit,update,doors,openDoor,
      detail(distance){if(low){shell.visible=distance<65;low.visible=!shell.visible;}},
      reset(){spring.reset();for(const w of wheels){w.arc=w.travel=w.rotor.rotation.x=w.hub.rotation.y=0;}cockpit?.reset();for(const door of doors)if(door)door.rotation.y=0;} };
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

// One mould per detail level, shared by all four wheels and their clones.
// The lathe runs around X. Track width is in half-tyres, radii in tyre radii.
function wheelSurface(T,m,close) {
  const group=new T.Group(), shop=workshop(T,group);
  const rubber=new T.MeshStandardMaterial({color:0x15161a,roughness:.84});
  const axis=new T.Vector3(1,0,0);
  function lathe(material,points) {
    const section=points.map(([x,r])=>new T.Vector2(r,x));
    shop.add(material,new T.LatheGeometry(section,close?48:24).rotateZ(-Math.PI/2));
  }
  const tread=close ? [-.41,0,.41].flatMap(x=>[[x-.049,1],[x-.031,.979],[x+.031,.979],[x+.049,1]]) : [];
  lathe(rubber,[[-.95,.01],[-.98,.83],[-.88,.97],[-.68,1],...tread,
    [.68,1],[.89,.969],[.998,.888],[1,.806],[.966,.735],[.81,.69],[.63,.65],[.63,.01]]);
  lathe(m.rim,[[.67,.70],[.985,.732],[1,.695],[.976,.661],[.77,.643]]);
  lathe(close?m.slat:rubber,[[.695,.576],[.724,.57],[.724,.01]]);
  lathe(m.rim,[[.69,.135],[.936,.18],[.983,.124],[.983,.016]]);
  const count=close?10:5;
  for(let i=0;i<count;i++) {
    const a=2*Math.PI*i/count;
    const q=new T.Quaternion().setFromAxisAngle(axis,a);
    shop.block(m.rim,.91,.39*Math.cos(a),.39*Math.sin(a),.111,.594,close ? .062 : .134,q);
    if(close) {
      shop.block(m.rim,.91,.46*Math.cos(a+.108),.46*Math.sin(a+.108),.099,.423,.04,
        new T.Quaternion().setFromAxisAngle(axis,a+.225));
      shop.block(rubber,.97,.45*Math.cos(a),.45*Math.sin(a),.012,.35,.017,q);
      if (i%2===0) shop.oval(m.trim,.99,.094*Math.cos(a),.094*Math.sin(a),.024,.019,.019);
    }
  }
  if (close) {
    for(let k=0;k<64;k++){
      const a=k*Math.PI/32,rotation=new T.Quaternion().setFromAxisAngle(axis,a);
      shop.block(rubber,0,.996*Math.cos(a),.996*Math.sin(a),1.43,.008,.062,rotation);
    }
    lathe(rubber,[[.981,.1],[1.006,.068],[1.006,.001]]);
    shop.block(m.slat,1.001,.791,.137,.018,.042,.087);
  }
  shop.finish();
  for(const mesh of group.children) mesh.castShadow=true;
  return group;
}
