'use strict';
// Offline, transparent GPU cloud layers. Sky colour belongs to the separate CSS backdrop.
const skyVertex=`attribute vec2 position; void main(){gl_Position=vec4(position,0.,1.);}`;
const skyFragment=`precision highp float;
uniform vec2 resolution;
uniform vec2 parallax;
uniform float detail;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;mat2 m=mat2(.80,.60,-.60,.80);for(int i=0;i<5;i++){s+=a*noise(p);p=2.03*m*p+vec2(12.7,9.2);a*=.51;}return s;}
float density(vec2 p,float threshold){vec2 w=vec2(fbm(p*.53+14.),fbm(p*.57-23.));float n=fbm(p+1.4*w);return smoothstep(threshold,threshold+.19,n);}
vec4 cloud(vec2 uv,float scale,float altitude,float width,float seed,float depth,float threshold){
  vec2 p=vec2(uv.x*scale, (uv.y-altitude)*scale*1.65)+vec2(seed,seed*1.7)+parallax*depth;
  float band=exp(-pow((uv.y-altitude)/max(width,.02),2.));
  float d=density(p,threshold)*band;
  float light=clamp(.57+(d-density(p+vec2(-.24,.31),threshold))*1.5,0.,1.);
  float particles=fbm(p*2.2+seed);
  vec3 shadow=mix(vec3(.54,.68,.83),vec3(.79,.85,.92),1.-depth*.28);
  vec3 edge=vec3(1.,.985,.951);
  vec3 colour=mix(shadow,edge,clamp(light+.22*particles,0.,1.));
  float alpha=clamp(d*(.44+.21*detail+.13*depth),0.,.95);
  return vec4(colour,alpha);
}
vec4 over(vec4 back,vec4 front){float a=front.a+back.a*(1.-front.a);return vec4((front.rgb*front.a+back.rgb*back.a*(1.-front.a))/max(a,.0001),a);}
void main(){vec2 uv=gl_FragCoord.xy/resolution;uv.x=(uv.x-.5)*max(1.,resolution.x/resolution.y)+.5;
  vec4 rear=cloud(uv,5.2,.28,.16,31.,.25,.46);
  vec4 middle=cloud(uv,4.0,.58,.24,4.2,.58,.48);
  vec4 nearLayer=cloud(uv,2.75,.83,.23,15.3,1.,.52);
  gl_FragColor=over(over(rear,middle),nearLayer);
}`;

function mountSky(hero,isStatic,isUsable=()=>true){
    const canvas=document.createElement('canvas');canvas.className='sky-clouds';canvas.setAttribute('aria-hidden','true');hero.prepend(canvas);
    const motion=matchMedia('(prefers-reduced-motion: reduce)');let gl=null,program=null,buffer=null,frame=0,timer=0,disposed=false,px=0,py=0,tx=0,ty=0;
    let resolution,position,detail,parallax,observer=null;const shaders=[],bootDeadline=performance.now()+22000;
    const pause=()=>isStatic()||motion.matches||document.hidden;
    function shader(type,source){const s=gl.createShader(type);shaders.push(s);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error('sky shader unavailable');return s;}
    function release(){if(!gl)return;try{if(buffer)gl.deleteBuffer(buffer);if(program)gl.deleteProgram(program);for(const s of shaders)gl.deleteShader(s);gl.getExtension('WEBGL_lose_context')?.loseContext();}catch{}gl=null;}
    function draw(){
        frame=0;if(disposed||!gl||document.hidden)return;
        const rect=hero.getBoundingClientRect();if(rect.width<1||rect.height<1)return;
        const cap=850000,dpr=Math.min(1.5,window.devicePixelRatio||1,Math.sqrt(cap/(rect.width*rect.height)));
        const w=Math.max(1,Math.round(rect.width*dpr)),h=Math.max(1,Math.round(rect.height*dpr));
        if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
        if(pause()){px=py=tx=ty=0;}else{px+=(tx-px)*.23;py+=(ty-py)*.23;}
        gl.viewport(0,0,w,h);gl.useProgram(program);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.enableVertexAttribArray(position);gl.vertexAttribPointer(position,2,gl.FLOAT,false,0,0);
        gl.uniform2f(resolution,w,h);gl.uniform2f(parallax,px,py);gl.uniform1f(detail,1);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
        if(!canvas.dataset.rendered){if(gl.getError()!==gl.NO_ERROR){hero.classList.remove('sky-gpu');release();return;}canvas.dataset.rendered='true';}
        if(!pause()&&Math.abs(tx-px)+Math.abs(ty-py)>.002)schedule();
    }
    function schedule(){if(!frame&&!disposed&&!document.hidden)frame=requestAnimationFrame(draw);}
    function pointer(event){if(pause())return;const r=hero.getBoundingClientRect();tx=(event.clientX-r.left-r.width/2)/Math.max(r.width,1)*.52;ty=(event.clientY-r.top-r.height/2)/Math.max(r.height,1)*.23;schedule();}
    function leave(){tx=ty=0;schedule();}
    function visibility(){if(document.hidden&&frame){cancelAnimationFrame(frame);frame=0;}else schedule();}
    function init(){
        timer=0;if(disposed)return;
        // The decorative GPU work must never contend with layout/cache bootstrap,
        // even when the first cold Chromium launch is an outlier.
        if(!isUsable()){if(performance.now()<bootDeadline)timer=setTimeout(init,200);return;}
        try{gl=canvas.getContext('webgl',{alpha:true,premultipliedAlpha:false,antialias:false,depth:false,stencil:false,preserveDrawingBuffer:false,powerPreference:'low-power'});if(!gl)throw Error('GPU unavailable');
            program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,skyVertex));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,skyFragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('sky link failed');
            buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);position=gl.getAttribLocation(program,'position');resolution=gl.getUniformLocation(program,'resolution');parallax=gl.getUniformLocation(program,'parallax');detail=gl.getUniformLocation(program,'detail');
            hero.classList.add('sky-gpu');observer=new ResizeObserver(schedule);observer.observe(hero);schedule();
        }catch{release();canvas.remove();}
    }
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();hero.classList.remove('sky-gpu');if(frame)cancelAnimationFrame(frame);frame=0;gl=null;});
    hero.addEventListener('pointermove',pointer);hero.addEventListener('pointerleave',leave);motion.addEventListener('change',leave);document.addEventListener('visibilitychange',visibility);
    // Do not put GPU shader compilation on the authenticated startup critical path.
    timer=setTimeout(init,1200);
    return {refresh:leave,dispose(){disposed=true;clearTimeout(timer);if(frame)cancelAnimationFrame(frame);observer?.disconnect();hero.removeEventListener('pointermove',pointer);hero.removeEventListener('pointerleave',leave);motion.removeEventListener('change',leave);document.removeEventListener('visibilitychange',visibility);release();}};
}
