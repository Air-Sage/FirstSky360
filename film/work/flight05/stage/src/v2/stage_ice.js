// Contact reference in metres. Native samples use the same world origin as
// the 8K camera. Swap X,Z for the studio basis, with +Y vertical.
import {fistIce} from './fist_ice.js'
import {contactLight} from './contact_light.js'
import {crystals} from '../spatial/powder.js'
export function contactSection({T,scene,data,decode,refresh}){
 const {x,z,y,track}=data
 const side=decode(x),run=decode(z),height=decode(y,Int16Array)
 const origin=decode(track),N=run.length,M=side.length
 const root=new T.Group(),base=new T.Group()
 root.name='坑沿与落脚面'
 scene.add(root);root.add(base)
 function mesh(geom,mat){
   const obj=new T.Mesh(geom,mat)
   obj.receiveShadow=true
   base.add(obj)
   return obj
 }
 const vector=(j,i)=>[run[j],height[j*M+i]*.00025,side[i]]
 // The lateral samples end at the foot of the rim. Keep the central
 // lattice and the independent launch patch at their native indices.
 const extra=data.slide,rows=extra?.rows||[]
 const radii=extra?decode(extra.x):[],levels=extra?decode(extra.y,Int16Array):[]
 const total=N*M+2*radii.length
 const pos=new Float32Array(total*3),color=new Float32Array(total*3),indices=[]
 for(let j=0;j<N;j++)for(let i=0;i<M;i++){
    let k=i+j*M
    let [u,v,w]=vector(j,i)
    pos.set([u,v,w],3*k)
    const dx=side[Math.min(M-1,i+1)]-side[Math.max(0,i-1)]
    const dz=run[Math.min(N-1,j+1)]-run[Math.max(0,j-1)]
    const sx=.00025*(height[k+(i<M-1?1:0)]-height[k-(i>0?1:0)])/Math.max(.0002,dx)
    const sz=.00025*(height[k+(j<N-1?M:0)]-height[k-(j>0?M:0)])/Math.max(.0002,dz)
    const crust=1/Math.sqrt(1+sx*sx+sz*sz)
    const c=.53+.38*crust+.038*Math.sin(34.23*w+16*u+3*v)+.018*Math.sin(66*w-35*u)
    color.set([c*.803,c*.906,c],3*k)
    if(j+1<N&&i+1<M)indices.push(k,k+1,k+M,k+M,k+1,k+M+1)
 }
 // Join both side strips to the existing edge vertices. The cut narrows
 // monotonically, so surplus cells end in a fan at the next station.
 const offset=[0],station=new Uint16Array(radii.length)
 for(const count of rows)offset.push(offset.at(-1)+count)
 const atEdge=(j,s,r=rows[j]||0)=>r?N*M+2*(offset[j]+r-1)+s:j*M+s*(M-1)
 for(let j=0;j<rows.length;j++)for(let r=1;r<=rows[j];r++){
    const next=rows[j+1]||0,k=offset[j]+r-1
    station[k]=j
    for(let s=0;s<2;s++){
       const a=atEdge(j,s,r-1),b=atEdge(j,s,r)
       const c=atEdge(j+1,s,Math.min(r-1,next)),d=atEdge(j+1,s,Math.min(r,next))
       pos.set([run[j],.00025*levels[2*k+s],(2*s-1)*radii[k]],3*b)
       const src=3*atEdge(j,s,0)
       color.set(color.subarray(src,src+3),3*b)
       if(s){
          indices.push(a,b,c)
          if(c!==d)indices.push(c,b,d)
       }else{
          indices.push(b,a,d)
          if(c!==d)indices.push(d,a,c)
       }
    }
 }
 let g=new T.BufferGeometry()
 g.setAttribute('position',new T.BufferAttribute(pos,3))
 g.setAttribute('color',new T.BufferAttribute(color,3))
 g.setIndex(indices);g.computeVertexNormals()
 // Lay the ice along the curving cross-section, so that a near-vertical
 // wall has the same texel density as the level patch above the lip.
 const center=M>>1,distance=new Float32Array(N)
 for(let j=1;j<N;j++)distance[j]=distance[j-1]+Math.hypot(run[j]-run[j-1],.00025*(height[j*M+center]-height[(j-1)*M+center]))
 const rimIndex=run.findIndex(x=>x>=0)
 const layCrust=(geo,baseRow)=>{
    const n=geo.attributes.position.count,uv=new Float32Array(2*n)
    for(let k=0;k<n;k++){
       const row=k<N*M?baseRow+Math.floor(k/M):station[(k-N*M)>>1]
       const s=distance[row]-distance[rimIndex],t=geo.attributes.position.getZ(k)
       uv[2*k]=.372+(s*.908+t*.418)/.832
       uv[2*k+1]=.249+(s*.418-t*.908)/.832
    }
    geo.setAttribute('uv',new T.BufferAttribute(uv,2))
 }
 layCrust(g,0)
 const loader=new T.TextureLoader()
 const [crust,bump]=(data.crust||[]).map(url=>{
    const map=loader.load(url,refresh)
    map.wrapS=map.wrapT=T.RepeatWrapping;map.anisotropy=4
    return map
 })
 const snow=new T.MeshStandardMaterial({vertexColors:true,roughness:.89,metalness:0,side:T.DoubleSide})
 if(crust&&bump){
   snow.map=crust;snow.normalMap=bump;snow.normalScale.set(.81,.81)
 }
 const surface=mesh(g,snow)
 const contact=contactLight({T,material:snow})
 const hands=crystals(base,true,false),fist=crystals(scene,false,true)
 // Cut a second surface from the same height samples used for the fingers.
 // Its position follows the studio's eye-relative basis. Keep contact shadows
 // in the common world coordinate system, even on the small ridges.
 const launchPos=[],launchColor=[],launchIndices=[]
 for(let j=0;j<N;j++)if(run[j]>=-.085&&run[j]<=2.75){
   for(let i=0;i<M;i++){
      const o=launchPos.length/3
      let [x,y,z]=vector(j,i)
      // Dissolve the sampled strip into the clean studio floor like a wind
      // drift. Leave the entire fist and the contact rim at surveyed height.
      const drift=.50+.50*Math.sin(7.1*x-5*z)*Math.sin(19*z+9.4*x)
      const taper=Math.max(.45,1-.42*((x-1.075)/1.5)**2-.135*drift)
      const edge=Math.min((.428*taper-Math.abs(z))/.227,(x+.085)/.67,(2.74-x)/1.14)
      const anchor=1-(Math.hypot(x-1.075,z-.201)-.105)/.114
      const rim=Math.max(0,Math.min(1,Math.max(edge,anchor),(.428-Math.abs(z))/.095))
      const fade=rim*rim*(3-2*rim)
      launchPos.push(x,y*fade-.00045*(1-fade),z)
      const light=.78+.04*Math.cos(x*121+13*z)*Math.sin(z*59)+.05*Math.sin(286*z+x*69)
      launchColor.push(light*.77,light*.892,light,fade)
      if(o>=M&&i>0)launchIndices.push(o-M-1,o-M,o-1,o-1,o-M,o)
   }
 }
 const patch=new T.BufferGeometry()
 patch.setAttribute('position',new T.Float32BufferAttribute(launchPos,3))
 patch.setAttribute('color',new T.Float32BufferAttribute(launchColor,4))
 patch.setIndex(launchIndices);patch.computeVertexNormals()
 layCrust(patch,run.findIndex(x=>x>=-.085))
 const powder=snow.clone()
 powder.transparent=true;powder.depthWrite=false;powder.side=T.FrontSide
 powder.onBeforeCompile=snow.onBeforeCompile
 const bed=new T.Mesh(patch,powder)
 bed.name='右拳下的雪面';bed.receiveShadow=true;bed.renderOrder=-1
 scene.add(bed)
 const imprint=fistIce({T,bed,side,run,height})
 function shade(skin,frame){contact(skin,frame);imprint(skin,frame)}
 surface.name='承重雪面'
 const ring=[]
 const edgePoint=(j,s,r)=>{
    if(!rows[j])return vector(j,s*(M-1))
    const k=3*atEdge(j,s,r)
    return [pos[k],pos[k+1],pos[k+2]]
 }
 for(let j=0;j<N;j++)ring.push(edgePoint(j,0))
 for(let i=1;i<M;i++)ring.push(vector(N-1,i))
 for(let j=N-2;j>=0;j--)ring.push(edgePoint(j,1))
 for(let r=rows[0]-1;r>0;r--)ring.push(edgePoint(0,1,r))
 for(let i=rows.length?M-1:M-2;i>=0;i--)ring.push(vector(0,i))
 for(let r=1;r<=rows[0];r++)ring.push(edgePoint(0,0,r))
 let q=[],color2=[],ind=[]
 for(let [i,[u,v,w]] of ring.entries()){
   const y=[v,v-.016,v-.049,v-.08,v-.15,v-.32,v-.64,v-1.4,-5.35]
   const col=[[.605,.783,.889],[.533,.693,.772],[.17,.359,.429],[.12,.253,.359],[.123,.234,.326],[.072,.173,.241],[.053,.116,.18],[.047,.09,.133],[.032,.048,.069]]
   const r=y.length
   for(let j=0;j<r;j++){
      q.push(u,Math.max(-5.35,y[j]),w);color2.push(...col[j])
      if(j===0||i===0)continue
      const k=r*i+j
      ind.push(k-r-1,k-r,k,k,k-1,k-r-1)
   }
 }
 const edge=new T.BufferGeometry()
 edge.setAttribute('position',new T.Float32BufferAttribute(q,3))
 edge.setAttribute('color',new T.Float32BufferAttribute(color2,3))
 edge.setIndex(ind);edge.computeVertexNormals()
 const slab=mesh(edge,new T.MeshStandardMaterial({vertexColors:true,metalness:.08,roughness:.63,side:T.DoubleSide}))
 // This is a cut face, not a physical vertical surface; a cape outside
 // the section must not cast a long black silhouette across the core.
 slab.receiveShadow=false
 slab.material.onBeforeCompile=shader=>{
   shader.vertexShader='varying vec3 iceSection;\n'+shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n iceSection=position;')
   shader.fragmentShader='varying vec3 iceSection;\n'+shader.fragmentShader.replace('#include <color_fragment>',[
      '#include <color_fragment>',
      'float p=iceSection.x+.43*iceSection.z;',
      'float k=iceSection.y+.026*sin(1.37*p+iceSection.z)+.004*sin(8.13*p+iceSection.y*3.4);',
      'float zoom=1.-smoothstep(.006,.041,fwidth(k));',
      'float layer=sin(39.*k+sin(11.*k)+.14*sin(16.81*p))+.57*sin(102.*k+1.328*sin(69.*k));',
      'float frost=pow(.5+.5*sin(78.*k+1.14*sin(20.*k)+sin(.741*p)),9.);',
      'float speckle=fract(vec3(p*64.5,iceSection.yz*89.41).xyx*vec3(3.14,1.73,2.1)).x;',
      'diffuseColor.rgb*=1.+.045*sin(11.*k)+zoom*(.031*layer+.084*frost+.022*(speckle-.5));'
   ].join('\n'))
 }
 slab.material.customProgramCacheKey=()=>'ice-core-2'
 slab.name='压实冰层剖面'
 const sampled=(frame,l)=>{
    let k=Math.min(4880,Math.max(0,Math.floor(frame))),u=frame-k
    return origin[3*k+l]*(1-u)+origin[3*Math.min(4880,k+1)+l]*u
 }
 const move=new T.Vector3(),shift=new T.Vector3()
 function point(n,dst){
    return dst.set(sampled(n,2)-2528,sampled(n,1)-280,sampled(n,0))
 }
 // In stationary support views, lock the camera to the shelf instead of
 // the moving eyes. Allow a slow follow only on wider displacements.
 // An independent dolly follows the climber's centre of mass. Its path
 // is measured in the environment, so reaching further or turning the
 // head can never drag the ice along with a wrist.
 const guide=[
   [1977,-29,-.01],[1988,-8.51,-1.96],[1996,-3.82,-2.02],[2001,-1.91,-1.81],
   [2007,-1.16,-1.295],[2016,-.824,-.909],[2058,-.824,-.909],[2087,-.793,-.841],
   [2106,-.727,-.762],
   [2138,-.727,-.762],[2170,-.668,-.592],[2196,-.555,-.413],[2221,-.398,-.317],
   [2252,-.249,.011],[2266,-.19,.166],[2279,-.147,.465],[2292,-.079,.54],
   [2302,.035,.561],[2316,.346,.548],[2326,.449,.54],[2336,.62,.689],[2356,.795,.858],[2364,.795,.858]
 ]
 function at(t,k){
   if(t<=guide[0][0])return guide[0][k]
   if(t>=guide.at(-1)[0])return guide.at(-1)[k]
   let i=1
   while(guide[i][0]<t)i++
   let a=guide[Math.max(i-2,0)],b=guide[i-1],c=guide[i],d=guide[Math.min(i+1,guide.length-1)]
   const u=(t-b[0])/(c[0]-b[0])
   const tangent=(a,b,c)=>{
     if(a===b||b===c)return 0
     const lo=(b[k]-a[k])/(b[0]-a[0]),hi=(c[k]-b[k])/(c[0]-b[0])
     return lo*hi<=0?0:2*lo*hi/(lo+hi)
   }
   return b[k]+u*u*(3-2*u)*(c[k]-b[k])+(c[0]-b[0])*u*(1-u)*((1-u)*tangent(a,b,c)-u*tangent(b,c,d))
 }
 function solve(frame,reference,enabled,follow=false){
    const valid=frame>=1977&&frame<=2366
    hands(frame);fist(frame)
    if(fist.layer.visible)fist.layer.position.set(2528-sampled(frame,2),280-sampled(frame,1),-sampled(frame,0))
    bed.visible=frame>=2914&&frame<=3234
    if(bed.visible)bed.position.set(2528-sampled(frame,2),280-sampled(frame,1),-sampled(frame,0))
    root.visible=enabled&&valid
    if(follow&&valid){
       point(frame,move)
       shift.set(at(frame,1),at(frame,2),0)
       // At first contact the torso moves over five metres in one frame.
       // Aim behind the eye at the prone rib cage. Ease into the existing
       // world-space dolly before it locks to the snow rim at the stop.
       if(frame<2005){
          const k=Math.max(0,Math.min(1,(frame-1993)/12))
          const hold=k*k*(3-2*k)
          shift.x=shift.x*hold+(move.x-.738)*(1-hold)
          shift.y=shift.y*hold+(move.y-.072)*(1-hold)
       }
       base.position.copy(shift).negate()
       return move.sub(shift)
    }
    if(!valid||!enabled)return move.set(0,0,0)
    point(frame,move);point(reference,shift)
    move.sub(shift)
    for(let k of ['x','y','z']){
       const ax=Math.abs(move[k]),band=k==='x'?.42:.29
       const smooth=band+band*.371*Math.tanh((ax-band)/(.371*band))
       if(ax>band){
         const excess=Math.sign(move[k])*(ax-smooth)
         move[k]-=excess;shift[k]+=excess
       }
    }
    base.position.copy(shift).negate()
    return move
 }
 return {root,bed,solve,shade,elevation:n=>(n>1928?280:0)-sampled(n,1)}
}
