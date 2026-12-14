import { workshop } from './coachwork.js';

// Millimetre-scale facial details in head space. Retain the original UVs and colour map.
export function portrait(T,face,group,eyes) {
  const geo=face.geometry, pos=geo.attributes.position;
  const skin=face.material=face.material.clone();
  skin.color.setHex(0xe4c6b3);skin.roughness=.69;
  geo.setAttribute('restFace',pos.clone());
  skin.onBeforeCompile=shader=>{
    shader.uniforms.stubble={value:skin.userData.stubble??1};
    shader.vertexShader='attribute vec3 restFace; varying vec3 vRest;\n'+shader.vertexShader
      .replace('#include <begin_vertex>','#include <begin_vertex>\n vRest=restFace;');
    shader.fragmentShader='uniform float stubble; varying vec3 vRest;\n'+shader.fragmentShader
      .replace('#include <color_fragment>',`#include <color_fragment>
        vec3 p=vRest*1000.;
        vec2 st=vec2(abs(p.x),p.y);
        vec2 pore=vec2(p.x+.34*p.z,p.y+.13*p.z)*2.5;
        float skinDetail=1.-smoothstep(.6,2.,max(length(dFdx(pore)),length(dFdy(pore))));
        float grain=mix(.5,fract(sin(dot(floor(pore),vec2(12.99,48.73)))*1174.),skinDetail);
        float cheek=smoothstep(14.,55.,st.x)*smoothstep(-2.,30.,p.z);
        float beard=(1.-smoothstep(-28.,1.,p.y+14.-cheek*31.))*smoothstep(-8.,43.,p.z);
        beard=max(beard,(1.-smoothstep(3.,11.,abs(p.y+14.+.13*st.x)))*(1.-smoothstep(14.,27.,st.x)));
        beard*=smoothstep(4.,10.,length(vec2(st.x*.37,p.y+23.)));
        float orbit=1.-smoothstep(6.,22.,length((st-vec2(30.,40.))*vec2(.65,1.3)));
        float brow=1.-smoothstep(1.7,4.6,abs(p.y-52.-3.*sin((st.x-18.)*.092)));
        brow*=smoothstep(9.,17.,st.x)*(1.-smoothstep(42.,54.,st.x))*smoothstep(55.,82.,p.z);
        float lips=(1.-smoothstep(2.5,6.8,abs(p.y+22.+.083*st.x)))*(1.-smoothstep(14.,25.,st.x))*smoothstep(88.,107.,p.z);
        diffuseColor.rgb*=mix(vec3(1.),vec3(.97,.62,.62),lips);
        float underHair=1.-smoothstep(75.,96.,p.y);
        diffuseColor.rgb*=mix(vec3(1.),vec3(.22,.235,.25),stubble*beard*(.54+.32*grain));
        diffuseColor.rgb*=1.-.18*orbit-.16*(1.-underHair)-.045*grain;
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.038,.019,.012),brow*(.51+.31*grain));
      `).replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
        float tzone=exp(-pow(abs(vRest.x)/.021,2.))*smoothstep(-.018,.005,vRest.y);
        roughnessFactor=clamp(.72-.17*tzone+.035*(grain-.5),.49,.78);
      `);
  };
  // Fitted brows follow the mesh instead of a decal on a flat billboard.
  const strokes=[],ray=new T.Raycaster(),normal=new T.Vector3(0,0,-1);
  face.updateMatrixWorld(true);
  for(const [x,y,z] of eyes) {
    const sign=Math.sign(x);
    for(let i=0;i<60;i++){
      const u=i/59,dx=sign*(.012+u*.039),dy=.052+.003*Math.sin((Math.abs(dx)-.018)*92);
      ray.set(new T.Vector3(dx,dy,.145),normal);
      const h=ray.intersectObject(face,false)[0];
      if(!h)continue;
      for(let j=0;j<3;j++){
        const d=.002*Math.sin(i*17+j*2.2),len=.003*(1-.65*u);
        strokes.push(dx,dy+d-.001,h.point.z+.00075,dx+sign*.003,dy+d+len,h.point.z+.0007);
      }
    }
  }
  const lines=new T.BufferGeometry();lines.setAttribute('position',new T.Float32BufferAttribute(strokes,3));
  group.add(new T.LineSegments(lines,new T.LineBasicMaterial({color:0x342017,transparent:true,opacity:.24})));
  const blink=pos.clone();
  for(let i=0;i<pos.count;i++){
    const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i),dx=Math.abs(x)-.02931,dy=y-.03887;
    if(Math.abs(dx)>.017||Math.abs(dy)>.014||z<.089)continue;
    const falloff=Math.max(0,Math.min(1,(.016-Math.abs(dx))/.005,(.014-Math.abs(dy))/.006));
    const ny=y-falloff*(dy+.001);
    const sphere=.083435+Math.sqrt(Math.max(0,.0122**2-dx**2-(ny-.03887)**2));
    blink.setXYZ(i,x,ny,Math.max(z,sphere+.00025));
  }
  geo.morphAttributes.position=[blink];
}

// A rigid accessory attached to the anatomical head, including arms behind the ears.
export function sunglasses(T,head){
  const root=new T.Group();root.name='sunglasses';head.add(root);
  const frame=new T.MeshPhysicalMaterial({color:0x151b1c,roughness:.31,clearcoat:.6});
  const lens=new T.MeshPhysicalMaterial({color:0x263936,metalness:.18,roughness:.095,
    clearcoat:1,clearcoatRoughness:.06,side:T.DoubleSide});
  const s=workshop(T,root);
  for(const sign of [-1,1]){
    const points=[];
    for(let i=0;i<=48;i++){
      const a=i/48*Math.PI*2,x=sign*(.033+.026*Math.cos(a)),y=.039+.017*Math.sin(a);
      points.push([x,y,.108-Math.abs(x)*.085]);
    }
    s.tube(frame,points,.0023,48,8);
    const g=new T.CircleGeometry(1,48);g.scale(.025,.016,1);
    const glass=new T.Mesh(g,lens);glass.position.set(sign*.033,.039,.106);glass.rotation.y=sign*.085;root.add(glass);
    s.tube(frame,[[sign*.059,.044,.103],[sign*.071,.047,.075],[sign*.075,.043,-.004],[sign*.070,.03,-.034]],.0024,18,8);
    s.oval(frame,sign*.011,.029,.103,.003,.006,.003);
  }
  s.tube(frame,[[-.009,.042,.108],[0,.045,.112],[.009,.042,.108]],.002,10,8);
  s.finish();root.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
  return root;
}

// Specular cornea, limbal ring, iris fibres and catch-light move with gaze.
export function eyePair(T,group,eyes) {
  const canvas=document.createElement('canvas');canvas.width=canvas.height=256;
  const c=canvas.getContext('2d');c.translate(128,128);
  c.fillStyle='#252824';c.beginPath();c.arc(0,0,127,0,Math.PI*2);c.fill();
  for(let i=0;i<960;i++){
    const t=i*.006545;
    c.strokeStyle='hsl('+(42+Math.sin(i*13)*14)+' 29% '+(29+Math.sin(i*53)*10)+'%)';
    c.lineWidth=1.7;c.beginPath();c.moveTo(40*Math.cos(t),40*Math.sin(t));
    const r=109+8*Math.sin(i*14);c.lineTo(r*Math.cos(t),r*Math.sin(t));c.stroke();
  }
  c.fillStyle='#100d0b';c.beginPath();c.arc(0,0,53,0,Math.PI*2);c.fill();
  c.fillStyle='#ffffe8';c.beginPath();c.arc(-27,-39,12,0,Math.PI*2);c.fill();
  const map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace;
  const iris=new T.MeshPhysicalMaterial({map,roughness:.18,clearcoat:1,transparent:true,alphaTest:.3});
  const sclera=new T.MeshStandardMaterial({color:0xaaa49c,roughness:.33});
  // A shallow convex cap remains visible at grazing angles.
  const cap=new T.RingGeometry(0,.00625,36,6);
  const p=cap.attributes.position,uv=cap.attributes.uv;
  for(let i=0;i<p.count;i++){
    const x=p.getX(i),y=p.getY(i);
    p.setZ(i,Math.sqrt(.01224**2-x*x-y*y));
    uv.setXY(i,.5+x/.0125,.5+y/.0125);
  }
  cap.computeVertexNormals();
  return eyes.map(([x,y,z])=>{
    const eye=new T.Mesh(new T.SphereGeometry(.0119,32,20),sclera);
    eye.position.set(x,y,z);group.add(eye);
    eye.add(new T.Mesh(cap,iris));return eye;
  });
}
