// Time is the movie frame. The same specks stay attached to the ice if the
// viewer scrubs backwards or walks around a frozen pose. Coordinates are
// metres (forward, up, right) from the ice lip at 2528,280,0.
import * as T from 'three'
const step=(a,b,x)=>{
 const u=Math.min(1,Math.max(0,(x-a)/(b-a)))
 return u*u*(3-2*u)
}
export function crystals(parent,contact=true,lift=true){
 const layer=new T.Group()
 parent.add(layer)
 let seed=1754
 const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const shard=new T.IcosahedronGeometry(1,0)
 const mat=new T.MeshStandardMaterial({roughness:.886,metalness:.012,flatShading:true})
 const basis=new T.Object3D(),tint=new T.Color()
 const set=(n,name)=>{
   let m=new T.InstancedMesh(shard,mat,n)
   m.name=name;m.frustumCulled=false;layer.add(m)
   return m
 }
 function shardAt(field,i,x,y,z,r,spin,stretch=.72){
   basis.position.set(x,y,z)
   basis.rotation.set(spin*.439,spin,spin*.37)
   basis.scale.set(r*1.17,r*stretch,r*.833)
   basis.updateMatrix()
   field.setMatrixAt(i,basis.matrix)
 }
 function color(field,i,c){
   field.setColorAt(i,tint.setRGB(c*.847,c*.934,c))
 }
 const near=contact&&set(991,'雪沿上的冰晶')
 const impulse=contact&&set(218,'压雪')
 const sub=lift&&set(1174,'悬石')
 if(lift){
   // At the low insert lens, regular icosahedra read as little balls.
   // Split, chip, and bevel a single shard shared by the instanced draw.
   const stone=new T.IcosahedronGeometry(1,1),xyz=stone.attributes.position
   for(let j=0;j<xyz.count;j++){
     const x=xyz.getX(j),y=xyz.getY(j),z=xyz.getZ(j)
     const s=1+.097*Math.sin(5.1*x+4.6*z)+.117*Math.cos(3.2*z-6.7*y-.21)
     xyz.setXYZ(j,x*s+.26*z,Math.min(.71,y*s+.19*x),z*s-.077*x)
   }
   stone.computeVertexNormals();stone.computeBoundingSphere()
   sub.geometry=stone
 }
 const particles=[],floating=[]
 if(contact){
   for(let i=0;i<near.count;i++){
     let x=-.133+.568*rnd(),z=(i%3===0?-.363:.21)+.284*(rnd()-.5)
     const basalt=rnd()>.891
     const r=.00042+.0041*rnd()**4
     shardAt(near,i,x,-.00039+.0003*rnd(),z,r,5.1*rnd())
     color(near,i,basalt?.069+.209*rnd():.57+.324*rnd())
   }
   for(let i=0;i<impulse.count;i++){
     let right=i<150
     const b=rnd()*Math.PI*2,h=.144+.166*rnd()
     const r=(.044+.061*rnd())
     const dx=Math.cos(b),dz=Math.sin(b)
     const x=right?-.024:.195,z=right?.209:-.351
     const speed=.096+.749*rnd()**1.25
     particles.push({x:x+r*dx,z:z+r*dz,dx:dx*speed,dz:dz*speed,r:.0006+.0022*rnd()**2,f:(right?2104.2:2231.1)+3.71*rnd(),vy:h+.665*rnd(),b})
     color(impulse,i,rnd()<.091?.146+.091*rnd():.708+.29*rnd())
   }
 }
 // A camera switching to the study need not carry the entire ice shelf.
 // Use the same grain positions and spin whether that shelf is loaded or not.
 if(lift)seed=1754
 if(lift)for(let i=0;i<sub.count;i++){
    let v=rnd(),b=rnd()*Math.PI*2,r0=.066+rnd()**1.85*1.76
    let size=(.00072+.0078*rnd()**5.22)*(i>519?.435:1)
    floating.push({v,b,r0,size,force:.56+.63*rnd()})
    color(sub,i,rnd()<.287?.059+.207*rnd():.54+.46*rnd())
 }
 layer.visible=false
 function frame(f){
   const push=contact&&f>=1980&&f<2410,takeoff=lift&&f>2972&&f<3257
   layer.visible=push||takeoff
   if(!layer.visible)return
   if(contact){
     near.visible=push;impulse.visible=push
     if(push){
       impulse.visible=f>=2103&&f<2136||f>=2230&&f<2264
       if(impulse.visible){
         for(let i=0;i<particles.length;i++){
           const p=particles[i],t=(f-p.f)*1001/24000
           const y=t*(p.vy-4.9*t)
           const rad=y<0||t<0?.0000001:p.r*step(-.003,.0002,y)
           shardAt(impulse,i,p.x+t*p.dx,Math.max(0,y),p.z+t*p.dz,rad,p.b+4.82*t)
         }
         impulse.instanceMatrix.needsUpdate=true
       }
     }
   }
   if(lift){
     sub.visible=takeoff
     if(!takeoff)return
     const t=f*1001/24000,a=step(3036,3215,f),ramp=step(3158,3236,f),release=Math.max(0,f-3233)*.29
     for(let i=0;i<floating.length;i++){
       let {v,b,r0,size,force}=floating[i]
       const h=-.006+v*.148*a+(.012+.61*v**1.8)*ramp+release*force+.057*a*Math.sin(11*t+i)
       const theta=b+(a+ramp*3.1)/(.65+r0)
       const r=Math.max(.113,r0+.036*a*Math.cos(t*24+i)+release*1.05+.068*step(.201,.022,r0))
       const z=.2+Math.cos(theta)*r,x=1.073+Math.sin(theta)*r
       const scale=step(2972,2996,f)*step(3257,3245,f)
       shardAt(sub,i,x,h,z,Math.max(1.e-7,size*scale),b+a*v*5,.53+.36*force)
     }
     sub.instanceMatrix.needsUpdate=true
   }
 }
 return Object.assign(frame,{layer})
}
