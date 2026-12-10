'use strict';
// D428 (USER 10/12/2026 15:44–15:58): «πραγματικό γραφικό ocean drive στην έναρξη … θα το αφήνεις να παίζει ακόμη και αν φορτώσει απλώς θα εμφανίζεις
// μυνημα είσοδος … σχεδόν ρεαλιστικό ocean drive miami έναν τύπο με caprio fpv που θα οδηγεί κουρσάρα … το ίδιο γραφικό θα παίζει και μέσα. αμα δε
// βρεθί αξιολογη κάρτα γραφικών θα προσαρμόζεται», «φωτορεαλιστικό βάλε engine απο πίσω για το φως τη σκέδαση … μοντέλα που θα χτιζουν όλα τα
// αντικείμενα … (τρια μοντέλα για να αποφασίζουν το χρώμα και τη σκέδαση του φωτός)», «όχι δε τα θέλω αι», «θέλω το engine όπως είπες».
// An engine of eight procedural models, no AI, no library, no image or video of anyone else's: five build the world (the city, the cars, the street,
// the palms, the sea and the sky) as signed distance fields; three decide the light (the atmosphere's scattering, the local lights and their
// in-scattering in the haze, the image: wet reflections, exposure, tone mapping, the colour grade). One WebGL2 fragment shader marches each pixel
// through them. First person from a convertible at night, northbound on a street of art-deco hotels with the beach and the ocean on the right.
// A ladder of quality (resolution, steps, reflections) is chosen by a short probe and stepped while it runs; with no WebGL2, or a card too slow
// even for the last step, the caller keeps its own picture (oceanMount returns null). Deterministic: the same seed and time draw the same frame.
const OCEAN_MODULES = [
  { id: 'city', kind: 'world', name: { el: 'Πόλη', en: 'City' } },
  { id: 'cars', kind: 'world', name: { el: 'Αυτοκίνητα', en: 'Cars' } },
  { id: 'street', kind: 'world', name: { el: 'Δρόμος', en: 'Street' } },
  { id: 'palms', kind: 'world', name: { el: 'Φοίνικες', en: 'Palms' } },
  { id: 'seasky', kind: 'world', name: { el: 'Θάλασσα και ουρανός', en: 'Sea and sky' } },
  { id: 'atmosphere', kind: 'light', name: { el: 'Ατμόσφαιρα και σκέδαση', en: 'Atmosphere and scattering' } },
  { id: 'lights', kind: 'light', name: { el: 'Τοπικά φώτα', en: 'Local lights' } },
  { id: 'image', kind: 'light', name: { el: 'Εικόνα', en: 'Image' } },
];
// The ladder, best first: the share of the canvas's pixels drawn, the march's steps, the reflection's steps (0: the sky's only).
const OCEAN_TIERS = [
  { scale: 1, steps: 120, refl: 48 }, { scale: 0.8, steps: 100, refl: 36 }, { scale: 0.62, steps: 84, refl: 24 },
  { scale: 0.48, steps: 70, refl: 0 }, { scale: 0.36, steps: 56, refl: 0 }, { scale: 0.27, steps: 44, refl: 0 },
];
const OCEAN_SLOW_MS = 21, OCEAN_FAST_MS = 11, OCEAN_GIVE_UP_MS = 70;
// The first step from a probe's mean frame time at the last step: the cost of a frame grows about with the pixels and the steps.
function oceanTierFor(probeMs) {
  if (!(probeMs > 0) || probeMs > OCEAN_GIVE_UP_MS) return -1;
  const last = OCEAN_TIERS[OCEAN_TIERS.length - 1], cost = (t) => t.scale * t.scale * (t.steps + t.refl * 0.6);
  for (let i = 0; i < OCEAN_TIERS.length; i++) if (probeMs * cost(OCEAN_TIERS[i]) / cost(last) <= 16) return i;
  return OCEAN_TIERS.length - 1;
}
// While it runs: one step down after a second of slow frames, one up after four seconds of fast ones (never above the probe's choice).
function oceanStep(tier, best, meanMs, slowFor, fastFor) {
  if (meanMs > OCEAN_SLOW_MS && slowFor >= 1000 && tier < OCEAN_TIERS.length - 1) return tier + 1;
  if (meanMs < OCEAN_FAST_MS && fastFor >= 4000 && tier > best) return tier - 1;
  return tier;
}

