import { workshop,profile } from './coachwork.js';

// Small, reusable data descriptions are compiled into one buffer per finish.
// Dimensions, attachment points and detail thresholds remain plain data.
export function assemble(T,description,materials,detail=2) {
  const root=new T.Group();root.name=description.id;
  const shop=workshop(T,root);
  for(const part of description.parts) {
    if((part.detail??0)>detail)continue;
    const material=materials[part.material],p=part.at??[0,0,0],size=part.size??[1,1,1];
    if(!material)throw Error('Missing assembly material: '+part.material);
    const q=new T.Quaternion().setFromEuler(new T.Euler(...(part.rotation??[0,0,0])));
    if(part.shape==='box')shop.block(material,...p,...size,q);
    else if(part.shape==='oval')shop.oval(material,...p,...size,q);
    else if(part.shape==='tube')shop.tube(material,part.path,part.radius,part.steps??12,part.sides??8);
    else if(part.shape==='profile')shop.add(material,profile(T,part.rows,part.sides??20),...p,...size,q);
    else throw Error('Unknown assembly shape: '+part.shape);
  }
  shop.finish();root.userData.anchors=description.anchors??{};root.userData.assembly=description.id;
  root.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
  return root;
}

export function instanceModel(T,template,transforms,parent) {
  template.updateMatrixWorld(true);
  const instances=[],matrix=new T.Matrix4();
  template.traverse(source=>{
    if(!source.isMesh)return;
    const mesh=new T.InstancedMesh(source.geometry,source.material,transforms.length);
    mesh.name=template.name;mesh.customDepthMaterial=source.customDepthMaterial;
    mesh.castShadow=source.castShadow;mesh.receiveShadow=source.receiveShadow;
    transforms.forEach((transform,i)=>mesh.setMatrixAt(i,matrix.multiplyMatrices(transform,source.matrixWorld)));
    mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();parent.add(mesh);instances.push(mesh);
  });
  return instances;
}

// Position/UV/normal clusters preserve texture islands and hard edges. This
// bounded reduction is used only for palms more than 70 metres away.
export function distantGeometry(T,source,divisions=26) {
  source.computeBoundingBox();const span=source.boundingBox.getSize(new T.Vector3());
  const step=Math.max(span.x,span.y,span.z)/divisions,ids=new Map(),remap=[],positions=[],normals=[],uvs=[],index=[];
  const p=source.attributes.position,n=source.attributes.normal,uv=source.attributes.uv;
  for(let i=0;i<p.count;i++) {
    const key=[Math.round(p.getX(i)/step),Math.round(p.getY(i)/step),Math.round(p.getZ(i)/step),
      Math.round(n.getX(i)*3),Math.round(n.getY(i)*3),Math.round(n.getZ(i)*3),
      uv?Math.round(uv.getX(i)*24):0,uv?Math.round(uv.getY(i)*24):0].join(',');
    if(!ids.has(key)) {
      ids.set(key,positions.length/3);positions.push(p.getX(i),p.getY(i),p.getZ(i));
      normals.push(n.getX(i),n.getY(i),n.getZ(i));if(uv)uvs.push(uv.getX(i),uv.getY(i));
    }
    remap.push(ids.get(key));
  }
  const count=source.index?.count??p.count;
  for(let i=0;i<count;i+=3) {
    const a=remap[source.index?source.index.getX(i):i],b=remap[source.index?source.index.getX(i+1):i+1],c=remap[source.index?source.index.getX(i+2):i+2];
    if(a!==b&&b!==c&&a!==c)index.push(a,b,c);
  }
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  g.setAttribute('normal',new T.Float32BufferAttribute(normals,3));if(uv)g.setAttribute('uv',new T.Float32BufferAttribute(uvs,2));
  g.setIndex(index);g.computeBoundingSphere();return g;
}

// Metrics distinguish generated geometry from the number of submitted copies.
export function modelStats(root) {
  let parts=0,meshes=0,bones=0,vertices=0,triangles=0,draws=0,bytes=0,residentVertices=0;
  const seen=new Set();
  root.traverse(o=>{
    parts+=o.userData.authoredParts??0;bones+=Number(!!o.isBone);
    if(!o.isMesh)return;meshes++;
    const g=o.geometry;
    if(!seen.has(g)) {
      seen.add(g);residentVertices+=g.attributes.position.count;
      for(const a of Object.values(g.attributes))bytes+=a.array.byteLength;
      if(g.index)bytes+=g.index.array.byteLength;
    }
  });
  root.traverseVisible(o=>{
    if(!o.isMesh||o.material?.visible===false)return;
    const g=o.geometry,copies=o.isInstancedMesh?o.count:1;
    vertices+=g.attributes.position.count*copies;
    triangles+=(g.index?g.index.count:g.attributes.position.count)/3*copies;
    if(copies)draws+=Array.isArray(o.material)?g.groups.length:1;
  });
  return {parts,meshes,bones,vertices,triangles,potential_draws:draws,geometry_bytes:bytes,
    resident_vertices:residentVertices,unique_geometries:seen.size};
}

