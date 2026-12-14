import { workshop, profile, loft } from './coachwork.js';
import { buildDriver, ROADSTER_STATION } from './driver.js';
import { surfaceDetail } from './finishes.js';

// Printed dial faces. Keep the two needles separate so speed changes never
// redraw a texture. Positive local Z points down the road, +X is driver's left.
function instrument(T,body,shop,x,metal,leather,needlePaint,speedometer) {
  const c=document.createElement('canvas');
  c.width=c.height=384;
  const d=c.getContext('2d');
  d.translate(192,192);
  const face=d.createRadialGradient(0,0,20,0,0,190);
  face.addColorStop(0,'#1a2631'); face.addColorStop(.8,'#0e1920'); face.addColorStop(1,'#03060a');
  d.fillStyle=face; d.fillRect(-192,-192,384,384);
  d.textAlign='center'; d.textBaseline='middle';
  d.font='bold 27px sans-serif';
  const divisions=speedometer?6:8;
  for(let i=0;i<=divisions*5;i++) {
    const t=-2.35+4.7*i/(divisions*5);
    d.save(); d.rotate(t);
    d.fillStyle=!speedometer && i>=33 ? '#ff6043':'#ecfff7';
    if (i%5===0) {
      d.fillRect(-3,-179,6,26);
      d.translate(0,-126);d.rotate(-t);
      d.fillText(String(i/5*(speedometer?10:1)),0,0);
    } else d.fillRect(-1.5,-179,3,13);
    d.restore();
  }
  d.fillStyle='#ffcb88';d.font='bold 23px sans-serif';
  d.fillText(speedometer?'km/h':'×1000',0,65);
  d.fillStyle='#a4d5ce';d.font='bold 16px sans-serif';
  d.fillText(speedometer?'SPEED':'RPM',0,92);
  const map=new T.CanvasTexture(c);
  map.colorSpace=T.SRGBColorSpace;
  const dial=new T.Mesh(new T.CircleGeometry(.069,64),
    new T.MeshBasicMaterial({map,toneMapped:false}));
  dial.rotation.y=Math.PI;
  dial.position.set(x,1.012,.392);
  body.add(dial);
  shop.add(metal,new T.TorusGeometry(.071,.004,8,48),x,1.012,.392);
  shop.add(leather,new T.TorusGeometry(.077,.006,8,48),x,1.012,.400);
  const axle=new T.Group();
  axle.position.set(x,1.012,.388);
  body.add(axle);
  const pointer=workshop(T,axle);
  pointer.add(needlePaint,profile(T,[[-.012,0,0,.003,.001],[.009,0,0,.0028,.001],[.061,0,0,.0007,.0007]],8));
  pointer.oval(metal,0,0,-.002,.007,.007,.003);
  pointer.finish();
  return axle;
}

function bucketSeat(T,shop,x,saddle,leather,metal,seam) {
  shop.add(saddle,profile(T,[[.587,x,-.32,.19,.23],[.606,x,-.32,.213,.254],
    [.621,x,-.32,.20,.245],[.627,x,-.32,.17,.22]],28));
  const back=[[.58,x,-.588,.21,.095],[.69,x,-.60,.255,.095],[.89,x,-.603,.259,.085],
    [1.046,x,-.613,.262,.087],[1.098,x,-.628,.223,.080],[1.13,x,-.642,.141,.064],
    [1.132,x,-.642,.001,.001]];
  shop.add(leather,profile(T,back,28));
  shop.add(saddle,profile(T,back.map(([y,x,z,w,d])=>[y,x,z+.017,w*.955,d]),28));
  for (const sign of [-1,1]) {
    shop.tube(saddle,[[x+sign*.195,.665,-.428],[x+sign*.20,.86,-.510],
      [x+sign*.211,1.032,-.56],[x+sign*.15,1.08,-.585]],.046,12,10);
    shop.link(metal,[x+sign*.074,1.085,-.64],[x+sign*.074,1.202,-.66],.011);
    shop.tube(seam,[[x+sign*.162,.699,-.404],[x+sign*.17,.89,-.47],
      [x+sign*.166,1.04,-.529],[x+sign*.124,1.086,-.542]],.003);
  }
  for (let i=-3;i<=3;i++) {
    const z=-.564-.005*i*i;
    shop.link(saddle,[x+.041*i,.79,z+.06],[x+.041*i,1.066,z-.026],.023);
  }
  shop.add(saddle,profile(T,[[1.156,x,-.66,.002,.001],[1.164,x,-.66,.126,.055],
    [1.188,x,-.66,.152,.076],[1.283,x,-.686,.144,.071],[1.307,x,-.687,.111,.056],
    [1.318,x,-.687,.001,.001]],24));
  shop.tube(metal,[[x-.212,.86,-.853],[x-.203,1.144,-.85],[x-.15,1.245,-.85],[x,1.292,-.85],
    [x+.15,1.245,-.85],[x+.203,1.144,-.85],[x+.212,.86,-.853]],.024,28,12);
}

