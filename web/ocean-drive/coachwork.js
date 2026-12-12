// Fixed details are baked into one indexed buffer per finish on each rigid part.
// The scene's existing disposer owns the finished buffers. Units are metres.
const primitives = new WeakMap();
export function workshop(T, parent) {
  const batches = new Map(), up = new T.Vector3(0,1,0);
  const point = new T.Vector3(), matrix = new T.Matrix4(), normal = new T.Matrix3();
  if (!primitives.has(T)) primitives.set(T,{
    box:new T.BoxGeometry(),ball:new T.SphereGeometry(1,20,14),
    cylinder:new T.CylinderGeometry(1,1,1,12),
  });
  const {box,ball,cylinder}=primitives.get(T);
  let parts=0;
  function add(material,g,x=0,y=0,z=0,sx=1,sy=1,sz=1,rotation=new T.Quaternion()) {
    parts++;
    if (!batches.has(material)) batches.set(material,{p:[],n:[],i:[]});
    const {p,n,i} = batches.get(material), base = p.length/3;
    matrix.compose(point.set(x,y,z),rotation,new T.Vector3(sx,sy,sz));
    normal.getNormalMatrix(matrix);
    for (let k=0;k<g.attributes.position.count;k++) {
      point.fromBufferAttribute(g.attributes.position,k).applyMatrix4(matrix).toArray(p,p.length);
      point.fromBufferAttribute(g.attributes.normal,k).applyNormalMatrix(normal).toArray(n,n.length);
    }
    const mirrored = sx*sy*sz<0;
    for (let k=0;k<g.index.count;k+=3) {
      i.push(base+g.index.getX(k),base+g.index.getX(k+(mirrored?2:1)),base+g.index.getX(k+(mirrored?1:2)));
    }
  }
  function block(m,...args) { add(m,box,...args); }
  function oval(m,...args) { add(m,ball,...args); }
  function link(m,a,b,r) {
    const start=new T.Vector3(...a), axis=new T.Vector3(...b).sub(start);
    const mid=start.addScaledVector(axis,.5), len=axis.length();
    add(m,cylinder,mid.x,mid.y,mid.z,r,len,r,new T.Quaternion().setFromUnitVectors(up,axis.normalize()));
  }
  function tube(m,points,r,steps=12,sides=6) {
    const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));
    add(m,new T.TubeGeometry(curve,steps,r,sides));
  }
  function finish() {
    for (const [material,{p,n,i}] of batches) {
      const geometry=new T.BufferGeometry();
      geometry.setAttribute('position',new T.Float32BufferAttribute(p,3));
      geometry.setAttribute('normal',new T.Float32BufferAttribute(n,3));
      geometry.setIndex(i);
      const mesh=new T.Mesh(geometry,material);
      mesh.receiveShadow=true;
      parent.add(mesh);
    }
    parent.userData.authoredParts=(parent.userData.authoredParts||0)+parts;
    parts=0;
    batches.clear();
  }
  return {add,block,oval,link,tube,finish};
}

// Join equal-size cross sections. Rows follow the long axis, columns the
// perimeter. Wrapping the last column shares normals across the seam.
export function loft(T,rows,closed=true) {
  const width=rows[0].length, indices=[];
  for (let row=1;row<rows.length;row++) {
    for (let col=0;col<width-(closed?0:1);col++) {
      const a=(row-1)*width+col, b=(row-1)*width+(col+1)%width;
      indices.push(a,b,a+width,b,b+width,a+width);
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(rows.flat(2),3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

// Horizontal elliptical sections, e.g. a tapered sleeve or a seat bolster.
// Each row holds height, centre X/Z, lateral and fore-aft radii.
export function profile(T,rows,segments=16) {
  return loft(T,rows.map(([y,x,z,w,d])=>Array.from({length:segments},(_,i)=>{
    const a=2*Math.PI*i/segments;
    return [x+w*Math.cos(a),y,z-d*Math.sin(a)];
  })));
}
