import { mooring } from './coast.js';

export const seaLevel=-16;
export function mediterranean(T,terrain,quality,renderer,scene){
  // Render only the far terrain and boats, excluding the sea and the cockpit.
  const reflection=quality>=2 ? new T.WebGLRenderTarget(quality===3?1024:640,quality===3?576:360) : null;
  const mirror=new T.PerspectiveCamera(), vp=new T.Matrix4(),heading=new T.Vector3(),clear=new T.Color();
  mirror.layers.set(2);
  let stamp=-Infinity;
  function reflect(camera,now){
    if(!reflection||now-stamp<32)return;
    stamp=now;
    camera.updateMatrixWorld();
    mirror.position.copy(camera.position);mirror.position.y=2*seaLevel-camera.position.y;
    camera.getWorldDirection(heading);heading.y*=-1;
    mirror.up.copy(camera.up);mirror.up.y*=-1;mirror.lookAt(heading.add(mirror.position));
    mirror.projectionMatrix.copy(camera.projectionMatrix);
    mirror.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    mirror.updateMatrixWorld();
    vp.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
    const previous=renderer.getRenderTarget(),auto=renderer.shadowMap.autoUpdate,alpha=renderer.getClearAlpha();
    renderer.getClearColor(clear);renderer.shadowMap.autoUpdate=false;
    try{
      renderer.setRenderTarget(reflection);renderer.setClearColor(0,0);
      renderer.render(scene,mirror);
    }finally{
      renderer.setRenderTarget(previous);renderer.setClearColor(clear,alpha);renderer.shadowMap.autoUpdate=auto;
    }
  }
  for(const light of scene.children)if(light.isLight)light.layers.enable(2);
  const waterTime={value:0}, sun={value:new T.Vector3(.83,.67,.27).normalize()}, phase={value:0};
  const sea=new T.ShaderMaterial({
    uniforms:{uTime:waterTime,uSun:sun,uPhase:phase,uMirror:{value:reflection?.texture??null},uVP:{value:vp},uQuality:{value:quality}},
    vertexShader:`
      varying vec3 coord;
      uniform float uTime;
      void main(){
        coord=(modelMatrix*vec4(position,1.)).xyz;
        vec2 p=coord.xz;
        coord.y+=.115*sin(dot(p,vec2(.83,.31))+2.948*uTime)
                +.068*sin(dot(p,vec2(1.43,-.66))+3.931*uTime)
                +.027*sin(dot(p,vec2(2.1,2.21))+5.47*uTime);
        gl_Position=projectionMatrix*viewMatrix*vec4(coord,1.);
      }`,
    fragmentShader:`
      varying vec3 coord;
      uniform vec3 uSun;
      uniform sampler2D uMirror;
      uniform mat4 uVP;
      uniform float uQuality;
      uniform float uTime,uPhase;
      float hash(vec2 p) {
        vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
        q+=dot(q,q.yzx+33.33);
        return fract((q.x+q.y)*q.z);
      }
      float noise(vec2 p){
        vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
        return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
      }
      void main(){
        vec2 p=coord.xz;
        float t=uTime;
        vec3 view=normalize(cameraPosition-coord);
        float dist=length(cameraPosition-coord);
        vec2 q=vec2(p.x*.62,p.y)*.71;
        vec2 flow=vec2(.24,-.29)*t;
        float r=noise(q+flow)+.41*noise(2.4*q-flow)+.17*noise(5.2*q+flow);
        vec2 w=p+vec2(.31,-.42)*t;
        vec2 ramp=vec2(noise(w*.84)-.5,noise(w*.66+7.)-.5);
        vec2 high=vec2(noise(w*2.6+flow)-.5,noise(w*3.3-flow)-.5);
        float fine=1.-smoothstep(.07,.6,max(fwidth(p.x),fwidth(p.y)));
        vec2 slope=.12*ramp+.13*high*fine;
        slope+=.034*vec2(cos(dot(p,vec2(.83,.31))+2.948*t),cos(dot(p,vec2(1.43,-.66))+3.931*t));
        vec3 norm=normalize(vec3(slope.x,1.,slope.y));
        float fres=.018+.53*pow(1.-clamp(dot(view,norm),0.,1.),5.);
        float n=-p.y;
        float d=p.x-(26.*sin(n/51.+.44)+7.*sin(n/26.+.5)+8.*sin(n/114.));
        float shelf=1.-smoothstep(25.,116.,d+14.*noise(p*.076)+9.*noise(p*.19));
        float patches=.65*noise(p*.065)+.35*noise(p*.32);
        vec3 deep=mix(vec3(.001,.077,.154),vec3(.009,.59,.56),shelf*(.62+.6*patches));
        vec3 sky=mix(vec3(.16,.42,.72),vec3(1.,.55,.29),uPhase);
        if(uQuality>1.5){
          vec4 uv=uVP*vec4(coord,1.);
          vec2 pos=.5+.5*uv.xy/max(.01,uv.w)+slope*vec2(.14,.43);
          vec4 refl=texture2D(uMirror,clamp(pos,0.,1.));
          float edge=min(min(pos.x,pos.y),min(1.-pos.x,1.-pos.y));
          sky=mix(sky,refl.rgb,smoothstep(.0,.018,edge)*refl.a);
        }
        float glint=max(0.,dot(norm,normalize(uSun+view)));
        vec3 col=mix(deep*(.74+.32*r),sky*(.83+.18*r),fres);
        float shimmer=pow(glint,900.)*7.+.52*pow(glint,90.);
        col+=vec3(1.,.77,.4)*shimmer;
        col=mix(col,col*vec3(.69,.46,.39)+vec3(.145,.044,.017)*fres,smoothstep(.05,.56,uPhase));
        float foam=(1.-smoothstep(1.,3.8,abs(d-17.-sin(n*.31)*1.6-r*1.8)))*smoothstep(.42,.93,r);
        col=mix(col,vec3(.74,.97,.98),foam);
        col=mix(col,mix(vec3(.51,.68,.78),vec3(.76,.44,.28),uPhase),smoothstep(178.,810.,dist)*.78);
        col*=mix(vec3(1.),vec3(.035,.06,.13),smoothstep(.65,1.,uPhase));
        gl_FragColor=vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  const steps=[90,144,210,270][quality];
  const grid=new T.PlaneGeometry(1850,3500,steps,steps*2);
  grid.rotateX(-Math.PI/2);
  const a=grid.attributes.position;
  for(let i=0;i<a.count;i++){
    const u=a.getX(i)/1850+.5,v=a.getZ(i)/1750;
    a.setXYZ(i,-80+1850*(.13*u+.87*u**3),0,1750*(.28*v+.72*v**3));
  }
  const sheet=new T.Mesh(grid,sea);
  sheet.position.set(0,seaLevel,-300);terrain.add(sheet);
  const white=new T.MeshStandardMaterial({color:0xf4eee2,side:T.DoubleSide});
  const blue=new T.MeshStandardMaterial({color:0x142232,roughness:.27});
  const rope=new T.MeshStandardMaterial({color:0x847968});
  const hull=new T.SphereGeometry(1,24,10);
  const box=new T.BoxGeometry(),mast=new T.CylinderGeometry(.036,.054,1,7);
  const sails=[];
  for(const [low,high,z,top,end,belly] of [[2.08,11.3,.19,2.38,4.2,.51],[1.53,10.6,-.26,1.04,-4.8,.39]]){
    const sail=new T.PlaneGeometry(1,1,16,14);
    const pos=sail.attributes.position;
    for(let i=0;i<pos.count;i++){
      const u=pos.getX(i)+.5,v=pos.getY(i)+.5;
      const curve=belly*Math.sin(Math.PI*u)*(1-v);
      pos.setXYZ(i,curve+.11*u,(1-v)*(low+u*(top-low))+v*high,z+(end-z)*u*(1-v));
    }
    sail.computeVertexNormals();sails.push(sail);
  }
  const lines=new T.CylinderGeometry(.013,.013,1,5);
  const deck=new T.MeshStandardMaterial({color:0xb99163,roughness:.65});
  const yachts=[];
  for(const [x,n,yaw,scale,full] of [[93,58,.93,1.46,true],[144,98,2,1.61,true],[107,126,1.4,.84,false],
    [78,165,.36,.91,true],[103,249,1.81,1.23,false],[66,306,-.9,1.06,true],[91,358,.6,1.24,true],
    [134,424,.55,1,false],[110,483,1.78,1.5,true],[96,558,.55,.79,true],[87,645,.93,1.14,true]]){
    const boat=new T.Group();
    function part(g,m,y,w=1,h=1,l=1,z=0){
      const o=new T.Mesh(g,m);o.scale.set(w,h,l);o.position.set(0,y,z);boat.add(o);
    }
    part(hull,white,.16,1.76,1,5.86);
    part(hull,blue,.12,1.79,.48,5.95);
    part(box,white,1,2.15,.62,3.6,.68);
    part(box,blue,1.21,2.19,.25,3.65,.68);
    part(mast,rope,6.42,1,11,1);
    part(mast,rope,1.94,1,4,1,1.9);boat.children.at(-1).rotation.x=Math.PI/2;
    if(full)for(const panel of sails)part(panel,white,0);
    part(hull,deck,.66,1.57,.26,5.06);
    for(const dir of [-1,1]){
      part(lines,rope,6.03,1,11.39,1,2.42*dir);
      boat.children.at(-1).rotation.x=-dir*.44;
    }
    for(let j=-2;j<=2;j++){
      part(mast,blue,.58,1.9,.45,1.9,j*1.03);
      const port=boat.children.at(-1);
      port.rotation.z=Math.PI/2;port.scale.y=3.12-.13*j*j;
    }
    boat.traverse(o=>o.layers.enable(2));
    boat.position.set(x,seaLevel,-n);boat.scale.setScalar(scale);boat.rotation.y=yaw;
    terrain.add(boat);yachts.push({boat,body:mooring(x,-n)});
  }
  return {
    reflect,dispose(){reflection?.dispose();},
    light(night,dusk,dir){stamp=-Infinity;phase.value=night?1:dusk?.56:0;sun.value.copy(dir);},
    update(dt){
      waterTime.value+=Math.min(.2,dt);
      for(const {boat,body} of yachts){
        const p=body.advance(dt);boat.position.y=seaLevel+p.y;
        boat.rotation.x=.22*p.rx;boat.rotation.z=.29*p.rz;
      }
    },
    reset(){waterTime.value=0;for(const {body} of yachts)body.reset();this.update(0);},
  };
}
