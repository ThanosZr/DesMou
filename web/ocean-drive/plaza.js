import { workshop, profile } from './coachwork.js';
import { buildHuman } from './human.js';
import { linen, locks } from './tailor.js';
import { offsetX, tangent } from './route.js';

// A terrace in a cut in the hill. The same transform places the people,
// furniture and the travelling camera. +X faces the water, +Z faces south.
export const CAFE_NORTH=121;
export const terrace=(n,d=0)=>Math.abs(n-CAFE_NORTH)<21&&d<18;

export function village(T,terrain,template,quality){
  const plaza=new T.Group();
  plaza.name='Cala Clara';
  plaza.position.set(offsetX(CAFE_NORTH,-9.4),.15,-CAFE_NORTH);
  plaza.rotation.y=-tangent(CAFE_NORTH);
  terrain.add(plaza);
  const mood=new T.Group();plaza.add(mood);
  const shop=workshop(T,mood);
  const {block,link,oval,tube}=shop;
  const mat=(color,roughness=.81)=>new T.MeshStandardMaterial({color,roughness});
  const faience=mat(0xfff3d9,.25),wall=mat(0xfffaeb),ochre=mat(0xc69b71),tile=mat(0xdac6a9);
  const cedar=mat(0x865130),cane=mat(0xc39658),blue=mat(0x307578),deep=mat(0x123339);
  const clay=mat(0xb9613b),ash=mat(0x54301e),iron=mat(0x262227,.45),cream=mat(0xffe6af);
  const lamp=mat(0xffedb5);lamp.emissive.setHex(0xffab49);
  const plant=mat(0x425921),lime=mat(0x739331),petal=mat(0xcc1e56),pink=mat(0xff7897);
  // Grain in object space stays still through a moving camera and daylight changes.
  for(const material of [wall,clay,tile,blue,cedar,ochre,cane]){
    material.onBeforeCompile=shader=>{
      shader.vertexShader='varying vec3 vSurface;\n'+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\n vSurface=position;');
      shader.fragmentShader='varying vec3 vSurface;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        vec3 p=vSurface;
        float sand=fract(sin(dot(floor(p*480.),vec3(19.2,72.4,17.1)))*1476.);
        float patina=sin(21.*p.x+sin(28.*p.z+sin(16.*p.y))+5.*p.y);
        float shade=smoothstep(.04,.68,p.y);
        diffuseColor.rgb*=mix(.76,1.,shade)*(.904+.091*sand+.051*patina);
      `);
    };
  }
  const round=(m,x,y,z,r,h,n=20)=>shop.add(m,new T.CylinderGeometry(r,r,h,n),x,y,z);
  let seed=3617;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  block(tile,-2,-.18,0,10.6,.36,31);
  for(let i=0;i<34;i++)block(ochre,3.32,-.087,(i-16.5)*.906,.16,.17,.89);
  // Three adjoining whitewashed houses with recessed openings, shutters
  // and a habitable roof terrace. Leave the entrance recessed in the centre.
  for(const [z,width,h,front] of [[0,10.1,3.76,-2.36],[9.55,9,6.58,-2.95],[-10.3,10.5,4.76,-2.72]]){
    block(wall,front-3.79,h/2,z,7.23,h,width);
    block(wall,front-3.67,h+.095,z,7.62,.21,width+.24);
    block(tile,front-3.6,h+.224,z,7.7,.063,width+.29);
    for(const side of [-1,1])block(wall,front-.24,h/2,z+side*(width/2-.23),.63,h,.46);
    for(const j of [-1,0,1]){
      const door=!j,mid=z+j*3.23,top=2.53,bottom=door?.01:.89;
      const half=door?.72:.58;
      block(deep,front-.132,(top+bottom)/2,mid,.13,top-bottom,half*2);
      block(ochre,front+.02,top+.087,mid,.31,.149,2*half+.37);
      block(tile,front+.025,bottom-.044,mid,.41,.098,2*half+.29);
      for(const s of [-1,1]){
        block(blue,front-.04,(top+bottom)/2,mid+s*half,.135,top-bottom,.096);
        block(blue,front+.018,(top+bottom)/2,mid+s*half*1.52,.11,top-bottom,half*.89);
        for(let l=0;l<14;l++)block(deep,front+.078,bottom+.1+(top-bottom-.2)*l/13,mid+s*half*1.52,.027,.026,half*.71);
        for(const y of [bottom+.18,top-.18])block(iron,front+.098,y,mid+s*half*1.29,.025,.052,.21);
      }
      if(!door){
        block(cedar,front-.029,1.71,mid,.066,1.62,.052);
        block(cedar,front-.029,1.84,mid,.067,.051,1.19);
      }
      if(h>5){
        block(blue,front-.06,4.66,mid,.29,1.56,1.43);
        block(deep,front+.096,4.66,mid,.057,1.36,1.22);
        block(wall,front+.36,3.79,mid,1.21,.2,2.4);
        for(let k=-6;k<=6;k++)link(iron,[front+.9,3.87,mid+k*.18],[front+.9,4.72,mid+k*.18],.019);
        link(iron,[front+.9,4.72,mid-1.11],[front+.9,4.72,mid+1.11],.036);
      }
    }
  }
  // A glazed cafe entrance with shelves and a brass rail behind the table.
  for(const s of [-1,1]){
    block(cedar,-2.36,1.22,.667*s,.086,2.4,.07);
    block(ash,-2.373,1.14,.33*s,.032,2.23,.56);
    for(const y of [.52,.97,1.43,1.9]){
      block(iron,-2.34,y,.33*s,.038,.39,.511);
      block(cedar,-2.286,y-.19,.33*s,.136,.035,.525);
      for(let j=0;j<4;j++){
        const w=s*(.14+.116*j),h=.14+rand()*.1;
        const bottle=[blue,ash,ochre,plant,clay][Math.floor(rand()*5)];
        round(bottle,-2.303,y-.174+h/2,w,.038,h);
        round(bottle,-2.303,y-.143+h,w,.017,.071);
        round(j%3?tile:cedar,-2.303,y-.106,w,.039,.072);
      }
    }
  }
  block(cedar,-2.29,.986,0,.142,.08,1.39);
  block(iron,-2.24,2.184,0,.082,.258,1.34);
  for(const z of [-.54,-.27,0,.27,.54])oval(lamp,-2.184,2.174,z,.054,.054,.054);
  block(wall,-5.7,4.93,-1.62,4.85,2.41,5.75);
  block(tile,-5.7,6.18,-1.62,5.05,.14,6.02);
  for(const z of [-3.1,-.38])block(blue,-3.22,5.08,z,.15,1.45,1.25);
  for(let i=-5;i<=5;i++)block(cedar,-2.49,5.97,-1.62+i*.51,2.08,.12,.099);
  for(const z of [-4.18,.94])block(cedar,-1.54,4.94,z,.115,2.1,.125);
  for(const z of [-2.7,2.7,-8,8]){
    tube(iron,[[-2.4,2.6,z],[-1.95,2.76,z],[-1.81,2.64,z]],.023);
    round(iron,-1.81,2.61,z,.158,.08,6);round(lamp,-1.81,2.447,z,.105,.27,6);
    round(iron,-1.81,2.306,z,.123,.051,6);
  }
  // Pots, climbing bougainvillea, and small sprays in the windbreak.
  const sprig=new T.IcosahedronGeometry(1,0);
  sprig.setIndex(Array.from({length:sprig.attributes.position.count},(_,i)=>i));
  function flowers(x,y,z,r,n){
    for(let i=0;i<n;i++){
      const a=rand()*6.28,b=r*Math.sqrt(rand()),u=x+b*Math.cos(a),v=y+b*Math.sin(a),w=z+(rand()-.5)*r*1.55;
      const rot=new T.Quaternion().setFromEuler(new T.Euler(rand()*3,rand()*3,rand()*3));
      shop.add(i%3?plant:lime,sprig,u,v,w,.095,.028,.056,rot);
      if(i%3){
        const shade=i%4?petal:pink;
        for(let l=0;l<3;l++){
          const angle=a+l*2.0944;
          rot.setFromEuler(new T.Euler(angle,.52*Math.sin(a),.58));
          shop.add(shade,sprig,u+.047,v+.031*Math.cos(angle),w+.031*Math.sin(angle),.027,.049,.022,rot);
        }
        if(!(i%5))shop.add(cream,sprig,u+.066,v,w,.011,.01,.01,rot);
      }
    }
  }
  for(const [x,z,r] of [[-1.72,-1.97,.32],[-1.76,1.84,.39],[2.6,-7.7,.33],[2.57,7.7,.35],[-1.71,5.41,.4],[-1.77,-6.17,.31]]){
    shop.add(clay,profile(T,[[0,x,z,r*.56,r*.56],[r*.4,x,z,r*.79,r*.79],[r*1.38,x,z,r,r],
      [r*1.9,x,z,r*.68,r*.68],[r*2,x,z,r*.75,r*.75]],24));
    round(ash,x,r*2,z,r*.67,.02);
    for(const y of [1.73,1.91])round(ochre,x,r*y,z,r*.82,.026);
    const vine=Math.abs(z)<3;
    tube(cedar,[[x,r*1.9,z],[x-.05,1.27,z+.11],[x-.29,vine?2.35:1.55,z-.05],[x-.4,vine?3.42:1.84,z+.31]],.037);
    for(let i=0;i<(vine?12:5);i++)flowers(x-.031*i,.96+i*.212,z+Math.sin(i)*.15,.34,quality>0?32:15);
  }
  for(let i=0;i<32;i++)flowers(-2.01,2.96+.34*Math.sin(i*.48),-4.8+i*.31,.41,quality>0?32:14);
  function chair(x,z,yaw){
    const c=Math.cos(yaw),s=Math.sin(yaw),pt=(u,h,v)=>[x+u*c+v*s,h,z+v*c-u*s];
    const q=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),yaw);
    block(cane,x,.426,z,.463,.038,.45,q);
    for(const a of [-1,1]){
      link(cedar,pt(.204*a,0,.196),pt(.204*a,.43,.19),.021);
      link(cedar,pt(.204*a,0,-.165),pt(.204*a,.914,-.25),.023);
      link(cane,pt(.204*a,.18,.193),pt(.204*a,.18,-.184),.015);
    }
    for(let i=0;i<5;i++)link(cane,pt(-.21,.68+.051*i,-.229-.005*i),pt(.21,.68+.051*i,-.229-.005*i),.019);
  }
  function table(x,z){
    round(iron,x,.032,z,.253,.061);
    round(iron,x,.393,z,.046,.74);
    round(cedar,x,.741,z,.454,.058,44);
    round(tile,x,.77,z,.446,.013,44);
    for(const side of [-1,1]){
      const u=x-.056,v=z+side*.272;
      round(faience,u,.788,v,.093,.017);
      shop.add(faience,profile(T,[[.796,u,v,.034,.034],[.81,u,v,.043,.043],
        [.863,u,v,.049,.049],[.868,u,v,.049,.049],[.868,u,v,.043,.043],[.846,u,v,.041,.041]],24));
      round(ash,u,.853,v,.042,.005);
      shop.add(faience,new T.TorusGeometry(.025,.005,6,16),u+.048,.834,v);
      round(iron,u-.081,.802,v,.006,.02);
      link(iron,[u-.079,.804,v],[u-.066,.803,v+.083],.003);
    }
    round(blue,x-.12,.85,z,.052,.149);
    for(let i=0;i<7;i++){
      const a=i*2.39;
      oval(i%2?plant:ash,x+.193+.052*Math.sin(a),.812,z+.062*Math.cos(a),.021,.018,.016);
    }
    round(faience,x+.193,.791,z,.105,.023);
    for(let i=0;i<9;i++){
      const a=i*2.39,b=[x-.12+Math.sin(a)*.098,.998+rand()*.063,z+Math.cos(a)*.087];
      link(plant,[x-.12,.94,z],b,.004);
      for(let j=0;j<6;j++){
        const theta=j*Math.PI/3+a;
        const rot=new T.Quaternion().setFromEuler(new T.Euler(-.42,theta,0,'YXZ'));
        oval(i%3?petal:pink,b[0]+.019*Math.sin(theta),b[1],b[2]+.019*Math.cos(theta),.013,.005,.024,rot);
      }
      oval(ochre,b[0],b[1]+.002,b[2],.013,.009,.013);
    }
  }
  table(0,0);
  for(const z of [-11.4,-5.24,4.83,10.7]){
    const x=.56;
    table(x,z);chair(x,z+.69,Math.PI);chair(x,z-.69,0);
    round(cedar,x-.62,1.36,z,.034,2.72);
    round(cane,x-.62,.048,z,.218,.088);
    const canopy=profile(T,[[2.146,x-.62,z,1.84,1.84],[2.28,x-.62,z,1.85,1.85],
      [2.615,x-.62,z,.61,.61],[2.79,x-.62,z,.042,.042]],12);
    cream.side=T.DoubleSide;shop.add(cream,canopy);
    for(let j=0;j<12;j++){
      const a=j*Math.PI/6;
      link(cane,[x-.62,2.733,z],[x-.62+1.85*Math.cos(a),2.27,z+1.85*Math.sin(a)],.014);
    }
  }
  const guests=[];
  for(const side of [-1,1]){
    const yaw=side>0?Math.PI-.225:.225;
    const person=buildHuman(T,template);
    const scale=side>0?1:.963;
    const {root,head,skeleton}=person;
    linen(T,person,side>0?0x94b9d5:0xb75637,side>0?0x7394af:0x9c492c);
    locks(T,head,side<0);
    root.name=side>0?'speaker':'listener';
    root.position.set(.131,0,side*(.706-.385*scale*Math.cos(.225)));
    root.rotation.y=yaw;root.scale.setScalar(scale);
    chair(.131-.385*scale*Math.sin(.225),side*.706,yaw);
    plaza.add(root);person.sit(1,.445/scale);
    const face=root.children.find(m=>m.name==='head-skin');
    if(side<0){
      for(const m of root.children)if(m.material?.name==='Zip tape')m.material.color.setHex(0x7d3929);
      face.material.userData.stubble=0;
      face.material.color.setHex(0xf9d9c6);
      head.scale.set(.97,1,.97);
    }
    const skull=skeleton.getBoneByName('head'),neck=skeleton.getBoneByName('neck');
    // Animate the jaw and lip corners on the same skin that carries the eyelids.
    const g=face.geometry,rest=g.attributes.restFace,smile=g.attributes.position.clone();
    for(let i=0;i<rest.count;i++){
      const x=Math.abs(rest.getX(i)),y=rest.getY(i),z=rest.getZ(i);
      if(z<.048||y>.006)continue;
      const mouth=Math.exp(-((y+.022)**2)/.00042-((x-.021)**2)/.00012);
      const jaw=Math.max(0,Math.min(1,(-y-.021)*85,(z-.05)*24));
      smile.setY(i,smile.getY(i)+.004*mouth-.005*jaw);
    }
    g.morphAttributes.position.push(smile);face.updateMorphTargets();
    const chest=skeleton.getBoneByName('chest');
    guests.push({person,side,face,skull,neck,chest});
  }
  shop.finish();
  mood.traverse(m=>{if(m.isMesh)m.castShadow=true;});
  const wrist=new T.Quaternion(),body=new T.Quaternion(),rot=new T.Euler();
  function gesture(person,side,amount){
    const arm=person.arms.find(a=>a.side===side);
    const remote=person.root.name==='speaker'?side>0:side<0;
    const lap=remote&&side<0;
    const x=lap?.145:remote?.324:.161-.026*amount;
    const y=(lap?.556:.804)/person.root.scale.y;
    person.reach(side,[side*x,y+.159*amount,lap?-.225:remote?-.012:-.053+.043*amount]);
    // The local hand points down +Z. Counter-rotate the parent so fingertips
    // extend over the table instead of retaining the standing wrist angle.
    arm.lowerBone.getWorldQuaternion(wrist).invert();
    person.root.getWorldQuaternion(body);
    rot.set(.048-.39*amount,-side*(remote?.04:.24),side*(1.56-1.79*amount),'YXZ');
    arm.handBone.quaternion.copy(wrist).multiply(body).multiply(wrist.setFromEuler(rot));
    // Relax the fingers just enough to break up a flat, splayed silhouette.
    for(const [i,chain] of arm.digits.entries()){
      const curl=(.052+.02*i)*(1-.55*amount);
      chain[0].joint.quaternion.identity().slerp(chain[0].rot,curl);
    }
  }
  let clock=0;
  function animate(dt){
    clock+=dt;
    for(const {person,side,face,skull,neck,chest} of guests){
      const t=clock+side,beat=Math.sin(t*2.76),speak=.5+.5*side*Math.sin(clock*1.42);
      const blink=Math.max(0,1-Math.abs((clock+side*.63+4)%3.79-2)/.115);
      chest.rotation.x=side<0?.218+.014*beat:.145+.026*beat;
      skull.rotation.set(.036*beat-.073,side*(-.111+.065*Math.sin(t)),.043*Math.cos(t*1.18));
      neck.rotation.x=-.066+.026*Math.sin(t*3.1);
      face.morphTargetInfluences[1]=.17+.77*speak*(.57+.43*Math.sin(t*14.1));
      face.morphTargetInfluences[0]=blink;
      for(const eye of person.head.eyes){
        eye.scale.y=1-.96*blink;
        eye.rotation.y=side*(.29-.047*Math.sin(t));
        eye.rotation.x=side<0?-.098:.034;
      }
      const motion=Math.max(0,(speak-.34)/.66)*(.76+.22*beat);
      gesture(person,side,0);
      gesture(person,-side,side>0?motion:.43*motion);
      person.root.updateMatrixWorld(true);
    }
  }
  animate(0);
  return {
    focus:plaza.localToWorld(new T.Vector3(0,1.04,0)),
    light(night,dusk){lamp.emissiveIntensity=night?3.5:dusk?1.5:.14;},
    reset(){clock=0;animate(0);},
    update(north,dt,ambient){
      plaza.visible=Math.abs(north-CAFE_NORTH)<(quality>0?133:91);
      const near=Math.abs(north-CAFE_NORTH)<(quality>0?50:34);
      for(const g of guests)g.person.root.visible=near;
      if(near&&ambient)animate(dt);
    },
    frame(camera,t){
      const wide=Math.max(1,1.52/camera.aspect);
      const eye=new T.Vector3((2.02-.52*t)*wide,1.24+.055*t,.27-.49*t);
      const aim=new T.Vector3(0,1.005,0);
      camera.position.copy(plaza.localToWorld(eye));
      camera.lookAt(plaza.localToWorld(aim));
    },
  };
}
