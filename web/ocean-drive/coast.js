// Metres, seconds, Y up. The same deep-water components drive the surface and flotation.
const swell=[[.115,.83,.31],[.068,1.43,-.66],[.027,2.1,2.21]];
export function wave(x,z,t){
  let h=0;
  for(const [a,k,l] of swell)h+=a*Math.sin(k*x+l*z+Math.sqrt(9.81*Math.hypot(k,l))*t);
  return h;
}

export function mooring(x,z){
  const dt=1/120, mass=96, radius=.37, area=Math.PI*radius**2;
  const spring=1025*9.81*area,drag=2*.74*Math.sqrt(spring*mass);
  let y=0,v=0,t=0,carry=0,rx=0,rz=0;
  return {
    reset(){y=v=t=carry=rx=rz=0;},
    advance(seconds){
      carry+=Math.max(0,Math.min(.2,seconds));
      while(carry>=dt-1e-10){
        carry-=dt;t+=dt;
        const h=wave(x,z,t),draft=mass*9.81/spring;
        const submerged=Math.min(.59,Math.max(0,draft+h-y));
        const force=spring*submerged-mass*9.81-drag*v;
        v+=force*dt/mass;y+=v*dt;
        const gradient=(a,b)=>Math.atan((wave(x+a,z+b,t)-wave(x-a,z-b,t))/(2*radius));
        rx+=(-gradient(0,radius)-rx)*.061;rz+=(gradient(radius,0)-rz)*.061;
      }
      return {y,v,rx,rz,t};
    },
  };
}

export function coast(T,parent,mid,quality){
  const time={value:0},resolution=[90,144,236,320][quality];
  const geometry=new T.PlaneGeometry(445,590,resolution,resolution);
  geometry.rotateX(-Math.PI/2);
  // Concentrate vertices near the marker and the shore. Keep the distant horizon.
  const xyz=geometry.attributes.position;
  for(let i=0;i<xyz.count;i++){
    const u=xyz.getX(i)/445+.5,v=xyz.getZ(i)/295;
    const depth=v<0?-(.24*-v+.76*(-v)**3):.24*v+.76*v**3;
    xyz.setXYZ(i,445*(.071*u+.929*u**3-.5),0,295*depth);
  }
  const surface=new T.MeshStandardMaterial({color:0x09656f,roughness:.295,metalness:0});
  const terms=swell.map(([a,k,l])=>
    'h+='+a+'*sin('+k+'*p.x+('+l+')*p.y+'+Math.sqrt(9.81*Math.hypot(k,l)).toFixed(8)+'*uTime);').join('\n');
  surface.onBeforeCompile=shader=>{
    shader.uniforms.uTime=time;
    const fn='uniform float uTime; varying vec2 oceanXZ; float swell(vec2 p){float h=0.;'+terms+'return h;}\n';
    shader.vertexShader=fn+shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\n oceanXZ=(modelMatrix*vec4(position,1.)).xz; transformed.y+=swell(oceanXZ);');
    shader.fragmentShader=fn+`
      float odHeight(vec2 xy){
        vec3 p=fract(xy.xyx*vec3(.1031,.1030,.0973));
        p+=dot(p,p.yzx+33.33);
        return fract((p.x+p.y)*p.z);
      }
      vec2 odSlope(vec2 p){
        vec2 i=floor(p),f=fract(p),w=f*f*(3.-2.*f);
        float a=odHeight(i),b=odHeight(i+vec2(1.,0.)),c=odHeight(i+vec2(0.,1.)),d=odHeight(i+1.);
        return 6.*f*(1.-f)*vec2(mix(b-a,d-c,w.y),mix(c-a,d-b,w.x));
      }
    `+shader.fragmentShader.replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
      vec2 p=oceanXZ;
      float h=swell(p);
      vec2 slope=(vec2(swell(p+vec2(.05,0.)),swell(p+vec2(0.,.05)))-h)*20.;
      // Wind ripples only perturb normals. Filter unresolved bands by their pixel footprint.
      vec2 footprint=fwidth(p);
      float span=max(footprint.x,footprint.y);
      vec2 q=p+vec2(.067,-.033)*uTime;
      q+=.132*sin(q.yx*2.7+.61*uTime)+.073*cos(q.xy*3.1-.48*uTime);
      float shear=sin(3.1*q.y+1.6*q.x);
      float wind=.69+.21*shear+.10*cos(.92*q.x-1.6*q.y+uTime);
      vec2 ripple=odSlope(q*vec2(4.6,3.8)+vec2(1.3,-1.7)*uTime);
      slope+=wind*.155*ripple*(1.-smoothstep(.055,.36,span));
      q+=.045*ripple;
      vec2 chop=odSlope(mat2(12.,-7.3,5.1,9.3)*q+vec2(-2.2,-1.6)*uTime);
      slope+=wind*.126*chop*(1.-smoothstep(.026,.12,span));
      vec2 capillary=odSlope(q*vec2(38.,32.)+.23*chop+vec2(3.1,-2.8)*uTime);
      slope+=.091*capillary*(1.-smoothstep(.004,.056,span));
      normal=normalize(mat3(viewMatrix)*vec3(-slope.x,1.,-slope.y));
      diffuseColor.rgb*=mix(vec3(.99,1.14,1.02),vec3(.28,.44,.69),smoothstep(80.,160.,p.x))*(.84+.63*h);
      // Clear shallow water darkens with optical path length.
      float facing=max(.0,dot(normal,normalize(vViewPosition)));
      diffuseColor.rgb*=.36+.79*smoothstep(.03,.72,facing);
    `);
  };
  const sea=new T.Mesh(geometry,surface);sea.position.set(296.5,-.14,-mid*.15);sea.name='Atlantic';parent.add(sea);
  const red=new T.MeshStandardMaterial({color:0xb12c18,roughness:.48});
  const white=new T.MeshStandardMaterial({color:0xf0eee0,metalness:.22});
  const dark=new T.MeshStandardMaterial({color:0x203033,metalness:.7});
  const template=new T.Group();
  for(const [top,bottom,height,y,m] of [[.37,.28,.46,-.05,dark],[.33,.37,.22,.29,red],
    [.20,.33,.13,.465,white],[.12,.20,.28,.67,red],[.027,.036,.43,1,dark],[.061,.061,.084,1.25,white]]){
    const part=new T.Mesh(new T.CylinderGeometry(top,bottom,height,28),m);part.position.y=y;template.add(part);
  }
  // Rubber collars, moulded seams and a tide mark.
  for(const [r,y,t,m] of [[.35,.04,.018,dark],[.371,.188,.014,red],[.33,.397,.010,white],[.12,.807,.012,red]]){
    const ring=new T.Mesh(new T.TorusGeometry(r,t,6,36),m);
    ring.rotation.x=Math.PI/2;ring.position.y=y;template.add(ring);
  }
  const floats=[-9,6,29,53,81,111,135].map((north,i)=>{
    const buoy=template.clone(),x=86+i%2*4;buoy.position.set(x,-.14,-north);buoy.name='moored-marker';
    parent.add(buoy);return {buoy,body:mooring(x,-north)};
  });
  return {
    reset(){for(const f of floats)f.body.reset();this.update(0);},
    update(dt){for(const {buoy,body} of floats){
      const p=body.advance(dt);time.value=p.t;buoy.position.y=p.y-.14;buoy.rotation.set(p.rx,0,p.rz);
    }},
  };
}
