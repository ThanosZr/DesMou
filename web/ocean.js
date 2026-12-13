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
// D429 (USER 10/12/2026 16:35, «ναι θέλω»): where the card renders half floats the scene is drawn in HDR with its depth, and the light is made
// progressive: each frame is shifted inside its pixel and draws its soft shadows, ambient occlusion and haze with fresh random samples; the frames
// are accumulated, each reprojected to where the camera was (a temporal average, so the noise converges to penumbrae); then a bloom pass (a chain
// of 13-tap downsamples and tent upsamples), a motion blur along each pixel's motion under the moving camera (the car's inside, which moves
// with the camera, stays sharp), exposure, ACES and the grade. Without half floats the single pass of D428 stays.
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
// D429: the soft shadows' and occlusion's march steps (0: none) and the motion blur's taps (0: none).
const OCEAN_TIERS = [
  { scale: 1, steps: 120, refl: 48, shadow: 40, blur: 12 }, { scale: 0.8, steps: 100, refl: 36, shadow: 28, blur: 10 },
  { scale: 0.62, steps: 84, refl: 24, shadow: 18, blur: 8 }, { scale: 0.48, steps: 70, refl: 0, shadow: 0, blur: 6 },
  { scale: 0.36, steps: 56, refl: 0, shadow: 0, blur: 4 }, { scale: 0.27, steps: 44, refl: 0, shadow: 0, blur: 0 },
];
const OCEAN_SLOW_MS = 21, OCEAN_FAST_MS = 11, OCEAN_GIVE_UP_MS = 70;
// The first step from a probe's mean frame time at the last step: the cost of a frame grows about with the pixels and the steps.
function oceanTierFor(probeMs) {
  if (!(probeMs > 0) || probeMs > OCEAN_GIVE_UP_MS) return -1;
  const last = OCEAN_TIERS[OCEAN_TIERS.length - 1], cost = (t) => t.scale * t.scale * (t.steps + t.refl * 0.6 + t.shadow * 1.5);
  for (let i = 0; i < OCEAN_TIERS.length; i++) if (probeMs * cost(OCEAN_TIERS[i]) / cost(last) <= 16) return i;
  return OCEAN_TIERS.length - 1;
}
// D432: a probe that is hopeless early: two frames after the first two (the shaders' compile) each over three times the last limit. A
// software renderer then gives the caller its picture after four frames instead of twelve (the HDR passes made those twelve take seconds).
function oceanProbeHopeless(samples) { return samples.length >= 4 && samples.slice(2, 4).every((d) => d > OCEAN_GIVE_UP_MS * 3); }
// While it runs: one step down after a second of slow frames, one up after four seconds of fast ones (never above the probe's choice).
function oceanStep(tier, best, meanMs, slowFor, fastFor) {
  if (meanMs > OCEAN_SLOW_MS && slowFor >= 1000 && tier < OCEAN_TIERS.length - 1) return tier + 1;
  if (meanMs < OCEAN_FAST_MS && fastFor >= 4000 && tier > best) return tier - 1;
  return tier;
}

