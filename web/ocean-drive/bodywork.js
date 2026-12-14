import { loft, workshop } from './coachwork.js';

// Longitudinal stations through the front and rear wings. Use the actual axle
// centres and tyre radii to open the arches, independently of paint or pose.
function panels(T,shop,spec,m,root) {
  const h=spec.length/2, w=spec.width/2, r=spec.wheel, arch=r+.056;
  const [back,front]=spec.axles, open=spec.driver;
  const clearance=.165, shoulder=open ? .889 : spec.belt+.036;
  const stations=new Set([-h,-h+.024,-h+.072,-h+.135,-h+.205,
    -.91,-.80,-.74,-.71,.658,-.54,-.27,0,.32,.55,.72,.81,.94,
    h-.205,h-.135,h-.072,h-.024,h]);
  for (const axle of spec.axles) {
    for(let i=0;i<=20;i++) stations.add(axle+arch*Math.sin((i/20-.5)*Math.PI));
    for(const sign of [-1,1]) for(const gap of [.024,.068,.12]) stations.add(axle+sign*(arch+gap));
  }
  function section(z) {
    const d=Math.min(Math.abs(z-back),Math.abs(z-front)), end=h-Math.abs(z);
    const rounding=Math.max(0,1-end/(open?.41:.52))**2.25;
    const taper=Math.max(0,(z-.66)/(h-.66))**1.67;
    const venturi=spec.wing?.078:.041;
    const bulge=Math.exp(-((d/.60)**2));
    const waist=w-(open ? .058 : venturi)*(1-bulge)-.115*rounding;
    const blend=Math.max(0,Math.min(1,(z+.74)/1.46));
    const lift=open ? .077 : .045;
    const belt=shoulder+lift*bulge-(open ? .088 : .02)*blend-.059*rounding-(open?.058:.115)*taper;
    const cut=d<=arch?r+Math.sqrt(Math.max(0,arch*arch-d*d)):
      clearance+(r-clearance)*Math.max(0,1-(d-arch)/.038);
    const low=Math.max(cut,clearance+.102*rounding);
    const top=belt-.068;
    const flare=Math.max(0,1-Math.max(0,d-arch)/.08);
    const side=[
      [waist-.118,low+.014,z],[waist-.024+.028*flare,low,z],[waist+.005*flare,low+.019,z],
      [waist-.028+.032*flare,low+.08*(top-low),z],
      [waist-(open?.042:.061)*(1-flare)-.007,low+.34*(top-low),z],
      [waist-(open?.031:.013)+.012*flare,low+.68*(top-low),z],
      [waist,top,z],[waist-.006,belt-.038,z],[waist-.022,belt-.015,z],
      [waist-.050,belt,z],[waist-.087,belt+.002,z],
    ];
    const deck=open ? (z<0 ? .894 : .784) : (z<0?spec.deck+.055:spec.hood+.065);
    const mid=deck-.050*rounding-(open?.062:.124)*taper+(open?0:.046*Math.max(0,1-Math.abs(z)/1.6));
    const crown=[[waist-.147,belt-.015,z],[waist-.202,mid+.019,z],
      [waist-.230,mid+.013,z],[waist-.29,mid+.012,z],[0,mid+.025,z]];
    return {side,crown,waist,belt,low,mid};
  }
  const zs=[...stations].sort((a,b)=>a-b);
  const rows=zs.map(section);
  const mirror=points=>points.slice().reverse().map(([x,y,z])=>[-x,y,z]);
  const doorStart=zs.indexOf(-.71),doorEnd=zs.indexOf(.658);
  const flanks=open?[rows.slice(0,doorStart+1),rows.slice(doorEnd)]:[rows];
  for(const part of flanks){
    const flank=loft(T,part.map(o=>o.side),false);
    for(const sign of [-1,1])shop.add(m.paint,flank,0,0,0,sign);
  }
  const tops=rows.map(({side,crown})=>{
    const half=[side.at(-1),...crown];
    return [...half,...mirror(half.slice(0,-1))];
  });
  const hood=open ? [tops.slice(0,zs.indexOf(-.80)+1),tops.slice(zs.indexOf(.81))] : [tops];
  for (const surface of hood) shop.add(m.paint,loft(T,surface,false));
  // Close the end faces with a shallow rolled edge, then a flat fascia.
  for(const sign of [-1,1]) {
    const {side,crown}=section(h*sign);
    const outline=[...side,...crown,...mirror([...side,...crown.slice(0,-1)])];
    const faces=[[1,0],[.975,.022],[.938,.032],[.002,.032]].map(([f,dz])=>
      outline.map(([x,y,z])=>[x*f,.47+(y-.47)*f,z+sign*dz]));
    shop.add(m.paint,loft(T,sign>0?faces:faces.reverse()));
  }
  shop.block(m.trim,0,.295,0,spec.width-.38,.235,spec.length-.21);
  for(const sign of [-1,1]) {
    const sillZ=[back+arch+.07,-.52,0,.52,front-arch-.07];
    const at=(z,y,offset=0)=>[sign*(section(z).waist+offset),y,z];
    shop.tube(m.trim,sillZ.map(z=>at(z,.185,-.025)),.026,12);
    shop.tube(m.rim,sillZ.map(z=>at(z,.208,-.008)),.006,12);
    for(const axle of spec.axles) {
      const liner=[];
      for(let i=0;i<=22;i++) {
        const a=i/22*Math.PI, z=axle+arch*Math.cos(a);
        liner.push([sign*(section(z).waist+.002),r+arch*Math.sin(a)+.008,z]);
      }
      shop.tube(open?m.paint:m.trim,liner,open ? .010 : .015,22);
      // A recessed well closes the gap behind the tyre at oblique angles.
      const well=liner.map(([x,y,z])=>[[x-sign*.018,y+.012,z],[sign*(w-.284),y+.012,z],
        [sign*(w-.284),r+(y-r)*.025,axle+(z-axle)*.025]]);
      shop.add(m.well,loft(T,well,false));
    }
    const door=new T.Group(),trim=open?workshop(T,door):shop;
    if(open){
      trim.add(m.paint,loft(T,rows.slice(doorStart,doorEnd+1).map(o=>o.side),false),0,0,0,sign);
      // Indented side intake with a painted return and a dark inner throat.
      const duct=[[-.672,.255,.81],[-.65,.57,.772],[-.567,.535,.76],[-.267,.253,.763]];
      const outer=duct.map(([z,y,x])=>[sign*x,y,z]);
      const throat=duct.map(([z,y,x])=>[sign*(x+.004),.356+(y-.356)*.84,-.54+(z+.54)*.82]);
      const vent=loft(T,[outer,throat,throat.map(([x,y,z])=>[sign*.774,.37+(y-.37)*.01,-.54+(z+.54)*.01])]);
      trim.add(m.well,vent);
      trim.tube(m.paint,[outer[1],outer[2],outer[3]],.012);
      trim.block(m.trim,sign*.682,.506,-.026,.044,.64,1.361);
      const inner=rows.slice(doorStart,doorEnd+1).map(({side})=>{
        const [x,y,z]=side.at(-1);
        return [[sign*x,y,z],[sign*.701,y-.008,z],[sign*.669,.821,z]];
      });
      trim.add(m.paint,loft(T,sign>0?inner:inner.reverse(),false));
      trim.block(m.trim,sign*.672,.745,-.026,.04,.161,1.33);
      trim.link(m.rim,[sign*.649,.803,.58],[sign*.649,.803,-.666],.006);
      trim.block(m.rim,sign*.64,.722,.224,.022,.03,.18);
      trim.block(m.trim,sign*.637,.648,-.068,.068,.05,.41);
    }
    const ends=open?[-.71,.658]:[-.89,.835];
    for(const z of ends) {
      const p=section(z);
      const points=[[sign*(p.waist-.073),p.belt+.005,z],at(z,p.belt-.03,-.004),at(z,p.belt-.104),
        at(z,.58,-.014),at(z,.36,-.029),at(z*.938,.225,-.021)];
      trim.tube(m.trim,points,.004,16);
    }
    for(const z of open?[-.536]:[-.72]) {
      const y=section(z).belt-.107;
      trim.oval(m.trim,...at(z,y,-.002),.014,.028,.101);
      trim.oval(m.rim,...at(z,y+.007,.012),.018,.016,.093);
    }
    const pivot=open ? .549 : .832, height=section(pivot).belt;
    trim.link(m.trim,at(pivot,height-.034,-.045),[sign*(w+.067),height+.049,pivot-.046],.024);
    trim.oval(m.trim,sign*(w+.094),height+.048,pivot-.051,.115,.068,.089);
    trim.oval(m.paint,sign*(w+.094),height+.061,pivot-.039,.116,.061,.084);
    if (open) trim.oval(m.trim,sign*(w+.094),.915,.433,.105,.055,.025);
    else trim.oval(m.rim,sign*(w+.094),height+.051,pivot-.127,.091,.045,.02);
    if(open){
      trim.finish();door.name=sign>0?'door-left':'door-right';
      door.position.set(sign*.751,.55,.658);
      for(const mesh of door.children)mesh.position.sub(door.position);
      root.add(door);
    }
  }
  return section;
}