function steeringWheel(T,wheel,leather,metal,seam) {
  const shop=workshop(T,wheel);
  shop.add(leather,new T.TorusGeometry(.177,.018,16,96));
  shop.add(seam,new T.TorusGeometry(.164,.0013,6,96),0,0,-.012);
  shop.add(metal,new T.TorusGeometry(.159,.002,6,96));
  shop.add(seam,new T.TorusGeometry(.177,.0186,12,6, .07),0,0,0,1,1,1,
    new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),Math.PI/2-.035));
  for (const angle of [-1.62,1.62,Math.PI]) {
    const rotation=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),angle);
    const spoke=profile(T,[[.036,0,-.016,.031,.009],[.074,0,-.013,.024,.007],
      [.138,0,-.002,.015,.006],[.17,0,.002,.023,.008]],12);
    shop.add(metal,spoke,0,0,0,1,1,1,rotation);
    for(const y of [.083,.106,.127]) {
      const r=.009-(y-.083)*.068;
      shop.oval(leather,-Math.sin(angle)*y,Math.cos(angle)*y,-.019+(y-.083)*.18,r,r,.0018);
    }
  }
  shop.oval(leather,0,0,-.02,.067,.062,.032);
  shop.add(metal,new T.TorusGeometry(.048,.002,8,56),0,0,-.042);
  shop.add(metal,new T.TorusGeometry(.027,.002,8,40),0,0,-.05);
  for (const sign of [-1,1]) shop.link(seam,[sign*.014,.008,-.053],[0,-.010,-.054],.0025);
  shop.finish();
}

