import { loadModels } from './world.js';
import { vehicleFactory } from './vehicles.js';
import { bounds } from './route.js';
import { mediterranean } from './mediterranean.js';
import { pearlFinish, PEARL } from './pearl.js';
import { linen, locks, sunglasses } from './tailor.js';
import { village } from './plaza.js';
import { landscape } from './balearic.js';
import { buildCafe } from './village.js';

export async function buildIsland(T,Loader,scene,renderer,onAsset,quality){
  const {bank,car,humanHead,palmStraight,palmBend}=await loadModels(T,Loader,renderer,onAsset,true);
  const terrain=new T.Group(),vehicles=new T.Group(),paintwork=new Set();
  scene.add(terrain,vehicles);
  const {makeVehicle}=vehicleFactory(T,car.scene,humanHead.scene);
  const player=makeVehicle('roadster',PEARL,0);
  const human=player.cockpit.human;
  linen(T,human,0xe8ddcc,0xc8bcac);
  locks(T,human.head);
  const shades=sunglasses(T,human.head);
  player.root.traverse(o=>{
    if(['Coach finish','Glazing','Window glass'].includes(o.material?.name))paintwork.add(o.material);
  });
  vehicles.add(player.root);
  const paint=[...paintwork].find(m=>m.name==='Coach finish');
  const pearl=pearlFinish(T,paint,scene,renderer,vehicles,quality);
  const sea=mediterranean(T,terrain,quality,renderer,scene);
  const shore=landscape(T,terrain,bank,quality,[palmStraight.scene,palmBend.scene]);
  const cafe=village(T,terrain,humanHead.scene,quality);
  const harbour=buildCafe(T,terrain,humanHead.scene,quality);
  let dark=false;
  return {
    terrain,vehicles,player,paintwork,island:true,cafe,harbour,
    light(night,dusk,direction){
      dark=night;shades.visible=!night;
      sea.light(night,dusk,direction);
      shore.light(night,dusk);cafe.light(night,dusk);
    },
    reflect:sea.reflect, reflectCar:pearl.draw, dispose(){pearl.dispose();sea.dispose();},
    advanceTraffic(){},
    resetTraffic(){player.reset();sea.reset();cafe.reset();harbour.reset();},
    limitDriver(_,goal){return {x:bounds(goal.north,goal.x),north:goal.north};},
    updateView(north,dt,pose,view,ambient){
      cafe.update(north,dt,ambient);
      if(ambient){sea.update(dt);shore.advance(dt);}
      harbour.update(ambient?dt:0,north);
      player.root.position.set(pose.x,0,-north);
      player.root.rotation.y=Math.PI-pose.heading;
      player.body.visible=view!=='road';
      player.cockpit.setView(view);
      for(const {hub} of player.wheels)hub.visible=player.body.visible;
      player.update(dt,{...pose,flat:true},dark);
    },
  };
}
