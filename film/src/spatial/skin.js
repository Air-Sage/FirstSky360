// Use a rest-space coordinate in mm, not a projected UV. Creases, veins,
// nails and pores follow the moving knuckles when the hand turns over.
import {skinModel} from './skin_model.js'
export function handMaterial(T,material,states){
  const shot={value:new T.Vector4(0,0,9,0)}
  material.onBeforeCompile=shader=>{
     shader.uniforms.contactShot=shot
     shader.vertexShader='attribute vec3 suitData; attribute float palmOcclusion; varying float tissueAO; varying vec3 palmPoint; varying float padElevation; uniform vec4 contactShot;\n'+shader.vertexShader.replace('#include <begin_vertex>',
       '#include <begin_vertex>\n tissueAO=palmOcclusion;palmPoint=suitData.xzy;padElevation=position.y+contactShot.z;')
     shader.fragmentShader='varying float tissueAO; varying vec3 palmPoint; varying float padElevation; uniform vec4 contactShot;\n'+skinModel+
      shader.fragmentShader.replace('#include <color_fragment>',[
        '#include <color_fragment>',
        'float footprint=length(fwidth(palmPoint));',
        'float skinDetail=1.-smoothstep(1.37,7.36,footprint);',
        'float iceHeight=abs(padElevation);',
        'float nearSnow=contactShot.x*(1.-smoothstep(.05,.318,iceHeight));',
        'float knucklePressure=contactShot.x*(1.-smoothstep(.002,.013,iceHeight));',
        'SkinLobes tissue=skinMaterial(palmPoint,1.31/max(footprint,.019),contactShot.y);',
        'vec3 tissueColor=tissue.diffuse*vec3(.917,.991,1.032);',
        'tissueColor=mix(diffuseColor.rgb,tissueColor,.36+.64*skinDetail);',
        // Frost collects on the tips and folds touching the snow.
        'float frost=smoothstep(.576,.85,skin_noise(palmPoint.xz*1.385+vec2(.787,1.091)*palmPoint.y));',
        'float wet=knucklePressure*(.021+frost*.121)*skinDetail;',
        'tissueColor=mix(tissueColor,vec3(.85,.902,.98),wet);',
        'diffuseColor.rgb=tissueColor*(1.-.61*knucklePressure);'
      ].join('\n')).replace('#include <roughnessmap_fragment>',
         '#include <roughnessmap_fragment>\n roughnessFactor=mix(roughnessFactor,tissue.rough,skinDetail);')
       .replace('#include <normal_fragment_maps>',
         '#include <normal_fragment_maps>\n normal=normalize(normal+skinDetail*tissue.bump*.854);')
       .replace('#include <opaque_fragment>',[
         // Occlusion follows bent digits, even with the key behind the camera.
         'float hollow=clamp(tissueAO,0.,1.);',
         'float contact=1.-smoothstep(.0,.009,iceHeight);',
         'vec3 folds=exp(-vec3(1.77,2.01,2.18)*hollow);',
         // As the right shoulder rolls over the snow it shades the fist.
         'float shelter=contactShot.w*(1.-smoothstep(.18,.55,iceHeight));',
         'vec3 bounce=mix(vec3(1.),vec3(.745,.783,.877),nearSnow);',
         'bounce=mix(bounce,vec3(.247,.329,.427),shelter);',
         'float edgeLight=smoothstep(4.,32.,palmPoint.x)*(1.-smoothstep(81.,130.,palmPoint.z));',
         'float palmShade=(1.-smoothstep(-11.,3.,palmPoint.y))*(1.-smoothstep(22.,58.,palmPoint.x));',
         'float coolWhite=1.+shelter*(.39*edgeLight-.264*palmShade);',
         'outgoingLight*=folds*bounce*coolWhite*(1.-.37*contactShot.x*contact);',
         '#include <opaque_fragment>'
       ].join('\n'))
  }
  material.customProgramCacheKey=()=>'rest-palm-5'
  return f=>{
    if(!states){shot.value.set(0,0,9,0);return}
    const k=Math.max(0,Math.min(states.length/2-1,Math.floor(f)))
    const j=Math.min(k+1,states.length/2-1),w=f-k
    const ease=(x,y)=>{const t=Math.max(0,Math.min(1,(f-x)/(y-x)));return t*t*(3-2*t)}
    const ground=ease(2078,2084)*ease(2278,2268)+ease(2937,2961)*ease(3230,3227)+ease(1263,1251)
    shot.value.set(ground,states[k*2]*(1-w)+states[j*2]*w,states[k*2+1]*(1-w)+states[j*2+1]*w,ease(2924,2972)*ease(3246,3230))
  }
}