export function buildCockpit(T,body,materials,headTemplate) {
  const leather = surfaceDetail(new T.MeshStandardMaterial({color:0x171c22,roughness:.69}),{scale:260,bump:.00012});
  const saddle = surfaceDetail(new T.MeshStandardMaterial({color:0xa76f4a,roughness:.58}),{scale:200,bump:.00016});
  const seam = new T.MeshStandardMaterial({color:0xb48960,roughness:.52});
  const metal = materials.rim;
  const needlePaint=new T.MeshBasicMaterial({color:0xff6138,toneMapped:false});
  const glass = new T.MeshPhysicalMaterial({
    name:"Glazing",transparent:true,opacity:.19,roughness:.06,metalness:.36,color:0x8acfdc,side:T.DoubleSide,depthWrite:false,
  });
  const shop=workshop(T,body);
  const {block,link,oval,tube}=shop;
  for(const side of [-1,1]) {
    bucketSeat(T,shop,side*.34,saddle,leather,metal,seam);
    const door=body.getObjectByName(side>0?'door-left':'door-right');
    const insert=new T.Mesh(new T.BoxGeometry(.03,.13,1.28),saddle);
    insert.position.set(side*.651,.752,-.035).sub(door.position);door.add(insert);
    tube(leather,[[side*.774,.803,.94],[side*.745,1.01,.751],[side*.68,1.29,.43],[side*.64,1.43,.234]],.032);
    tube(metal,[[side*.79,.83,.94],[side*.749,1.01,.782],[side*.692,1.29,.449],[side*.65,1.44,.245]],.009);
    tube(leather,[[side*.025,.925,.68],[side*.19,.927,.69],[side*.53,.925,.72]],.006);
  }
  const arc=(w,y,z)=>Array.from({length:25},(_,i)=>{
    const t=i/12-1;
    return [w*t,y+.018*(1-t*t),z+.087*(1-t*t)];
  });
  const rim=arc(.64,1.43,.234);
  for(const s of [-1,1])oval(leather,s*.64,1.43,.234,.034,.034,.034);
  tube(leather,rim,.033,32,12);
  tube(metal,rim.map(([x,y,z])=>[x,y+.025,z+.016]),.007,32);
  const screen=new T.Mesh(loft(T,[arc(.774,.803,.94),arc(.745,1.01,.751),arc(.68,1.29,.43),rim],false),glass);
  body.add(screen);
  block(leather,0,1.36,.253,.245,.084,.045);
  link(leather,[0,1.447,.32],[0,1.36,.253],.011);
  const mirror=new T.MeshBasicMaterial({color:0xbfcbd0});
  // One panoramic rear pass. Each mirror samples its part of that view,
  // with some overlap. The texture is flipped once by the rear camera.
  const mirrors=[];
  function reflector(shape,x,y,z,start,width) {
    const uv=shape.attributes.uv;
    for(let i=0;i<uv.count;i++) uv.setX(i,start+width*uv.getX(i));
    const mesh=new T.Mesh(shape.rotateY(Math.PI),metal);
    mesh.position.set(x,y,z);
    mirrors.push(mesh);
    if(x===0)body.add(mesh);
    else{
      const door=body.getObjectByName(x>0?'door-left':'door-right');
      mesh.position.sub(door.position);door.add(mesh);
    }
  }
  reflector(new T.PlaneGeometry(.22,.059),0,1.36,.227,.20,.60);
  for(const side of [-1,1]) {
    const face=new T.CircleGeometry(1,36).scale(.094,.046,1);
    reflector(face,side*.924,.915,.407,side>0?0:.69,.31);
  }
  block(leather,0,.543,-.029,1.47,.085,1.19);
  // Leave the actual footwell open below the dashboard.
  block(leather,0,.873,.5,1.47,.064,.25);
  block(saddle,0,.641,-.02,.216,.145,.88);
  block(leather,0,.758,.246,.18,.16,.12);
  for(let i=0;i<5;i++) block(metal,-.012+i*.034,.778,.182,.016,.023,.022);
  oval(leather,0,.87,.646,.782,.119,.272);
  oval(leather,.34,.982,.561,.233,.134,.166);
  for(const x of [.255,.425]){
    shop.add(leather,new T.CylinderGeometry(.078,.08,.134,48).rotateX(Math.PI/2),x,1.012,.468);
  }
  block(saddle,0,.875,.421,1.39,.151,.064);
  block(metal,0,.952,.384,1.38,.006,.012);
  link(seam,[-.664,.944,.387],[.664,.944,.387],.0018);
  for(const x of [-.084,.061,-.53,.635]) {
    oval(leather,x,.892,.382,.052,.052,.011);
    shop.add(metal,new T.TorusGeometry(.051,.004,8,32),x,.892,.378);
    for(let i=-2;i<=2;i++) block(leather,x,.892+i*.014,.37,.09-.006*i*i,.006,.009);
    block(metal,x,.892,.363,.03,.006,.006);
  }
  const speed=instrument(T,body,shop,.255,metal,leather,needlePaint,true);
  const revs=instrument(T,body,shop,.425,metal,leather,needlePaint,false);
  // Pedal surfaces correspond to the driver's left rest, accelerator and
  // brake targets. Their rubber ribs are part of the static cockpit batch.
  for(const [x,z] of [[.46,.625],[.235,.648],[.328,.645]]) {
    block(metal,x,.596,z,.074,.018,.105);
    for(let i=-2;i<=2;i++)block(leather,x,.607,z+i*.018,.060,.005,.006);
    link(metal,[x,.584,z+.04],[x,.72,z+.11],.007);
  }
  shop.finish();
  const column=new T.Group(), wheel=new T.Group();
  column.position.fromArray(ROADSTER_STATION.column);
  column.rotation.x=ROADSTER_STATION.rake;
  body.add(column);
  column.add(wheel);
  steeringWheel(T,wheel,leather,metal,seam);
  let occupant=null,lastView='road';
  function occupy(template){
    const old=occupant;
    old?.root.removeFromParent();
    occupant=template?buildDriver(T,body,column,wheel,template):null;
    occupant?.visibility(lastView);
    return old;
  }
  if(headTemplate)occupy(headTemplate);
  function setView(view) {
    lastView=view;occupant?.visibility(view);
    for (const mesh of mirrors) mesh.material=view==='cockpit'?mirror:metal;
  }
  return {mirror,mirrors,setView,occupy,station:ROADSTER_STATION,column,wheel,speed,
    get arms(){return occupant?.arms??[];},get human(){return occupant;},reset(){occupant?.reset();},
    update(steer,velocity,night,dt=0,pose={}) {
    wheel.rotation.z=steer*3.1;
    occupant?.update(steer,night,dt,{...pose,speed:velocity});
    leather.emissive.setHex(night?0x080c11:0);
    speed.rotation.z=-2.35+4.7*Math.min(1,Math.abs(velocity)*3.6/60);
    // No drivetrain telemetry is available. The left instrument is illustrative.
    revs.rotation.z=-2.35+4.7*Math.min(1,(850+Math.abs(velocity)*400)/8000);
  }};
}
