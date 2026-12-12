import { articulatedSurface } from './assembly.js';

// Wrist relative to the centreline of the rim, in the mirrored palm frame.
export const WRIST=[.021,-.006,-.104];
const fingers=[
  [[.024,.018,.034],[-.008,.032,.039],[-.018,.041,.070],[-.012,.045,.099]],
  [[.029,.033,-.006],[.017,.032,.021],[-.004,.031,.028],[-.025,.030,.013]],
  [[.033,.008,-.006],[.018,.008,.024],[-.008,.009,.029],[-.027,.011,.011]],
  [[.032,-.013,-.012],[.021,-.011,.019],[-.003,-.010,.029],[-.024,-.009,.014]],
  [[.026,-.036,-.018],[.022,-.033,.006],[.006,-.032,.023],[-.014,-.028,.019]],
];

// Project the closed hand out of the rim in wheel space. Invert the weighted
// skin transform per vertex once for relaxed and firm grips. The two corrective
// shapes follow the skeleton, with no CPU vertex iteration in the driving loop.
export function fitGrip(T,arm,wheel,radius,pressure){
  const mesh=arm.surface,g=mesh.geometry;
  if(!arm.fitted){
    const {skinIndex:ids,skinWeight:weights,position}=g.attributes;
    const inverseWheel=wheel.matrixWorld.clone().invert();
    const transform=new T.Matrix4(),v=new T.Vector3(),delta=new T.Vector3();
    const shapes=[];
    for(const force of [0,1]){
      arm.hand.grasp(force);arm.handBone.updateWorldMatrix(true,true);
      const basis=mesh.skeleton.bones.map((b,i)=>inverseWheel.clone().multiply(b.matrixWorld)
        .multiply(mesh.skeleton.boneInverses[i]).multiply(mesh.bindMatrix));
      const shape=new T.Float32BufferAttribute(new Float32Array(position.count*3),3);
      for(let i=0;i<position.count;i++){
        transform.elements.fill(0);
        for(let l=0;l<4;l++){
          const w=weights.getComponent(i,l);if(!w)continue;
          const values=basis[ids.getComponent(i,l)].elements;
          for(let k=0;k<16;k++)transform.elements[k]+=w*values[k];
        }
        v.fromBufferAttribute(position,i).applyMatrix4(transform);
        const radial=Math.hypot(v.x,v.y);
        if(radial<1e-6)continue;
        const d=Math.hypot(radial-radius,v.z);
        if(d>=.020||d<1e-7)continue;
        // A 2 mm transition band keeps the inner knuckles tangent to the leather.
        const push=.01812-d+.00188*(Math.max(0,d-.01624)/.00376)**2;
        const f=(1-radius/radial)*push/d;
        v.x+=v.x*f;v.y+=v.y*f;v.z+=v.z*push/d;
        delta.fromBufferAttribute(position,i);
        v.applyMatrix4(transform.invert()).sub(delta);
        shape.setXYZ(i,v.x,v.y,v.z);
      }
      shapes.push(shape);
    }
    g.morphTargetsRelative=true;g.morphAttributes.position=shapes;mesh.updateMorphTargets();
    arm.fitted=true;arm.hand.grasp(pressure);arm.handBone.updateWorldMatrix(true,true);
  }
  mesh.morphTargetInfluences[0]=1-pressure;mesh.morphTargetInfluences[1]=pressure;
}

export function drivingHand(T,template,arm,bone,index){
  const {side,handBone}=arm,source=template.getObjectByName('hand-form');
  const model={name:side>0?'left-hand':'right-hand',side,source,targets:fingers,
    finish(g,rest){
      const colors=[];
      for(let i=0;i<rest.count;i++){
        const x=rest.getX(i),z=rest.getZ(i),y=rest.getY(i);
        const crease=.075*Math.cos(z*656+y*112)*Math.exp(-((z-.109)**2)/.00076);
        const shade=.96+crease+.04*Math.sin(713*x+92*y)-.15*Math.max(0,1-z/.036);
        colors.push(shade,shade*.96,shade*.94);
      }
      g.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    }};
  const part=articulatedSurface(T,model,handBone,bone,index);
  const grip=new T.Group();grip.name=model.name+'-contact';
  grip.scale.x=side;grip.position.set(-side*WRIST[0],-WRIST[1],-WRIST[2]);
  handBone.add(grip);
  grip.grasp=(pressure,stand=false)=>part.pose(i=>stand?0:1-(1-pressure)*(.012+.004*i));
  arm.hand=grip;arm.digits=part.chains;arm.bindHand=part.bind;
}