const OCEAN_VS = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;
const OCEAN_GLSL = {
  head: `#version 300 es
precision highp float;
out vec4 frag;
uniform vec2 uRes; uniform float uTime; uniform float uSeed; uniform int uSteps; uniform int uRefl; uniform float uDark;
#define PI 3.14159265
float h11(float n){ return fract(sin(n*127.1+uSeed*311.7)*43758.5453); }
float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))+uSeed*17.3)*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
float sdBox(vec3 p, vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.); }
float sdRBox(vec3 p, vec3 b, float r){ return sdBox(p, b-r)-r; }
float sdCap(vec3 p, vec3 a, vec3 b, float r){ vec3 pa=p-a, ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.); return length(pa-ba*h)-r; }
float sdTorus(vec3 p, vec2 t){ vec2 q=vec2(length(p.xy)-t.x, p.z); return length(q)-t.y; }
vec2 opU(vec2 a, vec2 b){ return a.x<b.x?a:b; }
// the car's own place: it drives north (+z) at SPEED; the camera sits in it
#define SPEED 13.
float carZ(){ return uTime*SPEED; }
`,
  // (1) the city: art-deco hotels on the west side, x < -7: setbacks, rounded corners, ledges over the windows, fins, pastel stucco, neon outlines
  city: `
float cityId(float z){ return floor(z/16.); }
vec2 city(vec3 p){
  if (p.x > -6.5) return vec2(p.x+6.6, 0.);
  float id=cityId(p.z), lz=mod(p.z,16.)-8.;
  float w=6.2+2.4*h11(id), hgt=7.+9.*h11(id+3.), dep=9.;
  vec3 q=vec3(p.x+7.2+dep, p.y, lz);
  float body=sdRBox(q-vec3(0.,hgt*.5,0.), vec3(dep, hgt*.5, w*.5), .6);
  float top=sdRBox(q-vec3(1.2,hgt+1.4,0.), vec3(dep-1.6, 1.4, w*.33), .5);
  float fin=sdBox(q-vec3(dep, hgt+2.3, 0.), vec3(.18, 2.3, .35));
  float ledge=1e5; for(int k=1;k<5;k++){ float y=float(k)*hgt/4.5; ledge=min(ledge, sdBox(q-vec3(dep+.25, y, 0.), vec3(.25,.06,w*.5-.4))); }
  float tower=h11(id+21.)>.5?sdRBox(q-vec3(-2.,hgt+3.2,w*.18), vec3(dep-3.,3.2,w*.18), .7):1e5;
  float d=min(min(min(body,top),min(fin,ledge)),tower);
  return vec2(d, 2.5);
}
// the neon: tubes along the façade's roof line and a vertical sign; their distance feeds the glow (the lights model)
float neon(vec3 p, out vec3 col){
  float id=cityId(p.z), lz=mod(p.z,16.)-8., w=6.2+2.4*h11(id), hgt=7.+9.*h11(id+3.);
  vec3 q=vec3(p.x+7.2, p.y, lz);
  float a=sdCap(q, vec3(.05,hgt+.15,-w*.5+.6), vec3(.05,hgt+.15,w*.5-.6), .045);
  float b=sdCap(q, vec3(.1,hgt*.35,0.), vec3(.1,hgt+3.8,0.), .05);
  float c=sdCap(q, vec3(.05,1.,-w*.5+.6), vec3(.05,1.,w*.5-.6), .035);
  float t=h11(id+7.);
  vec3 c1=t<.33?vec3(1.,.18,.62):t<.66?vec3(.15,.95,1.):vec3(.75,.35,1.), c2=t<.5?vec3(1.,.55,.15):vec3(.25,1.,.55);
  float d=min(a,b); col=a<b?c1:c2; if(c<d){ d=c; col=c2; }
  float flick=.86+.14*step(.08,fract(sin(id*91.+floor(uTime*9.)*1.7)*99.));
  col*=flick; return d;
}`,
  // (2) the cars: the driver's convertible seen from inside (wheel, hands, dashboard, bonnet, the windscreen's frame) and the traffic
  cars: `
vec2 ego(vec3 p){
  vec3 q=p-vec3(1.9, 0., carZ());
  float bonnet=sdRBox(q-vec3(0.,.78,3.1), vec3(.95,.14,1.4), .18);
  float dash=sdRBox(q-vec3(0.,.84,1.5), vec3(.95,.1,.24), .07);
  float doors=min(sdRBox(q-vec3(-.98,.82,.6), vec3(.08,.12,1.2), .06), sdRBox(q-vec3(.98,.82,.6), vec3(.08,.12,1.2), .06));
  float frameT=sdCap(q, vec3(-.88,1.5,1.72), vec3(.88,1.5,1.72), .018);
  float frameL=sdCap(q, vec3(-.92,.95,1.82), vec3(-.88,1.5,1.72), .02), frameR=sdCap(q, vec3(.92,.95,1.82), vec3(.88,1.5,1.72), .02);
  vec3 wc=vec3(-.36,1.0,1.18), wq=q-wc; float a=-.42; wq.yz=mat2(cos(a),-sin(a),sin(a),cos(a))*wq.yz;
  float wheel=sdTorus(wq, vec2(.17,.017));
  float spoke=min(sdCap(wq, vec3(-.16,0.,0.), vec3(.16,0.,0.), .012), sdCap(wq, vec3(0.,0.,0.), vec3(0.,-.16,0.), .012));
  float hub=length(wq)-.04;
  float steer=0.05*sin(uTime*.35);
  vec3 hl=q-wc-vec3(-.165,.05+steer,0.), hr=q-wc-vec3(.165,.05-steer,0.);
  float hands=min(sdRBox(hl, vec3(.038,.05,.032), .028), sdRBox(hr, vec3(.038,.05,.032), .028));
  vec3 eL=vec3(-.6,.86,.42), eR=vec3(-.06,.86,.42), wL=wc+vec3(-.17,.02,-.05), wR=wc+vec3(.17,.02,-.05);
  float fore=min(sdCap(q, mix(eL,wL,.45), wL, .036), sdCap(q, mix(eR,wR,.45), wR, .036));
  float sleeve=min(sdCap(q, eL, mix(eL,wL,.45), .052), sdCap(q, eR, mix(eR,wR,.45), .052));
  vec2 r=vec2(min(bonnet,doors), 10.);
  r=opU(r, vec2(dash, 11.)); r=opU(r, vec2(min(min(frameT,frameL),frameR), 12.));
  r=opU(r, vec2(min(min(wheel,spoke),hub), 13.)); r=opU(r, vec2(min(hands,fore), 14.)); r=opU(r, vec2(sleeve, 15.));
  return r;
}
// oncoming cars in the left lane and cars ahead in the right one, a few metres apart, each its own shape and colour
vec2 traffic(vec3 p, out float lamps, out vec3 lampCol){
  float zo=p.z+uTime*SPEED*1.6, id=floor(zo/38.), lz=mod(zo,38.)-19.;
  vec3 q=vec3(p.x+1.9, p.y, lz);
  float l=1.9+.3*h11(id), hgt=.55+.1*h11(id+2.);
  float body=min(sdRBox(q-vec3(0.,.5,0.), vec3(.86,hgt*.5,l), .22), sdRBox(q-vec3(0.,.95,.25), vec3(.72,.25,l*.5), .2));
  float hl=min(length(q-vec3(-.55,.58,-l-.05))-.09, length(q-vec3(.55,.58,-l-.05))-.09);
  float zf=p.z-carZ()-8., idf=floor(zf/46.), lzf=mod(zf,46.)-23.;
  vec3 r=vec3(p.x-1.9, p.y, lzf);
  float lf=2.+.3*h11(idf+9.);
  float body2=min(sdRBox(r-vec3(0.,.5,0.), vec3(.86,.3,lf), .22), sdRBox(r-vec3(0.,.92,-.2), vec3(.7,.24,lf*.45), .2));
  float tl=min(length(r-vec3(-.6,.62,-lf-.04))-.07, length(r-vec3(.6,.62,-lf-.04))-.07);
  lamps=min(hl,tl); lampCol=hl<tl?vec3(1.,.93,.82)*3.:vec3(1.,.05,.04)*2.2;
  vec2 res=vec2(body, 20.+fract(id*.37));
  res=opU(res, vec2(body2, 21.+fract(idf*.53)));
  return res;
}`,
  // (3) the street: asphalt with puddles, kerbs, the pavements, lamp posts
  street: `
vec2 street(vec3 p){
  float road=p.y;
  float walkL=sdBox(p-vec3(-6.,.07,p.z), vec3(1.6,.07,1e3)), walkR=sdBox(p-vec3(6.,.07,p.z), vec3(1.6,.07,1e3));
  float lz=mod(p.z,22.)-11.;
  vec3 q=vec3(abs(p.x)-5.2, p.y, lz);
  float pole=sdCap(q, vec3(0.,0.,0.), vec3(0.,5.,0.), .07);
  float arm=sdCap(q, vec3(0.,5.,0.), vec3(-1.1,5.25,0.), .05);
  vec2 r=vec2(road, 30.); r=opU(r, vec2(min(walkL,walkR), 31.)); r=opU(r, vec2(min(pole,arm), 32.));
  return r;
}
float lampGlow(vec3 p){ float lz=mod(p.z,22.)-11.; vec3 q=vec3(abs(p.x)-5.2, p.y, lz); return length(q-vec3(-1.1,5.1,0.))-.12; }`,
  // (4) the palms: a leaning, tapering trunk and fronds that droop and sway, on the beach side and between the hotels
  palms: `
vec2 palms(vec3 p){
  float side=p.x>0.?1.:-1., x0=side>0.?8.4:-6.9, period=side>0.?9.:12.;
  float id=floor((p.z+side*3.)/period), lz=mod(p.z+side*3.,period)-period*.5;
  float hgt=7.5+3.*h11(id*1.7+side), lean=(h11(id+5.)-.5)*1.4;
  vec3 q=vec3(p.x-x0, p.y, lz);
  float t=clamp(q.y/hgt,0.,1.); vec3 c=vec3(lean*t*t, 0., 0.);
  float trunk=length((q-c).xz)-mix(.24,.12,t); trunk=max(trunk, max(-q.y, q.y-hgt));
  vec3 top=vec3(lean, hgt, 0.); float fr=1e5, sway=.12*sin(uTime*1.3+id);
  for(int k=0;k<7;k++){
    float a=float(k)*2.*PI/7.+id; vec2 dir=vec2(cos(a),sin(a));
    vec3 e=top+vec3(dir.x*2.6, -1.3+sway, dir.y*2.6);
    vec3 m=mix(top,e,.5)+vec3(0.,.55,0.);
    vec3 fq=q; fq.y=(q.y-top.y)*2.6+top.y; vec3 m2=m; m2.y=(m.y-top.y)*2.6+top.y; vec3 e2=e; e2.y=(e.y-top.y)*2.6+top.y;
    fr=min(fr, min(sdCap(fq, top, m2, .34), sdCap(fq, m2, e2, .2))/2.6);
  }
  return opU(vec2(trunk, 40.), vec2(fr, 41.));
}`,
  // (5) the sea and the sky: the beach, the ocean's surface (its waves are a sum of Gerstner-like waves in the normal), the moon and the stars
  seasky: `
vec2 beach(vec3 p){ return vec2(p.y-.04-.05*smoothstep(12.,22.,p.x), 50.); }
float seaH(vec2 x){ float h=0.; float t=uTime;
  h+=.11*sin(dot(x,vec2(.2,.55))+t*1.1); h+=.07*sin(dot(x,vec2(-.6,.3))*1.4+t*1.6); h+=.035*sin(dot(x,vec2(1.3,.9))*2.1+t*2.3); h+=.02*noise(x*1.7+t*.4);
  return h; }
vec3 seaN(vec2 x){ float e=.08; return normalize(vec3(seaH(x-vec2(e,0.))-seaH(x+vec2(e,0.)), 2.*e, seaH(x-vec2(0.,e))-seaH(x+vec2(0.,e)))); }
const vec3 MOON=vec3(.5525,.2210,.8037);`,
  // (6) the atmosphere: the night sky by single scattering of the moon (Rayleigh for the blue, Mie for the halo and the haze over the sea), the city's
  // glow at the horizon, the stars
  atmosphere: `
vec3 sky(vec3 rd){
  float mu=dot(rd,MOON), y=max(rd.y,0.);
  float ray=.75*(1.+mu*mu); float g=.76, mie=(1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*mu,1.5));
  vec3 rayCol=vec3(.05,.1,.28)*ray*exp(-y*2.2), mieCol=vec3(.5,.55,.7)*mie*.06;
  vec3 col=vec3(.002,.004,.012)+rayCol*.09+mieCol;
  col+=vec3(.5,.12,.38)*exp(-y*10.)*.16*smoothstep(-.2,.6,-rd.x); // the city's glow over the hotels, west
  col+=vec3(.12,.22,.42)*exp(-y*16.)*.08*smoothstep(-.1,.7,rd.x);  // the haze over the sea, east
  col+=vec3(1.,.97,.9)*smoothstep(.99955,.9998,mu)*4.;              // the moon
  vec2 sp=rd.xz/(rd.y+.25)*90.; float s=h21(floor(sp)); col+=vec3(.9)*step(.996,s)*smoothstep(.12,.32,rd.y)*(.5+.5*sin(uTime*2.+s*40.));
  return col; }
vec3 fog(vec3 col, float t, vec3 rd, vec3 glow){
  float f=1.-exp(-t*.009); vec3 fc=sky(normalize(vec3(rd.x,.05,rd.z)))*.9+glow*.05;
  return mix(col, fc, f); }`,
  // (7) the local lights: lamps, neon, headlights and tail lights, the lit windows; their light on the surfaces and their in-scattering in the haze
  lights: `
vec3 lampsOn(vec3 p, vec3 n){
  vec3 acc=vec3(0.);
  for(int s=-1;s<=1;s+=2) for(int k=-1;k<=1;k++){
    float zc=(floor(p.z/22.)+float(k))*22.+11.;
    vec3 lp=vec3(float(s)*5.2-float(s)*1.1, 5.05, zc), l=lp-p; float d2=dot(l,l);
    acc+=vec3(1.,.7,.4)*7.*max(dot(n,normalize(l)),0.)/d2;
  }
  return acc; }
vec3 windows(vec3 p, vec3 n){
  if(abs(n.x)<.7 || p.x>-6.5) return vec3(0.);
  float id=floor(p.z/16.); vec2 c=vec2(p.z*1.25, p.y*.9), cell=floor(c), f=fract(c);
  float lit=step(.58,h21(cell+id))*step(.6,p.y)*step(.12,f.x)*step(f.x,.82)*step(.2,f.y)*step(f.y,.78);
  vec3 tint=mix(vec3(1.,.78,.5), vec3(.6,.8,1.), h21(cell*.7));
  return tint*lit*1.4; }
// art-deco façades are washed from the ground with coloured light: the hotel's own neon colour, fading upwards
vec3 flood(vec3 p, vec3 n){
  if(p.x>-6.5 || n.x<.5) return vec3(0.);
  vec3 c; neon(p+vec3(0.,0.,0.), c);
  return c*.28*exp(-p.y*.16)*(.7+.3*n.x); }`,
  // (8) the image: the march, the materials and the wet reflections, the glows added as scattered light, exposure, ACES tone mapping, the grade
  image: `
vec2 map(vec3 p){
  vec2 r=street(p); r=opU(r, city(p)); r=opU(r, palms(p)); r=opU(r, ego(p));
  float lam; vec3 lc; r=opU(r, traffic(p, lam, lc)); if(p.x>11.) r=opU(r, beach(p));
  return r; }
vec3 normalAt(vec3 p){ vec2 e=vec2(.004,0.); return normalize(vec3(map(p+e.xyy).x-map(p-e.xyy).x, map(p+e.yxy).x-map(p-e.yxy).x, map(p+e.yyx).x-map(p-e.yyx).x)); }
// march with the glows of the neon, the lamps and the cars' lights gathered along the way (their in-scattering in the night's haze)
vec2 march(vec3 ro, vec3 rd, int steps, out vec3 glow, float tmax){
  float t=.05; vec2 h=vec2(1e5,-1.); glow=vec3(0.);
  for(int i=0;i<160;i++){
    if(i>=steps || t>tmax) break;
    vec3 p=ro+rd*t; h=map(p);
    vec3 nc; float dn=neon(p, nc); float lam; vec3 lc; traffic(p, lam, lc); float dl=lampGlow(p);
    glow+=nc*.0035/(.0012+dn*dn)*min(h.x,.6)*1.2 + lc*.002/(.002+lam*lam)*min(h.x,.6)*.5 + vec3(1.,.7,.4)*.004/(.003+dl*dl)*min(h.x,.6)*.6;
    if(abs(h.x)<.0015*t){ return vec2(t,h.y); }
    t+=h.x*.9;
  }
  return vec2(t, (t>tmax||h.x>.25)?-1.:h.y);
}
vec3 material(float m, vec3 p, out float rough){
  rough=.8;
  if(m>=2.&&m<3.){ float id=floor(p.z/16.); float k=h11(id+11.); rough=.9;
    return k<.25?vec3(.98,.72,.78):k<.5?vec3(.62,.92,.84):k<.75?vec3(.98,.93,.62):vec3(.66,.8,.98); }
  if(m==10.){ rough=.18; return vec3(.55,.04,.08); }        // the convertible's red bonnet, lacquered
  if(m==11.){ rough=.6; return vec3(.06,.05,.05); }
  if(m==12.){ rough=.15; return vec3(.55); }                 // chrome of the windscreen's frame
  if(m==13.){ rough=.5; return vec3(.04); }
  if(m==14.){ rough=.6; return vec3(.66,.45,.34); }          // the driver's hands and forearms
  if(m==15.){ rough=.85; return vec3(.86,.85,.8); }          // linen sleeves
  if(m>=20.&&m<22.){ float k=fract(m)*7.; rough=.22; return k<2.?vec3(.85,.85,.88):k<4.?vec3(.1,.25,.55):k<5.5?vec3(.9,.75,.2):vec3(.05); }
  if(m==30.){ rough=.22; return vec3(.03,.03,.034); }       // wet asphalt
  if(m==31.){ rough=.7; return vec3(.45,.42,.4); }
  if(m==32.){ rough=.4; return vec3(.12); }
  if(m==40.){ rough=.9; return vec3(.32,.23,.16)*(.75+.25*sin(p.y*16.)); }
  if(m==41.){ rough=.8; return vec3(.08,.22,.09); }
  if(m==50.){ rough=.95; return vec3(.55,.5,.4); }
  return vec3(.5); }
vec3 shade(vec3 p, vec3 rd, vec3 n, float m, out float rough, out vec3 F){
  vec3 alb=material(m,p,rough);
  vec3 moon=vec3(.35,.45,.7)*.1*max(dot(n,MOON),0.);
  vec3 amb=vec3(.012,.014,.03)*(.6+.4*n.y);
  vec3 col=alb*(moon+amb+lampsOn(p,n)+flood(p,n)) + windows(p,n);
  if(m==11. && n.y>.5) col+=vec3(.15,.55,1.)*.006*smoothstep(.02,.0,abs(p.z-carZ()-1.28));  // the dashboard's edge, lit by its gauges
  float f0=m==30.?.06:m==10.||m==12.?.08:.03; F=vec3(f0+(1.-f0)*pow(1.-max(dot(n,-rd),0.),5.));
  return col; }
void main(){
  vec2 uv=(gl_FragCoord.xy*2.-uRes)/uRes.y;
  float z=carZ(); vec3 ro=vec3(1.62+.015*sin(uTime*1.7), 1.42+.012*sin(uTime*2.9), z+.35);
  vec3 ta=ro+vec3(-.06+.03*sin(uTime*.35), -.07, 1.);
  vec3 ww=normalize(ta-ro), uu=normalize(cross(vec3(0.,1.,0.),ww)), vv=cross(ww,uu);
  vec3 rd=normalize(uv.x*uu+uv.y*vv+1.25*ww);
  vec3 glow; vec2 h=march(ro, rd, uSteps, glow, 180.);
  vec3 col;
  if(h.y<0.){
    // the sky, or the sea where the ray goes down past the beach
    if(rd.y<0.){ float t=(-.25-ro.y)/rd.y; vec3 p=ro+rd*t;
      if(p.x>20.){ vec3 n=seaN(p.xz); vec3 r=reflect(rd,n); float F=.02+.98*pow(1.-max(dot(n,-rd),0.),5.);
        col=mix(vec3(.004,.012,.03), sky(r), F)+vec3(1.,.95,.85)*pow(max(dot(r,MOON),0.),900.)*3.;
        col=fog(col, t, rd, glow); }
      else col=sky(rd); }
    else col=sky(rd);
  } else {
    vec3 p=ro+rd*h.x, n=normalAt(p); float rough; vec3 F;
    if(h.y==30.){ float wet=smoothstep(.45,.7,noise(p.xz*.35)); n=normalize(n+vec3(noise(p.xz*9.)-.5,0.,noise(p.zx*9.)-.5)*.04*(1.-wet)); }
    col=shade(p, rd, n, h.y, rough, F);
    if(rough<.3){
      vec3 r=reflect(rd,n), rc;
      if(uRefl>0){ vec3 g2; vec2 hr=march(p+n*.02, r, uRefl, g2, 60.);
        if(hr.y<0.) rc=sky(r); else { vec3 q=p+n*.02+r*hr.x, nq=normalAt(q); float r2; vec3 F2; rc=shade(q, r, nq, hr.y, r2, F2); rc=fog(rc, hr.x, r, g2); }
        rc+=g2; }
      else rc=sky(r)+glow*.3;
      float wet=h.y==30.?mix(.18,1.,smoothstep(.5,.75,noise(p.xz*.35))):1.;
      col=mix(col, rc, F*wet*(1.-rough));
    }
    col=fog(col, h.x, rd, glow);
  }
  col+=glow;
  // exposure, ACES (Narkowicz), the grade: teal in the shadows, magenta in the lights; a vignette; grain
  col*=1.9; col=clamp((col*(2.51*col+.03))/(col*(2.43*col+.59)+.14),0.,1.);
  float L=dot(col,vec3(.2126,.7152,.0722)); col=mix(col, col*vec3(.92,1.02,1.08), 1.-L); col=mix(col, col*vec3(1.06,.97,1.03), L);
  col=pow(col, vec3(1./2.2));
  vec2 q=gl_FragCoord.xy/uRes; col*=.55+.45*pow(16.*q.x*q.y*(1.-q.x)*(1.-q.y),.18);
  col+=(h21(gl_FragCoord.xy+fract(uTime)*91.)-.5)*.018;
  frag=vec4(col*mix(1.,.9,uDark),1.);
}`,
};
// The shader assembled from the models, in their order.
function oceanSource() { return OCEAN_GLSL.head + OCEAN_MODULES.map((m) => OCEAN_GLSL[m.id]).join('\n'); }