export const BENCH={id:'promenade-bench',anchors:{seat:[0,.54,0]},parts:[
  ...[-2,-1,0,1,2].map(i=>({shape:'box',material:'wood',at:[0,.54,i*.09],size:[1.65,.045,.072]})),
  ...[0,1,2].map(i=>({shape:'box',material:'wood',at:[0,.70+i*.09,.24],size:[1.65,.064,.043],rotation:[-.13,0,0]})),
  ...[-1,1].flatMap(side=>[
    {shape:'tube',material:'metal',path:[[side*.62,.17,-.21],[side*.62,.51,-.14],[side*.62,.55,.18],[side*.62,.92,.28]],radius:.022},
    {shape:'tube',material:'metal',path:[[side*.62,.17,.22],[side*.62,.51,.15]],radius:.022},
    {shape:'tube',material:'metal',path:[[side*.69,.54,-.17],[side*.69,.75,-.12],[side*.69,.76,.19]],radius:.019,detail:1},
    ...[-.15,.15].map(z=>({shape:'oval',material:'metal',at:[side*.62,.568,z],size:[.008,.003,.008],detail:2})),
  ]),
]};

export function farVehicle(T,spec,m) {
  const w=spec.width,l=spec.length,b=spec.belt??.88,h=spec.roof??1.32;
  return assemble(T,{id:'distant-vehicle',parts:[
    {shape:'box',material:'paint',at:[0,b*.68,0],size:[w*.97,b*.57,l*.94]},
    {shape:'box',material:'paint',at:[0,b*.87,l*.28],size:[w*.93,b*.16,l*.36]},
    {shape:'box',material:'paint',at:[0,b*.88,-l*.34],size:[w*.92,b*.16,l*.25]},
    {shape:'profile',material:'glass',rows:[[b,0,-.12,w*.43,l*.265],[h-.07,0,-.23,w*.345,l*.18]],sides:12},
    {shape:'box',material:'paint',at:[0,h-.05,-.23],size:[w*.70,.09,l*.36]},
    ...[-1,1].flatMap(side=>[
      {shape:'box',material:'front',at:[side*w*.32,b*.74,l*.475],size:[w*.20,.13,.025]},
      {shape:'box',material:'rear',at:[side*w*.32,b*.78,-l*.475],size:[w*.20,.12,.025]},
    ]),
  ]},m);
}


// Assemble a weighted, branched object from rest landmarks and per-link target directions.
// Link transforms are relative to the parent. Posing never stretches an element.
export function articulatedSurface(T,model,rootBone,bone,index) {
  const {name,side,source,targets}=model;
  const mirror=point=>new T.Vector3(point[0]*side,point[1],point[2]);
  const ids=[index(rootBone)],chains=source.userData.chains.map((points,i)=>{
    const rest=points.map(mirror),goal=targets[i].map(mirror);
    let parent=rootBone;
    const chain=[];
    for(let k=0;k<rest.length-1;k++){
      const delta=k?rest[k].clone().sub(rest[k-1]):rest[0];
      const joint=bone(name+'-'+i+'-'+k,parent,delta.toArray());ids.push(index(joint));
      const from=rest[k+1].clone().sub(rest[k]).normalize(),to=goal[k+1].clone().sub(goal[k]).normalize();
      const rot=new T.Quaternion().setFromUnitVectors(from,to);
      chain.push({joint,rot,length:rest[k].distanceTo(rest[k+1])});parent=joint;
    }
    return chain;
  });
  const absolute=new T.Quaternion(),prior=new T.Quaternion(),identity=new T.Quaternion();
  function pose(amount){
    for(let i=0;i<chains.length;i++){
      prior.identity();
      for(const {joint,rot} of chains[i]){
        absolute.slerpQuaternions(identity,rot,amount(i));
        joint.quaternion.copy(prior).invert().multiply(absolute);
        prior.copy(absolute);
      }
    }
  }
  function bind(root,skeleton,material) {
    const src=source.geometry,g=new T.BufferGeometry(),a=src.attributes;
    g.setAttribute('position',a.position.clone());
    if(a.uv)g.setAttribute('uv',a.uv.clone());
    g.setAttribute('skinIndex',new T.Uint16BufferAttribute(Array.from(a._bones.array,x=>ids[x]),4));
    g.setAttribute('skinWeight',a._weights4.clone());
    const idx=Array.from(src.index.array);
    if(side<0)for(let k=0;k<idx.length;k+=3)[idx[k],idx[k+1]]=[idx[k+1],idx[k]];
    g.setIndex(idx);g.scale(side,1,1);g.applyMatrix4(rootBone.matrixWorld);g.computeVertexNormals();
    model.finish?.(g,a.position);
    const mesh=new T.SkinnedMesh(g,material);mesh.name=name;mesh.frustumCulled=false;
    mesh.castShadow=mesh.receiveShadow=true;root.add(mesh);mesh.bind(skeleton,new T.Matrix4());
    return mesh;
  }
  return {chains,pose,bind};
}