function roof(T,shop,spec,m,section) {
  const [rear,a,b,front]=spec.glass, high=spec.roof>1.6, w=spec.width/2;
  const base=w-.12, top=w-(high ? .21 : .255);
  const Y=z=>section(z).belt-.049;
  // Raked glass, curved roof edges, painted pillars and bright window surrounds.
  const stations=[
    [rear,base,Y(rear)],[rear+.08,base-.009,Y(rear)+.081],
    [a-.09,top+.035,spec.roof-.065],[a,top,spec.roof-.025],
    [a+.24,top-.004,spec.roof],[b-.21,top,spec.roof],[b,top,spec.roof-.025],
    [b+.12,top+.025,spec.roof-.077],[front-.095,base-.025,Y(front)+.09],[front,base,Y(front)],
  ];
  const rows=stations.map(([z,x,y])=>[[x+.018,Y(z)-.056,z],[x+.01,y-.021,z],[x,y,z],
    [x-.035,y+.018,z],[0,y+.045,z],[-x+.035,y+.018,z],[-x,y,z],[-x-.01,y-.021,z],[-x-.018,Y(z)-.056,z]]);
  // The door glass starts at the belt even below a narrow roof.
  for(const row of rows) {
    row[0][0]=base+.02;
    row.at(-1)[0]=-base-.02;
  }
  shop.add(m.glass,loft(T,rows,false));
  const topRows=stations.slice(3,7).map(([z,x,y])=>[[x+.018,y-.013,z],[x+.009,y+.011,z],
    [x-.036,y+.028,z],[0,y+.053,z],[-x+.036,y+.028,z],[-x-.009,y+.011,z],[-x-.018,y-.013,z]]);
  shop.add(m.paint,loft(T,topRows,false));
  for (const sign of [-1,1]) {
    const points=stations.map(([z,x,y])=>[sign*(x+.009),y-.012,z]);
    shop.tube(m.paint,points.slice(0,4),high ? .059 : .048,12,8);
    shop.tube(m.paint,points.slice(5),.033,16,8);
    shop.link(m.trim,[sign*(base+.016),Y(-.05),-.05],[sign*(top+.012),spec.roof-.024,-.125],.039);
    shop.tube(m.rim,stations.map(([z])=>[sign*(base+.019),Y(z)+.049,z]),.010,16);
    if(high) shop.link(m.trim,[sign*(top-.072),spec.roof+.048,a+.071],
      [sign*(top-.072),spec.roof+.048,b-.111],.023);
  }
  // Painted cowls close the gaps below the front and rear windows.
  for (const z of [rear,front]) {
    const sill=section(z);
    const curve=[...sill.crown,...sill.crown.slice(0,-1).reverse().map(([x,y,d])=>[-x,y,d])];
    const cowl=curve.map(([x,y,d])=>[[x,y-.012,d],[x,y+.004,d],[x,Y(z)+.011,d-.035*Math.sign(z)]]);
    shop.add(m.paint,loft(T,cowl,false));
  }
}

