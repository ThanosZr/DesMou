import { workshop, profile } from './coachwork.js';
import { surfaceDetail } from './finishes.js';
import { buildHuman } from './human.js';
import { offsetX, tangent } from './route.js';

const smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);};
// The terrace is cut into the same height field used by the roadside and trees.
export const cafeStation=69;
export function terraceWeight(n,d){
  return (1-smooth((Math.abs(n-cafeStation)-12)/11))*(1-smooth((d-18)/10));
}

export function villageMaterials(T){
  const std=(color,roughness=.85)=>new T.MeshStandardMaterial({color,roughness});
  return {
    plaster:surfaceDetail(std(0xece7db),{scale:74,bump:.0008,variation:.11,world:true}),
    limestone:surfaceDetail(std(0xbaa98c),{scale:37,bump:.0012,variation:.14,world:true}),
    timber:surfaceDetail(std(0x806444,.79),{scale:110,bump:.0002,variation:.12}),
    shutter:surfaceDetail(std(0x4e7778),{scale:160,bump:.0001}),
    recess:std(0x292b29),iron:std(0x272c2a,.51),pot:std(0xae7657),
    glass:new T.MeshPhysicalMaterial({color:0x344c50,roughness:.17,metalness:.28,clearcoat:1}),
    canvas:new T.MeshPhysicalMaterial({color:0xe9dfc8,roughness:.93,sheen:.4,sheenRoughness:.85,side:T.DoubleSide}),
    ceramic:std(0xf5eddf,.25),leaf:std(0x3c5635),flower:std(0x99526d),
  };
}

// A hollow building shell: the windows sit behind actual wall openings and stone reveals.
export function villageHouse(T,parent,m,{x,n,ground,yaw=0,index=0,cafe=false}){
  const root=new T.Group();root.name=cafe?'cafe-house':'village-house';
  root.position.set(x,ground,-n);root.rotation.y=yaw;parent.add(root);
  const s=workshop(T,root),height=cafe?3.55:4.15+(index%3)*.31;
  const front=3.0,back=-3.6,length=9.6;
  s.block(m.plaster,(front+back)/2,height/2,-length/2,front-back,height,.3);
  s.block(m.plaster,(front+back)/2,height/2,length/2,front-back,height,.3);
  s.block(m.plaster,back,height/2,0,.3,height,length);
  s.block(m.plaster,(front+back)/2,height+.05,0,front-back+.28,.24,length+.3);
  s.block(m.limestone,(front+back)/2,.06,0,front-back+.4,.12,length+.35);
  s.block(m.recess,front-.32,1.8,0,.035,3.2,length-.2);
  for(let i=0;i<3;i++){
    const z=(i-1)*3.2,door=cafe&&i===1,w=door?1.9:1.55,bottom=door?.12:1.0,top=2.86;
    const sillH=bottom-.06,upperH=height-top;
    if(sillH>0)s.block(m.plaster,front,sillH/2,z,.30,sillH,3.2);
    s.block(m.plaster,front,top+upperH/2,z,.30,upperH,3.2);
    for(const side of [-1,1]){
      s.block(m.plaster,front,(top+bottom)/2,z+side*(w/2+(3.2-w)/4),.30,top-bottom,(3.2-w)/2);
      s.block(m.limestone,front+.03,(top+bottom)/2,z+side*(w/2+.065),.37,top-bottom+.17,.13);
      s.block(m.timber,front-.12,(top+bottom)/2,z+side*(w/2-.055),.095,top-bottom,.065);
      if(!door){
        const shutterZ=z+side*(w/2+.45);
        s.block(m.shutter,front+.17,(top+bottom)/2,shutterZ,.12,top-bottom+.10,.60);
        for(let l=0;l<14;l++)s.block(m.timber,front+.24,bottom+.08+l*(top-bottom-.1)/14,shutterZ,.022,.025,.51);
      }
    }
    s.block(m.glass,front-.23,(top+bottom)/2,z,.04,top-bottom-.06,w-.14);
    s.block(m.timber,front-.09,(top+bottom)/2,z,.07,.07,w-.08);
    s.block(m.timber,front-.09,(top+bottom)/2,z,.07,top-bottom-.08,.065);
    s.block(m.limestone,front+.055,top+.07,z,.43,.14,w+.26);
    s.block(m.limestone,front+.14,bottom-.04,z,.59,.13,w+.28);
  }
  // Parapet, roof coping, rain pipe and warm stone stair at a real entrance.
  for(const z of [-4.7,4.7])s.block(m.plaster,-.3,height+.34,z,6.6,.45,.16);
  s.block(m.plaster,-3.5,height+.34,0,.16,.45,9.3);
  s.link(m.timber,[3.19,.18,4.5],[3.19,height-.1,4.5],.035);
  if(cafe){
    for(let i=0;i<3;i++)s.block(m.limestone,3.3+i*.24,.09-i*.025,0,.27,.12,2.25);
    // Pergola and fabric awning, kept above seated heads.
    for(const z of [-4.6,4.6])s.link(m.timber,[5.8,.12,z],[5.8,3.02,z],.065);
    for(let j=0;j<20;j++)s.block(m.timber,4.4,3.02,-4.55+j*.48,3.12,.11,.08);
  }else{
    s.block(m.plaster,-1.35,height+1.12,-.9,3.7,2.25,4.8);
    s.block(m.limestone,-1.35,height+2.28,-.9,3.91,.16,5.02);
    for(const z of [-2.2,.35])s.block(m.glass,.52,height+1.15,z,.05,1.36,1.24);
  }
  s.finish();root.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
  return root;
}

