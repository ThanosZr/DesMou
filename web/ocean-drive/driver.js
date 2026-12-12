import { profile, workshop } from './coachwork.js';

// The hand is built around the centreline of an 18 mm radius steering rim.
// Local X points towards the outside of the wheel and -Z towards the driver.
// Mirror the whole grip, including the thumb, for the other hand.
const RIM=.177, WRIST=[.018,-.050,-.042];
const UPPER=.315, LOWER=.285;

function drivingGlove(T,materials) {
  const {hide,edge,piping,lining,metal}=materials;
  const hand=new T.Group();
  const {add,tube,oval,finish}=workshop(T,hand);
  add(hide,profile(T,[
    [-.067,.019,-.044,.023,.019],[-.054,.018,-.042,.031,.024],
    [-.035,.015,-.037,.037,.023],[-.012,.013,-.034,.041,.019],
    [.012,.014,-.034,.039,.018],[.033,.017,-.032,.034,.016],
    [.046,.020,-.030,.020,.013],[.048,.020,-.029,.001,.001],
  ],24));
  // Offset individual metacarpals and bend the three phalanges around
  // the far face. The fingertips come back under the rim.
  for (let i=0;i<4;i++) {
    const y=.035-i*.021, reach=[.97,1,.95,.79][i];
    const radius=[.011,.0114,.0106,.0094][i];
    const knuckle=[.032-i*.001,y,-.030];
    const path=[knuckle,[.041,y,-.017],[.038,y,.007],
      [.024,y+.001,.022*reach],[.005,y+.002,.027*reach],
      [-.015*reach,y+.003,.024],[-.025*reach,y+.004,.010]];
    tube(hide,path,radius,15,10);
    oval(hide,...path.at(-1),radius,radius,radius);
    oval(hide,...knuckle,.016,.012,.014);
    tube(edge,[[.019,y,-.048],[.033,y,-.043],[.045,y,-.028],[.051,y,-.009]],.0012,8);
    oval(hide,.022,y,-.046,.012,.010,.008);
    oval(lining,.021,y,-.053,.0052,.0042,.002);
    if(i<3) tube(edge,[[.048,y-.011,-.014],[.043,y-.011,-.036],
      [.028,y-.011,-.048],[.016,y-.011,-.052]],.0009,7);
    for(let k=0;k<3;k++) oval(edge,.008-k*.006,y,-.052,.0015,.0015,.0013);
  }
  // Opposable thumb rests along the inner lip, clear of the index finger.
  tube(hide,[[-.006,-.025,-.039],[-.022,-.005,-.037],[-.029,.022,-.030],
    [-.031,.042,-.015],[-.028,.051,-.002]],.0145,16,12);
  oval(hide,-.028,.051,-.002,.014,.015,.014);
  tube(edge,[[-.012,-.032,-.050],[-.022,-.012,-.051],[-.029,.014,-.044],[-.033,.038,-.030]],.0014);
  tube(piping,[[.046,-.030,-.049],[.032,-.033,-.056],[.012,-.036,-.060],[-.010,-.028,-.053]],.0012);
  add(edge,profile(T,[[-.065,.019,-.044,.033,.026],[-.060,.019,-.043,.035,.027],
    [-.046,.018,-.041,.035,.027],[-.044,.018,-.041,.033,.025]]));
  oval(metal,.025,-.054,-.070,.005,.005,.002);
  finish();
  return hand;
}

function sleeve(T,materials,forearm) {
  const {cloth,cuff,piping,edge}=materials;
  const group=new T.Group();
  const {add,oval,finish}=workshop(T,group);
  const rows=forearm ? [[-.02,.044],[.025,.058],[.057,.059],[.085,.054],[.096,.056],
    [.103,.052],[.118,.055],[.141,.049],[.198,.043],[.206,.047],[.215,.041],[.238,.039]]
    : [[-.01,.064],[.05,.076],[.15,.064],[.215,.059],[.230,.062],[.240,.055],[.283,.06],[UPPER,.055]];
  add(cloth,profile(T,rows.map(([y,w])=>[y,0,0,w,w*.93])));
  if (forearm) {
    add(cuff,profile(T,[[.220,0,0,.044,.042],[.225,0,0,.046,.044],
      [.245,0,0,.044,.041],[.251,0,0,.041,.040],[.252,0,0,.034,.034]]));
    add(piping,profile(T,[[.239,0,0,.045,.043],[.242,0,0,.045,.043]]));
    oval(edge,0,.263,0,.035,.042,.034);
  } else oval(cloth,0,UPPER,0,.056,.055,.056);
  finish();
  return group;
}