const OCEAN_VS = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;
// The camera at time t (the driver's eyes in the convertible, which drives north at SPEED), the same in every pass, so a pass can find where a
// point of the world was on the screen a moment before.
const OCEAN_CAM = `
#ifndef SPEED
#define SPEED 13.
#endif
void oceanCam(float t, out vec3 ro, out vec3 ww, out vec3 uu, out vec3 vv){
  ro=vec3(1.62+.015*sin(t*1.7), 1.42+.012*sin(t*2.9), t*SPEED+.35);
  vec3 ta=ro+vec3(-.06+.03*sin(t*.35), -.07, 1.);
  ww=normalize(ta-ro); uu=normalize(cross(vec3(0.,1.,0.),ww)); vv=cross(ww,uu); }
`;
const OCEAN_GLSL = {
  head: `#version 300 es
precision highp float;
out vec4 frag;
uniform vec2 uRes; uniform float uTime; uniform float uSeed; uniform int uSteps; uniform int uRefl; uniform float uDark;
uniform int uShadow; uniform float uFrame; uniform vec2 uJitter;
// D432: the installed CC0 assets (uTex 1), else the procedural surfaces (0): asphalt, stucco, the night's HDRI
uniform int uTex; uniform sampler2D uRoadD, uRoadN, uRoadA, uWallD, uWallN, uWallA, uEnv; uniform float uEnvK;
float gFoot=.01;   // the world size of a pixel where the surface being shaded is (the textures' level of detail)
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
${OCEAN_CAM}
// a fresh random number per pixel and per frame (interleaved gradient noise): the progressive light's samples
float ign(float k){ vec2 q=gl_FragCoord.xy+vec2(47.,17.)*fract(uFrame*.618034+k*.371)*64.; return fract(52.9829189*fract(dot(q,vec2(.06711056,.00583715)))); }
// D432: a texture's level of detail for a surface whose pixel is gFoot metres wide, the texture texels wide over metres
float texLod(float texels, float metres){ return max(log2(gFoot*texels/metres), 0.); }
// D432: the HDRI (equirectangular) in a direction, at a level of its mipmap (higher: blurrier, as the light a rough surface gathers)
vec3 envAt(vec3 d, float lod){ vec2 uv=vec2(atan(d.x,-d.z)/(2.*PI)+.5, acos(clamp(d.y,-1.,1.))/PI); return textureLod(uEnv, uv, lod).rgb*uEnvK; }
// D432: planar texture coordinates by the surface's dominant axis, and the directions of its u and v
void planar(vec3 p, vec3 n, float s, out vec2 uv, out vec3 T, out vec3 B){
  vec3 a=abs(n);
  if(a.x>=a.y && a.x>=a.z){ uv=p.zy/s; T=vec3(0.,0.,sign(n.x)); B=vec3(0.,1.,0.); }
  else if(a.z>=a.y){ uv=p.xy/s; T=vec3(-sign(n.z),0.,0.); B=vec3(0.,1.,0.); }
  else { uv=p.xz/s; T=vec3(1.,0.,0.); B=vec3(0.,0.,1.); } }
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
float smin(float a, float b, float k){ float h=clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
// a capsule from a to b whose radius goes from ra to rb
float sdTaper(vec3 p, vec3 a, vec3 b, float ra, float rb){ vec3 pa=p-a, ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.); return length(pa-ba*h)-mix(ra,rb,h); }
// D434: a finger round the wheel's rim: an arc about the rim's tube (its centre at d = 0), at height y, from angle a0 to a1 (0: the
// rim's outer side, pi/2: its back, towards the dashboard, -pi/2: its front, towards the driver), its centre line r0 from the tube's
vec2 finger(vec3 d, float y, float a0, float a1, float r0, float th){
  vec3 e=d-vec3(0.,y,0.); float ph=clamp(atan(e.z,-e.x),a0,a1);
  return vec2(length(e-vec3(-cos(ph)*r0,0.,sin(ph)*r0))-th, ph); }
// D434: one hand gripping the rim at nine o'clock (the other is its mirror), its forearm to the elbow E; .x the skin, .y the sleeve,
// .z the watch (left wrist only)
vec3 hand(vec3 w, vec3 E, bool left){
  const float R=.17, TUBE=.019;
  vec3 d=w-vec3(-R,0.,0.);
  float sk=1e5;
  // four fingers wrapped round the back of the rim, the little one shorter and thinner, a knuckle at each one's base
  sk=min(sk, finger(d, .025, -.05, 2.55, TUBE+.0105, .0098).x);
  sk=min(sk, finger(d, .006, -.05, 2.7, TUBE+.011, .0102).x);
  sk=min(sk, finger(d, -.013, -.05, 2.6, TUBE+.0105, .0097).x);
  sk=min(sk, finger(d, -.03, -.05, 2.25, TUBE+.0095, .0085).x);
  for(int k=0;k<4;k++){ float y=.025-float(k)*.0183; sk=smin(sk, length(d-vec3(-(TUBE+.012),y,-.004))-.0118, .006); }
  // the palm on the rim's outer front, and the back of the hand to the wrist
  vec2 ex=vec2(dot(d.xz,vec2(-.825,-.565)), dot(d.xz,vec2(-.565,.825)));
  float palm=sdRBox(vec3(ex.x-.036, d.y+.001, ex.y+.004), vec3(.012,.04,.026), .011);
  vec3 W=vec3(-.052,-.03,-.074);
  float back=sdTaper(d, vec3(-.035,-.002,-.008), W, .024, .021);
  sk=smin(sk, smin(palm, back, .014), .01);
  // the thumb along the rim's front, towards the hub, its base to the wrist
  vec2 th=finger(d, .036, -2.35, -1.05, TUBE+.012, .0108);
  sk=smin(sk, min(th.x, sdTaper(d, vec3(-cos(-1.05)*(TUBE+.012),.036,sin(-1.05)*(TUBE+.012)), W+vec3(.008,.008,.01), .011, .016)), .008);
  // the forearm, tapering from the elbow to the wrist; the sleeve over its upper part, a rolled cuff at its end
  vec3 Wd=W+vec3(-R,0.,0.), fa=E-Wd;
  float fore=sdTaper(w, Wd, E, .029, .043);
  sk=smin(sk, fore, .012);
  vec3 c0=Wd+fa*.4;
  float sleeve=min(sdTaper(w, c0, E, .042, .055), sdTaper(w, c0-fa*.03, c0+fa*.03, .05, .051));
  float watch=1e5;
  if(left){ vec3 c1=Wd+fa*.06; watch=sdTaper(w, c1, c1+fa*.04, .0325, .0332); }
  return vec3(sk, sleeve, watch); }
vec2 ego(vec3 p){
  vec3 q=p-vec3(1.9, 0., carZ());
  float bonnet=sdRBox(q-vec3(0.,.78,3.1), vec3(.95,.14,1.4), .18);
  float dash=sdRBox(q-vec3(0.,.84,1.5), vec3(.95,.1,.24), .07);
  float doors=min(sdRBox(q-vec3(-.98,.82,.6), vec3(.08,.12,1.2), .06), sdRBox(q-vec3(.98,.82,.6), vec3(.08,.12,1.2), .06));
  float frameT=sdCap(q, vec3(-.88,1.5,1.72), vec3(.88,1.5,1.72), .018);
  float frameL=sdCap(q, vec3(-.92,.95,1.82), vec3(-.88,1.5,1.72), .02), frameR=sdCap(q, vec3(.92,.95,1.82), vec3(.88,1.5,1.72), .02);
  vec3 wc=vec3(-.36,1.0,1.18), wq=q-wc; float a=-.42; wq.yz=mat2(cos(a),-sin(a),sin(a),cos(a))*wq.yz;
  float st=.06*sin(uTime*.35); wq.xy=mat2(cos(st),sin(st),-sin(st),cos(st))*wq.xy;   // the wheel turns a little, the hands with it
  float wheel=sdTorus(wq, vec2(.17,.019));
  float spoke=min(sdCap(wq, vec3(-.16,0.,0.), vec3(.16,0.,0.), .011), sdCap(wq, vec3(0.,0.,0.), vec3(0.,-.16,0.), .011));
  float hub=sdRBox(wq-vec3(0.,0.,-.01), vec3(.045,.038,.018), .016);
  vec2 r=vec2(min(bonnet,doors), 10.);
  r=opU(r, vec2(dash, 11.)); r=opU(r, vec2(min(min(frameT,frameL),frameR), 12.));
  r=opU(r, vec2(min(min(wheel,spoke),hub), 13.));
  // D434: the hands, one computed for both (mirrored), and only near the wheel and the arms
  if(length(wq-vec3(0.,.09,-.38))<.75){
    vec3 w=vec3(-abs(wq.x), wq.y, wq.z);
    vec3 hd=hand(w, vec3(-.27,.18,-.75), wq.x<0.);
    r=opU(r, vec2(hd.x, 14.)); r=opU(r, vec2(hd.y, 15.)); r=opU(r, vec2(hd.z, 12.));
  } else r=opU(r, vec2(length(wq-vec3(0.,.09,-.38))-.7, 14.));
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
vec2 map(vec3 p);
bool gShadow=true;   // false while a reflection is shaded: its shadows would cost a second march for little
// D429: soft shadows. A shadow ray goes to a point of the light's disk chosen anew each frame; the frames' average is the penumbra.
float softShadow(vec3 ro, vec3 rd, float tmax){
  if(uShadow<=0 || !gShadow) return 1.;
  float res=1., t=.04+.05*ign(1.);
  for(int i=0;i<48;i++){
    if(i>=uShadow || t>tmax) break;
    float h=map(ro+rd*t).x; res=min(res, 10.*h/t); if(res<.003) break; t+=clamp(h,.03,.8);
  }
  return clamp(res,0.,1.); }
// D429: ambient occlusion from the distance field, its sample lengths shifted each frame
float ambOcc(vec3 p, vec3 n){
  if(uShadow<=0 || !gShadow) return 1.;
  float o=0., s=1., j=.75+.5*ign(2.);
  for(int i=1;i<=4;i++){ float h=.07*float(i)*j; o+=(h-map(p+n*h).x)*s; s*=.6; }
  return clamp(1.-2.2*o,0.,1.); }
vec3 lampsOn(vec3 p, vec3 n){
  vec3 acc=vec3(0.); float zn=floor((p.z-11.)/22.+.5)*22.+11.;   // the nearest lamps cast shadows; the farther ones are too weak to show theirs
  for(int s=-1;s<=1;s+=2) for(int k=-1;k<=1;k++){
    float zc=(floor(p.z/22.)+float(k))*22.+11.;
    vec3 lp=vec3(float(s)*5.2-float(s)*1.1, 5.05, zc), l=lp-p; float d2=dot(l,l);
    float nl=max(dot(n,normalize(l)),0.);
    if(nl<=0.) continue;
    float sh=1.;
    if(abs(zc-zn)<1.){ float a=6.2831853*ign(4.+float(s)), r=.18*sqrt(ign(6.+float(s))); vec3 lj=lp+vec3(cos(a)*r,0.,sin(a)*r)-p;
      sh=softShadow(p+n*.03, normalize(lj), length(lj)-.2); }
    acc+=vec3(1.,.7,.4)*7.*nl*sh/d2;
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
  float t=.05*(1.+ign(3.)); vec2 h=vec2(1e5,-1.); glow=vec3(0.);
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
    vec3 pastel=k<.25?vec3(.98,.72,.78):k<.5?vec3(.62,.92,.84):k<.75?vec3(.98,.93,.62):vec3(.66,.8,.98);
    if(uTex>0){ vec2 uv; vec3 T, B; planar(p, vec3(1.,0.,0.), 2.5, uv, T, B); float l=texLod(2048.,2.5);   // D432: Poly Haven's painted stucco, in the hotel's colour
      vec3 d=textureLod(uWallD, uv, l).rgb, arm=textureLod(uWallA, uv, l).rgb; rough=mix(.75,1.,arm.g);
      return pastel*(dot(d,vec3(.2126,.7152,.0722))/.3)*mix(.7,1.,arm.r); }
    float st=.86+.12*noise(p.yz*2.3)+.06*noise(p.yz*17.);                  // the stucco's grain
    return st*pastel; }
  if(m==10.){ rough=.18; return vec3(.55,.04,.08); }        // the convertible's red bonnet, lacquered
  if(m==11.){ rough=.6; return vec3(.06,.05,.05); }
  if(m==12.){ rough=.15; return vec3(.55); }                 // chrome of the windscreen's frame
  if(m==13.){ rough=.5; return vec3(.04); }
  if(m==14.){ rough=.55; return vec3(.62,.41,.31)*(.92+.08*noise(p.xy*40.)); }   // the driver's hands and forearms (D434)
  if(m==15.){ rough=.9; return vec3(.86,.85,.8)*(.9+.1*noise(p.xz*90.+p.y*30.)); }   // linen sleeves, their weave
  if(m>=20.&&m<22.){ float k=fract(m)*7.; rough=.22; return k<2.?vec3(.85,.85,.88):k<4.?vec3(.1,.25,.55):k<5.5?vec3(.9,.75,.2):vec3(.05); }
  if(m==30. && uTex>0){ vec2 uv=p.xz/3.5; float l=texLod(1024.,3.5), ax=abs(p.x);   // D432: Poly Haven's asphalt, wet
    vec3 d=textureLod(uRoadD, uv, l).rgb, arm=textureLod(uRoadA, uv, l).rgb; float wet=smoothstep(.5,.75,noise(p.xz*.35));
    rough=mix(.2+.16*arm.g, .05, wet);
    if(abs(ax-.13)<.055){ rough=.5; return vec3(.62,.46,.08)*(.6+.5*d.r); }
    if(abs(ax-4.15)<.07){ rough=.5; return vec3(.7)*(.6+.5*d.r); }
    return d*mix(.55,.3,wet)*arm.r; }                                      // wet asphalt is darker
  if(m==30.){ rough=.22; float g=.82+.3*noise(p.xz*13.)+.16*noise(p.xz*61.), ax=abs(p.x);  // wet asphalt and its grain
    if(abs(ax-.13)<.055){ rough=.55; return vec3(.62,.46,.08)*g; }        // the double yellow line in the middle
    if(abs(ax-4.15)<.07){ rough=.55; return vec3(.7)*g; }                  // the edge lines by the kerbs
    return vec3(.03,.03,.034)*g; }
  if(m==31.){ rough=.7; return vec3(.45,.42,.4); }
  if(m==32.){ rough=.4; return vec3(.12); }
  if(m==40.){ rough=.9; return vec3(.32,.23,.16)*(.75+.25*sin(p.y*16.)); }
  if(m==41.){ rough=.8; return vec3(.08,.22,.09); }
  if(m==50.){ rough=.95; return vec3(.55,.5,.4); }
  return vec3(.5); }
// D432: the photographed surfaces' relief (normal maps), where the assets are installed
vec3 detailN(float m, vec3 p, vec3 n){
  if(uTex<=0) return n;
  if(m==30.){ vec3 tn=textureLod(uRoadN, p.xz/3.5, texLod(1024.,3.5)).xyz*2.-1.; return normalize(n+vec3(tn.x,0.,-tn.y)*.7); }
  if(m>=2.&&m<3.){ vec2 uv; vec3 T, B; planar(p, n, 2.5, uv, T, B); vec3 tn=textureLod(uWallN, uv, texLod(2048.,2.5)).xyz*2.-1.; return normalize(n+(T*tn.x-B*tn.y)*.8); }
  return n; }
// the sky a reflection sees: the procedural night, and the HDRI's lights where it is installed
vec3 skyEnv(vec3 r){ vec3 s=sky(r); return uTex>0 ? s+envAt(r, 1.) : s; }
vec3 shade(vec3 p, vec3 rd, vec3 n, float m, out float rough, out vec3 F){
  vec3 alb=material(m,p,rough);
  float ao=ambOcc(p,n), nm=max(dot(n,MOON),0.);
  float ms=(uShadow>=28 && nm>0.) ? softShadow(p+n*.03, normalize(MOON+(vec3(ign(8.),ign(9.),ign(10.))-.5)*.03), 40.) : 1.;
  vec3 moon=vec3(.35,.45,.7)*.1*nm*ms;
  vec3 amb=vec3(.012,.014,.03)*(.6+.4*n.y)*ao;
  if(uTex>0) amb+=envAt(n, 7.)*.35*ao;   // D432: the light gathered from the HDRI
  vec3 col=alb*(moon+amb+lampsOn(p,n)*mix(.6,1.,ao)+flood(p,n)*ao) + windows(p,n);
  if(m==11. && n.y>.5) col+=vec3(.15,.55,1.)*.006*smoothstep(.02,.0,abs(p.z-carZ()-1.28));  // the dashboard's edge, lit by its gauges
  float f0=m==30.?.06:m==10.||m==12.?.08:.03; F=vec3(f0+(1.-f0)*pow(1.-max(dot(n,-rd),0.),5.));
  return col; }
void main(){
  vec2 uv=((gl_FragCoord.xy+uJitter)*2.-uRes)/uRes.y;
  vec3 ro, ww, uu, vv; oceanCam(uTime, ro, ww, uu, vv);
  vec3 rd=normalize(uv.x*uu+uv.y*vv+1.25*ww);
  vec3 glow; vec2 h=march(ro, rd, uSteps, glow, 180.);
  vec3 col; float depth=1e4;   // D429: the distance to what the pixel shows (the sky: far; the car's inside: negative, it moves with the camera)
  if(h.y<0.){
    // the sky, or the sea where the ray goes down past the beach
    if(rd.y<0.){ float t=(-.25-ro.y)/rd.y; vec3 p=ro+rd*t;
      if(p.x>20.){ depth=t; vec3 n=seaN(p.xz); vec3 r=reflect(rd,n); float F=.02+.98*pow(1.-max(dot(n,-rd),0.),5.);
        col=mix(vec3(.004,.012,.03), skyEnv(r), F)+vec3(1.,.95,.85)*pow(max(dot(r,MOON),0.),900.)*3.;
        col=fog(col, t, rd, glow); }
      else col=sky(rd); }
    else col=sky(rd);
  } else {
    vec3 p=ro+rd*h.x, n=normalAt(p); float rough; vec3 F; depth=(h.y>=10.&&h.y<16.)?-h.x:h.x;
    gFoot=h.x*2./(uRes.y*1.25)/max(abs(dot(n,rd)),.2); n=detailN(h.y, p, n);
    if(h.y==30.){ float wet=smoothstep(.45,.7,noise(p.xz*.35)); n=normalize(n+vec3(noise(p.xz*9.)-.5,0.,noise(p.zx*9.)-.5)*.04*(1.-wet)); }
    col=shade(p, rd, n, h.y, rough, F);
    if(rough<.3){
      vec3 r=reflect(rd,n), rc;
      if(uRefl>0){ vec3 g2; vec2 hr=march(p+n*.02, r, uRefl, g2, 60.);
        if(hr.y<0.) rc=skyEnv(r); else { vec3 q=p+n*.02+r*hr.x, nq=normalAt(q); float r2; vec3 F2; gShadow=false; gFoot*=1.+hr.x*.5; rc=shade(q, r, nq, hr.y, r2, F2); gShadow=true; rc=fog(rc, hr.x, r, g2); }
        rc+=g2; }
      else rc=skyEnv(r)+glow*.3;
      float wet=h.y==30.?mix(.18,1.,smoothstep(.5,.75,noise(p.xz*.35))):1.;
      col=mix(col, rc, F*wet*(1.-rough));
    }
    col=fog(col, h.x, rd, glow);
  }
  col+=glow;
#ifdef OCEAN_HDR
  if(any(isnan(col))||any(isinf(col))) col=vec3(0.);   // one bad sample must not spread through the accumulation and the bloom
  frag=vec4(min(col, vec3(1e3)), depth);   // the light as it is, and the depth: the passes after this one accumulate, bloom, blur and grade it
#else
  // exposure, ACES (Narkowicz), the grade: teal in the shadows, magenta in the lights; a vignette; grain
  col*=1.9; col=clamp((col*(2.51*col+.03))/(col*(2.43*col+.59)+.14),0.,1.);
  float L=dot(col,vec3(.2126,.7152,.0722)); col=mix(col, col*vec3(.92,1.02,1.08), 1.-L); col=mix(col, col*vec3(1.06,.97,1.03), L);
  col=pow(col, vec3(1./2.2));
  vec2 q=gl_FragCoord.xy/uRes; col*=.55+.45*pow(16.*q.x*q.y*(1.-q.x)*(1.-q.y),.18);
  col+=(h21(gl_FragCoord.xy+fract(uTime)*91.)-.5)*.018;
  frag=vec4(col*mix(1.,.9,uDark),1.);
#endif
}`,
};
// The shader assembled from the models, in their order.
function oceanSource(hdr) {
  const head = hdr ? OCEAN_GLSL.head.replace('#version 300 es\n', '#version 300 es\n#define OCEAN_HDR 1\n') : OCEAN_GLSL.head;
  return head + OCEAN_MODULES.map((m) => OCEAN_GLSL[m.id]).join('\n');
}