// ---------------------------------------------------------------- mounting
// oceanMount(host, {still, onFail}) -> {stop(), pause(on), tier()} or null when WebGL2 is missing or the shader does not build.
// The canvas fills `host`; the drawing is paused while it is not on the screen or the page is hidden.
function oceanMount(host, opts = {}) {
  if (typeof document === 'undefined' || !host) return null;
  const canvas = document.createElement('canvas'); canvas.className = 'ocean-canvas'; canvas.setAttribute('aria-hidden', 'true');
  let gl = null;
  try { gl = canvas.getContext('webgl2', { antialias: false, depth: false, stencil: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); } catch { gl = null; }
  if (!gl) return null;
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { const e = gl.getShaderInfoLog(s); gl.deleteShader(s); throw new Error(e || 'shader'); } return s; };
  let prog;
  try { prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, OCEAN_VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, oceanSource())); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog) || 'link'); }
  catch (e) { oceanMount.lastError = String(e?.message || e).slice(0, 400); return null; }
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.useProgram(prog); const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const U = Object.fromEntries(['uRes', 'uTime', 'uSeed', 'uSteps', 'uRefl', 'uDark'].map((n) => [n, gl.getUniformLocation(prog, n)]));
  host.prepend(canvas);
  const state = { tier: OCEAN_TIERS.length - 1, best: OCEAN_TIERS.length - 1, probe: [], times: [], last: 0, slow: 0, fast: 0, running: true, visible: true, raf: 0,
    t0: performance.now(), seed: opts.seed ?? 7, still: !!opts.still, fixed: opts.time ?? null };
  const draw = (now) => {
    const t = OCEAN_TIERS[state.tier], dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(2, Math.round(canvas.clientWidth * dpr * t.scale)), h = Math.max(2, Math.round(canvas.clientHeight * dpr * t.scale));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    gl.uniform2f(U.uRes, w, h); gl.uniform1f(U.uTime, state.fixed ?? 8 + (now - state.t0) / 1000); gl.uniform1f(U.uSeed, state.seed);
    gl.uniform1i(U.uSteps, t.steps); gl.uniform1i(U.uRefl, t.refl); gl.uniform1f(U.uDark, opts.dim ? 1 : 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  const frame = (now) => {
    state.raf = 0;
    if (!state.running) return;
    if (state.last) {
      const dt = now - state.last;
      if (state.probe !== null) {
        // the probe: the first 12 frames at the last step, then the first step from their mean
        state.probe.push(dt);
        if (state.probe.length >= 12) { const m = state.probe.slice(2).reduce((a, b) => a + b, 0) / (state.probe.length - 2); state.probeMs = m;
          const tier = oceanTierFor(m); state.probe = null;
          if (tier < 0) { api.stop(); canvas.remove(); if (opts.onFail) opts.onFail('slow'); return; }
          state.tier = state.best = tier; state.times = []; }
      } else {
        state.times.push(dt); if (state.times.length > 30) state.times.shift();
        const mean = state.times.reduce((a, b) => a + b, 0) / state.times.length;
        state.slow = mean > OCEAN_SLOW_MS ? state.slow + dt : 0; state.fast = mean < OCEAN_FAST_MS ? state.fast + dt : 0;
        const next = oceanStep(state.tier, state.best, mean, state.slow, state.fast);
        if (next !== state.tier) { state.tier = next; state.times = []; state.slow = state.fast = 0; }
      }
    }
    state.last = now;
    draw(now);
    if (!state.still) schedule();
  };
  const schedule = () => { if (!state.raf && state.running && state.visible && !document.hidden) state.raf = requestAnimationFrame(frame); };
  const io = typeof IntersectionObserver === 'function' ? new IntersectionObserver((e) => { state.visible = e.some((x) => x.isIntersecting); state.last = 0; schedule(); }) : null;
  io?.observe(canvas);
  const onVis = () => { state.last = 0; schedule(); };
  document.addEventListener('visibilitychange', onVis);
  const api = {
    stop() { state.running = false; if (state.raf) cancelAnimationFrame(state.raf); state.raf = 0; io?.disconnect(); document.removeEventListener('visibilitychange', onVis); },
    pause(on) { state.running = !on; if (on) { if (state.raf) cancelAnimationFrame(state.raf); state.raf = 0; } else { state.last = 0; schedule(); } },
    tier: () => state.tier, probeMs: () => state.probeMs ?? null, canvas,
  };
  if (state.still) { state.probe = null; state.tier = 2; requestAnimationFrame(frame); } else schedule();
  return api;
}
