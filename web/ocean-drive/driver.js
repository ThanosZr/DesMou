import { buildHuman } from './human.js';

export const ROADSTER_STATION=Object.freeze({
  hips:[.34,.733,-.362],sole:.6095,rest:[.46,.434],accelerator:[.235,.462],brake:[.328,.459],
  column:[.34,1.035,.218],rake:.32,
});

export function buildDriver(T,body,column,wheel,headTemplate,station=ROADSTER_STATION) {
  const human=buildHuman(T,headTemplate,{jacket:0xc9c1ae,trim:0x9b927f,pants:0x303945,glasses:true});
  body.add(human.root);
  const update=(steer,night,dt=0,pose={})=>human.drive(column,wheel,steer,night,dt,pose,station);
  update(0,false);
  return {...human,driver:human.root,update};
}
