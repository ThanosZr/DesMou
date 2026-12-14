import { portrait, eyePair, sunglasses } from './portrait.js';
import { profile, workshop } from './coachwork.js';
import { fitGrip, drivingHand, WRIST } from './hands.js';
import { surfaceDetail } from './finishes.js';

// Metre-scale rig with a reviewed CC0 anatomical head. Clothing shares one skeleton; palms and
// shoes attach to its wrists and ankles. Geometry is compiled only at init.
export const HUMAN=Object.freeze({upperArm:.315,forearm:.285,thigh:.43,shin:.42,rim:.177});

const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t);};
export function sections(rows,steps=3) {
  const out=[];
  for(let i=0;i<rows.length-1;i++)for(let j=0;j<steps;j++) {
    const t=j/steps,a=rows[i],b=rows[i+1],before=rows[Math.max(0,i-1)],after=rows[Math.min(rows.length-1,i+2)],dy=b[0]-a[0];
    out.push(a.map((v,k)=>{
      if(k===0)return v+dy*t;
      const m0=(b[k]-before[k])/(b[0]-before[0]),m1=(after[k]-a[k])/(after[0]-a[0]);
      const value=(2*t**3-3*t*t+1)*v+(t**3-2*t*t+t)*dy*m0+(-2*t**3+3*t*t)*b[k]+(t**3-t*t)*dy*m1;
      return k>=3?Math.max(.0005,value):value;
    }));
  }
  return [...out,rows.at(-1)];
}
function skinPart(T,root,skeleton,group,weights) {
  const result=[];
  for(const mesh of group.children) {
    const g=mesh.geometry,p=g.attributes.position,indices=[],values=[];
    for(let i=0;i<p.count;i++) {
      const pairs=weights(p.getX(i),p.getY(i),p.getZ(i));
      for(let j=0;j<4;j++){indices.push(pairs[j]?.[0]??0);values.push(pairs[j]?.[1]??0);}
    }
    g.setAttribute('skinIndex',new T.Uint16BufferAttribute(indices,4));
    g.setAttribute('skinWeight',new T.Float32BufferAttribute(values,4));
    const skinned=new T.SkinnedMesh(g,mesh.material);skinned.name=group.name;
    skinned.castShadow=skinned.receiveShadow=true;
    // One near-field character: avoid a CPU skin of all vertices per frame
    // just for bounds, while retaining every limb in every external view.
    skinned.frustumCulled=false;root.add(skinned);skinned.bind(skeleton,new T.Matrix4());result.push(skinned);
  }
  root.userData.authoredParts=(root.userData.authoredParts||0)+(group.userData.authoredParts||0);
  return result;
}
function headModel(T,template,m) {
  if(!template?.userData.eyes)throw Error('The reviewed anatomical head is required');
  const root=template.clone(true);root.name='head';
  for(const name of ['jacket','trousers','hand-form'])root.getObjectByName(name).removeFromParent();
  const face=root.getObjectByName('anatomical-head');face.geometry=face.geometry.clone();
  portrait(T,face,root,template.userData.eyes);
  root.eyes=eyePair(T,root,template.userData.eyes);
  return root;
}