function details(T,shop,spec,m,section) {
  const h=spec.length/2,w=spec.width/2, open=spec.driver, suv=spec.roof>1.6;
  const rear=spec.deck-.204, front=spec.hood-.178;
  const ring=(mat,x,y,z,r,thick)=>shop.add(mat,new T.TorusGeometry(r,thick,6,28),x,y,z);
  for(const sign of [-1,1]) {
    const wraps=[[-.225,w-.075],[-.077,w-.094],[.014,w-.125],[.054,w-.185],[.067,w-.254]];
    const skirt=wraps.map(([z,x])=>[[x,.182,z],[x,.264,z],[x-.025,.292,z],[-x+.025,.292,z],
      [-x,.264,z],[-x,.182,z],[-x+.034,.157,z],[x-.034,.157,z]]);
    skirt.push(skirt.at(-1).map(([x,y,z])=>[.001*x,.22+.001*y,z+.001]));
    shop.add(m.trim,loft(T,skirt),0,0,sign*h,1,1,sign);
    const lip=[-1,-.94,-.83,0,.83,.94,1].map(f=>[f*(w-.11),.283,
      sign*(h+.052-.182*Math.pow(f,10))]);
    shop.tube(m.paint,lip,.032,24,8);
  }
  shop.block(m.trim,0,.405,h+.031,.885,.201,.039);
  if (!open) {
    shop.block(m.trim,0,front,h+.035,2*w-.344,.144,.018);
    shop.block(m.rim,0,front-.071,h+.043,2*w-.353,.009,.021);
    for(let i=-6;i<=6;i++) shop.block(m.slat,i*.049,front,h+.047,.012,.124,.01);
  }
  for(let i=0;i<5;i++) shop.block(i===4?m.rim:m.slat,0,.331+i*.038,h+.056,.861,.009,.012);
  shop.block(m.trim,0,rear,-h-.026,2*w-.35,open ? .193 : .148,.044);
  shop.block(m.rim,0,rear-.101,-h-.036,2*w-.39,.012,.021);
  shop.block(m.trim,0,.425,-h-.041,.441,.165,.029);
  shop.block(m.plate,0,.426,-h-.059,.397,.124,.012);
  for (const sign of [-1,1]) shop.oval(m.slat,.172*sign,.466,-h-.066,.006,.006,.002);
  // A decorative seven-bar motif, independent of registration numbers.
  for(let i=-3;i<=3;i++) shop.block(m.slat,i*.032,.426,-h-.066,.016,.045+.008*(3-Math.abs(i)),.002);
  for(let i=-3;i<=3;i++) shop.block(m.trim,i*.087,.192,-h-.063,.017,.106,.112);
  for(const sign of [-1,1]) {
    const x=sign*(w-.323);
    if(open) {
      const tail=[[.172,.65],[.317,.684],[.563,.684],[.614,.62],[.554,.581],[.339,.581]];
      for(let j=1;j<tail.length;j++){
        const point=k=>[sign*tail[k][0],tail[k][1],-h-.064];
        shop.link(m.rear,point(j-1),point(j),.012);
      }
      const blade=[[.32,.529],[.53,.61],[.606,.581],[.617,.529]].map(([x,y])=>[x*sign,y,h+.046]);
      shop.tube(m.well,blade,.043,18);
      shop.tube(m.front,blade.map(([x,y,z])=>[x,y+.008,z+.042]),.012,18);
      for(let i=0;i<6;i++) {
        const z=-1.071-i*.083;
        const y=section(z).mid+.024;
        shop.block(m.trim,sign*.383,y,z,.292,.012,.045);
        shop.block(m.paint,sign*.383,y+.006,z-.02,.295,.016,.015);
      }
    } else {
      // Curved recesses and a continuous LED signature wrap around each wing.
      const blade=[[.272,-.033,.056],[.412,-.017,.067],[.615,.022,.063],[w-.174,.048,.024],[w-.091,.095,-.137]]
        .map(([px,dy,dz])=>[sign*px,front+dy,h+dz]);
      shop.tube(m.well,blade,.047,26,10);
      shop.tube(m.front,blade.map(([px,py,pz])=>[px,py+.017,pz+.042]),.010,28,8);
      for(let i=0;i<3;i++)shop.oval(m.front,sign*(.469+.064*i),front-.018+i*.009,h+.106,.022,.016,.009);
      shop.tube(m.trim,[[sign*(w-.036),.29,-.86],[sign*(w-.063),.329,-.519],
        [sign*(w-.084),.396,-.31],[sign*(w-.073),.49,-.65]],.027,16,8);
      for(const y of [-.031,.031]) {
        shop.block(m.rear,x,rear+y,-h-.054,.307,.028,.024);

      }
      shop.block(m.rear,x+sign*.141,rear,-h-.056,.029,.083,.026);

    }
    shop.block(m.reverse,x*.51,rear,-h-.054,.09,.034,.015);
    ring(m.rim,x,.238,-h-.092,.052,.009);
    shop.oval(m.trim,x,.238,-h-.083,.049,.049,.009);
    shop.block(m.rear,x,.32,-h-.059,.143,.018,.023);
    shop.block(m.trim,x,.318,h+.028,.226,.103,.057);
    shop.block(m.front,x,.332,h+.06,.167,.017,.018);
  }
  // Shared brake strip, diffuser strakes and front splitter. The track coupe has
  // a fixed rear wing with end plates. The GT keeps a flush ducktail.
  for(const side of [-1,1]){
    shop.tube(m.trim,[[side*(w-.085),.162,-.75],[side*(w-.055),.135,0],[side*(w-.068),.164,.78]],.032);
    if(!open)for(let i=0;i<4;i++){
      const z=-.82+i*.056;
      const x=side*(section(z).waist-.022);
      shop.link(m.trim,[x,.42,z],[x+side*.014,.603,z-.069],.014);
    }
    shop.block(m.trim,side*.466,.152,h-.05,.56,.035,.206);
    shop.link(m.trim,[side*.57,.155,-h-.06],[side*.48,.18,-h+.28],.022);
  }
  if(!open){
    shop.block(m.rear,0,rear+.047,-h-.058,1.45,.015,.013);
    shop.block(m.trim,0,spec.deck+.055,-h+.153,1.59,.032,.136);
    if(spec.wing){
      for(const side of [-1,1]){
        shop.block(m.trim,side*.48,spec.deck+.143,-h+.174,.027,.24,.1);
        shop.block(m.trim,side*.823,spec.deck+.258,-h+.174,.018,.11,.268);
      }
      shop.block(m.trim,0,spec.deck+.26,-h+.174,1.65,.042,.23);
    }
  }
  if(open) {
    const edge=[[-.70,.884,-1.709],[-.50,.907,-1.784],[0,.91,-1.798],[.50,.907,-1.784],[.70,.884,-1.709]];
    shop.tube(m.paint,edge,.024,24,10);
    shop.tube(m.trim,edge.map(([x,y,z])=>[x,y-.024,z+.003]),.013,24);
    shop.block(m.rear,0,.899,-1.821,.414,.021,.015);
    shop.block(m.trim,0,.882,-.824,1.30,.044,.127);
  } else if(suv) {
    shop.block(m.trim,0,spec.roof-.007,spec.glass[1]-.064,1.38,.043,.182);
    shop.block(m.rear,0,spec.roof-.032,spec.glass[1]-.158,.462,.02,.018);
  }
}

export function buildVehicle(T,spec,material) {
  const root=new T.Group(), shop=workshop(T,root);
  const section=panels(T,shop,spec,material,root);
  if (!spec.driver) roof(T,shop,spec,material,section);
  details(T,shop,spec,material,section);
  shop.finish();
  return root;
}