// ---------------------------------------------------------------- D429: the passes after the scene
// Where a point that a pixel shows at time t1 was on the screen at time t0 (x, y in pixels) and how far it was from the camera then (z).
const OCEAN_REPROJ = `
vec3 oceanReproject(vec2 px, float d, float t0, float t1){
  vec2 uv=(px*2.-uRes)/uRes.y; vec3 ro,ww,uu,vv; oceanCam(t1,ro,ww,uu,vv);
  vec3 P=ro+normalize(uv.x*uu+uv.y*vv+1.25*ww)*d;
  oceanCam(t0,ro,ww,uu,vv); vec3 v=P-ro; float z=max(dot(v,ww),1e-3);
  return vec3((vec2(dot(v,uu),dot(v,vv))/z*1.25*uRes.y+uRes)*.5, length(v)); }
`;
const OCEAN_POST_HEAD = `#version 300 es
precision highp float;
out vec4 frag;
`;
const OCEAN_POST = {
  // the accumulation: the new frame mixed into the history, which is first moved to where the camera saw it; a history that saw something
  // else there (a disocclusion, the car's inside against the world) is dropped; while the camera moves it is clamped to the new frame's
  // neighbourhood, so moving things leave no trail
  accum: OCEAN_POST_HEAD + `uniform sampler2D uCur, uHist; uniform vec2 uRes; uniform float uTime, uTimePrev, uAlpha, uClamp;
${OCEAN_CAM}${OCEAN_REPROJ}
void main(){
  ivec2 ip=ivec2(gl_FragCoord.xy), top=ivec2(uRes)-1; vec4 c=texelFetch(uCur, ip, 0);
  if(uAlpha>=1.){ frag=c; return; }
  vec3 pr=c.a<0.?vec3(gl_FragCoord.xy,-c.a):oceanReproject(gl_FragCoord.xy, c.a, uTimePrev, uTime);
  vec2 tuv=pr.xy/uRes;
  if(any(lessThan(tuv,vec2(0.)))||any(greaterThan(tuv,vec2(1.)))){ frag=c; return; }
  vec4 h=texture(uHist, tuv);
  if(any(isnan(h)) || (h.a<0.)!=(c.a<0.) || abs(abs(h.a)-pr.z)>.06*pr.z+.2){ frag=c; return; }
  vec3 hc=h.rgb;
  if(uClamp>0.){ vec3 mn=c.rgb, mx=c.rgb;
    for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec3 s=texelFetch(uCur, clamp(ip+ivec2(x,y), ivec2(0), top), 0).rgb; mn=min(mn,s); mx=max(mx,s); }
    hc=clamp(hc, mn, mx); }
  frag=vec4(mix(hc, c.rgb, uAlpha), c.a);
}`,
  // bloom, down: a 13-tap filter (the first level keeps only what is brighter than the threshold, with a soft knee)
  down: OCEAN_POST_HEAD + `uniform sampler2D uSrc; uniform vec2 uSrcTexel, uOutRes; uniform float uThresh; uniform int uFirst;
vec3 S(vec2 uv){ return texture(uSrc, uv).rgb; }
void main(){
  vec2 uv=gl_FragCoord.xy/uOutRes, t=uSrcTexel;
  vec3 a=S(uv+t*vec2(-2.,2.)), b=S(uv+t*vec2(0.,2.)), c=S(uv+t*vec2(2.,2.)), d=S(uv+t*vec2(-2.,0.)), e=S(uv), f=S(uv+t*vec2(2.,0.));
  vec3 g=S(uv+t*vec2(-2.,-2.)), h=S(uv+t*vec2(0.,-2.)), i=S(uv+t*vec2(2.,-2.)), j=S(uv+t*vec2(-1.,1.)), k=S(uv+t*vec2(1.,1.)), l=S(uv+t*vec2(-1.,-1.)), m=S(uv+t*vec2(1.,-1.));
  vec3 col=e*.125+(a+c+g+i)*.03125+(b+d+f+h)*.0625+(j+k+l+m)*.125;
  if(uFirst==1){ float br=max(col.r,max(col.g,col.b)), soft=clamp(br-uThresh*.5,0.,uThresh); soft=soft*soft/(2.*uThresh+1e-4);
    col*=max(soft, br-uThresh)/max(br,1e-4); col=min(col, vec3(40.)); }
  frag=vec4(col,1.);
}`,
  // bloom, up: a tent filter of the smaller level, added to the larger one
  up: OCEAN_POST_HEAD + `uniform sampler2D uSrc; uniform vec2 uSrcTexel, uOutRes;
vec3 S(vec2 uv){ return texture(uSrc, uv).rgb; }
void main(){
  vec2 uv=gl_FragCoord.xy/uOutRes, t=uSrcTexel;
  vec3 c=S(uv)*4.+(S(uv+vec2(t.x,0.))+S(uv-vec2(t.x,0.))+S(uv+vec2(0.,t.y))+S(uv-vec2(0.,t.y)))*2.+S(uv+t)+S(uv-t)+S(uv+vec2(t.x,-t.y))+S(uv+vec2(-t.x,t.y));
  frag=vec4(c/16.,1.);
}`,
  // the image: motion blur along each pixel's motion under the moving camera (not the car's inside, nor smeared over it), the bloom added,
  // exposure, ACES (Narkowicz), the grade (teal in the shadows, magenta in the lights), a vignette, grain
  comp: OCEAN_POST_HEAD + `uniform sampler2D uAcc, uBloom; uniform vec2 uRes; uniform float uTime, uShutter, uBloomK, uDark, uFrame; uniform int uBlur;
${OCEAN_CAM}${OCEAN_REPROJ}
float h21c(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
void main(){
  vec2 px=gl_FragCoord.xy, tuv=px/uRes; vec4 c=texture(uAcc, tuv); vec3 col=c.rgb;
  if(uBlur>0 && uShutter>0. && c.a>0.){
    vec3 pr=oceanReproject(px, min(c.a,2e3), uTime-uShutter, uTime); vec2 mv=px-pr.xy; float len=length(mv);
    if(len>.75){ mv*=min(1.,24./len); vec3 acc=vec3(0.); float wsum=0., j=h21c(px+fract(uFrame*.618)*97.);
      for(int i=0;i<16;i++){ if(i>=uBlur) break; float f=(float(i)+j)/float(uBlur)-.5; vec4 s=texture(uAcc,(px+mv*f)/uRes); float w=s.a>0.?1.:0.; acc+=s.rgb*w; wsum+=w; }
      if(wsum>.5) col=acc/wsum; } }
  col+=texture(uBloom, tuv).rgb*uBloomK;
  col*=1.9; col=clamp((col*(2.51*col+.03))/(col*(2.43*col+.59)+.14),0.,1.);
  float L=dot(col,vec3(.2126,.7152,.0722)); col=mix(col, col*vec3(.92,1.02,1.08), 1.-L); col=mix(col, col*vec3(1.06,.97,1.03), L);
  col=pow(col, vec3(1./2.2));
  col*=.55+.45*pow(16.*tuv.x*tuv.y*(1.-tuv.x)*(1.-tuv.y),.18);
  col+=(h21c(px+fract(uTime)*91.)-.5)*.018;
  frag=vec4(col*mix(1.,.9,uDark),1.);
}`,
};
// ---------------------------------------------------------------- D432: the CC0 assets, installed by the person and served by DesMou itself
// desmou/scene_assets.py fetches them on a press in Settings, checks each by its SHA-256 and serves them here; this file never asks
// any other address. Missing (not installed): the procedural surfaces stay.
const OCEAN_ASSET_BASE = '/scene-assets/';
const OCEAN_ASSET_TEX = {  // sampler -> [file, sRGB colour (true) or linear data (false)]
  uRoadD: ['asphalt_02_diff_1k.jpg', true], uRoadN: ['asphalt_02_nor_gl_1k.jpg', false], uRoadA: ['asphalt_02_arm_1k.jpg', false],
  uWallD: ['beige_wall_001_diff_2k.jpg', true], uWallN: ['beige_wall_001_nor_gl_2k.jpg', false], uWallA: ['beige_wall_001_arm_2k.jpg', false],
};
// The HDRI's lamps reach 10^5 (past a half float): it is clipped at OCEAN_ENV_CLIP and scaled by OCEAN_ENV_K to the scene's night exposure.
const OCEAN_ASSET_ENV = 'blue_lagoon_night_2k.hdr', OCEAN_ENV_K = 0.08, OCEAN_ENV_CLIP = 64;
// A Radiance picture (.hdr, RGBE, its scanlines run-length encoded or flat) -> {w, h, rgbe: Uint8Array w*h*4}; null for anything else.
function oceanReadHdr(buf) {
  const b = new Uint8Array(buf); let i = 0;
  const line = () => { let s = ''; while (i < b.length && b[i] !== 10) s += String.fromCharCode(b[i++]); i++; return s; };
  if (!line().startsWith('#?')) return null;
  let format = '';
  for (let s = line(); s !== ''; s = line()) { if (i >= b.length) return null; if (s.startsWith('FORMAT=')) format = s.slice(7); }
  if (format && format !== '32-bit_rle_rgbe') return null;
  const m = /^-Y (\d+) \+X (\d+)$/.exec(line()); if (!m) return null;
  const h = +m[1], w = +m[2]; if (!(w > 0 && h > 0 && w <= 16384 && h <= 16384)) return null;
  const out = new Uint8Array(w * h * 4), row = new Uint8Array(w * 4);
  for (let y = 0; y < h; y++) {
    if (i + 4 > b.length) return null;
    if (w >= 8 && w < 32768 && b[i] === 2 && b[i + 1] === 2 && ((b[i + 2] << 8) | b[i + 3]) === w) {
      i += 4;
      for (let c = 0; c < 4; c++) for (let x = 0; x < w;) {
        if (i >= b.length) return null;
        let n = b[i++];
        if (n > 128) { n -= 128; if (x + n > w || i >= b.length) return null; const v = b[i++]; while (n--) row[(x++) * 4 + c] = v; }
        else { if (n === 0 || x + n > w || i + n > b.length) return null; while (n--) row[(x++) * 4 + c] = b[i++]; }
      }
      out.set(row, y * w * 4);
    } else { if (i + w * 4 > b.length) return null; out.set(b.subarray(i, i + w * 4), y * w * 4); i += w * 4; }
  }
  return { w, h, rgbe: out };
}
// A float as a half float's 16 bits (round to nearest; overflow to infinity, tiny values to zero or a subnormal).
function oceanHalf(f) {
  if (!(f === f)) return 0x7e00;
  const s = f < 0 || Object.is(f, -0) ? 0x8000 : 0; f = Math.abs(f);
  if (f >= 65520) return s | 0x7c00;
  if (f < 6.103515625e-05) return s | Math.round(f / 5.960464477539063e-08);
  let e = Math.floor(Math.log2(f)); let m = Math.round((f / Math.pow(2, e) - 1) * 1024);
  if (m === 1024) { m = 0; e++; }
  return s | ((e + 15) << 10) | m;
}
// RGBE -> RGBA half floats (alpha 1, each channel clipped at `clip`), for an RGBA16F texture.
function oceanRgbeHalf(img, clip = OCEAN_ENV_CLIP) {
  const n = img.w * img.h, out = new Uint16Array(n * 4), one = oceanHalf(1);
  for (let k = 0; k < n; k++) {
    const e = img.rgbe[k * 4 + 3], f = e ? Math.pow(2, e - 136) : 0;
    out[k * 4] = oceanHalf(Math.min(img.rgbe[k * 4] * f, clip)); out[k * 4 + 1] = oceanHalf(Math.min(img.rgbe[k * 4 + 1] * f, clip)); out[k * 4 + 2] = oceanHalf(Math.min(img.rgbe[k * 4 + 2] * f, clip)); out[k * 4 + 3] = one;
  }
  return out;
}
// The installed assets as textures of `gl`, or null when they are not installed (or a file cannot be read): asked once per engine.
// One file of /scene-assets/ (DesMou's own, no cookies); its index ('') says whether the files are installed.
async function oceanGet(name) { const r = await fetch(OCEAN_ASSET_BASE + name, { credentials: 'omit' }); if (!r.ok) throw new Error('missing ' + name); return r; }
async function oceanAssetsLoad(gl, renderable) {
  const get = oceanGet;
  const params = (mip, wrapT) => {
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrapT);
  };
  const image = async ([name, srgb]) => {
    const bmp = await createImageBitmap(await (await get(name)).blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, bmp);
    gl.generateMipmap(gl.TEXTURE_2D); params(true, gl.REPEAT);
    const aniso = gl.getExtension('EXT_texture_filter_anisotropic');
    if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    if (bmp.close) bmp.close();
    return tex;
  };
  const env = async () => {
    const img = oceanReadHdr(await (await get(OCEAN_ASSET_ENV)).arrayBuffer());
    if (!img) throw new Error('not an HDR picture');
    const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, img.w, img.h, 0, gl.RGBA, gl.HALF_FLOAT, oceanRgbeHalf(img));
    if (renderable) gl.generateMipmap(gl.TEXTURE_2D);  // a half-float mipmap needs a card that renders half floats
    params(renderable, gl.CLAMP_TO_EDGE);
    return tex;
  };
  try {
    if (!(await (await get('')).json()).installed) return null;  // the index first: a page without them asks nothing else
    const names = Object.keys(OCEAN_ASSET_TEX);
    const results = await Promise.allSettled([...names.map((k) => image(OCEAN_ASSET_TEX[k])), env()]);
    if (results.some(r => r.status === 'rejected')) {
      for (const r of results) if (r.status === 'fulfilled') gl.deleteTexture(r.value);
      return null;
    }
    const made = results.map(r => r.value);
    const out = {}; names.forEach((k, i) => { out[k] = made[i]; }); out.uEnv = made[names.length];
    return out;
  } catch { return null; }
}
// The jitter of frame n inside its pixel: Halton (2, 3), eight positions, centred on the pixel.
function oceanJitter(n) {
  const hal = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
  const k = (Math.abs(Math.floor(n)) % 8) + 1;
  return [hal(k, 2) - 0.5, hal(k, 3) - 0.5];
}
// The new frame's weight in the accumulation: a plain average while the picture stands still; never under OCEAN_ACCUM_MIN while it moves.
const OCEAN_ACCUM_MIN = 0.16, OCEAN_SHUTTER = 1 / 48, OCEAN_STILL_FRAMES = 24, OCEAN_BLOOM = 0.06;
function oceanAlpha(n, moving) { return n <= 0 ? 1 : Math.max(1 / (n + 1), moving ? OCEAN_ACCUM_MIN : 0); }
// One program of the vertex shader and a fragment shader; its uniforms by name.
// D435: in two halves. oceanBegin hands the card the sources and the link and asks nothing back, so the page does not wait while the
// card's driver translates them (on Windows, ANGLE to Direct3D: many seconds for the scene's shader); oceanEnd reads the outcome, once
// the card says it is done (KHR_parallel_shader_compile) or when asked (then it waits).
function oceanBegin(gl, fs) {
  const prog = gl.createProgram(), shs = [];
  for (const [type, src] of [[gl.VERTEX_SHADER, OCEAN_VS], [gl.FRAGMENT_SHADER, fs]]) {
    const sh = gl.createShader(type); gl.shaderSource(sh, src); gl.compileShader(sh); gl.attachShader(prog, sh); shs.push(sh);
  }
  gl.bindAttribLocation(prog, 0, 'p'); gl.linkProgram(prog);
  return { prog, shs };
}
function oceanEnd(gl, b) {
  const ok = gl.getProgramParameter(b.prog, gl.LINK_STATUS);
  const log = ok ? '' : b.shs.map((sh) => gl.getShaderInfoLog(sh)).filter(Boolean).join('\n') || gl.getProgramInfoLog(b.prog) || 'link';
  for (const sh of b.shs) { gl.detachShader(b.prog, sh); gl.deleteShader(sh); }
  if (!ok) { gl.deleteProgram(b.prog); throw new Error(log); }
  const cache = {};
  return { prog: b.prog, u: (n) => (n in cache ? cache[n] : (cache[n] = gl.getUniformLocation(b.prog, n))) };
}
function oceanProgram(gl, fs) { return oceanEnd(gl, oceanBegin(gl, fs)); }
// Whether the card has finished a set of programs begun by oceanBegin (without the extension the answer is yes: oceanEnd then waits).
function oceanBuilt(gl, par, set) { return !par || Object.values(set).every((b) => gl.getProgramParameter(b.prog, par.COMPLETION_STATUS_KHR)); }
// A half-float target of w x h (linear filtering, clamped at the edges), or null where the card cannot render to it.
function oceanTarget(gl, w, h) {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  if (!ok) { gl.deleteFramebuffer(fb); gl.deleteTexture(tex); return null; }
  return { tex, fb, w, h };
}
function oceanFree(gl, t) { if (t) { gl.deleteFramebuffer(t.fb); gl.deleteTexture(t.tex); } }

