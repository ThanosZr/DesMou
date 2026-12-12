// The road is a graph in world metres. +x faces the water, north is -Z in Three.
export const center = n => 26*Math.sin(n/51+.44)+7*Math.sin(n/26+.5)+8*Math.sin(n/114);
export const slope = n => 26/51*Math.cos(n/51+.44)+7/26*Math.cos(n/26+.5)+8/114*Math.cos(n/114);
export const tangent = n => Math.atan(slope(n));
export const widthFactor = n => Math.hypot(1,slope(n));
export const offsetX = (n,lateral) => center(n)+lateral*widthFactor(n);
const end=600;
const metres=[0];
for(let i=1;i<=end;i++)metres.push(metres[i-1]+widthFactor(i-.5));
export function progress(n) {
  const v=Math.max(0,Math.min(end,n)),i=Math.min(end-1,Math.floor(v));
  return metres[i]+(v-i)*(metres[i+1]-metres[i]);
}
export const IBIZA={start:0,end,initialX:center(0),laneCenter:0,heading:tangent(0)};
export function follow(n,speed) {
  const goal=n+(6+.57*Math.abs(speed))/widthFactor(n);
  return {x:center(goal),north:goal};
}
export function bounds(n,x) {
  const limit=2.78*widthFactor(n),c=center(n);
  return Math.max(c-limit,Math.min(c+limit,x));
}
// Timed manual runs, separate from sightseeing. Clock uses simulation time.
export function sprint() {
  let best=null,elapsed=0,active=false,finish=false,assisted=false,penalty=0,touching=false;
  return {
    reset(){elapsed=penalty=0;active=finish=assisted=touching=false;},
    advance(dt,north,driving,automatic,edge){
      if(finish)return;
      if(automatic)assisted=true;
      if(driving || north>.01)active=true;
      if(!active)return;
      elapsed+=dt;
      if(edge&&!touching&&!assisted)penalty+=2;
      touching=edge;
      if(north>=end-.1){
        finish=true;
        if(!assisted)best=Math.min(best??Infinity,elapsed+penalty);
      }
    },
    read(){return {time:elapsed+penalty,penalty,best,finish,assisted,active};},
  };
}