export function buildCafe(T,terrain,template,quality){
  const m=villageMaterials(T),root=new T.Group();root.name='village-cafe';
  const n=cafeStation;root.position.set(offsetX(n,-12.4),.13,-n);root.rotation.y=-tangent(n);terrain.add(root);
  // Local furniture faces the sea (+X); all seat and foot anchors are in metres.
  const furniture=new T.Group();root.add(furniture);const s=workshop(T,furniture);
  s.block(m.limestone,0,-.05,0,13,.1,19);
  villageHouse(T,root,m,{x:-5.2,n:0,ground:0,cafe:true});
  const tiles=new T.BoxGeometry(.61,.025,.42);
  for(let i=0;i<19;i++)for(let j=0;j<40;j++){
    const x=-5.7+i*.64+(j%2)*.22,z=-8.75+j*.445;
    if(x>-.9)s.add(m.plaster,tiles,x,.014,z);
  }
  function chair(x,z,yaw){
    const chair=new T.Group();chair.position.set(x,0,z);chair.rotation.y=yaw;root.add(chair);
    const c=workshop(T,chair);
    for(const dx of [-.22,.22])for(const dz of [-.20,.20])c.link(m.timber,[dx*1.12,.02,dz*1.15],[dx,.47,dz],.024);
    for(let j=0;j<5;j++)c.block(m.timber,0,.435,-.19+j*.095,.49,.032,.066);
    for(const dx of [-.22,.22])c.link(m.timber,[dx,.44,-.21],[dx,.96,-.27],.023);
    for(let j=0;j<4;j++)c.block(m.timber,0,.59+j*.10,-.23-j*.008,.48,.068,.023);
    c.finish();return chair;
  }
  const people=[],placements=[];
  for(const z of [-4.1,3.1]){
    const x=2.05;
    s.add(m.limestone,new T.CylinderGeometry(.66,.66,.055,40),x,.76,z);
    s.link(m.iron,[x,.04,z],[x,.74,z],.045);
    for(const sign of [-1,1]){
      s.link(m.iron,[x,.08,z],[x+sign*.44,.03,z+.31],.023);
      s.add(m.ceramic,new T.CylinderGeometry(.046,.036,.082,20),x+sign*.26,.827,z+.10);
      s.add(m.ceramic,new T.TorusGeometry(.025,.008,6,16),x+sign*.32,.829,z+.10);
      s.add(m.ceramic,new T.CylinderGeometry(.083,.083,.012,28),x+sign*.26,.796,z+.1);
      const chairX=x+sign*.98,yaw=-sign*Math.PI/2;
      chair(chairX,z,yaw);placements.push({x:chairX,z,yaw,sign});
    }
    // Eight sewn panels create a slightly scalloped, ivory parasol.
    const points=[],indices=[];
    for(let ring=0;ring<=10;ring++)for(let j=0;j<=96;j++){
      const t=ring/10,a=j/96*Math.PI*2,r=1.77*t;
      points.push(x+r*Math.cos(a),3.12-.63*t-.055*Math.sin(a*8)**2*t*t,z+r*Math.sin(a));
      if(ring&&j){const k=ring*97+j;indices.push(k-98,k-97,k,k-98,k,k-1);}
    }
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(points,3));g.setIndex(indices);g.computeVertexNormals();
    s.add(m.canvas,g);s.link(m.timber,[x,.01,z],[x,3.19,z],.037);
    for(let k=0;k<8;k++){const a=k*Math.PI/4;
      s.link(m.timber,[x,2.91,z],[x+1.74*Math.cos(a),2.49,z+1.74*Math.sin(a)],.014);
    }
  }
  for(const [x,z] of [[4.8,-7.7],[4.8,7.8],[-1.4,-5.7],[-1.4,6]]){
    s.add(m.pot,profile(T,[[.02,0,0,.25,.25],[.52,0,0,.37,.37],[.58,0,0,.39,.39]],32),x,0,z);
    for(let k=0;k<17;k++){
      const a=k*2.399,r=.1+(k%4)*.08,y=.62+(k%6)*.075;
      s.link(m.timber,[x,.56,z],[x+Math.cos(a)*r,y+.21,z+Math.sin(a)*r],.009);
      s.oval(m.leaf,x+Math.cos(a)*r,y+.23,z+Math.sin(a)*r,.15,.095,.13);
      if(k%3===0)s.oval(m.flower,x+Math.cos(a)*r,y+.32,z+Math.sin(a)*r,.065,.037,.057);
    }
  }
  s.finish();root.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
  const palette=[0xc4b89d,0x446769,0xa47765,0x48526d];
  for(const [i,p] of placements.slice(0,[2,3,4,4][quality]).entries()){
    const h=buildHuman(T,template,{jacket:palette[i],pants:i%2?0x716951:0x30363c,glasses:i===2});
    // sit() moves the pelvis 0.385 m backwards; locate it over the chair centre.
    h.root.rotation.y=p.yaw;h.root.position.set(p.x+Math.sin(p.yaw)*.385,0,p.z+Math.cos(p.yaw)*.385);
    root.add(h.root);h.sit(1,.445,0,i*1.71);h.root.visible=false;people.push(h);
  }
  let time=0,last=-Infinity;
  return {root,people,station:n,
    update(dt,north){
      time+=Math.max(0,dt);const visible=Math.abs(north-n)<55;
      for(const h of people)h.root.visible=visible;
      if(!visible||time-last<1/(Math.abs(north-n)<25?24:12))return;
      last=time;people.forEach((h,i)=>h.sit(1,.445,time,i*1.71));
    },
    reset(){time=0;last=-Infinity;people.forEach((h,i)=>h.sit(1,.445,0,i*1.71));},
  };
}
