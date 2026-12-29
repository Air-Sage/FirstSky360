// An instanced rig for each species. Each coat has its own phase and is
// indexed by the same scene sample as the camera. Rewinding is deterministic.
import * as T from 'three'
const shaderHead=`
varying vec3 animalLocal;
varying float hoofMaterial;
float rangeHash(vec2 q){
 vec3 p=fract(q.xyx*vec3(.1031,.103,.0973));
 p+=dot(p,p.yzx+33.33);
 return fract((p.x+p.y)*p.z);
}
`
const coat=`
  float unit=length(fwidth(animalLocal));
  float detail=1.-smoothstep(.043,.21,unit);
  float x=animalLocal.x;
  float y=animalLocal.y;
  float z=abs(animalLocal.z);
  float id=floor(hoofMaterial+.4);
  vec3 hide=vec3(.226,.258,.261);
  if(id==67.){
    vec2 p=vec2(x+.67*z,y)*4.41+.11*sin(animalLocal.yx*10.15);
    vec2 low=floor(p);
    float a=4.,b=6.;
    for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
      vec2 k=low+vec2(float(i),float(j));
      float u=distance(p,k+.14+.72*vec2(rangeHash(k),rangeHash(k+31.71)));
      if(u<a){b=a;a=u;}else b=min(u,b);
    }
    float lines=1.-smoothstep(.058,.136,b-a);
    hide=mix(vec3(.501,.453,.357),vec3(.349,.29,.202)+lines*vec3(.412,.436,.421),detail);
  }else if(id==68.){
    float brush=sin(x*42.+11.44*z+sin(y*6.14)+3.737*sin(2.42*x+y*1.95));
    hide=mix(vec3(.41,.426,.42),mix(vec3(.098,.121,.133),vec3(.657,.704,.701),smoothstep(-.21,.17,brush)),detail);
  }else if(id==65.){
    hide*=.77+.22*smoothstep(.35,1.58,y)+detail*.059*sin(41.8*x+7.61*y+11.*z);
  }else if(id==70.)hide=vec3(.018,.021,.022);
  else if(id==71.)hide=vec3(.308,.334,.325);
  else hide=vec3(.091,.118,.126);
  diffuseColor.rgb*=hide*(.744+.256*smoothstep(.02,.583,y));
`
function pinTexture(){
  const c=document.createElement('canvas');c.width=128;c.height=64
  const p=c.getContext('2d');p.scale(128,64)
  const g=p.createRadialGradient(.5,.5,.005,.5,.5,.495)
  g.addColorStop(0,'rgba(25,41,46,.52)')
  g.addColorStop(.42,'rgba(27,43,50,.39)')
  g.addColorStop(.84,'rgba(44,59,61,.083)')
  g.addColorStop(1,'rgba(43,54,54,0)')
  p.fillStyle=g;p.fillRect(0,0,1,1)
  const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;return t
}
export function prairieHerd(set,groups,decode){
 if(!groups?.length)return null
 const texture=pinTexture(),floor=new T.MeshBasicMaterial({map:texture,transparent:true,opacity:.88,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2})
 const suit=new T.MeshStandardMaterial({color:0xffffff,roughness:.854,metalness:.015,side:T.DoubleSide})
 suit.onBeforeCompile=shader=>{
   shader.vertexShader='varying vec3 animalLocal;\nvarying float hoofMaterial;\nattribute float coatRegion;\n'+shader.vertexShader.replace('#include <begin_vertex>',
    '#include <begin_vertex>\n animalLocal=position;hoofMaterial=coatRegion;')
   shader.fragmentShader=shaderHead+shader.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n'+coat)
 }
 suit.customProgramCacheKey=()=>'running-prairie-1'
 const attr=(p,s=3)=>new T.BufferAttribute(p,s)
 const samples=250
 const matrix=new T.Matrix4(),scale=new T.Matrix4()
 const x=set.x,z=set.z,h=set.h,cols=x.length
 function locate(keys,t){
    let a=0,b=keys.length-1
    while(a+1<b){let k=(a+b)>>1;if(keys[k]<=t)a=k;else b=k}
    return a
 }
 const layers=groups.map(group=>{
    const mesh=new T.BufferGeometry(),cap=group.rank,n=group.n,L=group.code===67?1.31:1
    const pos=decode(group.pos),len=pos.length
    mesh.setAttribute('position',attr(pos))
    mesh.setAttribute('normal',attr(decode(group.normal)))
    mesh.setAttribute('coatRegion',attr(decode(group.coat,Uint8Array),1))
    mesh.setIndex(attr(decode(group.indices,Uint16Array),1))
    mesh.morphTargetsRelative=true
    for(const [name,ref] of [['position',group.basis],['normal',group.nBasis]]){
       const src=decode(ref)
       mesh.morphAttributes[name]=Array.from({length:cap},(_,j)=>attr(src.subarray(len*j,len*(j+1))))
    }
    const model=new T.InstancedMesh(mesh,suit,n)
    model.name=({65:'角马',67:'长颈鹿',68:'斑马'})[group.code]
    const spot=new T.InstancedMesh(new T.PlaneGeometry(3.71*L,1.59*L).rotateX(-Math.PI*.5),floor,n)
    spot.name=model.name+' · 接地'
    const W=decode(group.weights[0],Int16Array),mag=decode(group.weights[1])
    const A=decode(group.axis),B=decode(group.origin)
    const anim={morphTargetInfluences:new Float32Array(cap)}
    spot.frustumCulled=model.frustumCulled=false
    spot.instanceMatrix.setUsage(T.DynamicDrawUsage);model.instanceMatrix.setUsage(T.DynamicDrawUsage)
    set.group.add(model,spot)
    return (a,b,u)=>{
       const v=1-u
       for(let j=0;j<n;j++){
         const f=3*(a*n+j),g=3*(b*n+j)
         const X=B[f]*v+B[g]*u,Y=B[f+1]*v+B[g+1]*u,Z=B[f+2]*v+B[g+2]*u
         const angleX=A[j*3],angleZ=A[j*3+1],s=A[j*3+2],c=s*angleZ,t=s*angleX
         matrix.set(c,0,-t,X,0,s,0,Y,t,0,c,Z,0,0,0,1)
         model.setMatrixAt(j,matrix)
         const i=locate(x,Z),k=locate(z,X)
         const ix=i+k*cols
         const lo=(Z-x[i])/(x[i+1]-x[i])+(X-z[k])/(z[k+1]-z[k])<=1
         const ie=ix+(lo?0:cols+1)
         const sign=lo?1:-1
         const dx=sign*(h[ie+sign]-h[ie])/(x[i+1]-x[i])
         const dz=sign*(h[ie+cols*sign]-h[ie])/(z[k+1]-z[k])
         scale.set(c,0,-t,X-.113,c*dz+t*dx,s,-t*dz+c*dx,Y+.012-.113*dz-.086*dx,t,0,c,Z-.086,0,0,0,1)
         spot.setMatrixAt(j,scale)
         const la=(a*n+j)*cap,lb=(b*n+j)*cap
         for(let l=0;l<cap;l++)anim.morphTargetInfluences[l]=(v*W[la+l]+u*W[lb+l])*mag[l]
         model.setMorphAt(j,anim)
       }
       spot.instanceMatrix.needsUpdate=model.instanceMatrix.needsUpdate=model.morphTexture.needsUpdate=true
    }
 })
 let last=-1
 const sample=f=>{
    let k=Math.min(samples,Math.max(0,f-3542))
    if(k===last)return
    last=k
    const a=Math.floor(k),b=Math.min(a+1,samples)
    for(const layer of layers)layer(a,b,k-a)
 }
 sample(3542)
 return sample
}

