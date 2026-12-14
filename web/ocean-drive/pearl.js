// The static PMREM supplies broad illumination. A second, narrow view of the
// passing landscape supplies details on the visible flank at the two upper tiers.
export const PEARL = 0x92d6ff;

export function pearlFinish(T,paint,scene,renderer,vehicles,quality){
  paint.roughness=.255;
  paint.metalness=.36;
  paint.clearcoatRoughness=.072;
  paint.iridescence=.19;
  paint.iridescenceIOR=1.38;
  paint.iridescenceThicknessRange=[180,350];
  const high=quality>=2;
  const target=high?new T.WebGLRenderTarget(quality===3?512:320,quality===3?256:160,{
    type:renderer.extensions.has('EXT_color_buffer_float')?T.HalfFloatType:T.UnsignedByteType,
    minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true,
  }):null;
  const probe=new T.PerspectiveCamera(91,2,.26,115);
  const local=new T.Matrix3(),gain={value:0};
  // Compose the filtered clearcoat grain and side view on the same material.
  const surface=paint.onBeforeCompile,key=paint.customProgramCacheKey();
  paint.customProgramCacheKey=()=>key+(high?'-pearl-side':'-pearl');
  paint.onBeforeCompile=(shader,activeRenderer)=>{
    surface.call(paint,shader,activeRenderer);
    if(high)Object.assign(shader.uniforms,{
      streetView:{value:target.texture},streetRotation:{value:local},streetGain:gain,
    });
    const sample=high?`
      vec3 ray=streetRotation*inverseTransformDirection(reflect(-V,normal),viewMatrix);
      vec2 p=ray.xy*vec2(.491,.983)/max(.01,-ray.z);
      float coverage=(1.-smoothstep(.74,.99,max(abs(p.x),abs(p.y))))*step(.01,-ray.z);
      vec3 passing=texture2D(streetView,clamp(p*.5+.5,0.,1.),.55).rgb;
      float gloss=streetGain*coverage*(.35+.19*edge);
      outgoingLight=mix(outgoingLight,passing*vec3(.78,.93,1.)*1.96,gloss);
    `:'';
    shader.fragmentShader=(high?'uniform sampler2D streetView; uniform mat3 streetRotation; uniform float streetGain;\n':'')+
      shader.fragmentShader.replace('#include <opaque_fragment>',`
        vec3 V=normalize(vViewPosition);
        float edge=pow(1.-clamp(dot(normal,V),0.,1.),2.);
        vec3 N=inverseTransformDirection(normal,viewMatrix);
        outgoingLight*=mix(vec3(.69,.85,.98),vec3(1.13,1.10,1.05),smoothstep(-.26,.32,N.y));
        outgoingLight+=edge*reflectedLight.indirectDiffuse*vec3(.55,.35,.19);
        ${sample}
        #include <opaque_fragment>
      `);
  };
  let last=-Infinity;
  return {
    draw(now,x,north,heading,view,night){
      if(!target)return;
      gain.value=view==='driver'||(view==='pearl'&&north<86)?1:0;
      if(!gain.value){last=-Infinity;return;}
      if(now-last<(quality===3?32:64)&&night===probe.userData.night)return;
      const prev=renderer.getRenderTarget(),auto=renderer.shadowMap.autoUpdate,visible=vehicles.visible;
      probe.position.set(x,1.08,-north);
      probe.lookAt(x-Math.cos(heading),1.08,-north-Math.sin(heading));
      probe.updateMatrixWorld();
      local.setFromMatrix4(probe.matrixWorldInverse);
      try{
        vehicles.visible=false;renderer.shadowMap.autoUpdate=false;
        renderer.setRenderTarget(target);renderer.render(scene,probe);
        last=now;probe.userData.night=night;
      }finally{
        renderer.setRenderTarget(prev);renderer.shadowMap.autoUpdate=auto;vehicles.visible=visible;
      }
    },
    dispose(){target?.dispose();},
  };
}
