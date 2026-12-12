import { loadModels } from './world.js';
import { vehicleFactory } from './vehicles.js';
import { bounds } from './route.js';
import { mediterranean } from './mediterranean.js';
import { landscape } from './balearic.js';

export async function buildIsland(T,Loader,scene,renderer,onAsset,quality){
  const {bank,car,humanHead,palmStraight,palmBend}=await loadModels(T,Loader,renderer,onAsset,true);
  const terrain=new T.Group(),vehicles=new T.Group(),paintwork=new Set();
  scene.add(terrain,vehicles);
  const {makeVehicle}=vehicleFactory(T,car.scene,humanHead.scene);
  const player=makeVehicle('roadster',0xb82d11,0);
  player.root.traverse(o=>{
    if(['Coach finish','Glazing','Window glass'].includes(o.material?.name))paintwork.add(o.material);
  });
  vehicles.add(player.root);
  const sea=mediterranean(T,terrain,quality,renderer,scene);
  const shore=landscape(T,terrain,bank,quality,[palmStraight.scene,palmBend.scene]);
  let dark=false;
  return {
    terrain,vehicles,player,paintwork,island:true,
    light(night,dusk,direction){
      dark=night;
      sea.light(night,dusk,direction);
      shore.light(night,dusk);
    },
    reflect:sea.reflect, dispose:sea.dispose,
    advanceTraffic(){},
    resetTraffic(){player.reset();sea.reset();},
    limitDriver(_,goal){return {x:bounds(goal.north,goal.x),north:goal.north};},
    updateView(north,dt,pose,view,ambient){
      if(ambient){sea.update(dt);shore.advance(dt);}
      player.root.position.set(pose.x,0,-north);
      player.root.rotation.y=Math.PI-pose.heading;
      player.body.visible=view!=='road';
      player.cockpit.setView(view);
      for(const {hub} of player.wheels)hub.visible=player.body.visible;
      player.update(dt,{...pose,flat:true},dark);
    },
  };
}
