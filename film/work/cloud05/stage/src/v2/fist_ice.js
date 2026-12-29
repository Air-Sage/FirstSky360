import {knuckleMap} from '../spatial/knuckles.js'
// A small layer of windblown powder on the sampled surface. Heights in
// metres. Filter the actual finger mesh on this plane for millimetre shadows.
export function fistIce({T,bed,side,run,height}){
 const g=bed.geometry,m=bed.material,base=m.onBeforeCompile
 const M=side.length
 const touch=knuckleMap(T)
 const push={value:0},weights=new Float32Array(g.attributes.position.count)
 // Retain the shape of the contact patch. Loose grains gather in front
 // of the knuckles as the shoulder presses down behind them.
 for(let i=0;i<weights.length;i++){
   const x=g.attributes.position.getX(i)-1.075,z=g.attributes.position.getZ(i)-.201
   const dx=(x+z)*.7071/.039,dz=(x-z)*.7071/.058
   const d=Math.hypot(dx,dz)
   weights[i]=Math.exp(-((d-1.16)**2)*14)*(.0025+.0012*Math.sin(582*x-145*z))
 }
 g.setAttribute('lip',new T.BufferAttribute(weights,1))
 m.onBeforeCompile=(shader,...args)=>{
   base(shader,...args)
   // A separate millimetre-scale contact map takes over directly under the fist.
   shader.uniforms.wideWeight.value=.46
   shader.uniforms.knuckles={value:touch.texture};shader.uniforms.pressRect={value:touch.region};shader.uniforms.snowPush=push
   shader.vertexShader='attribute float lip;\nuniform float snowPush;\nvarying vec2 frostXZ;\n'+shader.vertexShader.replace('#include <begin_vertex>',
     '#include <begin_vertex>\n transformed.y+=snowPush*lip;frostXZ=position.xz;')
   shader.fragmentShader='uniform sampler2D knuckles;uniform vec3 pressRect;\nvarying vec2 frostXZ;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
       'vec2 fp=(frostXZ-pressRect.xy)*pressRect.z;',
       'float pinch=texture2D(knuckles,clamp(fp,.0,1.)).r;',
       'vec2 sc=frostXZ*1162.;',
       'float grain=fract(52.982*fract(dot(floor(sc),vec2(.06711056,.00583715))));',
       'float frostDetail=1.-smoothstep(.6,2.7,length(fwidth(sc)));',
       'float pock=smoothstep(.81,1.,grain);',
       'vec3 iceLight=mix(vec3(1.),vec3(.69,.785,.876),.74);',
       'outgoingLight*=iceLight*(1.+frostDetail*(.086*grain-.22*pock));',
       'outgoingLight*=exp(-vec3(1.68,1.49,1.33)*pinch);',
       '#include <opaque_fragment>'
   ].join('\n'))
 }
 m.customProgramCacheKey=()=>'studio-fist-snow-3'
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
 function cell(axis,u){
    let lo=0,hi=axis.length-1
    while(hi>lo+1){const m=(lo+hi)>>1;if(axis[m]<=u)lo=m;else hi=m}
    return lo
 }
 const first=run.findIndex(x=>x>=-.085)
 function snow(x,z){
    const i=cell(side,z),j=cell(run,x),k=j*M+i
    const u=clamp((z-side[i])/(side[i+1]-side[i]),0,1),v=clamp((x-run[j])/(run[j+1]-run[j]),0,1)
    const interp=(values,q)=>u+v<=1?(1-u-v)*values[q]+u*values[q+1]+v*values[q+M]
      :(u+v-1)*values[q+1+M]+(1-u)*values[q+M]+(1-v)*values[q+1]
    // Both terms use the same two triangles as the visibly raised lip.
    return .00025*interp(height,k)+push.value*interp(weights,k-first*M)
 }
 let seed=4312
 const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const ice=new T.IcosahedronGeometry(1,0),snowMat=new T.MeshStandardMaterial({roughness:.93,flatShading:true})
 const powder=new T.InstancedMesh(ice,snowMat,1160)
 const o=new T.Object3D(),tint=new T.Color()
 for(let i=0;i<powder.count;i++){
    const a=rnd()*Math.PI*2,r=.045+.305*rnd()**1.79
    const x=1.074+r*Math.cos(a),z=.201+r*Math.sin(a)
    const rock=rnd()>.925
    const k=(.00024+.0029*rnd()**4)*Math.min(1,r/.123)
    o.position.set(x,snow(x,z)-.16*k,z)
    o.rotation.set(5*rnd(),3*rnd(),4*rnd());o.scale.set(1.6*k,.87*k,k);o.updateMatrix()
    powder.setMatrixAt(i,o.matrix)
    const l=rock?.086+.218*rnd():.5+.43*rnd()
    powder.setColorAt(i,tint.setRGB(l*.723,l*.861,l))
 }
 powder.receiveShadow=true;powder.renderOrder=1;bed.add(powder)
 let last=-1
 return function imprint(skin,f){
   if(!bed.visible||last===f)return
   last=f
   const strength=clamp((f-3028)/13,0,1)
   push.value=strength*strength*(3-2*strength)
   const o=bed.position
   touch.project(f<3012||f>3231.5?null:skin,-o.x,-o.y,-o.z,snow)
 }
}
