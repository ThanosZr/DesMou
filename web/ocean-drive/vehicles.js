const VEHICLES = {
  coupe: { length:4.53, width:1.96 },
  sedan: { length:4.70, width:1.86, wheel:.325, axles:[-1.40,1.41],
    deck:.88, belt:.96, hood:.83, roof:1.43, glass:[-1.58,-.80,.46,1.11] },
  crossover: { length:4.57, width:1.94, wheel:.37, axles:[-1.37,1.38],
    deck:1.06, belt:1.13, hood:1.01, roof:1.72, glass:[-1.87,-1.47,.45,1.12] },
};

function pair(THREE, geometry, material, x, y, z) {
  const mesh = new THREE.InstancedMesh(geometry,material,2);
  const position = new THREE.Matrix4().makeTranslation(-x,y,z);
  mesh.setMatrixAt(0,position);
  position.setPosition(x,y,z);
  mesh.setMatrixAt(1,position);
  mesh.computeBoundingSphere();
  return mesh;
}

function buildVehicle(THREE, spec, material) {
  const root = new THREE.Group();
  const half = spec.length/2, halfWidth = spec.width/2;
  const [rear,roofRear,roofFront,front] = spec.glass;
  const sill = spec.wheel*.77, arch = spec.wheel+.052;
  const panel = new THREE.Shape();
  panel.moveTo(-half+.11,sill);
  panel.quadraticCurveTo(-half,sill+.04,-half,spec.deck-.23);
  panel.quadraticCurveTo(-half,spec.deck-.06,-half+.25,spec.deck);
  panel.lineTo(rear,spec.deck);
  panel.lineTo(roofRear,spec.belt);
  panel.lineTo(roofFront,spec.belt);
  panel.lineTo(front,spec.hood);
  panel.quadraticCurveTo(half-.16,spec.hood-.02,half-.035,spec.hood-.16);
  panel.quadraticCurveTo(half,sill+.12,half-.086,sill);
  for (const axle of spec.axles.slice().reverse()) {
    panel.lineTo(axle+arch,sill);
    panel.bezierCurveTo(axle+arch,spec.wheel+arch*.67,
      axle+arch*.58,spec.wheel+arch,axle,spec.wheel+arch);
    panel.bezierCurveTo(axle-arch*.58,spec.wheel+arch,
      axle-arch,spec.wheel+arch*.67,axle-arch,sill);
  }
  panel.closePath();
  const bevel = .067, bodyWidth = spec.width-2*bevel;
  const body = new THREE.ExtrudeGeometry(panel,{
    depth:bodyWidth, bevelEnabled:true, bevelThickness:bevel, bevelSize:bevel, bevelSegments:3, curveSegments:8,
  });
  body.translate(0,0,-bodyWidth/2);
  body.rotateY(-Math.PI/2);
  body.computeVertexNormals();
  root.add(new THREE.Mesh(body,material.paint));

  const greenhouse = [[],[]];
  const shoulder = halfWidth-.19, roofWidth = halfWidth-.34;
  const corners = (side) => [
    [side*shoulder,spec.deck-.012,rear], [side*roofWidth,spec.roof,roofRear],
    [side*roofWidth,spec.roof,roofFront], [side*shoulder,spec.hood-.012,front],
  ];
  const left = corners(-1), right = corners(1);
  function face(target, ...points) {
    for (const i of [0,1,2,0,2,3]) target.push(...points[i]);
  }
  const along = (a,b,t) => a.map((v,i) => v+(b[i]-v)*t);
  face(greenhouse[0],left[1],right[1],right[2],left[2]);
  face(greenhouse[1],right[0],left[0],left[1],right[1]);
  face(greenhouse[1],left[3],right[3],right[2],left[2]);
  for (const [a,b,c,d] of [left,right]) {
    const upperRear = along(b,c,.47), upperFront = along(b,c,.54);
    const lowerRear = along(a,d,.53), lowerFront = along(a,d,.60);
    face(greenhouse[1],a,b,upperRear,lowerRear);
    face(greenhouse[0],lowerRear,upperRear,upperFront,lowerFront);
    face(greenhouse[1],lowerFront,upperFront,c,d);
    face(greenhouse[0],a,d,[d[0],d[1]-.12,d[2]],[a[0],a[1]-.12,a[2]]);
  }
  greenhouse.forEach((positions,i) => {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
    geometry.computeVertexNormals();
    root.add(new THREE.Mesh(geometry,i===0 ? material.paintTwoSided : material.glass));
  });

  const wheel = new THREE.CylinderGeometry(spec.wheel,spec.wheel,.205,24,1);
  const rim = new THREE.CylinderGeometry(spec.wheel*.67,spec.wheel*.67,.219,16,1);
  wheel.rotateZ(Math.PI/2);
  rim.rotateZ(Math.PI/2);
  for (const z of spec.axles) {
    root.add(pair(THREE,wheel,material.tire,halfWidth-.123,spec.wheel+.012,z));
    root.add(pair(THREE,rim,material.rim,halfWidth-.123,spec.wheel+.012,z));
  }
  const frontLens = new THREE.BoxGeometry(.37,.105,.055);
  const rearLens = new THREE.BoxGeometry(.35,.113,.053);
  root.add(
    pair(THREE,frontLens,material.front,halfWidth-.28,spec.hood-.24,half+.028),
    pair(THREE,rearLens,material.rear,halfWidth-.29,spec.deck-.22,-half-.05),
    pair(THREE,new THREE.BoxGeometry(.18,.10,.24),material.trim,halfWidth+.016,spec.belt+.024,front-.22),
  );
  const grille = new THREE.Mesh(new THREE.BoxGeometry(.89,.18,.052),material.trim);
  grille.position.set(0,spec.hood-.33,half+.033);
  root.add(grille);
  return root;
}

