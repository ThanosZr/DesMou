// One soft contact mask per chassis type. Tyre shadows remain at the road
// plane when the sprung mass moves and do not depend on the sun's shadow map.
export function streetEffects(T) {
  const masks = new Map();
  return (root,spec,wheels,running) => {
    const w=spec.width+1.1, l=spec.length+1.3;
    if (!masks.has(spec)) {
      const c=document.createElement('canvas');
      c.width=128; c.height=256;
      const ctx=c.getContext('2d');
      ctx.translate(64,128); ctx.scale(128/w,256/l);
      function spot(x,z,rx,rz,a) {
        ctx.save(); ctx.translate(x,z); ctx.scale(rx,rz);
        const g=ctx.createRadialGradient(0,0,0,0,0,1);
        g.addColorStop(0,'rgba(0,0,0,'+a+')');
        g.addColorStop(.55,'rgba(0,0,0,'+a*.78+')');
        g.addColorStop(1,'rgba(0,0,0,0)');
        ctx.fillStyle=g; ctx.fillRect(-1,-1,2,2); ctx.restore();
      }
      for (const z of [-1,0,1]) spot(0,z*spec.length*.24,spec.width*.74,spec.length*.4,.66);
      for (const {hub} of wheels) spot(hub.position.x,hub.position.z,.32,.49,.95);
      const map=new T.CanvasTexture(c);
      masks.set(spec,new T.MeshBasicMaterial({map,transparent:true,depthWrite:false,toneMapped:false}));
    }
    const contact=new T.Mesh(new T.PlaneGeometry(w,l),masks.get(spec));
    contact.rotation.x=-Math.PI/2;
    contact.position.y=.006;
    root.add(contact);
    if (!running) return () => {};
    // Low-beam light actually falls on the roadway and cars ahead. Only the
    // driven car needs direct light on other objects. Traffic uses road shading.
    if (!spec.driver) return () => {};
    const lamps=[];
    for (const x of [-.54,.54]) {
      const beam=new T.SpotLight(0xffefd6,0,24,.34,.73,2);
      beam.position.set(x,.59,spec.length/2+.1);
      beam.target.position.set(x*1.65,0,9);
      root.add(beam,beam.target);
      lamps.push(beam);
    }
    return night => { for (const light of lamps) light.intensity=night ? 59 : 0; };
  };
}

// A bounded set of lamp pairs in road coordinates. Wet roughness and texture
// break up the longitudinal tail-light streaks before the final tone mapping.
export function roadLighting(T,count) {
  const points=Array.from({length:count},()=>new T.Vector4());
  const state=Array.from({length:count},()=>new T.Vector4());
  function set(i,root,spec,braking,reverse) {
    points[i].set(root.position.x,root.position.z,Math.sin(root.rotation.y),Math.cos(root.rotation.y));
    state[i].set(spec.length*.5,spec.width*.5-.28,braking ? 2.8 : 1,reverse ? 1 : 0);
  }
  function shader(program) {
    program.uniforms.dmCars={value:points};
    program.uniforms.dmLamps={value:state};
    program.fragmentShader=program.fragmentShader.replace('#include <common>', `#include <common>
      uniform vec4 dmCars[${count}], dmLamps[${count}];`).replace('#include <opaque_fragment>',`
      if (uWetness>0.0) {
        float grain = 0.42 + 0.8*dmNoise(vDmWorld.xz * vec2(23.,7.));
        for (int i=0;i<${count};i++) {
          vec4 car=dmCars[i], lamps=dmLamps[i];
          vec2 offset=vDmWorld.xz-car.xy;
          float along=dot(offset,car.zw);
          float lateral=abs(dot(offset,vec2(car.w,-car.z)));
          float d=abs(along)-lamps.x;
          if (d>0. && d<14. && lateral<4.2) {
            float x=lateral-lamps.y;
            if (along<0.) {
              float smear=exp(-d*.74)*exp(-pow(abs(x)/(.15+.14*d),2.));
              vec3 light=mix(vec3(.48,.012,.005)*lamps.z,vec3(.85,.76,.61),lamps.w);
              outgoingLight+=light*smear*grain*smoothstep(0.,.35,d);
            } else {
              float cone=1.-smoothstep(.15,.48+d*.18,abs(x-d*.052));
              outgoingLight+=vec3(.054,.055,.048)*grain*cone*smoothstep(0.,1.4,d)*(1.-smoothstep(2.,14.,d));
            }
          }
        }
      }
      #include <opaque_fragment>`);
  }
  return {set,shader};
}

// The same displacement in the colour, reflection and shadow passes keeps
// the trunk anchored. A travelling gust moves whole crowns, then leaf tips.
export function palmWind(T,material,map) {
  const time={value:0};
  const depth=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,map,alphaTest:material.alphaTest,side:T.DoubleSide});
  for (const m of [material,depth]) m.onBeforeCompile=shader=>{
    shader.uniforms.dmSeconds=time;
    shader.vertexShader=shader.vertexShader.replace('#include <common>',`#include <common>
      uniform float dmSeconds;`).replace('#include <begin_vertex>',`#include <begin_vertex>
      mat4 objectWorld=modelMatrix;
      #ifdef USE_INSTANCING
        objectWorld=modelMatrix*instanceMatrix;
      #endif
      vec3 world=(objectWorld*vec4(transformed,1.)).xyz;
      float phase=dmSeconds*1.35+objectWorld[3].z*.18+objectWorld[3].x*.31;
      float bend=smoothstep(.22,9.,world.y);
      float leaves=smoothstep(4.5,7.,world.y);
      float gust=.18*sin(phase)+.083*sin(phase*1.73+.8);
      float flutter=.065*leaves*sin(dmSeconds*4.6+dot(world.xz,vec2(1.7,1.3)));
      vec3 wind=vec3(gust*bend+flutter,flutter*.62,.07*bend*cos(phase*.79));
      mat3 basis=mat3(objectWorld);
      transformed += (wind*basis)/vec3(dot(basis[0],basis[0]),dot(basis[1],basis[1]),dot(basis[2],basis[2]));`);
  };
  return {depth,advance(dt){time.value+=dt;}};
}
