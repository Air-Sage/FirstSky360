// Pose-space light field. World-space contact on the coarse snow, the ship
// deck, and the exposed lip all sample the same field. Nothing is projected
// onto a fixed y plane, so the shadow also follows a slanted wall.
import * as T from 'three'
const basis = `
 uniform highp sampler3D poseField;
 uniform vec3 lightOrigin;
 uniform float proximityLight;
 const vec3 fieldStart=vec3(-2.39,-2.16,-1.152);
 const vec3 fieldSize=vec3(3.072,3.072,2.304);
 float atPose(vec3 q,float lod){
   if(any(lessThanEqual(q,vec3(0.)))||any(greaterThanEqual(q,vec3(1.))))return 0.;
   return textureLod(poseField,q,lod).r;
 }
 vec3 contactTransmittance(vec3 local){
   if(proximityLight<.0001)return vec3(1.);
   vec3 p=local-lightOrigin;
   if(p.y>1.||p.y< -3.1||abs(p.x)>3.||abs(p.z)>2.35)return vec3(1.);
   vec3 q=(p-fieldStart)/fieldSize;
   vec3 light=vec3(-1.03,1.,.165)/fieldSize;
   vec3 face=min(q,1.-q)*fieldSize;
   float fade=smoothstep(.0,.118,min(face.x,min(face.y,face.z)));
   float immediate=atPose(q,.61)*1.63+atPose(q,1.58)*1.81+atPose(q,2.97)*1.4+atPose(q,3.76)*.92;
   // The near-field projection supplies fine contact in the right-fist
   // insert. Retain the larger shadows from the shoulder and boot.
   float pad=1.-smoothstep(.063,.178,length(local.xz-vec2(3429.075,.201)));
   float ao=fade*min(immediate,1.79)*(1.-.44*pad);
   // Integrate an increasingly wide cone towards the key. It broadens as a
   // sole leaves the ground, without an extra shadow plane or a hard cutoff.
   float soft=atPose(q+light*.063,1.11)*1.76
      +atPose(q+light*.133,1.62)*1.46+atPose(q+light*.24,2.02)*1.59
      +atPose(q+light*.40,2.52)*1.65+atPose(q+light*.63,2.99)*1.93
      +atPose(q+light*.938,3.29)*1.77+atPose(q+light*1.285,3.68)*2.12
      +atPose(q+light*1.69,3.89)*2.38+atPose(q+light*2.08,4.24)*1.5;
   float shade=1.08*(1.-exp(-soft*1.35));
   return exp(-vec3(1.,.921,.818)*min(2.06,ao+shade)*proximityLight);
 }
`
export function snowImprint(){
 const w=128,h=128,d=96
 const density=new Uint8Array(w*h*d)
 const field=new T.Data3DTexture(density,w,h,d)
 Object.assign(field,{format:T.RedFormat,type:T.UnsignedByteType,magFilter:T.LinearFilter,minFilter:T.LinearMipmapLinearFilter,unpackAlignment:1,generateMipmaps:true})
 field.needsUpdate=true
 const origin=new T.Vector3(),strength={value:0}
 const params={poseField:{value:field},lightOrigin:{value:origin},proximityLight:strength}
 const apply=material=>{
   const prev=material.onBeforeCompile,prior=material.customProgramCacheKey()
   material.customProgramCacheKey=()=>prior+'-studio-light-4'
   material.onBeforeCompile=function(shader,gl){
      prev.call(material,shader,gl)
      Object.assign(shader.uniforms,params)
      shader.vertexShader='varying vec3 surfacePoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\n surfacePoint=position;')
      shader.fragmentShader=basis+'varying vec3 surfacePoint;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',
        'outgoingLight*=contactTransmittance(surfacePoint);\n#include <opaque_fragment>')
   }
 }
 let prevFrame
 const frame=(skin,n,eye,amount)=>{
   strength.value=amount
   if(!amount||!skin)return
   origin.copy(eye)
   if(n===prevFrame)return
   prevFrame=n
   // Work only over the garment, hand and sole positions already decoded
   // for this frame. Trilinear splats avoid shimmer on slow heel lifts.
   const a=skin.body.geometry.attributes.position.array
   density.fill(0)
   const k=1/.024
   const deposit=(px,py,pz)=>{
     const x=(pz+2.39)*k-.5,y=(py+2.16)*k-.5,z=(px+1.152)*k-.5
     if(x<0||x>=w-1||y<0||y>=h-1||z<0||z>=d-1)return
     const u=x|0,v=y|0,r=z|0,base=(r*h+v)*w+u
     const dx=x-u,dy=y-v,dz=z-r
     for(let j=0;j<8;j++){
       const slot=base+(j&1)+((j>>1)&1)*w+(j>>2)*w*h
       const weight=(j&1?dx:1-dx)*(j&2?dy:1-dy)*(j&4?dz:1-dz)
       density[slot]=Math.min(255,density[slot]+Math.round(214*weight))
     }
   }
   for(let i=0;i<a.length;i+=3)deposit(a[i],a[i+1],a[i+2])
   // Looking from the eyes hides the facial mesh. Its silhouette still
   // interrupts the key light, especially when bowing over the snow.
   // Sample the posed neck and the transformed head in body coordinates.
   const neck=skin.neck.geometry.attributes.position.array
   for(let i=0;i<neck.length;i+=3)deposit(neck[i],neck[i+1],neck[i+2])
   const head=skin.head,v=head.geometry.attributes.position.array,p=new T.Vector3()
   for(let i=0;i<v.length;i+=15){
     p.fromArray(v,i).applyQuaternion(head.quaternion).add(head.position)
     deposit(p.x,p.y,p.z)
   }
   field.needsUpdate=true
 }
 return {material:apply,params,fragment:basis,frame}
}