export function buildHuman(T,headTemplate,appearance={}) {
  const root=new T.Group();root.name='articulated-driver';
  const mat=(name,color,roughness=.8)=>new T.MeshStandardMaterial({name,color,roughness});
  const m={skin:mat('Skin',0xcda58f,.68),
    eye:mat('Eye white',0xcfc6b3,.25),iris:mat('Iris',0x4b6154,.34),pupil:mat('Pupil',0x13181a,.2),
    cloth:mat('Cotton jacket',0x283739,.93),cuff:mat('Ribbed cuffs',0x192524,.97),pants:mat('Trousers',0x303338,.95),
    hide:mat('Leather glove',0x442f25,.57),edge:mat('Leather seams',0x201916,.7),lining:mat('Glove lining',0x211c1b,.8),
    piping:mat('Stitch',0xb58a5b,.78),metal:mat('Zip and buttons',0x8d959b,.35),shoe:mat('Shoes',0x352c28,.68),sole:mat('Rubber soles',0x181b1e,.95)};
  m.metal.metalness=.65;
  m.cloth=new T.MeshPhysicalMaterial({name:'Cotton jacket',color:appearance.jacket??0x283739,
    roughness:.91,sheen:.5,sheenRoughness:.85,sheenColor:0xd9d3c3});
  surfaceDetail(m.cloth,{scale:350,bump:.00009,variation:.08});
  m.pants.color.setHex(appearance.pants??0x303338);
  if(appearance.trim!==undefined)m.cuff.color.setHex(appearance.trim);
  const grain=new Uint8Array(128*128);
  for(let i=0;i<grain.length;i++)grain[i]=118+((i*17713^(i>>3)*7919)%43)+((i+(i>>7))%4===0?37:0);
  const weave=new T.DataTexture(grain,128,128,T.RedFormat);
  weave.wrapS=weave.wrapT=T.RepeatWrapping;weave.generateMipmaps=true;
  weave.minFilter=T.LinearMipmapLinearFilter;weave.magFilter=T.LinearFilter;weave.needsUpdate=true;
  for(const mat of [m.cloth,m.pants]){mat.bumpMap=weave;mat.bumpScale=.00007;mat.side=T.DoubleSide;mat.vertexColors=true;}

  const bones=[],ids={},bone=(name,parent,position,rotation=0)=>{
    const b=new T.Bone();b.name=name;b.position.set(...position);b.rotation.z=rotation;
    (parent??root).add(b);ids[name]=bones.length;bones.push(b);return b;
  };
  const hips=bone('pelvis',null,[0,.96,0]),spine=bone('lumbar',hips,[0,.10,0]);
  const chest=bone('chest',spine,[0,.205,.018]),neck=bone('neck',chest,[0,.126,.004]);
  const head=bone('head',neck,[0,.102,0]),arms=[],legs=[];
  for(const side of [-1,1]) {
    const prefix=side>0?'left':'right',collar=bone(prefix+'-clavicle',chest,[side*.08,.043,0]);
    const upper=bone(prefix+'-upper-arm',collar,[side*.102,.009,.005],Math.PI);
    const lower=bone(prefix+'-forearm',upper,[0,HUMAN.upperArm,0]);
    const hand=bone(prefix+'-wrist',lower,[0,HUMAN.forearm,0]);
    arms.push({side,collar,upperBone:upper,lowerBone:lower,handBone:hand,
      shoulder:new T.Vector3(),elbow:new T.Vector3(),wrist:new T.Vector3(),upper:new T.Group(),lower:new T.Group(),
      gripQ:new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),side*.165),targetQ:new T.Quaternion()});
    const thigh=bone(prefix+'-thigh',hips,[side*.086,-.013,0],Math.PI);
    const shin=bone(prefix+'-shin',thigh,[0,HUMAN.thigh,0]);
    const ankle=bone(prefix+'-ankle',shin,[0,HUMAN.shin,0]);
    legs.push({side,thigh,shin,ankle,hip:new T.Vector3(),knee:new T.Vector3(),foot:new T.Vector3()});
  }
  const index=b=>ids[b.name];
  for(const arm of arms)drivingHand(T,headTemplate,arm,bone,index);
  root.updateMatrixWorld(true);
  const skeleton=new T.Skeleton(bones);
  m.skin.map=headTemplate.getObjectByName("anatomical-head").material.map;
  m.skin.color.setHex(0xe4c6b3);m.skin.vertexColors=true;
  for(const arm of arms)arm.surface=arm.bindHand(root,skeleton,m.skin);
  function skinned(name,build,weights) {
    const group=new T.Group();group.name=name;const s=workshop(T,group);
    build(s);s.finish();skinPart(T,root,skeleton,group,weights);
  }
  const pair=(a,b,t)=>[[index(a),1-t],[index(b),t]];
  // The cut panels have a common bind surface, including clavicle and axilla loops.
  for(const name of ['jacket','trousers']){
    const source=headTemplate.getObjectByName(name).geometry,used=[...new Set(source.index.array)];
    const remap=new Map(used.map((id,i)=>[id,i])),g=new T.BufferGeometry();
    for(const [from,to] of [['position','position'],['_bones','skinIndex'],['_weights4','skinWeight']]){
      const attr=source.attributes[from],copy=new attr.array.constructor(used.length*attr.itemSize);
      used.forEach((v,i)=>copy.set(attr.array.subarray(v*attr.itemSize,(v+1)*attr.itemSize),i*attr.itemSize));
      g.setAttribute(to,new T.BufferAttribute(copy,attr.itemSize));
    }
    g.setIndex(Array.from(source.index.array,i=>remap.get(i)));
    const uv=[],a=g.attributes.position;
    for(let i=0;i<a.count;i++)uv.push((a.getX(i)+.51*a.getZ(i))*6,a.getY(i)*6);
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    const colors=[];
    for(let i=0;i<a.count;i++){
      const x=a.getX(i),y=a.getY(i),z=a.getZ(i),ax=Math.abs(x);
      const shade=1-.33*Math.exp(-((ax-.154)**2/.0006+(y-1.23)**2/.004))-.17*smooth((.04-z)/.105);
      const v=shade*(.989+.006*Math.sin(43*y+17*x+Math.sin(z*61))+.005*Math.sin(x*92+z*104+y*22));
      colors.push(v,v,v);
    }
    g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.computeVertexNormals();
    const mesh=new T.SkinnedMesh(g,name==='jacket'?m.cloth:m.pants);
    mesh.name=name;mesh.frustumCulled=false;root.add(mesh);mesh.bind(skeleton,new T.Matrix4());
  }
  const tape=mat('Zip tape',0x172221),thread=mat('Topstitch',0x667065),brass=mat('Antique brass',0x967144,.43);
  brass.metalness=.55;
  const torsoWeight=(x,y)=>y<1.10?pair(hips,spine,smooth((y-.99)/.13)):pair(spine,chest,smooth((y-1.10)/.18));
  skinned('ribbing',s=>{
    s.add(m.cuff,profile(T,sections([[.981,0,.012,.159,.119],[.99,0,.012,.169,.124],[1.019,0,.012,.166,.123],[1.024,0,.012,.16,.12]],3),48));
    s.add(m.cuff,profile(T,sections([[1.32,0,.016,.111,.090],[1.362,0,.019,.099,.085],
      [1.393,0,.019,.085,.078],[1.401,0,.019,.078,.073],[1.402,0,.019,.06,.053]],3),48));
    const zipper=[[0,.987,.138],[0,1.05,.14],[.001,1.125,.144],[0,1.185,.147],
      [-.001,1.25,.141],[0,1.291,.127],[0,1.328,.109],[0,1.367,.106],[0,1.394,.096]];
    s.tube(tape,zipper,.0068,80,10);
    s.tube(brass,zipper.map(([x,y,z])=>[x,y,z+.006]),.0017,80,8);
    s.add(brass,new T.BoxGeometry(.008,.023,.003),.003,1.364,.116);
    for(const side of [-1,1]){
      const pocket=[[side*.072,1.05,.136],[side*.099,1.086,.126],[side*.138,1.145,.111]];
      s.tube(tape,pocket,.0034,14);s.tube(thread,pocket.map(([x,y,z])=>[x,y+.004,z+.001]),.00075);
      s.tube(tape,[[side*.049,1.242,.144],[side*.097,1.243,.143],[side*.146,1.251,.125]],.0023);
    }
  },torsoWeight);
  const headGroup=headModel(T,headTemplate,m);head.add(headGroup);
  if(appearance.glasses)sunglasses(T,headGroup);
  const surface=headGroup.getObjectByName('anatomical-head');
  const headSource=new T.Group();headSource.name='head-skin';surface.removeFromParent();
  surface.geometry.morphAttributes.position[0].applyMatrix4(head.matrixWorld);
  surface.geometry.applyMatrix4(head.matrixWorld);headSource.add(surface);
  const headSkin=skinPart(T,root,skeleton,headSource,(x,y)=>y<1.416?pair(chest,neck,smooth((y-1.354)/.062)):pair(neck,head,smooth((y-1.416)/.045)));
  for(const a of arms) {
    const {upperBone:upper,lowerBone:lower,handBone,side}=a;
    const cuff=new T.Mesh(profile(T,sections([[.222,0,0,.048,.048],[.249,0,0,.052,.050],
      [.282,0,0,.038,.038],[.29,0,0,.036,.036]],3),32),m.cuff);
    cuff.position.x=-side*.007;lower.add(cuff);
    const rib=new T.Mesh(new T.CylinderGeometry(.036,.034,.052,36),m.cuff);
    rib.rotation.x=Math.PI/2;rib.position.z=-.006;handBone.add(rib);
    root.add(a.upper,a.lower);
  }
  for(const l of legs) {
    const {thigh,shin,ankle,side}=l;
    const shoe=new T.Group();shoe.name=side>0?'left-shoe':'right-shoe';const s=workshop(T,shoe);
    const leather=mat('Suede',0x453531,.86),welt=mat('Welt',0x96836a,.86);
    s.add(leather,profile(T,sections([[-.055,0,.068,.052,.143],[-.032,0,.068,.054,.143],
      [-.012,0,.065,.052,.131],[.008,0,.017,.05,.083],[.028,0,-.006,.046,.066],
      [.057,0,-.01,.047,.061],[.064,0,-.01,.041,.054],[.065,0,-.01,.023,.034]],3),40));
    s.add(m.sole,profile(T,sections([[-.066,0,.068,.001,.001],[-.065,0,.068,.053,.141],
      [-.060,0,.068,.057,.147],[-.048,0,.068,.057,.147]],2),40));
    s.add(welt,profile(T,[[-.055,0,.068,.057,.148],[-.047,0,.068,.057,.148],[-.043,0,.068,.053,.144]],40));
    for(let i=0;i<5;i++)for(const d of [-1,1]){
      const y=.051-i*.009,z=.044+i*.016;
      s.link(m.cuff,[.026*d,y,z],[-.026*d,y-.005,z+.015],.0028);
      s.oval(m.metal,.027*d,y,z,.004,.002,.004);
    }
    s.finish();ankle.add(shoe);l.shoe=shoe;
    l.toe=new T.Object3D();l.toe.position.set(0,-.065,.209);ankle.add(l.toe);
  }
  root.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
  root.userData.human={version:2,bones:bones.length,fingers:10,feet:2};
  const axis=new T.Vector3(),bend=new T.Vector3(),up=new T.Vector3(0,1,0),q=new T.Quaternion();
  const matrix=new T.Matrix4(),parentInverse=new T.Matrix4(),one=new T.Vector3(1,1,1),axisX=new T.Vector3(1,0,0);
  const bodyPoint=(object,out)=>{object.getWorldPosition(out);return root.worldToLocal(out);};
  function place(object,position,rotation) {
    root.updateWorldMatrix(true,false);object.parent.updateWorldMatrix(true,false);
    matrix.compose(position,rotation,one).premultiply(root.matrixWorld);
    parentInverse.copy(object.parent.matrixWorld).invert();matrix.premultiply(parentInverse);
    matrix.decompose(object.position,object.quaternion,object.scale);object.updateWorldMatrix(false,true);
  }
  function solve(a,b,c,upper,lower,pole) {
    const distance=axis.subVectors(c,a).length();axis.normalize();
    const safe=clamp(distance,Math.abs(upper-lower)+.0001,upper+lower-.0001);
    const along=(upper*upper-lower*lower+safe*safe)/(2*safe);
    bend.copy(pole).addScaledVector(axis,-pole.dot(axis));
    if(bend.lengthSq()<1e-8)bend.set(1,0,0).addScaledVector(axis,-axis.x);
    bend.normalize();b.copy(a).addScaledVector(axis,along).addScaledVector(bend,Math.sqrt(Math.max(0,upper*upper-along*along)));
    return distance<=upper+lower;
  }
  const down=up.clone().negate(),bindDown=new T.Quaternion(0,0,1,0);
  function segment(object,a,b){q.setFromUnitVectors(down,axis.subVectors(b,a).normalize()).multiply(bindDown);place(object,a,q);}
  const tilt={forward:0,side:0},previous={speed:0},pole=new T.Vector3(),collarPoint=new T.Vector3(),reachVector=new T.Vector3();
  const velocity={forward:0,side:0};
  let brakeMix=0,clock=0;
  function expression(steer){
    const cycle=clock%4.15,blink=smooth((cycle-1.86)/.076)*smooth((2.06-cycle)/.105);
    headSkin[0].morphTargetInfluences[0]=blink;
    for(const eye of headGroup.eyes){
      eye.rotation.set(-.027+.016*Math.sin(clock*1.72),-steer*.4+.036*Math.sin(clock*.91),0);
      eye.scale.y=1-.96*blink;
    }
  }
  // Independent human articulation. All distances in metres, all joint inputs in radians.
  const neutral=bones.map(b=>({p:b.position.clone(),q:b.quaternion.clone()}));
  function finish(){root.updateWorldMatrix(true,true);skeleton.update();}
  function resetPose(){
    bones.forEach((b,i)=>{b.position.copy(neutral[i].p);b.quaternion.copy(neutral[i].q);});
    expression(0);
    hips.position.set(0,.928,0);
    for(const a of arms){
      a.upperBone.rotation.z=Math.PI+a.side*.127;a.lowerBone.rotation.x=-.14;
      a.handBone.rotation.set(-Math.PI/2,0,Math.PI);a.hand.grasp(0,true);
      if(a.fitted)a.surface.morphTargetInfluences.fill(0);
    }
    for(const l of legs)l.ankle.rotation.z=Math.PI;
  }
  function stand(){resetPose();finish();}
  const constraints={
    pelvis:[1.2,1.3,1.2],lumbar:[.65,.45,.4],chest:[.6,.68,.38],neck:[.6,.68,.4],head:[.45,.75,.35],
    clavicle:[.3,.24,.34],'upper-arm':[2.6,1.4,1.7],forearm:[2.48,1.35,.12],wrist:[1.18,.54,.88],
    thigh:[2.1,.65,.76],shin:[2.55,.09,.08],ankle:[.78,.3,.34],digit:[1.4,.33,.32],
  };
  function pose({joints={},grip={},look=[0,0],blink=0,breath=0}={}){
    resetPose();
    for(const a of arms){
      const amount=grip[a.side>0?'left':'right']??0;
      a.digits.forEach((chain,i)=>{const u=clamp(Array.isArray(amount)?amount[i]??0:amount,0,1);
        for(const part of chain)part.joint.rotation.set(0,0,0);
        if(u>0){
          const prior=new T.Quaternion(),abs=new T.Quaternion();
          for(const part of chain){abs.identity().slerp(part.rot,u);
            part.joint.quaternion.copy(prior).invert().multiply(abs);prior.copy(abs);}
        }
      });
    }
    for(const [name,xyz] of Object.entries(joints)){
      const b=bones[ids[name]],k=name.replace(/^(left|right)-/,'');
      const limit=constraints[k.startsWith('hand-')?'digit':k];
      if(!b||!limit||!Array.isArray(xyz)||xyz.length!==3||!xyz.every(Number.isFinite))throw Error('Invalid pose joint '+name);
      const angles=xyz.map((v,i)=>clamp(v,-limit[i],limit[i]));
      b.quaternion.multiply(q.setFromEuler(new T.Euler(...angles,'YXZ')));
    }
    chest.rotation.x+=.014*clamp(breath,-1,1);
    headSkin[0].morphTargetInfluences[0]=clamp(blink,0,1);
    for(const eye of headGroup.eyes){
      eye.rotation.set(clamp(look[1],-.32,.38),clamp(look[0],-.48,.48),0);
      eye.scale.y=1-.96*clamp(blink,0,1);
    }
    finish();
  }
  function targetLeg(l,x,y,z,pitch=0){
    bodyPoint(l.thigh,l.hip);l.foot.set(x,y,z);
    l.reachable=solve(l.hip,l.knee,l.foot,HUMAN.thigh,HUMAN.shin,pole.set(l.side*.10,1,.05));
    if(!l.reachable)throw Error('Foot outside reach');
    segment(l.thigh,l.hip,l.knee);segment(l.shin,l.knee,l.foot);
    q.setFromAxisAngle(axisX,pitch);place(l.ankle,l.foot,q);
  }
  // One stride per cycle. The ankle moves back in the local frame at the speed of
  // the root during stance. During swing it accelerates and lifts clear of the floor.
  function walk(cycles,stride=.84){
    resetPose();stride=clamp(stride,.12,.94);
    const phase=2*Math.PI*cycles;
    hips.position.set(.017*Math.sin(phase),.883-.012*Math.cos(2*phase),0);
    chest.rotation.y=.095*Math.cos(phase);head.rotation.y=-chest.rotation.y;
    for(const a of arms){
      a.upperBone.rotation.x=-.33*a.side*Math.cos(phase);
      a.lowerBone.rotation.x=-.24;
    }
    finish();
    for(const l of legs){
      const u=((cycles+(l.side>0?0:.5))%1+1)%1;
      const swing=Math.max(0,2*u-1);
      const z=stride*(.25-u+smooth(swing));
      targetLeg(l,l.side*.094,.066+.081*Math.sin(Math.PI*swing)**2,z);
    }
    finish();
  }
  // Generic chair, separate from the driver. Keep both soles planted throughout.
  function sit(fraction=1,height=.445,time=0,phase=0){
    resetPose();const t=smooth(fraction),lean=.36*Math.sin(Math.PI*t);
    hips.position.set(0,.927+(clamp(height,.37,.52)+.102-.927)*t,-.385*t);
    spine.rotation.x=lean;neck.rotation.x=-.64*lean;

    finish();
    for(const l of legs)targetLeg(l,l.side*.107,.066,.005);
    for(const a of arms)reach(a.side,[a.side*(.251-.105*t),1.005-.286*t,-.048+.036*t]);
    // Restrained seated conversation: anchored soles/hips, separate head and wrist targets.
    if(t===1){
      chest.rotation.x=.014*Math.sin(time*1.35+phase);
      head.rotation.y=.12*Math.sin(time*.49+phase);head.rotation.x=.025*Math.sin(time*.81+phase);
      clock=time+phase;expression(0);
      const gesture=.5+.5*Math.sin(time*.64+phase);
      reach(1,[.19,.73+.075*gesture,.014+.075*gesture]);
    }
    finish();
  }
  function reach(side,target){
    const a=arms.find(j=>j.side===side);
    if(!a||target.length!==3||!target.every(Number.isFinite))throw Error('Invalid hand target');
    bodyPoint(a.upperBone,a.shoulder);a.wrist.fromArray(target);
    const d=a.wrist.distanceTo(a.shoulder);if(d>.599||d<.062)return false;
    solve(a.shoulder,a.elbow,a.wrist,HUMAN.upperArm,HUMAN.forearm,pole.set(side*.48,-1,-.15));
    segment(a.upperBone,a.shoulder,a.elbow);segment(a.lowerBone,a.elbow,a.wrist);
    finish();return true;
  }

  function drive(column,wheel,steer,night,dt,pose,station) {
    clock+=Math.max(0,dt);expression(steer);
    const acceleration=dt>0?clamp(((pose.speed??0)-previous.speed)/dt,-7,7):0;previous.speed=pose.speed??0;

    const forward=clamp(-(pose.physics?.longitudinal??acceleration)*.007+(pose.braking?.028:0),-.035,.065);
    const lateral=clamp(pose.physics?.lateral!==undefined?
      -pose.physics.lateral*.008:-steer*Math.abs(pose.speed??0)*.009,-.045,.045);
    // Seat-supported, critically damped two-axis rotation. Closed form for a held input.
    for(const key of ['forward','side']){
      const target=key==='forward'?forward:lateral;
      if(dt<=0){tilt[key]=target;velocity[key]=0;continue;}
      const delta=tilt[key]-target,w=key==='forward'?15:11,decay=Math.exp(-w*dt);
      const c=velocity[key]+delta*w;
      tilt[key]=target+(delta+c*dt)*decay;velocity[key]=(velocity[key]-w*c*dt)*decay;
    }
    hips.position.fromArray(station.hips);hips.rotation.set(0,0,0);
    spine.rotation.set(-.10+tilt.forward,0,tilt.side);chest.rotation.set(tilt.forward*.35+.007*Math.sin(clock*1.42),steer*.045,tilt.side*.25);
    neck.rotation.set(.10-tilt.forward*.3,-steer*.30,steer*.06);head.rotation.set(-.043,-steer*.20,0);
    for(const a of arms){a.collar.position.set(a.side*.08,.043,0);a.collar.rotation.set(0,0,-a.side*clamp(Math.abs(steer)*.08,0,.03));}
    root.updateWorldMatrix(true,true);column.updateWorldMatrix(true,true);
    for(const a of arms) {
      const pressure=clamp(Math.abs(steer)*1.8+(pose.braking?.35:0),0,1);
      a.hand.grasp(pressure);
      bodyPoint(a.upperBone,a.shoulder);
      const targetQ=a.targetQ.copy(column.quaternion).multiply(wheel.quaternion).multiply(a.gripQ);
      a.wrist.set(a.side*(HUMAN.rim+WRIST[0]),WRIST[1],WRIST[2]).applyQuaternion(targetQ).add(column.position);
      // Scapular protraction gives the raised hand reach while keeping bone lengths fixed.
      const extra=Math.max(0,a.wrist.distanceTo(a.shoulder)-.589);
      if(extra>0){bodyPoint(a.collar,collarPoint);reachVector.subVectors(a.wrist,a.shoulder).normalize().multiplyScalar(Math.min(extra,.032));
        collarPoint.add(reachVector);root.localToWorld(collarPoint);a.collar.parent.worldToLocal(collarPoint);
        a.collar.position.copy(collarPoint);a.collar.updateWorldMatrix(false,true);bodyPoint(a.upperBone,a.shoulder);}
      a.reachable=solve(a.shoulder,a.elbow,a.wrist,HUMAN.upperArm,HUMAN.forearm,pole.set(a.side*.48,-1,-.15));
      segment(a.upperBone,a.shoulder,a.elbow);segment(a.lowerBone,a.elbow,a.wrist);place(a.handBone,a.wrist,targetQ);
      fitGrip(T,a,wheel,HUMAN.rim,pressure);
      segment(a.upper,a.shoulder,a.elbow);segment(a.lower,a.elbow,a.wrist);
    }
    brakeMix+=((pose.braking?1:0)-brakeMix)*(dt>0?1-Math.exp(-dt*18):1);
    for(const l of legs) {
      bodyPoint(l.thigh,l.hip);const brake=l.side<0?brakeMix:0;
      const pitch=l.side<0?.035+.030*brake:0;
      const height=station.sole+.065*Math.cos(pitch)+.209*Math.sin(pitch)+.018*Math.sin(brake*Math.PI);
      const from=l.side>0?station.rest:station.accelerator;
      l.foot.set(from[0]+(station.brake[0]-from[0])*brake,height,from[1]+(station.brake[1]-from[1])*brake);
      l.reachable=solve(l.hip,l.knee,l.foot,HUMAN.thigh,HUMAN.shin,pole.set(l.side*.10,1,.05));
      segment(l.thigh,l.hip,l.knee);segment(l.shin,l.knee,l.foot);
      q.setFromAxisAngle(axisX,pitch);place(l.ankle,l.foot,q);
    }
    m.hide.emissive.setHex(night?0x180b05:0);m.cloth.emissive.setHex(night?0x040810:0);
    root.updateWorldMatrix(true,true);skeleton.update();
  }
  function reset(){velocity.forward=velocity.side=0;tilt.forward=tilt.side=0;previous.speed=0;brakeMix=0;clock=0;expression(0);}
  function visibility(view){headGroup.visible=view!=='cockpit';for(const mesh of headSkin)mesh.visible=headGroup.visible;}
  stand();return {root,skeleton,arms,legs,head:headGroup,materials:m,drive,stand,walk,sit,pose,reach,joints:Object.keys(ids),reset,visibility};
}
