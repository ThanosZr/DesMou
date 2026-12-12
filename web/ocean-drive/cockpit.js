import { workshop, profile } from './coachwork.js';
import { buildDriver } from './driver.js';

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
  const back=[[.58,x,-.50,.21,.115],[.69,x,-.51,.255,.105],[.89,x,-.568,.259,.095],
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
    const z=-.529-.005*i*i;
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

export function buildCockpit(T,body,materials) {
  const leather = new T.MeshStandardMaterial({color:0x171c22,roughness:.65});
  const saddle = new T.MeshStandardMaterial({color:0x934626,roughness:.57});
  const seam = new T.MeshStandardMaterial({color:0xf0af6c,roughness:.52});
  const metal = materials.rim;
  const needlePaint=new T.MeshBasicMaterial({color:0xff6138,toneMapped:false});
  const glass = new T.MeshPhysicalMaterial({
    transparent:true,opacity:.056,roughness:.1,metalness:.27,color:0x8acfdc,side:T.DoubleSide,depthWrite:false,
  });
  const shop=workshop(T,body);
  const {block,link,oval,tube}=shop;
  for(const side of [-1,1]) {
    bucketSeat(T,shop,side*.34,saddle,leather,metal,seam);
    block(leather,side*.709,.662,-.035,.074,.36,1.52);
    block(saddle,side*.68,.758,-.035,.03,.13,1.44);
    link(metal,[side*.672,.824,.57],[side*.672,.824,-.70],.007);
    link(metal,[side*.77,.84,.83],[side*.67,1.53,.47],.026);
    link(leather,[side*.743,.84,.82],[side*.647,1.53,.46],.023);
    tube(leather,[[side*.025,.925,.68],[side*.19,.927,.69],[side*.53,.925,.72]],.006);
  }
  link(metal,[-.69,1.53,.47],[.69,1.53,.47],.026);
  link(leather,[-.665,1.524,.46],[.665,1.524,.46],.022);
  const screen=new T.Mesh(new T.PlaneGeometry(1.38,.766),glass);
  screen.rotation.x=-.48;
  screen.position.set(0,1.187,.65); body.add(screen);
  block(leather,0,1.46,.42,.245,.084,.045);
  link(leather,[0,1.53,.46],[0,1.46,.422],.011);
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
    body.add(mesh);
  }
  reflector(new T.PlaneGeometry(.22,.059),0,1.46,.395,.20,.60);
  for(const side of [-1,1]) {
    const face=new T.CircleGeometry(1,36).scale(.094,.046,1);
    reflector(face,side*.924,.915,.407,side>0?0:.69,.31);
  }
  block(leather,0,.543,-.029,1.47,.085,1.19);
  block(leather,0,.746,.5,1.47,.295,.25);
  block(saddle,0,.641,-.02,.216,.145,.88);
  block(leather,0,.758,.246,.18,.16,.12);
  for(let i=0;i<5;i++) block(metal,-.012+i*.034,.778,.182,.016,.023,.022);
  oval(leather,0,.87,.646,.782,.119,.272);
  oval(leather,.34,.982,.577,.233,.134,.166);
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
  shop.finish();
  const column=new T.Group(), wheel=new T.Group();
  column.position.set(.34,.99,.238);
  column.rotation.x=.32;
  body.add(column);
  column.add(wheel);
  steeringWheel(T,wheel,leather,metal,seam);
  const occupant=buildDriver(T,body,column,wheel,metal);
  function setView(view) {
    occupant.driver.visible=view==='chase';
    for (const mesh of mirrors) mesh.material=view==='cockpit'?mirror:metal;
  }
  return {mirror,mirrors,setView,arms:occupant.arms,wheel,speed,update(steer,velocity,night) {
    wheel.rotation.z=steer*3.1;
    occupant.update(steer,night);
    leather.emissive.setHex(night?0x080c11:0);
    speed.rotation.z=-2.35+4.7*Math.min(1,Math.abs(velocity)*3.6/60);
    // No drivetrain telemetry is available. The left instrument is illustrative.
    revs.rotation.z=-2.35+4.7*Math.min(1,(850+Math.abs(velocity)*400)/8000);
  }};
}
