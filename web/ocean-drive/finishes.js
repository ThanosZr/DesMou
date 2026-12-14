// Original, metre-scale surface fields. No external textures or per-frame allocations.
// Derivative filtering fades detail smaller than a pixel instead of sparkling in motion.
export function surfaceDetail(material,{scale=80,bump=.0002,variation=.06,world=false}={}) {
  material.customProgramCacheKey=()=>`surface-${scale}-${bump}-${variation}-${world}`;
  material.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 vSurfacePoint;\n'+shader.vertexShader.replace('#include <project_vertex>',`
      vec4 surfacePoint=vec4(${world?'transformed':'position'},1.);
      ${world?'#ifdef USE_INSTANCING\n surfacePoint=instanceMatrix*surfacePoint;\n #endif\n surfacePoint=modelMatrix*surfacePoint;':''}
      vSurfacePoint=surfacePoint.xyz;
      #include <project_vertex>`);
    shader.fragmentShader=`varying vec3 vSurfacePoint;
      float surfaceNoise(vec3 p){
        vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
        float n=dot(i,vec3(1.,57.,113.));
        vec4 a=fract(sin(n+vec4(0.,1.,57.,58.))*43758.5453);
        vec4 b=fract(sin(n+vec4(113.,114.,170.,171.))*43758.5453);
        return mix(mix(mix(a.x,a.y,f.x),mix(a.z,a.w,f.x),f.y),
          mix(mix(b.x,b.y,f.x),mix(b.z,b.w,f.x),f.y),f.z);
      }\n`+shader.fragmentShader
      .replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
        vec3 detailPoint=vSurfacePoint*${Number(scale).toFixed(3)};
        float detailWeight=1.-smoothstep(.35,1.8,max(length(dFdx(detailPoint)),length(dFdy(detailPoint))));
        float surfaceGrain=(surfaceNoise(detailPoint)-.5)*detailWeight;
        roughnessFactor=clamp(roughnessFactor+surfaceGrain*${Number(variation).toFixed(4)},.06,1.);
      `)
      .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
        float surfaceHeight=surfaceGrain*${Number(bump).toFixed(7)};
        vec3 surfaceDx=dFdx(vViewPosition),surfaceDy=dFdy(vViewPosition);
        vec3 surfaceRx=cross(surfaceDy,normal),surfaceRy=cross(normal,surfaceDx);
        float surfaceDet=dot(surfaceDx,surfaceRx);
        vec3 surfaceGradient=sign(surfaceDet)*(dFdx(surfaceHeight)*surfaceRx+dFdy(surfaceHeight)*surfaceRy);
        normal=normalize(normal+surfaceGradient/max(1e-8,abs(surfaceDet)));
      `);
  };
  return material;
}

export function coachFinish(T,color,pearl=false){
  return surfaceDetail(new T.MeshPhysicalMaterial({
    name:'Coach finish',color,roughness:pearl?.235:.25,metalness:pearl?.32:.55,
    clearcoat:1,clearcoatRoughness:.12,ior:1.5,
    iridescence:pearl?.13:0,iridescenceIOR:1.3,iridescenceThicknessMinimum:220,iridescenceThicknessMaximum:320,
  }),{scale:620,bump:.000006,variation:.035});
}