export function vehicleFactory(THREE, coupe, nightMaterials) {
  const material = {
    paint: new THREE.MeshStandardMaterial({ name:'Body paint' }),
    paintTwoSided: new THREE.MeshStandardMaterial({ name:'Roof paint', side:THREE.DoubleSide }),
    tire: new THREE.MeshStandardMaterial({ color:0x222426, roughness:.88 }),
    rim: new THREE.MeshStandardMaterial({ color:0x9ca5ae, roughness:.32, metalness:.71 }),
    glass: new THREE.MeshStandardMaterial({ color:0x26373e, roughness:.19, metalness:.48, side:THREE.DoubleSide }),
    trim: new THREE.MeshStandardMaterial({ color:0x303134, roughness:.53 }),
    front: new THREE.MeshStandardMaterial({ color:0xd9e4ed, emissive:0xffe6c1, emissiveIntensity:0, roughness:.25 }),
    rear: new THREE.MeshStandardMaterial({ color:0x811916, emissive:0xff1709, emissiveIntensity:0, roughness:.30 }),
  };
  nightMaterials.push([material.front,1.85],[material.rear,.92]);
  coupe.traverse(obj => {
    if (obj.isMesh && obj.material.name === 'Brake lens') {
      obj.material.emissive.setHex(0xf12313);
      nightMaterials.push([obj.material,.38]);
    }
  });
  const bounds = new THREE.Box3().setFromObject(coupe);
  const scale = VEHICLES.coupe.length / (bounds.max.z-bounds.min.z);
  const center = bounds.getCenter(new THREE.Vector3());
  coupe.position.set(-center.x*scale,-bounds.min.y*scale,-center.z*scale);
  coupe.scale.setScalar(scale);

  const templates = {
    coupe,
    sedan:buildVehicle(THREE,VEHICLES.sedan,material),
    crossover:buildVehicle(THREE,VEHICLES.crossover,material),
  };
  const dimensions = Object.fromEntries(Object.entries(templates).map(([type,root]) => {
    const size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3());
    return [type,{ width:size.x,length:size.z }];
  }));

  function makeVehicle(type,color) {
    const root = templates[type].clone(true);
    const paint = new THREE.MeshPhysicalMaterial({
      color, roughness:.34, metalness:.43, clearcoat:.76, clearcoatRoughness:.23,
    });
    let roof;
    root.traverse(obj => {
      if (!obj.isMesh) return;
      if (obj.material.name === 'Body paint') obj.material = paint;
      if (obj.material.name === 'Roof paint') {
        roof ??= paint.clone();
        roof.side = THREE.DoubleSide;
        obj.material = roof;
      }
      obj.castShadow = obj.material !== material.glass;
      obj.receiveShadow = true;
    });
    return root;
  }

  return { dimensions, makeVehicle };
}
