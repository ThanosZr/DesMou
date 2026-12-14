import { workshop } from './coachwork.js';

// Attach flowing, tapered locks to the reviewed scalp mesh. Each strip shares
// its root with the fitted hairstyle. Width, curl and highlights vary by lock.
export function locks(T,head,tied=false){
  const base=head.getObjectByName('short-hair'),p=base.geometry.attributes.position;
  const vertices=[],colors=[],indices=[];
  const root=new T.Vector3(),out=new T.Vector3(),along=new T.Vector3(),across=new T.Vector3();
  const point=new T.Vector3(),tone=new T.Color();
  let seed=812;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  for(let i=0;i<p.count;i++){
    root.fromBufferAttribute(p,i);
    if(root.y<.021||rand()<.09)continue;
    out.set(root.x*1.6,root.y-.05,root.z-.011).normalize();
    along.set(.25,.68*(root.z-.04)*10,-1);
    along.addScaledVector(out,-along.dot(out)).normalize();
    across.crossVectors(out,along).normalize();
    const id=vertices.length/3,phase=rand()*6.28,span=.017+rand()*.026;
    const rise=(.003+rand()*.008)*(tied?.55:1)*(.51+Math.max(0,root.y)*4);
    tone.setHex(tied?0x553122:0x44291d).multiplyScalar(.36+rand()**3*1.15);
    for(let k=0;k<=6;k++){
      const t=k/6;
      for(const s of [-1,1]){
        point.copy(root).addScaledVector(out,rise*Math.sin(t*3.4)-.001)
          .addScaledVector(along,t*span)
          .addScaledVector(across,.003*Math.sin(6*t+phase)+s*(.00014+.00195*(1-t)));
        vertices.push(point.x,point.y,point.z);colors.push(tone.r,tone.g,tone.b);
      }
      const j=id+k*2;
      if(k)indices.push(j-2,j-1,j,j,j-1,j+1);
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.setIndex(indices);geo.computeVertexNormals();
  const hair=new T.Mesh(geo,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.72}));
  hair.name='swept-locks';base.add(hair);
  if(tied){
    const curls=workshop(T,head);
    const brown=new T.MeshStandardMaterial({color:0x3c2117,roughness:.84});
    curls.oval(brown,0,.074,-.096,.062,.067,.067);
    for(let j=0;j<21;j++){
      const a=6.28*j/21;
      curls.oval(brown,.05*Math.cos(a),.074+.052*Math.sin(a),-.104,.017,.02,.055);
    }
    for(const s of [-1,1])curls.tube(brown,[[s*.069,.079,.077],[s*.071,.039,.071],
      [s*.073,.018,.062],[s*.068,-.021,.067],[s*.064,-.048,.053]],.0026,22);
    curls.finish();
  }
}

export function sunglasses(T,head){
  const group=new T.Group();group.name='sun-glasses';head.add(group);
  const metal=new T.MeshStandardMaterial({color:0x765034,metalness:.78,roughness:.25});
  const rim=new T.MeshStandardMaterial({color:0x211c1a,roughness:.3});
  const lens=new T.MeshPhysicalMaterial({color:0x192832,metalness:.35,roughness:.13,clearcoat:1,
    transparent:true,opacity:.91});
  const s=workshop(T,group);
  for(const side of [-1,1]){
    const q=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),side*.235);
    s.oval(lens,side*.037,.038,.113,.029,.0205,.004,q);
    const ring=[];
    for(let i=0;i<=40;i++){
      const a=i/40*Math.PI*2,u=.029*Math.cos(a);
      ring.push([side*(.037+u),.038+.0208*Math.sin(a)+u*.09,.114-.235*u]);
    }
    s.tube(rim,ring,.00185,44,8);
    s.tube(rim,[[side*.061,.049,.107],[side*.071,.048,.098],[side*.077,.045,.025],
      [side*.078,.043,-.004],[side*.075,.023,-.026]],.0025,20);
    s.link(metal,[side*.072,.049,.1],[side*.076,.048,.08],.0014);
  }
  s.tube(metal,[[-.012,.045,.12],[0,.049,.122],[.012,.045,.12]],.00155);
  s.link(rim,[-.032,.057,.113],[.032,.057,.113],.0016);
  s.finish();
  return group;
}

// Rest-space folds stay fixed to the sleeve as its bones rotate.
export function linen(T,person,color,cuff){
  const {cloth,cuff:rib}=person.materials;
  cloth.color.setHex(color);rib.color.setHex(cuff);
  const g=person.root.children.find(o=>o.name==='jacket').geometry;
  const pos=g.attributes.position,colors=g.attributes.color;
  for(let i=0;i<pos.count;i++){
    const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i);
    const elbow=Math.exp(-(((y-1.026)/.117)**2));
    const arm=Math.min(1,Math.max(0,(Math.abs(x)-.124)*19));
    const fold=Math.sin(159*y+Math.sin(z*45)*1.3+23*x)+.44*Math.sin(236*y-52*z+19*x);
    const mix=arm*(.38+.62*elbow);
    const v=colors.getX(i)*(.95+mix*.137*fold);
    colors.setXYZ(i,v,v,v);
    pos.setX(i,x+Math.sign(x)*.003*mix*fold);
  }
  colors.needsUpdate=pos.needsUpdate=true;g.computeVertexNormals();
}
