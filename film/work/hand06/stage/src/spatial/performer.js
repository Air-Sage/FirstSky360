// Dynamic suit geometry from the same eye-relative performer used in the ray renderer.
// Each region carries independent temporal coefficients. Keep a single video clock.
import {fittings} from './fittings.js'
import {handMaterial} from './skin.js'
import {portraitBridge} from './portraitBridge.js'
import {eyelidTrack} from './eyelids.js'
export function detailedSuit({T,actors,scene,data,decode,q,refresh=()=>{}}){
 const s=data.suit
 if(!s||!s.index)return null
 const meshes={},materials={},textures={},model=new T.Group(),rig=new T.Group()
 rig.name='原片试飞 · 角色';model.add(rig);scene.add(model)
 // Map production XYZ (right/up/forward) to the coordinate system of the map.
 rig.matrixAutoUpdate=false
 rig.matrix.set(0,0,1,0, 0,1,0,0, 1,0,0,0, 0,0,0,1)
 const loader=new T.TextureLoader()
 function load(name,repeatX=1,repeatY=1){
    let id=name+'/'+repeatX+'/'+repeatY
    if(textures[id])return textures[id]
    const t=loader.load(s.images[name],refresh)
    if(!name.includes('_depth'))t.colorSpace=T.SRGBColorSpace
    if(repeatX!==1||repeatY!==1){t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(repeatX,repeatY)}
    t.flipY=false;t.anisotropy=4
    return textures[id]=t
 }
 function mat(name,color,metalness,roughness,extra={}){
    const m=new T.MeshStandardMaterial({name,side:T.DoubleSide,color,metalness,roughness,...extra})
    return materials[name]=m
 }
 function cloth(name,map,x,y,scale,color=0xffffff,metal=.27,rough=.407){
    return mat(name,color,metal,rough,{map:load(map,x,y),bumpMap:load(map+'_depth',x,y),bumpScale:scale})
 }
 cloth('jersey','scale',22.3,17.8,.00047,0xd9edff)
 cloth('leg','scale',9.8,19.2,.00037,0xd7e6f8)
 cloth('sleeve','scale',7.18,18.94,.00057,0xe2ecff)
 cloth('boot','pile',3,7,.00024,0xc18481,.17,.36)
 cloth('crest','shield',1,1,.00068,0xfff3df,.23,.32)
 cloth('cape','pile',10,12,.00038,0xf1d8d2,.022,.71)
 mat('metal',0xc3994b,.65,.317)
 mat('trim',0x2e4655,.53,.283)
 mat('collar',0x243340,.47,.285)
 mat('bevel',0x7b2116,.45,.284)
 mat('hand',0xa97961,.022,.553)
 const placeHands=handMaterial(T,materials.hand,s.padTrack&&decode(s.padTrack))
 mat('face',0xffffff,.006,.684,{map:load('face_skin')})
 mat('skin',0x976f5a,.008,.647)
 mat('cervical',0x976f5a,.008,.649,{vertexColors:true})
 mat('hair',0x171319,.074,.49)
 mat('hairTip',0x221c1d,.093,.447)
 // Local vertex attributes distinguish the inlaid cuff from the surrounding mesh.
 materials.sleeve.onBeforeCompile=shader=>{
    shader.vertexShader='attribute vec3 suitData; varying vec3 design;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n design=suitData;')
    shader.fragmentShader='varying vec3 design;\n'+shader.fragmentShader.replace('#include <color_fragment>',[
    '#include <color_fragment>',
    'float a=6.2831853*design.x,mm=design.y*1000.;',
    'float offset=48.4+17.5*cos(a)-19.8*sin(a)+6.52*sin(a)*cos(a);',
    'float v=(mm-offset)/(15.6+4.71*cos(a)-3.25*sin(a));',
    'float edge=abs(fract(v+.5)-.5);',
    'float ch=1.-smoothstep(.018,.174,edge);',
    'float rings=ch*smoothstep(-.7,-.19,v)*(1.-smoothstep(3.23,3.71,v));',
    'float border=1.-smoothstep(.01,.15,abs(v-3.62));',
    'float cuff=1.-smoothstep(3.7,4.,v);',
    'vec3 rubber=vec3(.009,.022,.033)+vec3(.031,.047,.064)*(rings+.71*border);',
    'diffuseColor.rgb=mix(diffuseColor.rgb,rubber,cuff);'
    ].join('\n'))
 }
 function addMesh(parent,geo,index,parts,name){
    let a=0
    const slots=[]
    for(const [key,n] of parts){
       geo.addGroup(a,n,slots.length);a+=n;slots.push(materials[key])
    }
    geo.setIndex(new T.BufferAttribute(index,1))
    let obj=new T.Mesh(geo,slots)
    obj.name=name;obj.frustumCulled=false;obj.castShadow=true;obj.receiveShadow=true
    parent.add(obj);meshes[name]=obj
    return obj
 }
 const g=new T.BufferGeometry()
 const P=new Float32Array(s.count*3),attributes=decode(s.attrs),uv=new Float32Array(s.count*2)
 for(let i=0;i<s.count;i++){uv[i*2]=attributes[i*3];uv[i*2+1]=attributes[i*3+1]}
 const pos=new T.BufferAttribute(P,3).setUsage(T.DynamicDrawUsage)
 g.setAttribute('position',pos);g.setAttribute('uv',new T.BufferAttribute(uv,2));g.setAttribute('suitData',new T.BufferAttribute(attributes,3))
 // The pose cache stays read only. The two hands share one material.
 const handLight=new T.BufferAttribute(new Float32Array(s.count),1).setUsage(T.DynamicDrawUsage)
 g.setAttribute('palmOcclusion',handLight)
 const lightTracks=(s.fingerLight?.hands||[]).map(t=>({...t,values:decode(t.values,Uint8Array)}))
 function shadeFingers(f){
   if(!lightTracks.length)return
   handLight.clearUpdateRanges?.()
   for(const t of lightTracks){
      const times=t.time,values=t.values
      let i=0,j=times.length-1
      while(i+1<j){const mid=(i+j)>>1;if(times[mid]<=f)i=mid;else j=mid}
      const b=clamp((f-times[i])/(times[j]-times[i]),0,1)
      const u=t.codes[i]*t.n,v=t.codes[j]*t.n
      for(let l=0;l<t.n;l++)handLight.array[t.st+l]=(values[u+l]+b*(values[v+l]-values[u+l]))/255
      if(handLight.addUpdateRange)handLight.addUpdateRange(t.st,t.n)
   }
   handLight.needsUpdate=true
 }
 const body=addMesh(rig,g,decode(s.index,Uint16Array),s.parts,'战衣与披风')
 const h=new T.BufferGeometry()
 h.setAttribute('position',new T.BufferAttribute(decode(s.head.v),3));h.setAttribute('uv',new T.BufferAttribute(decode(s.head.uv),2))
 // The source face is wound for Blender's Y/Z conversion.
 const hi=decode(s.head.id,Uint16Array)
 for(let i=0;i<hi.length;i+=3){const t=hi[i+1];hi[i+1]=hi[i+2];hi[i+2]=t}
 const head=addMesh(rig,h,hi,s.head.parts,'头部')
 h.computeVertexNormals()
 const dir=new T.Vector3(),aPos=new T.Vector3(),bPos=new T.Vector3(),up=new T.Vector3(0,1,0)
 const edges=47,levels=24,neckGeo=new T.BufferGeometry(),neckArray=new Float32Array(edges*levels*3)
 const neckIdx=[]
 for(let i=0;i<levels-1;i++)for(let j=0;j<edges;j++){
    let a=i*edges+j,b=i*edges+(j+1)%edges
    neckIdx.push(a,b,b+edges,a,b+edges,a+edges)
 }
 neckGeo.setAttribute('position',new T.BufferAttribute(neckArray,3))
 const neckColor=new Float32Array(neckArray.length)
 for(let k=0;k<levels;k++){
    const t=k/(levels-1)
    for(let j=0;j<edges;j++){
       const v=j/edges*Math.PI*2
       const occlusion=(.96-.195*Math.pow(t,2)-.097*Math.pow(1-t,4))*(1-.087*Math.pow(Math.cos(v),2))
       neckColor.set([occlusion,occlusion*.986,occlusion*.976],(k*edges+j)*3)
    }
 }
 neckGeo.setAttribute('color',new T.BufferAttribute(neckColor,3))
 const neck=addMesh(rig,neckGeo,new Uint16Array(neckIdx),[['cervical',neckIdx.length]],'颈部')
 const tailoring=portraitBridge(T,materials,head,neck,levels,edges)
 const closeEyes=eyelidTrack(materials.face)
 const ranges=s.ranges.map(b=>({st:b.st,n:b.n,k:b.k,mid:decode(b.mid),basis:decode(b.basis,Int16Array),factor:decode(b.factor),weights:decode(b.weights,Int16Array),corr:b.corr&&decode(b.corr,Int16Array),offset:b.offset&&decode(b.offset,Uint32Array)}))
 const frames=s.time,anchors=decode(s.anchors),angles=decode(s.angles)
 const fit=fittings(s,attributes)
 let last=-Infinity
 const pitch=new T.Euler(),rot=new T.Quaternion(),tmp=new T.Vector3()
 const a1=new T.Vector3(),a2=new T.Vector3(),rad=new T.Vector3(),across=new T.Vector3(),bend=new T.Vector3(),socket=new T.Vector3(),joint=new T.Vector3()
 function clamp(x,lo,hi){return Math.max(lo,Math.min(hi,x))}
 // Sweep around the convex snow lip between sampled poses. Each entry
 // gives the start frame, mesh, lift and retreat in mm,
 // and an early/late bias for contact away from the middle of the frame.
 const hand=s.ranges.filter(r=>r.name==='handR'||r.name==='sleeveR')
 const knee=s.ranges.filter(r=>r.name==='lowerL')
 const lipArc=new Map([
    [2084,[hand,8.3,4.5,-.08]], [2085,[hand,5.3,3.4,.54]],
    [2248,[knee,6.8,.9,.19]], [2249,[knee,7.3,.8,.06]], [2250,[knee,3.3,1.2,.10]]
 ])
 function roundLip(f){
    const n=Math.floor(f),t=f-n,pass=lipArc.get(n)
    if(!t||!pass)return
    const [regions,lift,back,bias]=pass
    const arc=.004*t*(1-t)*(1+bias*(1-2*t))
    // Taper only near the eye-relative shoulder or hip. The hand and
    // boot translate rigidly along with their adjoining cuffs.
    for(const {name,st,n:count} of regions){
       for(let j=3*st;j<3*(st+count);j+=3){
          const w=name==='sleeveR'?clamp((Math.hypot(P[j]-.24,P[j+1]+.16,P[j+2]+.14)-.12)/.22,0,1):
                  name==='lowerL'?clamp((Math.hypot(P[j]+.06,P[j+1]+.43,P[j+2]+.73)-.125)/.145,0,1):1
          const d=arc*w*w*(3-2*w)
          P[j+1]+=lift*d
          P[j+2]-=back*d
       }
    }
 }

 // Fit the upper cape and its backing together after head placement. The
 // diagonal section follows the occiput in head space, leaving the skull,
 // cervical rings, arm poses and camera untouched. All lengths are metres.
 const backAxis=new T.Vector3(),napeAxis=new T.Vector3(),headSide=new T.Vector3()
 const yoke=s.ranges.find(r=>r.name==='cape')
 const backing=s.ranges.filter(r=>r.name==='torso'||r.name==='cape'||r.name==='collar')
 const probes=[]
 if(yoke)for(let j=3*yoke.st;j<3*(yoke.st+yoke.n);j+=3){
    if(attributes[j+1]*128<=40&&Math.abs(attributes[j]-.5)<.355)probes.push(j)
 }
 function clearNape(){
    if(!probes.length)return
    const ease=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)}
    const {quaternion:q,position:o}=head,d=Math.SQRT1_2
    headSide.set(1,0,0).applyQuaternion(q)
    napeAxis.set(0,d,-d).applyQuaternion(q)
    backAxis.set(0,-d,-d).applyQuaternion(q)
    const axis=(u,j)=>u.x*(P[j]-o.x)+u.y*(P[j+1]-o.y)+u.z*(P[j+2]-o.z)
    // A quadratic fitted outside the reconstructed nape, including loose
    // strands. Use one displacement for both layers to preserve their gap.
    let pressure=-.1
    for(const j of probes){
       const x=axis(headSide,j),y=axis(napeAxis,j)-.092,z=axis(backAxis,j)
       pressure=Math.max(pressure,.1865-5.8*x*x-9*y*y-z)
    }
    // Round off the approach over 8 mm. The result only depends on this
    // pose, so frame stepping and reverse scrubbing give the same fit.
    if(pressure<=-.004)return
    const shift=Math.min(.067,pressure<.004?(pressure+.004)**2/.016:pressure)
    // Leave both stitched rows at their attachment. Roll the next rows
    // 1.5 mm above the shirt where the two mesh resolutions diverge.
    const piping=.0015*ease(0,.017,shift)
    for(let j=3*yoke.st;j<3*(yoke.st+yoke.n);j+=3){
       const row=attributes[j+1]*128
       if(row<=1||row>12)continue
       const h=piping*ease(1,2,row)*ease(12,6,row)
       P[j]+=socket.x*h;P[j+1]+=socket.y*h;P[j+2]+=socket.z*h
    }
    for(const r of backing)for(let j=r.st*3;j<(r.st+r.n)*3;j+=3){
        const x=Math.abs(axis(headSide,j))
        if(x>=.185)continue
        const y=Math.abs(axis(napeAxis,j)-.092)
        if(y>=.184)continue
        const z=axis(backAxis,j)
        const w=ease(.185,.069,x)*ease(.184,.061,y)*ease(.4,.225,z)*ease(.036,.108,z)
        P[j]+=backAxis.x*w*shift;P[j+1]+=backAxis.y*w*shift;P[j+2]+=backAxis.z*w*shift
    }
 }
 function pose(f){
    if(Math.abs(f-last)<.0004)return
    last=f
    let i=0,k=frames.length-1
    while(i+1<k){let m=(i+k)>>>1;if(frames[m]<=f)i=m;else k=m}
    let b=Math.min(1,Math.max(0,(f-frames[i])/(frames[k]-frames[i]))),a=1-b
    if([3542,3793,4050,4590,4719].includes(frames[k])&&b<1){a=1;b=0}
    for(const r of ranges){
       const D=3*r.n,S=3*r.st,W=r.weights,B=r.basis
       P.set(r.mid,S)
       for(let j=0;j<r.k;j++){
          const w=(W[i*r.k+j]*a+W[k*r.k+j]*b)*r.factor[j]
          if(Math.abs(w)<1.e-12)continue
          let d=j*D
          for(let r0=0;r0<D;r0++)P[S+r0]+=B[d+r0]*w
       }
       if(r.corr){
          const fix=(f,t)=>{
             for(let l=4*r.offset[f];l<4*r.offset[f+1];l+=4){
                const step=t/80000,idx=S+r.corr[l]*3
                P[idx]+=r.corr[l+1]*step;P[idx+1]+=r.corr[l+2]*step;P[idx+2]+=r.corr[l+3]*step
             }
          }
          if(a>0)fix(i,a)
          if(b>0)fix(k,b)
       }
    }
    fit(f,P,anchors,i,k,a,b)
    roundLip(f)
    placeHands(f);shadeFingers(f)
    const val=n=>angles[3*i+n]*a+angles[3*k+n]*b
    pitch.set(-val(1),val(0),val(2),'YXZ');head.quaternion.setFromEuler(pitch)
    aPos.set(anchors[21*i]*a+anchors[21*k]*b,anchors[21*i+1]*a+anchors[21*k+1]*b,anchors[21*i+2]*a+anchors[21*k+2]*b)
    // The visual neck is a curved muscle sleeve between the shoulder
    // girdle and the occipital joint, never a scaled cylinder to the eyes.
    const bone=(n,v)=>v.set(...[0,1,2].map(k0=>anchors[21*i+n+k0]*a+anchors[21*k+n+k0]*b)).normalize()
    bone(6,across);bone(9,bend);bone(12,socket)
    aPos.addScaledVector(socket,.002).addScaledVector(bend,-.016)
    bPos.set(0,-.050,-.097).applyQuaternion(head.quaternion)
    dir.subVectors(bPos,aPos)
    const span=dir.length()
    dir.normalize()
    // The camera follows gaze. Let the skull rotate around the upper neck
    // when the eyes look sharply down while pushing off the rim.
    const correction=clamp((span-.133)*.95,0,.106)
    head.position.copy(dir).multiplyScalar(-correction)
    bPos.add(head.position)
    tailoring.place(f,socket,bend,bPos);closeEyes(f)
    clearNape()
    pos.needsUpdate=true;g.computeVertexNormals()
    aPos.addScaledVector(socket,-.069)
    up.set(0,1,0).applyQuaternion(head.quaternion)
    joint.lerpVectors(aPos,bPos,.5).addScaledVector(bend,-.018)
    for(let r=0;r<levels;r++){
      const t=r/(levels-1),q=1-t,w=t*t*(3.-2*t)
      tmp.copy(aPos).multiplyScalar(q*q).addScaledVector(joint,2*q*t).addScaledVector(bPos,t*t)
      dir.subVectors(joint,aPos).multiplyScalar(q).addScaledVector(bPos,t).addScaledVector(joint,-t).normalize()
      const s=clamp((t-.53)/.47,0,1),blend=s*s*(3.-2*s)
      dir.lerp(up,blend).normalize()
      a1.set(1,0,0).applyQuaternion(head.quaternion).lerp(across,q).normalize()
      a2.crossVectors(a1,dir).normalize();a1.crossVectors(dir,a2).normalize()
      for(let j=0;j<edges;j++){
         const angle=j/edges*Math.PI*2
         const ca=Math.cos(angle),sa=Math.sin(angle)
         const tendon=Math.exp(-Math.pow((ca-(.88-.79*t))/.24,2))
         const tone=.0053*tendon+.0021*Math.cos(2*angle+.58*t)+.0012*Math.cos(6*angle-1.7*t)
         const R=.061+.026*q**3-.0065*w+tone
         const flare=.046*q**4*(1.12-ca*.49)
         const throat=.0046*Math.exp(-Math.pow((t-.57)/.149,2)) * Math.pow(Math.max(0,ca),9)
         const lateral=(R+flare)*(1.-blend)+.044*blend
         const depth=(.967*R+.0034*q+throat)*(1.-blend)+.035*blend
         rad.copy(tmp).addScaledVector(a1,lateral*sa).addScaledVector(a2,depth*ca)
         tailoring.shape(r*edges+j,rad,a1,a2)
         rad.toArray(neckArray,3*(r*edges+j))
      }
    }
    neckGeo.attributes.position.needsUpdate=true;neckGeo.computeVertexNormals()
 }
 const show=({f,eye,scale=1,visible=true,cutaway=false})=>{
    model.visible=visible
    if(!visible)return true
    const dst=cutaway?actors:scene
    if(model.parent!==dst)dst.add(model)
    model.position.copy(eye);model.scale.setScalar(scale)
    pose(f)
    return true
 }
 Object.assign(show,{model,rig,pose,body,materials,head,neck,handRanges:['handL','handR'].map(name=>s.ranges.find(x=>x.name===name))})
 return show
}