function occupant(T,m) {
  const driver=new T.Group(), head=new T.Group();
  const {cloth,cuff,skin,hair,lining,metal}=m;
  const suit=workshop(T,driver);
  suit.add(cloth,profile(T,[[.66,.34,-.38,.165,.117],[.908,.34,-.35,.181,.113],
    [1.01,.34,-.33,.217,.132],[1.062,.34,-.327,.211,.116],
    [1.106,.34,-.335,.15,.1],[1.126,.34,-.33,.076,.073]]));
  suit.link(skin,[.34,1.08,-.344],[.34,1.226,-.325],.062);
  suit.add(cuff,profile(T,[[1.086,.34,-.328,.115,.1],[1.138,.34,-.33,.085,.081],
    [1.146,.34,-.33,.068,.07]]));
  for (const sign of [-1,1]) suit.oval(cloth,.34+sign*.17,1.037,-.313,.079,.075,.079);
  suit.finish();
  head.position.set(.34,1.255,-.328);
  driver.add(head);
  const face=workshop(T,head);
  face.add(skin,profile(T,[[-.109,0,.061,.012,.023],[-.093,0,.036,.055,.062],
    [-.066,0,.011,.078,.084],[-.022,0,0,.093,.106],[.035,0,0,.094,.102],
    [.088,0,-.008,.078,.078],[.115,0,-.01,.02,.025]]));
  face.oval(skin,0,-.017,.1,.015,.027,.02);
  face.oval(hair,0,.052,-.015,.104,.09,.118);
  face.oval(hair,0,.006,-.061,.088,.077,.066);
  for (let i=-4;i<=4;i++) {
    const x=i*.019;
    face.tube(hair,[[x,.067,.079-Math.abs(x)*.28],[x-.01,.113-Math.abs(x)*.57,.026],
      [x-.005,.113-Math.abs(x)*.6,-.044],[x,.063-Math.abs(x)*.42,-.084]],.024,9);
  }
  for(const sign of [-1,1]) {
    face.oval(skin,sign*.091,-.012,-.006,.015,.029,.019);
    face.oval(hair,sign*.085,.027,.017,.013,.043,.030);
    face.oval(lining,sign*.045,.005,.096,.043,.027,.012);
    face.link(metal,[sign*.084,.014,.095],[sign*.096,.017,-.019],.003);
  }
  face.link(metal,[-.011,.008,.102],[.011,.008,.102],.003);
  face.finish();
  return {driver,head};
}

export function buildDriver(T,body,column,wheel,metal) {
  const finish=(color,roughness)=>new T.MeshStandardMaterial({color,roughness});
  const m={metal,cloth:finish(0x243b51,.85),cuff:finish(0x537186,.79),
    hide:finish(0x8c4020,.52),edge:finish(0x532c20,.61),lining:finish(0x19191c,.39),
    piping:finish(0xe4b67c,.61),skin:finish(0xac6e51,.8),hair:finish(0x251d1a,.95)};
  const {driver,head}=occupant(T,m);
  const glove=drivingGlove(T,m), arm=sleeve(T,m,false), sleeveEnd=sleeve(T,m,true);
  body.add(driver);
  const arms=[];
  for(const side of [-1,1]) {
    const grip=new T.Group(), hand=glove.clone(), upper=arm.clone(), lower=sleeveEnd.clone();
    hand.scale.x=side;
    grip.rotation.z=side*.165;
    hand.position.x=side*RIM;
    grip.add(hand);
    wheel.add(grip);
    body.add(upper,lower);
    const anchor=new T.Vector3(...WRIST);
    anchor.x=side*(RIM+anchor.x);
    anchor.applyQuaternion(grip.quaternion);
    const shoulder=new T.Vector3(.34+side*.176,1.048,-.313);
    arms.push({side,upper,lower,grip,hand,anchor,shoulder,elbow:new T.Vector3(),wrist:new T.Vector3()});
  }
  const axis=new T.Vector3(), bend=new T.Vector3(), up=new T.Vector3(0,1,0);
  function pose(segment,a,b) {
    segment.position.copy(a);
    segment.quaternion.setFromUnitVectors(up,bend.subVectors(b,a).normalize());
  }
  function update(steer,night) {
    // Two-link inverse kinematics in sprung body coordinates. The elbow
    // stays on the outboard, downward side of the shoulder-to-wrist axis.
    for(const {side,upper,lower,anchor,shoulder,wrist,elbow} of arms) {
      wrist.copy(anchor).applyQuaternion(wheel.quaternion).applyQuaternion(column.quaternion).add(column.position);
      const distance=axis.subVectors(wrist,shoulder).length();
      axis.normalize();
      const along=(UPPER*UPPER-LOWER*LOWER+distance*distance)/(2*distance);
      bend.set(side*.48,-1,-.15);
      bend.addScaledVector(axis,-bend.dot(axis)).normalize();
      elbow.copy(shoulder).addScaledVector(axis,along).addScaledVector(bend,Math.sqrt(Math.max(0,UPPER*UPPER-along*along)));
      pose(upper,shoulder,elbow);
      pose(lower,elbow,wrist);
    }
    head.rotation.y=-steer*.52;
    head.rotation.z=steer*.13;
    m.hide.emissive.setHex(night?0x30170c:0);
    m.cloth.emissive.setHex(night?0x081321:0);
  }
  return {driver,arms,update};
}