// ---------------------------------------------------------------- mounting
// oceanMount(host, {still, onFail, onReady, time, seed, dim, hdr, probe, tier, assets}) -> {stop(), pause(on), tier(), probeMs(), info(), render(now), canvas}
// or null when WebGL2 is missing. D435: the programs build in the background and the mount returns at once; the canvas stays hidden until
// its first frame (`onReady` then), and a build that fails calls `onFail('build')`. The canvas fills `host`; the drawing is paused while it is not on the screen
// or the page is hidden. `time` fixes the clock (a still picture that the accumulation then refines); `probe: false` with `tier` skips the
// probe (tests); `hdr: false` keeps the single pass of D428; `assets: false` does not ask for the installed CC0 assets (D432).
function oceanMount(host, opts = {}) {
  if (typeof document === 'undefined' || !host) return null;
  const canvas = document.createElement('canvas'); canvas.className = 'ocean-canvas'; canvas.setAttribute('aria-hidden', 'true');
  let gl = null;
  try { gl = canvas.getContext('webgl2', { antialias: false, depth: false, stencil: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); } catch { gl = null; }
  if (!gl) return null;
  // D429: the HDR image where the card renders half floats; else, or if its programs do not build, the single pass of D428
  let hdr = opts.hdr !== false && !!gl.getExtension('EXT_color_buffer_float'), P = null, pending = null;
  const par = gl.getExtension('KHR_parallel_shader_compile');
  const begin = (withHdr) => {
    const o = { scene: oceanBegin(gl, oceanSource(withHdr)) };
    if (withHdr) for (const k of ['accum', 'down', 'up', 'comp']) o[k] = oceanBegin(gl, OCEAN_POST[k]);
    return o;
  };
  const drop = (set) => { for (const b of Object.values(set || {})) { for (const sh of b.shs) gl.deleteShader(sh); gl.deleteProgram(b.prog); } };
  const build = (withHdr) => { const set = begin(withHdr), o = {};
    try { for (const k in set) o[k] = oceanEnd(gl, set[k]); } catch (e) { drop(set); throw e; }
    return o; };
  canvas.style.visibility = 'hidden';  // until its first frame: what is under it shows meanwhile
  pending = begin(hdr);
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  host.prepend(canvas);
  // D432: the installed assets, asked once, never awaited (the scene draws procedurally until they are there)
  const stand = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, stand); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([128, 128, 255, 255]));
  let released = false;
  const assets = { state: opts.assets === false ? 'off' : 'loading', tex: null };
  if (assets.state === 'loading') oceanAssetsLoad(gl, hdr).then((tex) => {
    if (released) { if (tex) Object.values(tex).forEach((x) => gl.deleteTexture(x)); return; }  // stopped meanwhile: nothing kept
    assets.tex = tex; assets.state = tex ? 'ready' : 'missing'; state.n = 0;
  });
  const state = { tier: OCEAN_TIERS.length - 1, best: OCEAN_TIERS.length - 1, probe: [], times: [], last: 0, slow: 0, fast: 0, running: true, visible: true, raf: 0,
    t0: performance.now(), seed: opts.seed ?? 7, still: !!opts.still, fixed: opts.time ?? null, frame: 0, n: 0, prevTime: null, drawnTier: -1,
    buildT0: performance.now(), buildMs: null, poll: 0, shown: false };
  // D435: the outcome of the build; with HDR refused, the single pass is begun in its turn (in the background as well)
  const settle = () => {
    try { P = {}; const set = pending; pending = null; try { for (const k in set) P[k] = oceanEnd(gl, set[k]); } catch (e) { drop(set); throw e; } }
    catch (e) {
      P = null;
      if (hdr) { oceanMount.hdrError = String(e?.message || e).slice(0, 400); hdr = false; pending = begin(false); return false; }
      oceanMount.lastError = String(e?.message || e).slice(0, 400); api.stop(); canvas.remove(); if (opts.onFail) opts.onFail('build'); return false;
    }
    state.buildMs = Math.round(performance.now() - state.buildT0); state.t0 = performance.now();
    return true;
  };
  const watch = () => {
    state.poll = 0;
    if (!state.running || !pending) return;
    if (!oceanBuilt(gl, par, pending)) { state.poll = setTimeout(watch, 50); return; }
    if (settle()) start(); else if (pending) state.poll = setTimeout(watch, 50);
  };
  if (state.still && state.fixed === null) state.fixed = 8;
  // the targets of the HDR passes: the scene, the history (two, in turn) and the bloom's levels, each half the one before
  const T = { w: 0, h: 0, scene: null, hist: [null, null], cur: 0, bloom: [] };
  const freeTargets = () => { oceanFree(gl, T.scene); T.hist.forEach((x) => oceanFree(gl, x)); T.bloom.forEach((x) => oceanFree(gl, x));
    T.scene = null; T.hist = [null, null]; T.bloom = []; T.w = T.h = 0; };
  const ensure = (w, h) => {
    if (T.scene && T.w === w && T.h === h) return true;
    freeTargets();
    T.scene = oceanTarget(gl, w, h); T.hist = [oceanTarget(gl, w, h), oceanTarget(gl, w, h)];
    let bw = w, bh = h;
    while (T.bloom.length < 6) { bw >>= 1; bh >>= 1; if (bw < 4 || bh < 4) break; T.bloom.push(oceanTarget(gl, bw, bh)); }
    if (!T.scene || !T.hist[0] || !T.hist[1] || !T.bloom.length || T.bloom.some((x) => !x)) { freeTargets(); return false; }
    T.w = w; T.h = h; state.n = 0;
    return true;
  };
  const pass = (prog, target, w, h) => { gl.bindFramebuffer(gl.FRAMEBUFFER, target ? target.fb : null); gl.viewport(0, 0, w, h); gl.useProgram(prog.prog); };
  const bindTex = (prog, name, unit, target) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, target.tex); gl.uniform1i(prog.u(name), unit); };
  const draw = (now) => {
    if (!P) return;
    const t = OCEAN_TIERS[state.tier], dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(2, Math.round(canvas.clientWidth * dpr * t.scale)), h = Math.max(2, Math.round(canvas.clientHeight * dpr * t.scale));
    if (w < 16 || h < 16) return;  // not laid out yet (or folded away): nothing to draw, and no reason to give up the HDR image
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    const time = state.fixed ?? 8 + (now - state.t0) / 1000, moving = state.fixed === null;
    if (state.prevTime === null || Math.abs(time - state.prevTime) > 0.25 || state.tier !== state.drawnTier) state.n = 0;
    if (hdr && !ensure(w, h)) {  // the card refused a half-float target after all: the single pass
      hdr = false;
      for (const program of Object.values(P)) gl.deleteProgram(program.prog);
      P = null;
      try { P = build(false); } catch (e) { oceanMount.lastError = String(e?.message || e).slice(0, 400); api.stop(); canvas.remove(); if (opts.onFail) opts.onFail('build'); return; }
    }
    const S = P.scene, [jx, jy] = hdr ? oceanJitter(state.frame) : [0, 0];
    pass(S, hdr ? T.scene : null, w, h);
    gl.uniform2f(S.u('uRes'), w, h); gl.uniform1f(S.u('uTime'), time); gl.uniform1f(S.u('uSeed'), state.seed);
    gl.uniform1i(S.u('uSteps'), t.steps); gl.uniform1i(S.u('uRefl'), t.refl); gl.uniform1f(S.u('uDark'), opts.dim ? 1 : 0);
    gl.uniform1i(S.u('uShadow'), hdr ? t.shadow : 0); gl.uniform1f(S.u('uFrame'), state.frame % 4096); gl.uniform2f(S.u('uJitter'), jx, jy);
    ['uRoadD', 'uRoadN', 'uRoadA', 'uWallD', 'uWallN', 'uWallA', 'uEnv'].forEach((k, i) => {
      gl.activeTexture(gl.TEXTURE2 + i); gl.bindTexture(gl.TEXTURE_2D, assets.tex ? assets.tex[k] : stand); gl.uniform1i(S.u(k), 2 + i);
    });
    gl.uniform1i(S.u('uTex'), assets.tex ? 1 : 0); gl.uniform1f(S.u('uEnvK'), OCEAN_ENV_K);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (hdr) {
      const A = P.accum, src = T.hist[T.cur], dst = T.hist[1 - T.cur];
      pass(A, dst, w, h); bindTex(A, 'uCur', 0, T.scene); bindTex(A, 'uHist', 1, src);
      gl.uniform2f(A.u('uRes'), w, h); gl.uniform1f(A.u('uTime'), time); gl.uniform1f(A.u('uTimePrev'), state.prevTime ?? time);
      gl.uniform1f(A.u('uAlpha'), oceanAlpha(state.n, moving)); gl.uniform1f(A.u('uClamp'), moving ? 1 : 0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      T.cur = 1 - T.cur;
      const D = P.down; let from = dst;
      T.bloom.forEach((b, i) => {
        pass(D, b, b.w, b.h); bindTex(D, 'uSrc', 0, from);
        gl.uniform2f(D.u('uSrcTexel'), 1 / from.w, 1 / from.h); gl.uniform2f(D.u('uOutRes'), b.w, b.h); gl.uniform1f(D.u('uThresh'), 1); gl.uniform1i(D.u('uFirst'), i === 0 ? 1 : 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3); from = b;
      });
      const UP = P.up; gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      for (let i = T.bloom.length - 1; i > 0; i--) {
        const lo = T.bloom[i], hi = T.bloom[i - 1];
        pass(UP, hi, hi.w, hi.h); bindTex(UP, 'uSrc', 0, lo); gl.uniform2f(UP.u('uSrcTexel'), 1 / lo.w, 1 / lo.h); gl.uniform2f(UP.u('uOutRes'), hi.w, hi.h);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      gl.disable(gl.BLEND);
      const C = P.comp; pass(C, null, w, h); bindTex(C, 'uAcc', 0, dst); bindTex(C, 'uBloom', 1, T.bloom[0]);
      gl.uniform2f(C.u('uRes'), w, h); gl.uniform1f(C.u('uTime'), time); gl.uniform1f(C.u('uShutter'), moving ? OCEAN_SHUTTER : 0);
      gl.uniform1i(C.u('uBlur'), t.blur); gl.uniform1f(C.u('uBloomK'), OCEAN_BLOOM); gl.uniform1f(C.u('uDark'), opts.dim ? 1 : 0); gl.uniform1f(C.u('uFrame'), state.frame % 4096);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    state.prevTime = time; state.drawnTier = state.tier; state.frame++; state.n++;
    if (!state.shown) { state.shown = true; canvas.style.visibility = ''; if (opts.onReady) opts.onReady(); }
  };
  const frame = (now) => {
    state.raf = 0;
    if (!state.running) return;
    if (state.last) {
      const dt = now - state.last;
      if (state.probe !== null) {
        // the probe: the first 12 frames at the last step, then the first step from their mean
        state.probe.push(dt);
        if (oceanProbeHopeless(state.probe)) { state.probe = null; api.stop(); canvas.remove(); if (opts.onFail) opts.onFail('slow'); return; }
        if (state.probe.length >= 12) { const m = state.probe.slice(2).reduce((a, b) => a + b, 0) / (state.probe.length - 2); state.probeMs = m;
          const tier = oceanTierFor(m); state.probe = null;
          if (tier < 0) { api.stop(); canvas.remove(); if (opts.onFail) opts.onFail('slow'); return; }
          state.tier = state.best = tier; state.times = []; }
      } else if (!state.still && !state.pinned) {
        state.times.push(dt); if (state.times.length > 30) state.times.shift();
        const mean = state.times.reduce((a, b) => a + b, 0) / state.times.length;
        state.slow = mean > OCEAN_SLOW_MS ? state.slow + dt : 0; state.fast = mean < OCEAN_FAST_MS ? state.fast + dt : 0;
        const next = oceanStep(state.tier, state.best, mean, state.slow, state.fast);
        if (next !== state.tier) { state.tier = next; state.times = []; state.slow = state.fast = 0; }
      }
    }
    state.last = now;
    draw(now);
    // a still picture: the accumulation's frames, then nothing more (without HDR there is nothing to refine: one frame)
    if (!state.still || (hdr && state.n < OCEAN_STILL_FRAMES)) schedule();
  };
  const schedule = () => { if (!state.raf && state.running && state.visible && !document.hidden) state.raf = requestAnimationFrame(frame); };
  const io = typeof IntersectionObserver === 'function' ? new IntersectionObserver((e) => { state.visible = e.some((x) => x.isIntersecting); state.last = 0; schedule(); }) : null;
  io?.observe(canvas);
  const onVis = () => { state.last = 0; schedule(); };
  document.addEventListener('visibilitychange', onVis);
  const api = {
    stop() {
      if (released) return;
      released = true;
      removeEventListener('load', kick);
      state.running = false; if (state.raf) cancelAnimationFrame(state.raf); state.raf = 0; if (state.poll) clearTimeout(state.poll); state.poll = 0;
      if (pending) { drop(pending); pending = null; } io?.disconnect(); document.removeEventListener('visibilitychange', onVis);
      freeTargets();
      gl.useProgram(null);
      for (const program of Object.values(P || {})) gl.deleteProgram(program.prog);
      for (const texture of Object.values(assets.tex || {})) gl.deleteTexture(texture);
      gl.deleteTexture(stand);
      gl.deleteVertexArray(vao);
      gl.deleteBuffer(buf);
      assets.tex = P = null;
      canvas.remove();
    },
    pause(on) { if (released) return; state.running = !on; if (on) { if (state.raf) cancelAnimationFrame(state.raf); state.raf = 0; } else { state.last = 0; if (!pending) schedule(); else if (par || document.readyState === 'complete') kick(); } },
    tier: () => state.tier, probeMs: () => state.probeMs ?? null, canvas,
    info: () => ({ hdr, frame: state.frame, accumulated: state.n, tier: state.tier, w: canvas.width, h: canvas.height, passes: hdr ? 4 + 2 * T.bloom.length : 1, assets: assets.state,
      building: !P, buildMs: state.buildMs, parallel: !!par }),
    // a frame now (tests, a still picture to keep): if the programs are still building, this one call waits for them
    render(now) { while (state.running && pending) { if (state.poll) clearTimeout(state.poll); state.poll = 0; settle(); } if (state.running) draw(now ?? performance.now()); },
  };
  if (opts.probe === false) { state.probe = null; state.pinned = true; state.tier = state.best = Math.min(Math.max(Math.round(opts.tier ?? 2), 0), OCEAN_TIERS.length - 1); }
  if (state.still) { state.probe = null; if (!state.pinned) state.tier = 2; }
  const start = () => { if (state.still) requestAnimationFrame(frame); else schedule(); };
  // the build is watched from the next task on, never in this call: the page goes on loading meanwhile. A card without the extension
  // makes oceanEnd wait for the whole build: then only once the page has loaded, so its start (DesMou's session) is never held up by it.
  const kick = () => { if (state.running && pending && !state.poll) state.poll = setTimeout(watch, par ? 0 : 200); };
  if (par || document.readyState === 'complete') kick(); else addEventListener('load', kick, { once: true });
  return api;
}
