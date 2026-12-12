// Position anchored material variation. The same field runs across the edges
// of adjacent rocks and remains stable as the camera moves.
const rockField=`
  varying vec3 vIsland;
  float salt(vec3 p){
    p=fract(p*vec3(.1031,.103,.0973));
    p+=dot(p,p.yxz+33.33);
    return fract((p.x+p.y)*p.z);
  }
  float grain3(vec3 p) {
    vec3 k=floor(p),f=fract(p); f=f*f*(3.-2.*f);
    vec3 u=vec3(1.,0.,0.);
    return mix(mix(mix(salt(k),salt(k+u),f.x),mix(salt(k+u.yxy),salt(k+u.yxy+u),f.x),f.y),
      mix(mix(salt(k+u.yyx),salt(k+u.yyx+u),f.x),mix(salt(k+u.yxx),salt(k+1.),f.x),f.y),f.z);
  }
`;
export function limestone(m,scale){
  m.customProgramCacheKey=()=>'limestone-'+scale;
  m.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 vIsland;\n'+shader.vertexShader.replace('#include <project_vertex>',`
      vec4 ridge=vec4(transformed,1.);
      #ifdef USE_INSTANCING
        ridge=instanceMatrix*ridge;
      #endif
      vIsland=(modelMatrix*ridge).xyz;
      #include <project_vertex>`);
    shader.fragmentShader=rockField+shader.fragmentShader
      .replace('#include <color_fragment>',`#include <color_fragment>
        vec3 s=vIsland*${scale.toFixed(3)};
        float k=grain3(s*.7);
        s.y+=.21*s.z-.13*s.x+.23*k;
        vec3 vein=s*vec3(1.05,4.7,1.05);
        float layers=grain3(vein)+.57*grain3(vein*2.35)+.24*grain3(vein*6.3);
        float noise=grain3(s*11.)+.57*grain3(s*29.)+.28*grain3(s*81.);
        float crease=smoothstep(.22,.96,layers+.37*noise-.26);
        float porous=clamp(.17+.51*crease+.56*noise+.28*k,.22,1.26);
        diffuseColor.rgb*=mix(vec3(.41,.36,.33),vec3(.98,.94,.88),k)*porous;
        diffuseColor.rgb*=mix(.53,1.,smoothstep(-.4,.51,vIsland.y));
      `)
      .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
        float rockHeight=.036*layers+.012*noise;
        vec3 dx=dFdx(vViewPosition),dy=dFdy(vViewPosition);
        vec3 rx=cross(dy,normal),ry=cross(normal,dx);
        float det=dot(dx,rx);
        vec3 grad=sign(det)*(dFdx(rockHeight)*rx+dFdy(rockHeight)*ry);
        normal=normalize(normal+grad/max(1e-5,abs(det)));
      `);
  };
}

// A single procedural cutout for clusters of needles or scrub. Each card
// belongs to a 3D crown, with crossed axes, altitude and colour variation.
export function foliage(T,random){
  const canvas=document.createElement('canvas');
  canvas.width=canvas.height=512;
  const c=canvas.getContext('2d');
  for(let i=0;i<190;i++){
    const a=6.283*random(),l=189*Math.sqrt(random());
    const x=256+Math.cos(a)*l,y=256+Math.sin(a)*l*.79;
    const value=76+Math.floor(random()*148);
    c.strokeStyle='rgb('+value+','+value+','+value+')';
    c.lineWidth=2.3;
    c.beginPath();c.moveTo(256,308);c.lineTo(x,y);c.stroke();
    for(let j=0;j<68;j++){
      const b=random()*Math.PI*2,r=Math.sqrt(random());
      const u=x+Math.sin(b)*r*47,v=y+Math.cos(b)*r*39;
      const light=Math.min(255,value+(random()-.37)*64);
      c.fillStyle='rgb('+light+','+light+','+light+')';
      c.beginPath();c.ellipse(u,v,1.1+random()*3.8,2.4+random()*6.2,b,0,Math.PI*2);c.fill();
    }
  }
  const map=new T.CanvasTexture(canvas);
  return new T.MeshStandardMaterial({map,side:T.DoubleSide,alphaTest:.39,roughness:.98,
    emissiveMap:map,emissive:0x27300b,emissiveIntensity:.39});
}

export function coastlinePalms(T,terrain,model,bank,wind,instanceModel,placements){
  bank.palm.flipY=false;bank.palm.needsUpdate=true;
  const material=new T.MeshStandardMaterial({map:bank.palm,alphaTest:.46,side:T.DoubleSide,
    emissiveMap:bank.palm,emissive:0x969851,emissiveIntensity:.26});
  const breeze=wind(T,material,bank.palm);
  model.traverse(o=>{if(o.isMesh){o.material=material;o.customDepthMaterial=breeze.depth;o.castShadow=o.receiveShadow=true;}});
  const bounds=new T.Box3().setFromObject(model),tmp=new T.Object3D();
  const transforms=placements.map(([x,y,n,h,a])=>{
    const f=h/(bounds.max.y-bounds.min.y);
    tmp.scale.set(f*.85,f,f*.85);tmp.rotation.y=a;
    tmp.position.set(x,y-bounds.min.y*f,-n);tmp.updateMatrix();return tmp.matrix.clone();
  });
  instanceModel(T,model,transforms,terrain);
  return {advance:dt=>breeze.advance(dt),light:night=>{material.emissiveIntensity=night?.014:.26;}};
}
