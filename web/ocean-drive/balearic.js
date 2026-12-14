import { foliage, limestone, coastlinePalms } from './surfaces.js';
import { instanceModel } from './assembly.js';
import { palmWind } from './street-light.js';
import { center, offsetX, tangent, widthFactor } from './route.js';
import { terrace, CAFE_NORTH } from './village.js';
import { seaLevel } from './mediterranean.js';

// Static props share one instanced draw per mesh and material. A seeded stream
// keeps routes identical when switching between light presets or quality tiers.
export function landscape(T,root,bank,quality,palms){
  let seed=8146;
  function random(){seed=(1664525*seed+1013904223)>>>0;return seed/4294967296;}
  const standard=(color,options={})=>new T.MeshStandardMaterial({color,...options});
  const shapes={block:new T.BoxGeometry(),stone:new T.IcosahedronGeometry(1,1),spray:new T.PlaneGeometry(1,1),
    ball:new T.IcosahedronGeometry(1,1),pole:new T.CylinderGeometry(.42,.55,1,7)};
  const points=shapes.stone.attributes.position;
  for(let i=0;i<points.count;i++){
    const x=points.getX(i),y=points.getY(i),z=points.getZ(i);
    const l=1+.088*Math.sin(9*x+2*z)*Math.cos(6*y-3*x)+.095*Math.sin(17*y+z);
    points.setXYZ(i,x*l,.86*y*l+.16*x,z*l);
  }
  shapes.stone.computeVertexNormals();
  const stone=standard(0xffffff),concrete=standard(0xe4d6be);
  limestone(stone,1.9);
  const wood=standard(0x664a32),metal=standard(0xa6a7a4,{metalness:.55,roughness:.36});
  const white=standard(0xfff9e9),leaf=foliage(T,random);
  const paint=standard(0xede7d7),dark=standard(0x20262c);
  const glass=standard(0x214251,{roughness:.15,metalness:.58,emissive:0xff9842,emissiveIntensity:0});
  const amber=standard(0xffaf34,{emissive:0xff8421,emissiveIntensity:.35});
  const batches=new Map(), dummy=new T.Object3D();
  function add(shape,m,x,y,n,w,h,d,yaw=0,tilt=0,tint=0xffffff,rx=0){
    if(shape==='spray'&&x<center(n)&&terrace(n,center(n)-x))return;
    const g=shapes[shape];
    if(!batches.has(m))batches.set(m,new Map());
    const set=batches.get(m);
    if(!set.has(g))set.set(g,[]);
    dummy.position.set(x,y,-n);dummy.rotation.set(rx,yaw,tilt,'YXZ');
    dummy.scale.set(w,h,d);dummy.updateMatrix();
    set.get(g).push([dummy.matrix.clone(),new T.Color(tint)]);
  }
  function block(...args){add('block',...args);}
  const repeat=name=>{
    const tex=bank[name];tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.needsUpdate=true;return tex;
  };
  const road=standard(0xa09d9d,{map:repeat('asphalt'),normalMap:repeat('asphalt-normal'),roughness:.87});
  road.normalScale.set(.39,.39);
  const gravel=standard(0xc5ac91,{map:repeat('sand')});
  const field=standard(0xafa57b,{map:repeat('grass'),side:T.DoubleSide});
  const cliff=standard(0xb69b77,{side:T.DoubleSide});
  const kerb=standard(0xdac6a0,{map:repeat('paving')});
  const first=-100,last=744;
  function strip(material,profile,repeat=4,step=2){
    const positions=[],indices=[],uv=[];
    let length=0;
    for(let n=first,row=0;n<=last;n+=step,row++){
      const section=profile(n);
      const size=section.length;
      let u=0;
      if(row)length+=widthFactor(n-step/2)*step;
      for(let j=0;j<size;j++){
        const [x,y]=section[j];
        positions.push(x,y,-n);
        if(j)u+=Math.hypot((x-section[j-1][0])/widthFactor(n),y-section[j-1][1]);
        uv.push(u/repeat,length/repeat);
        if(row&&j){
          const k=row*size+j;
          indices.push(k-size-1,k-size,k,k-size-1,k,k-1);
        }
      }
    }
    const mesh=new T.BufferGeometry();
    mesh.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    mesh.setAttribute('uv',new T.Float32BufferAttribute(uv,2));mesh.setIndex(indices);mesh.computeVertexNormals();
    const obj=new T.Mesh(mesh,material);obj.receiveShadow=true;root.add(obj);
    return obj;
  }
  const lane=(m,l,r,h=0,scale=4)=>strip(m,n=>[[offsetX(n,l),h],[offsetX(n,r),h]],scale,1);
  lane(road,-4.23,4.23,0,5.9);
  for(const x of [-3.88,3.88])lane(paint,x-.073,x+.073,.008);
  lane(gravel,-6.8,-4.23,-.015);lane(gravel,4.23,6,-.015);
  lane(kerb,4.42,5.1,.035,1.8);
  const base=n=>center(n)+6*widthFactor(n);
  limestone(cliff,1.6);
  strip(cliff,n=>[[base(n),-.015],[base(n)+2+random(),-1-random()],[base(n)+6+random()*3,-8-random()*3],
    [center(n)+18+3*Math.sin(n*.3)+random(),-17-random()*2],[center(n)+30,-23]],3.2);
  function hill(n,d){
    const cut=Math.min(1,Math.max(0,(Math.abs(n-CAFE_NORTH)-18)/6,(d-13)/6));
    return cut*(1-Math.exp(-d/28))*(17+8*Math.sin(.033*n)+4*Math.cos(n*.086+d*.031)+d*.154);
  }
  strip(field,n=>Array.from({length:49},(_,i)=>{
    const d=i*3;
    return [offsetX(n,-6.8)-d,i?hill(n,d)+random()*(terrace(n,d)?.04:.7):-.015];
  }),6);
  for(let n=first;n<last;n+=.87){
    const w=widthFactor(n),a=-tangent(n);
    const land=offsetX(n,-6.75);
    for(let i=0;i<3;i++){
      const d=random()*7,r=.41+random()*1.45;
      if(!terrace(n,d))add('stone',stone,land-d,hill(n,d)-.6,n,r,r*(.8+random()),r*1.27,random()*4,random(),[0xa89276,0xc0ad90,0x897864,0xd1bb97][i]);
    }
    for(let k=0;k<4;k++){
      const r=.75+random()*2.05;
      add('stone',stone,base(n)+2.2+2.86*k+Math.sin(.36*n+3*k),-5.22-k*4.25+1.23*Math.sin(n*.64+k),n,r,r*.90,r*1.3,a,random(),0xbda381);
    }
    const r=1+random()*3;
    add('stone',stone,center(n)+17+random()*4,seaLevel-.92,n,r,r*.75,r*1.3,a,random(),0x92755a);
    if((n-first)%4<.87)block(metal,offsetX(n,4.63),.36,n,.09,.69,.1,a);
    for(const dy of [.32,.55])block(metal,offsetX(n,4.63),dy,n,.068,.103,.91*w,a);
    if((n-first)%8<.87){
      block(paint,center(n),.009,n,.119,.012,3.02,a);
      block(white,offsetX(n,4.7),.465,n,.13,.91,.16,a);
      block(dark,offsetX(n,4.7),.78,n,.135,.21,.17,a);
      block(amber,offsetX(n,4.7),.78,n-.092,.075,.117,.037,a);
    }
  }
  // Eroded offshore rock and its smaller stacks.
  function headland(x,n,r,h,ratio,phase){
    const slices=123,levels=45,pos=[],indices=[],colors=[];
    for(let j=0;j<=levels;j++)for(let i=0;i<slices;i++){
      const a=i/slices*Math.PI*2,t=j/levels;
      const crag=.16*Math.sin(5*a+phase)+.084*Math.cos(14*a+.89)+.052*Math.sin(31*a)+.14*Math.sin(2*a+phase);
      const r1=r*Math.pow(1-t,.39)*(.87+crag+.11*Math.sin(t*7+a)+.034*random()+.036*Math.sin(34*t+4*a));
      const y=seaLevel-4+h*t*(1+(.33*Math.cos(a*3+phase)+.21*Math.sin(a*7)+.09*random())*Math.sqrt(1-t));
      pos.push(x+Math.cos(a)*r1+Math.sin(phase)*t*r*.43,y,-n+ratio*Math.sin(a)*r1);
      const shrub=t>.49+crag*.41+random()*.22;
      const c=new T.Color(shrub?0x505825:0x9b866f).multiplyScalar(.58+random()*.48);
      colors.push(c.r,c.g,c.b);
      if(j){const k=j*slices+i,l=j*slices+(i+1)%slices;
        indices.push(k-slices,k,l,l,l-slices,k-slices);}
    }
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
    g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.setIndex(indices);g.computeVertexNormals();
    const rock=standard(0xffffff,{vertexColors:true});
    limestone(rock,.205);const outcrop=new T.Mesh(g,rock);outcrop.layers.enable(2);root.add(outcrop);
  }
  for(const args of [[252,275,68,61,.96,-1],[296,253,47,38,1.2,.43],[197,246,28,19,1.5,2],
    [453,47,71,22,.86,1],[282,544,88,52,1.52,-1.7],[177,561,35,29,1.28,.2],[247,889,103,63,1.19,1.2],
    [810,1020,220,122,1.3,1],[996,30,168,41,1.14,1]])headland(...args);
  for(let i=0;i<365;i++){
    const n=first+random()*(last-first),d=2+random()**2*61;
    const x=offsetX(n,-6.8)-d,y=hill(n,d),h=3+random()*7;
    const lean=.08*Math.sin(i*37),fork=h*.68;
    const clear=terrace(n,d);
    if(!clear)add('pole',wood,x-lean*h*.34,y+h*.34,n,h*.052,h*.84,h*.053,0,Math.atan(lean));
    for(let j=0;j<6;j++){
      const f=random()*6.28,r=h*(.17+.19*random()),v=h*(.62+random()*.29);
      const dx=Math.cos(f)*r,dn=Math.sin(f)*r;
      // Connect every crown to the leaning trunk at a real fork.
      const join=Math.min(fork,v-.56*r),rise=v-join,sx=-lean*join;
      const run=Math.hypot(dx-sx,dn);
      if(!clear)add('pole',wood,x+(dx+sx)*.5,y+(join+v)*.5,n+dn*.5,h*.019,Math.hypot(run,rise),h*.019,
        Math.atan2(dn,dx-sx),-Math.atan2(run,rise));
      for(let k=0;k<3;k++){
        const tilt=random()*.34,rx=random()*.98;
        if(!clear)add('spray',leaf,x+dx,y+v,n+dn,r*3.1,r*2.35,1,f+k*1.02,tilt,
          [0x465831,0x69783c,0x58642c,0x414e24][j%4],rx);
      }
    }
  }
  for(let n=5;n<686;n+=37+random()*39){
    const x=offsetX(n,-6.8)-25,y=hill(n,25);
    for(let j=0;j<3;j++){
      const dx=x-j*2.7,z=n+j*6.4,h=y+3.1+3*j;
      block(white,dx,h*.5,z,10,h,8);
      block(concrete,dx,h+.12,z,10.48,.26,8.36);
      for(let k=0;k<3;k++){
        block(glass,dx+5.01,h-1.6,z-2.6+k*2.6,.09,1.85,1.55);
        block(white,dx+5.13,h-2.55,z-2.6+k*2.6,.33,.13,1.9);
      }
    }
  }
  // Bright, stepped houses where the avenue opens up, with timber pergolas.
  const shutter=standard(0x2a6664);
  for(const n of [69,147,270,375,484,570,613]){
    const x=offsetX(n,-13.6),top=hill(n,7)+4.78;
    const a=-tangent(n),c=Math.cos(a),s=Math.sin(a);
    function facade(m,dx,y,dn,w,h,d){
      block(m,x+c*dx-s*dn,y,n+s*dx+c*dn,w,h,d,a);
    }
    facade(white,-.4,top/2,0,9,top,12);
    facade(concrete,-.4,top,0,9.37,.23,12.34);
    facade(white,-1.8,top+1.37,1.71,5.6,2.77,6.37);
    facade(white,-1.8,top+2.81,1.71,5.81,.26,6.64);
    for(const z of [-4.3,-1.42,1.42,4.3]){
      facade(glass,4.11,top-1.6,z,.13,2.14,1.51);
      for(const side of [-1,1])facade(shutter,4.21,top-1.6,z+.99*side,.17,2.2,.39);
      facade(wood,4.36,top-.36,z,.72,.135,2.36);
      facade(concrete,4.23,top-2.7,z,.49,.115,1.77);
    }
    for(const z of [-.25,1.85,3.8])facade(glass,1.03,top+1.22,z,.09,1.88,1.48);
    for(let i=0;i<17;i++)facade(wood,2.53,top+2.44,-1.34+.39*i,3.33,.093,.092);
    for(const z of [-1.34,4.9])facade(wood,4.02,top+1.32,z,.136,2.52,.136);
  }
  for(const n of [200,400,600]){
    const a=-tangent(n);
    for(const side of [-1,1]){
      const x=offsetX(n,side*4.38);
      block(metal,x,1.67,n,.052,3.34,.052,a);
      for(let j=0;j<4;j++)block(j%2?white:amber,x,2.1+j*.31,n,.47,.312,.058,a);
    }
    if(n===600)for(let col=0;col<20;col++)for(let row=0;row<2;row++)
      block((col+row)%2?white:dark,offsetX(n,(col-9.5)*.381),.015,n+.39*row,.39,.015,.39,a);
  }
  const groves=[[],[]];
  for(let i=0;i<48;i++){
    const n=i<3?[6,13,22][i]:34+random()*620;
    const side=i>=3 && i%5===0?1:-1;
    if(terrace(n)){random();random();continue;}
    groves[i%2].push([offsetX(n,side>0?5.67:-6.55),-.15,n,7+random()*5,random()*6]);
  }
  const palmsInWind=palms.map((p,i)=>coastlinePalms(T,root,p,bank,palmWind,instanceModel,groves[i]));
  for(let i=0;i<3100;i++){
    const n=-35+random()*713,side=i%3?-1:1;
    const x=offsetX(n,side>0?5.26+random()*.72:-4.9-random()*2.9);
    const size=.21+random()**2*(side>0 ? .72 : n<88?.52:1.55);
    const tint=[0xa59746,0x647325,0x718639,0x465724,0x949752,0x606226][i%6];
    for(let j=0;j<3;j++)
      add('spray',leaf,x,size*.26,n,size*1.32,size,1,j*1.071+i*.71,.26*Math.sin(i+j),tint,.39);
  }
  // Sun-dried grasses at the gravel lip. A single tapered, curved tuft per
  // instance keeps the blades rooted and avoids a second alpha texture.
  if(quality>0){
    const xyz=[],colors=[];
    for(let i=0;i<13;i++){
      const a=i*2.4,c=Math.cos(a),s=Math.sin(a),h=.44+.56*random(),bend=.12+.4*random();
      const p=(u,w)=>[c*(.05+bend*u*u)-s*w,h*u,s*(.05+bend*u*u)+c*w];
      for(const [u,w] of [[0,-.021],[0,.021],[.54,-.014],[.54,-.014],[0,.021],[.54,.014],[.54,-.014],[.54,.014],[1,0]]){
        xyz.push(...p(u,w));
        colors.push(.31+.69*u,.35+.65*u,.21+.67*u);
      }
    }
    const blades=shapes.tuft=new T.BufferGeometry();
    blades.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
    blades.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    blades.computeVertexNormals();
    const straw=standard(0xffffff,{vertexColors:true,roughness:.94,side:T.DoubleSide});
    for(let i=0;i<540;i++){
      const n=-10+random()*643,side=i%3?-1:1;
      const lateral=side>0?5.17+random()*.48:-4.49-random()*1.75;
      const tint=[0xd5b66e,0x939445,0xa98c55,0xb7af66][i%4];
      for(let j=0;j<(quality===1?2:5);j++){
        const d=n+random()*.74,h=.13+.33*random();
        if(side>0||!terrace(d))add('tuft',straw,offsetX(d,lateral+random()*.21),-.03,d,h*.84,h,h,random()*6.28,0,tint);
      }
    }
  }
  // Chunk long rows for the camera, mirror and shadow frusta.
  for(const [m,set] of batches)for(const [g,all] of set){
    const tiles=new Map();
    for(const entry of all){
      const k=Math.floor(entry[0].elements[14]/94);
      if(!tiles.has(k))tiles.set(k,[]);
      tiles.get(k).push(entry);
    }
    for(const list of tiles.values()){
      const mesh=new T.InstancedMesh(g,m,list.length);
      list.forEach(([matrix,color],i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,color);});
      mesh.castShadow=g!==shapes.tuft;mesh.receiveShadow=true;root.add(mesh);
    }
  }
  return {advance(dt){for(const p of palmsInWind)p.advance(dt);},light(night,dusk){for(const p of palmsInWind)p.light(night);glass.emissiveIntensity=night?1.8:dusk?.48:0;road.roughness=night?.48:.87;}};
}
