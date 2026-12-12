// Roadster interior in vehicle space, metres. The driver looks towards +Z.
export function buildCockpit(T,body,materials,paint) {
  const leather = new T.MeshStandardMaterial({color:0x202129,roughness:.65});
  const saddle = new T.MeshStandardMaterial({color:0x8e482c,roughness:.63});
  const glove = new T.MeshStandardMaterial({color:0x442619,roughness:.66});
  const cuff = new T.MeshStandardMaterial({color:0xe6dcc6,roughness:.84});
  const metal = materials.rim;
  const glow = new T.MeshStandardMaterial({color:0xa2e0d9,emissive:0x62c5b7});
  const glass = new T.MeshPhysicalMaterial({
    transparent:true,opacity:.08,roughness:.1,metalness:.27,color:0x8acfdc,side:T.DoubleSide,depthWrite:false,
  });
  const cube=new T.BoxGeometry(), ball=new T.SphereGeometry(1,16,10);
  function put(parent,g,m,x,y,z) {
    const obj = new T.Mesh(g,m);
    obj.position.set(x,y,z);
    obj.receiveShadow = m!==glass;
    parent.add(obj);
    return obj;
  }
  function block(parent,m,x,y,z,w,h,d) {
    const obj = put(parent,cube,m,x,y,z);
    obj.scale.set(w,h,d);
    return obj;
  }
  function oval(parent,m,x,y,z,w,h,d) {
    const obj = put(parent,ball,m,x,y,z);
    obj.scale.set(w,h,d);
    return obj;
  }
  const cylinder=new T.CylinderGeometry(1,1,1,12), up=new T.Vector3(0,1,0);
  function link(parent,m,a,b,r) {
    const start=new T.Vector3(...a), end=new T.Vector3(...b);
    const mid=start.clone().lerp(end,.5), axis=end.sub(start);
    const obj=put(parent,cylinder,m,mid.x,mid.y,mid.z);
    obj.scale.set(r,axis.length(),r);
    obj.quaternion.setFromUnitVectors(up,axis.normalize());
    return obj;
  }
  for (const side of [-1,1]) {
    const seat=side*.34;
    oval(body,saddle,seat,.92,-.61,.268,.34,.11);
    oval(body,saddle,seat,1.185,-.67,.156,.136,.083);
    block(body,leather,side*.73,.82,-.04,.125,.095,1.66);
    link(body,metal,[side*.77,.84,.83],[side*.67,1.53,.47],.029);
    link(body,leather,[side*.74,.84,.82],[side*.64,1.53,.46],.025);
  }
  link(body,metal,[-.69,1.53,.47],[.69,1.53,.47],.029);
  block(body,glass,0,1.18,.65,1.39,.76,.006).rotation.x=-.48;
  block(body,leather,0,1.46,.42,.245,.084,.045);
  const mirror = new T.MeshBasicMaterial({color:0xbfcbd0});
  block(body,mirror,0,1.46,.395,.22,.059,.006);
  const driver = new T.Group();
  body.add(driver);
  const skin = new T.MeshStandardMaterial({color:0x9b6245});
  const hair = new T.MeshStandardMaterial({color:0x201916,roughness:.93});
  oval(driver,cuff,.34,.951,-.34,.234,.283,.133);
  link(driver,skin,[.34,1.07,-.35],[.34,1.24,-.35],.068);
  oval(driver,skin,.34,1.247,-.327,.095,.135,.11);
  oval(driver,hair,.34,1.294,-.351,.106,.104,.111);
  oval(driver,hair,.34,1.253,-.41,.091,.092,.055);
  for (const side of [-1,1]) {
    link(driver,cuff,[.34+side*.176,1.043,-.313],[.34+side*.31,.754,-.13],.063);
    oval(driver,cuff,.34+side*.173,1.032,-.312,.078,.084,.085);
    oval(driver,skin,.34+side*.094,1.238,-.335,.016,.029,.022);
    oval(driver,leather,.34+side*.043,1.257,-.226,.054,.03,.021);
  }
  block(body,leather,0,.543,-.029,1.47,.085,1.19);
  block(body,leather,0,.746,.5,1.47,.295,.25);
  block(body,saddle,0,.641,-.02,.216,.145,.88);
  block(body,leather,0,.758,.246,.18,.16,.12);
  for (let i=0;i<5;i++) block(body,metal,-.012+i*.034,.778,.182,.016,.023,.022);
  oval(body,leather,0,.895,.65,.789,.148,.286);
  oval(body,leather,.34,.987,.58,.238,.116,.176);
  block(body,saddle,0,.893,.42,1.38,.123,.064);
  block(body,metal,0,.954,.384,1.38,.009,.012);
  block(body,paint,0,.779,1.21,1.48,.06,.65).rotation.x=.057;
  for (const x of [-.084,.061,-.53,.652]) {
    put(body,new T.TorusGeometry(.051,.006,8,24),metal,x,.93,.381);
    for (let i=-2;i<=2;i++) block(body,leather,x,.93+i*.014,.379,.078,.01,.014);
  }
  const needles=[];
  for (const x of [.255,.425]) {
    put(body,new T.TorusGeometry(.071,.006,8,36),metal,x,1.006,.418);
    put(body,new T.CircleGeometry(.069,36),leather,x,1.006,.416).rotation.y=Math.PI;
    for (let i=-5;i<=5;i++) {
      const t=i*.46;
      block(body,glow,x+.058*Math.sin(t),1.006+.058*Math.cos(t),.414,.003,.011,.002).rotation.z=-t;
    }
    const axle=new T.Group();
    axle.position.set(x,1.006,.411);
    body.add(axle);
    block(axle,glow,0,.024,0,.003,.058,.003);
    needles.push(axle);
  }
  for (const side of [-1,1]) {
    block(body,leather,side*.764,.742,-.035,.112,.29,1.51);
    block(body,saddle,side*.696,.81,-.035,.027,.093,1.43);
    link(body,metal,[side*.684,.868,.59],[side*.684,.868,-.71],.008);
  }
  const column=new T.Group(), wheel=new T.Group();
  column.position.set(.34,.99,.238);
  column.rotation.x=.32;
  body.add(column);
  column.add(wheel);
  put(wheel,new T.TorusGeometry(.177,.018,12,56),leather,0,0,0);
  put(wheel,new T.TorusGeometry(.158,.003,6,56),metal,0,0,0);
  block(wheel,glow,0,.178,-.002,.013,.037,.036);
  for (const angle of [-1.46,1.46,Math.PI]) {
    block(wheel,metal,Math.sin(angle)*.1,Math.cos(angle)*.1,.008,.033,.128,.018).rotation.z=-angle;
  }
  oval(wheel,leather,0,0,-.01,.077,.061,.041);
  put(wheel,new T.TorusGeometry(.025,.003,8,24),metal,0,0,-.05);
  // Fingers curl around the moving rim. The forearm pivots at a fixed elbow
  // and follows the wrist, independently of the camera or head motion.
  const arms=[];
  for (const side of [-1,1]) {
    const palm = new T.Group();
    palm.position.set(side*.169,.052,0);
    palm.rotation.z=side*-.31;
    wheel.add(palm);
    oval(palm,glove,side*.016,-.009,-.017,.041,.061,.035);
    for (let i=0;i<4;i++) {
      const y=.035-i*.021;
      oval(palm,glove,side*.007,y,.017,.041-.002*i,.012,.02);
      oval(palm,glove,side*-.019,y,.005,.012,.011,.02);
    }
    oval(palm,glove,-side*.024,.004,-.027,.017,.039,.017).rotation.z=side*.6;
    const arm=put(column,new T.CylinderGeometry(.036,.054,1,16),cuff,0,0,0);
    arms.push({arm,elbow:new T.Vector3(side*.31,-.34,-.275),wrist:new T.Vector3(side*.19,.01,-.025)});
  }
  const point=new T.Vector3(), delta=new T.Vector3();
  return { mirror,driver,update(steer,speed,night) {
    wheel.rotation.z=steer*3.1;
    for (const {arm,elbow,wrist} of arms) {
      point.copy(wrist).applyQuaternion(wheel.quaternion);
      delta.subVectors(point,elbow);
      arm.scale.y=delta.length();
      arm.position.copy(elbow).lerp(point,.5);
      arm.quaternion.setFromUnitVectors(up,delta.normalize());
    }
    leather.emissive.setHex(night ? 0x080c11 : 0);
    glove.emissive.setHex(night ? 0x1e0f08 : 0);
    cuff.emissive.setHex(night ? 0x191714 : 0);
    glow.emissiveIntensity=night ? 1.8 : .48;
    needles[0].rotation.z=-2.3+Math.min(4.6,Math.abs(speed)*.48);
    needles[1].rotation.z=-2.1+Math.min(4.3,Math.abs(speed)*.37);
  }};
}
