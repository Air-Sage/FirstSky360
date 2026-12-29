// The neck is encoded in shoulder space. Add shallow, paired muscle planes,
// blend their root into the shoulder line and occlude the underside of the chin.
export function portraitBridge(T,m,head,neck,levels,edges){
 const smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)}
 const fall=(x,w)=>Math.exp(-x*x/(w*w))
 const cos=Math.cos,sin=Math.sin,abs=Math.abs
 const geo=head.geometry,h=geo.attributes.position
 const colors=new Float32Array(h.count*3)
 const hair=new Uint8Array(h.count)
 for(const g of geo.groups)if(head.material[g.materialIndex].name.startsWith('hair')){
   for(let j=g.start;j<g.start+g.count;j++)hair[geo.index.array[j]]=1
 }
 for(let i=0;i<h.count;i++){
   let x=h.getX(i),y=h.getY(i),z=h.getZ(i)
   const jaw=fall(y+.084,.029)*smooth(.004,.051,abs(x))
   const crown=smooth(.004,.098,y)
   const brow=fall(y-.035,.047)
   x*=1+.063*jaw+.016*brow
   if(hair[i]){
     const puff=smooth(-.026,.035,y)
     x*=1+.052*puff+.035*fall(y-.047,.037)
     y+=crown*(.006+.002*sin(47*x-22*z))-.004*smooth(.075,.13,-z)*smooth(.028,.08,-y)
     z+=.006*puff*smooth(.137,.04,-z)
   }
   h.setXYZ(i,x,y,z)
   const shade=1-.19*smooth(.058,.107,-y)*smooth(.008,.076,-z)
   colors.set([shade,shade,shade],i*3)
 }
 h.needsUpdate=true;geo.computeVertexNormals()
 geo.setAttribute('color',new T.BufferAttribute(colors,3))
 m.skin.vertexColors=m.face.vertexColors=true
 m.face.color.setRGB(1.105,1.126,1.119)
 m.skin.color.setHex(0x9d7561)
 m.hair.roughness=.57;m.hairTip.roughness=.547
 m.cervical.map=m.face.map
 m.cervical.color.setRGB(1.072,1.096,1.089)
 m.cervical.roughness=.678
 m.collar.roughness=.528;m.collar.metalness=.26
 const upper=(key,mask)=>{
    const mat=m[key],before=mat.onBeforeCompile
    mat.customProgramCacheKey=()=>key+'-collar1'
    mat.onBeforeCompile=function(shader,renderer){
      before.call(this,shader,renderer)
      shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',[
        '#include <roughnessmap_fragment>',
        'float seamSoftness='+mask+';',
        'roughnessFactor=mix(roughnessFactor,.748,seamSoftness);',
        'diffuseColor.rgb*=1.-.21*seamSoftness;'
      ].join('\n'))
    }
 }
 upper('jersey','1.-smoothstep(.089,.205,vMapUv.y/17.8)')
 upper('sleeve','smoothstep(.536,.663,design.y)')
 const n=neck.geometry,cols=n.attributes.color,uv=new Float32Array(edges*levels*2)
 const dx=new Float32Array(edges*levels),dz=new Float32Array(edges*levels)
 const inset=new Float32Array(edges*levels),torsoUp=new T.Vector3()
 for(let r=0;r<levels;r++)for(let j=0;j<edges;j++){
   const t=r/(levels-1),a=2*Math.PI*j/edges,k=r*edges+j
   const u=cos(a),v=sin(a),az=Math.acos(u),right=Math.sign(v)
   // Keep the open front edge buried under the collar when the head tilts
   // back in flight. The adjustment fades out over the three lowest rings.
   inset[k]=.032*smooth(.355,.84,u)*smooth(.117,0,t)
   const axis=az-(.458+2.15*(t-.269)+.042*right+.061*cos(4.4*t))
   const free=smooth(.031,.255,t)*smooth(.94,.697,t)
   const scm=fall(axis,.181)+.52*fall(axis-.244,.24)-.42*fall(axis+.23,.112)
   const column=.0049*scm+.0025*fall(az-2.64,.24)-.0019*fall(az-Math.PI,.177)
   const larynx=fall(az,.211)*(.0029*fall(t-.519,.069)-.0029*fall(t-.342,.071))
   const base=fall(t-.255,.132),back=smooth(.69,-.67,u)
   const fold=fall(t-.455-.026*u+.012*sin(2*a),.014)+.6*fall(t-.525+.014*cos(3*a),.017)
   const flesh=free*(column+larynx-.00079*fold)
   dx[k]=v*(flesh+base*(.0138+.009*back)+.0029*free)
   dz[k]=u*(flesh+free*(.0023-.0017*u)+base*.0015)
   const throat=fall(az,.711)
   const occlude=(.635+.338*smooth(.221,.447,t))*(1-(.364+.254*throat)*smooth(.389,.776,t))
   const valley=1+.093*scm-.153*fall(axis+.25,.144)-.087*fall(axis-.59,.185)-.094*fold
   const warmth=.98+.017*cos(11.*a+8.*t)+.015*sin(19.*a-13.*t)
   const value=occlude*valley*warmth
   cols.setXYZ(k,value,value*.988,value*.985)
   uv[k*2]=.719+.072*v+.008*sin(3.*a+4.4*t)
   uv[k*2+1]=.573-.229*t+.016*cos(a)
 }
 n.setAttribute('uv',new T.BufferAttribute(uv,2));cols.needsUpdate=true
 const look=new T.Vector3(),shift=new T.Vector3()
 let value=0
 return {
   place(f,socket,bend,bPos){
     torsoUp.copy(socket)
     // The shoulders bunch first during the slide and again as the right
     // arm pulls. Keep the skull and upper neck joint together in torso space.
     const brace=smooth(1967,1978,f)*smooth(2097,2054,f)
     const recoil=smooth(1997,2008,f)*smooth(2024,2010,f)
     const pull=smooth(2140,2159,f)*smooth(2212,2188,f)
     if(brace>0||pull>0){
       shift.copy(socket).multiplyScalar(.055*brace+.023*recoil+.046*pull)
       shift.addScaledVector(bend,.024*pull)
       head.position.add(shift);bPos.add(shift)
     }
     value=smooth(380,633,f)*smooth(1266,1225,f)+smooth(2341,2358,f)*smooth(2945,2918,f)
     if(!value)return
     const gaze=look.set(0,0,1).applyQuaternion(head.quaternion).dot(socket)
     shift.copy(socket).multiplyScalar(-.0105*smooth(-.51,-.039,gaze))
     shift.addScaledVector(bend,.025*smooth(-.149,.241,gaze))
     shift.multiplyScalar(value)
     head.position.add(shift);bPos.add(shift)
   },
   shape(k,rad,a1,a2){
     if(inset[k])rad.addScaledVector(torsoUp,-inset[k])
     if(value)rad.addScaledVector(a1,value*dx[k]).addScaledVector(a2,value*dz[k])
   }
 }
}
