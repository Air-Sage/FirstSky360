import {aimEye} from './eyes.mjs'
import {knuckleMap} from './knuckles.js'
import {acacias} from './acacia.js'
import {prairieHerd} from './herd.js'
import {atmosphere} from './air.js'
import {jumpStudy} from './jumps.js'
import {impactBasin} from './basin.js'
import {snowImprint} from './imprint.js'
import {crystals} from './powder.js'
import {snowTrack,shellMaterial,spindrift} from './expanse.js'
import {capturedFigure} from './capture.js'
import {detailedSuit} from './performer.js'
import {figure} from './figure.js'
import {iceRidge} from './ridge.js'
import {createRoutes} from './routes.js'
import {inlineStudy} from './inline.js'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {Line2} from 'three/addons/lines/Line2.js'
import {LineGeometry} from 'three/addons/lines/LineGeometry.js'
import {LineMaterial} from 'three/addons/lines/LineMaterial.js'
const $=id=>document.getElementById(id), qa=s=>[...document.querySelectorAll(s)]
const embedded=document.documentElement.hasAttribute('data-studio')
const paths={
  dual:'<rect x="2.5" y="4.5" width="19" height="15" rx="2.2"/><path d="M12 5v14m3.4-10 3.2 3-3.2 3Z" fill="currentColor" stroke-width=".8"/>',
  link:'<path d="m10 13 4-4m-6 1-3 3a5 5 0 0 0 7 7l3-3m1-3 3-3a5 5 0 0 0-7-7L9 7"/>',
  back:'<path d="m14.5 5-7 7 7 7"/>',forward:'<path d="m9.5 5 7 7-7 7"/>',
  all:'<path d="m3 7 9-5 9 5-9 5zm0 0v10l9 5 9-5V7m-9 5v10"/>',
  local:'<path d="M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5"/><circle cx="12" cy="12" r="4"/>',
  follow:'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2"/><path d="M12 1v4m0 14v4M1 12h4m14 0h4"/>',
  eye:'<path d="M2 12q10-16 20 0-10 16-20 0Z"/><circle cx="12" cy="12" r="3.5"/>',
  side:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M14 5v14"/>',
  about:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 3c-1 .3-1 .8-1 1.7m0 3.2h.01"/>',
  top:'<path d="m2 14 10-5 10 5-10 5ZM12 1v6m-3-3 3 3 3-3M2 18l10 5 10-5"/>',
  section:'<path d="m2 19 8-14 4 7 3-4 5 11H2Zm9-11v10m0-5 4 6"/>',
  fist:'<path d="M4 12V8a2 2 0 0 1 4 0V6a2 2 0 0 1 4 0v1a2 2 0 0 1 4 0v2a2 2 0 0 1 4 0v5l-3 4v3H8v-3l-4-3v-3h6a2 2 0 0 1 0 4H9M8 8v4m4-5v4m4-2v3"/>',
  front:'<path d="m5 4 14 3v10L5 20V4Zm3 7h14m-10-3-4 3 4 3"/>',
  plus:'<path d="M5 12h14m-7-7v14"/>',minus:'<path d="M5 12h14"/>',
  fit:'<path d="M4 11a8 8 0 1 1 1.9 6M4 4v7h6"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  mute:'<path d="M3 9v6h4l5 4V5L7 9zM16 10l5 5m0-5-5 5"/>',
  sound:'<path d="M3 9v6h4l5 4V5L7 9zm13-1q3 4 0 8m3-11q6 7 0 14"/>',
  play:'<path d="M7 4v16l13-8Z" fill="currentColor" stroke="none"/>',
  pause:'<path d="M5.5 5h4.5v14H5.5zm8.5 0h4.5v14H14z" fill="currentColor" stroke="none"/>',
  prev:'<path d="M5 5v14M19 5l-10 7 10 7Z" fill="currentColor"/>',next:'<path d="M19 5v14M5 5l10 7-10 7Z" fill="currentColor"/>',
  loop:'<path d="m16 3 4 4-4 4M4 11V9a2 2 0 0 1 2-2h14M8 21l-4-4 4-4m12 0v2a2 2 0 0 1-2 2H4"/>',
  expand:'<path d="M9 3H3v6m0 6v6h6m6 0h6v-6m0-6V3h-6"/>',x:'<path d="m5 5 14 14m0-14L5 19"/>',
  mouse:'<rect x="5" y="2" width="14" height="20" rx="7"/><path d="M12 6v4"/>'
}
const icon=(id)=>'<svg viewBox="0 0 24 24" fill="none" aria-hidden="true" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'+paths[id]+'</svg>'
qa('[data-i]').forEach(i=>i.innerHTML=icon(i.dataset.i))
const decode=(s,Type=Float32Array)=>{if(Uint8Array.fromBase64)return new Type(Uint8Array.fromBase64(s).buffer);let a=atob(s),v=new Uint8Array(a.length);for(let i=0;i<a.length;i++)v[i]=a.charCodeAt(i);return new Type(v.buffer)}
const {sets,stages,speed,distance,score}=window.FlightData, q=decode(window.FlightData.keys)
const EARTH=window.FlightData.origins.radius, dZ=window.FlightData.origins.polarZ
const globalPeak=Math.max(...speed,1)
const F=24000/1001,N=4881, last=N-1, movie=$('movie'),A=$('viewer'),map=$('map'),V=T.Vector3
const clamp=(x,l,h)=>Math.min(h,Math.max(l,x)), fmt=(x,p=2)=>String(x).padStart(p,'0'), radians=Math.PI/180
// Round ties to the even millisecond, as in the frame sheet and three-panel player.
const tc=f=>{const raw=f*1001,v=raw%48===12?Math.floor(raw/24):Math.round(raw/24);return fmt(Math.floor(v/60000))+':'+fmt(Math.floor(v/1000)%60)+'.'+fmt(v%1000,3)}
const num=x=>x.toFixed(x<10?2:x<1000?1:0),inKm=(s,t)=>s===5||s===4&&t>=4690
const val=(s,v,t=f)=>num(v/(inKm(s,t)?1000:1)),unit=(s,t=f)=>inKm(s,t)?'km/s':'m/s'
const meters=v=>v>=1000?(v/1000).toFixed(v>100000?1:2)+' km':num(v)+' m'
const frameStage=new Int16Array(N),frameShot=new Int16Array(N)
stages.forEach((s,i)=>frameStage.fill(i,s.f,s.e))
score.groups.forEach((s,i)=>frameShot.fill(i,s.f,s.e))
let f=0,k=0,s=0,mode='all',playing=false,loop=false,gl,ctl,dirty=true,graphDirty=true,w=0,h=0,dpr=1
let planetRim,scene=new T.Scene(),actors=new T.Scene(),cam=new T.PerspectiveCamera(35,1,.005,200),orientation='3d',prevFocus,at,fx=0,fy=0,lockFov=86
let camActor,stepRing,markers=[],strokes=[],grid,door,instant=true,eyeheld=null
let seed=234568;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
const HOLD=1952, EXTRA=96, LOCK=2016
let fillIce=false,subframe=0,viewFrame=0,simFrame=0,section=false,cutaway=true,ridgeDraw=null
let skyDraw=null,densityActive=false
let jumps=null,jumping=false
let basin=false,basinDraw=null,capturePose=null,suitPose=null
let handView=false
const windingUp=(n=f)=>!embedded&&mode==='local'&&n>=2918&&n<=3231
const canInspectHand=()=>windingUp()&&f>=2975&&!!suitPose?.handRanges[1]
const contactSnow=snowImprint(),snowEye=new T.Vector3()
let sectionAmount=1,sectionAnim=0,bankExposure=0
const faceMask={value:new T.Vector4(0,0,0,1)}
let routes=null
const inserted=decode(window.FlightData.inset)
const screenLast=()=>last+(fillIce?EXTRA:0)
const toScreen=n=>n+(fillIce&&n>HOLD?EXTRA:0)
const toFilm=n=>!fillIce||n<=HOLD?n:Math.max(HOLD,n-EXTRA)
const toSim=n=>fillIce&&n>=HOLD&&n<LOCK+EXTRA?inserted[n*24+3]:toFilm(n)
const atSpeed=n=>{let m=toSim(n),i=Math.floor(m);return speed[i]+(speed[Math.min(i+1,last)]-speed[i])*(m-i)}
const trackNow=()=>fillIce?inserted:q
const atPoint=()=>{
  if(fillIce&&f>=HOLD&&f<LOCK){
    let id=viewFrame*24
    return sets[0].wpos(inserted[id],inserted[id+1],inserted[id+2])
  }
  return pts[f]
}
const centers=[], pts=[],scenePin=[]
let span=sets.reduce((n,p)=>n+p.w,0)+5*.95,edge=-span/2
sets.forEach((a,i)=>{
  a.i=i;a.f=stages.find(u=>u.scene===i).f;a.e=stages.filter(u=>u.scene===i).at(-1).e
  a.scale=a.w/(a.zr-a.zl);a.height=(a.xr-a.xl)*a.scale
  a.h=decode(a.h);a.x=decode(a.x);a.z=decode(a.z);a.xc=(a.xr+a.xl)*.5
  // A miniature stage per location. Preserve lengths within each stage.
  a.off=new V(edge-a.zl*a.scale,-a.bottom*a.scale,-a.xc*a.scale+[0,.22,.05,-.05,-.12,-.15][i])
  a.wpos=(x,y,z)=>new V(z,y,x).multiplyScalar(a.scale).add(a.off)
  // Project the surface arc on the same 6371 km globe used by the 360 shader.
  // Heights in the HUD are radial altitudes. The model and gaze share local up.
  a.route=i<4?a.wpos:(x,y,z)=>{
    const phi=z/EARTH,r=EARTH+y
    return a.wpos(x,r*Math.cos(phi)-EARTH,r*Math.sin(phi))
  }
  a.mid=a.wpos(a.xc,a.bottom,(a.zr+a.zl)*.5);centers.push(a.mid)
  edge+=a.w+.95
  a.group=new T.Group();a.group.position.copy(a.off);a.group.scale.setScalar(a.scale)
  for(let j=a.f;j<a.e;j++)pts.push(a.route(q[24*j],q[24*j+1],q[24*j+2]))
  a.bounds=new T.Box3().setFromPoints(pts.slice(a.f,a.e)).expandByPoint(a.mid)
  a.bounds.expandByPoint(a.wpos(a.xl,a.bottom,a.zl));a.bounds.expandByPoint(a.wpos(a.xr,a.bottom,a.zr))
})
let world=new T.Box3()
sets.forEach(a=>world.union(a.bounds))
world.min.y=-.55
const baseCube=new T.BoxGeometry(), matcache={}
function mat(color){return matcache[color]??=new T.MeshStandardMaterial({color,roughness:.93,metalness:0,side:T.DoubleSide,flatShading:true})}
function add(parent,geo,m,xyz){
  let mesh=new T.Mesh(geo,typeof m==='object'?m:mat(m));parent.add(mesh);if(xyz)mesh.position.copy(xyz)
  return mesh
}
function box(parent,x,y,z,w,h,d,c){let m=add(parent,baseCube,c,new V(x,y,z));m.scale.set(w,h,d);return m}
const lobe=new T.SphereGeometry(.5,13,9),stem=new T.CylinderGeometry(.43,.53,1,8)
function batch(group,items,c,shape=baseCube){
  if(!items.length)return
  const m=mat(c).clone();m.flatShading=shape===baseCube
  let mesh=new T.InstancedMesh(shape,m,items.length),dummy=new T.Object3D()
  items.forEach(([x,y,z,w,h,d,r=0,p=0],i)=>{
    dummy.position.set(x,y,z);dummy.rotation.set(0,r,p);dummy.scale.set(w,h,d);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix)
  })
  group.add(mesh);return mesh
}
function geo(p,ids,c){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(p instanceof Float32Array?p:new Float32Array(p),3))
  if(ids)g.setIndex(ids instanceof Uint32Array?new T.BufferAttribute(ids,1):ids)
  if(c)g.setAttribute('color',new T.Float32BufferAttribute(c,3))
  g.computeVertexNormals()
  return g
}
function relief(m){
  m.flatShading=false
  m.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',`
      #include <normal_fragment_maps>
      vec3 facet=normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition)));
      normal=normalize(mix(normal,facet,.38));
    `)
  }
  m.customProgramCacheKey=()=>'facet-relief'
}
function model(a,key,color){
  let data=a[key]; if(!data)return
  let g=geo(decode(data[0]),decode(data[1],Uint32Array)),m=mat(color).clone()
  m.flatShading=false
  m.side=T.DoubleSide;m.transparent=false;m.depthWrite=true;m.depthTest=true
  if(key==='cliffs'||key==='arch'||key==='hills'){
    relief(m)
    // Tilt-dependent ambient occlusion and pale bands along the actual
    // folded bedding. All shelf and bridge overhangs retain their depth.
    let p=g.attributes.position,n=g.attributes.normal
    const tint=[],arch=key==='arch'
    for(let i=0;i<p.count;i++){
      const z=p.getX(i),x=p.getZ(i),y=p.getY(i)
      const band=y*.23+Math.sin(z*.061+x*.008)+Math.sin(.041*x+y*.024)
      const ledge=.05*Math.sin(band)+.032*Math.cos(1.74*band)
      const ao=.57+.37*gate(-35,99,y)+ledge+.085*Math.abs(n.getY(i))
      if(arch)tint.push(ao*.918,ao*.869,ao*.792)
      else tint.push(ao*.865,ao*.918,ao*.965)
    }
    m.vertexColors=true;g.setAttribute('color',new T.Float32BufferAttribute(tint,3))
  }
  if(!a.i&&key==='deck')contactSnow.material(m)
  if(!a.i&&key==='ship')shellMaterial(T,g,m,data,decode)
  const mesh=add(a.group,g,m)
  if(key==='tops')acacias(a,mesh)
  if(key==='cliffs'||key==='arch'){
    const cropped=g.clone(),pos=cropped.attributes.position
    for(let i=0;i<pos.count;i++){
      const x=pos.getZ(i),z=pos.getX(i)
      if(x>=a.xl&&x<=a.xr&&z>=a.zl&&z<=a.zr)continue
      pos.setXYZ(i,clamp(z,a.zl,a.zr),-47,clamp(x,a.xl,a.xr))
    }
    cropped.computeVertexNormals()
    const section=add(a.group,cropped,m)
    a.trays.push(section);a.open.push(mesh)
  }
  delete a[key];return mesh
}
function line(ps,color,width,dashed=false,order=2,opacity=1,depth=false){
  let pos=[];for(let p of ps)pos.push(p.x,p.y,p.z)
  let g=new LineGeometry();g.setPositions(pos)
  let m=new LineMaterial({color,linewidth:width,dashed,dashSize:.153,gapSize:.105,depthWrite:false,depthTest:depth,transparent:true,opacity})
  let o=new Line2(g,m);o.computeLineDistances();o.renderOrder=order;scene.add(o);return o
}
function pavement(a){
  const {x,z,h,g=a.group,scale:sc}=a, xx=x.length,zz=z.length,v=[],idx=[],colors=[]
  a.trays=[];a.open=[]
  const floor=-.225/sc+a.bottom
  for(let j=0;j<zz;j++)for(let i=0;i<xx;i++){
    let n=j*xx+i,y=h[n];v.push(z[j],y,x[i])
    let ao=1
    if(i>0&&i<xx-1&&j>0&&j<zz-1){
      let shadow=0
      for(let r of [1,2,5,10])if(i>=r&&i<xx-r&&j>=r&&j<zz-r){
        shadow+=clamp((h[n+r]+h[n-r]-2*y)/(x[i+r]-x[i-r]),0,.9)
        shadow+=clamp((h[n+r*xx]+h[n-r*xx]-2*y)/(z[j+r]-z[j-r]),0,.9)
      }
      ao=clamp(1-shadow*.21,.55,1)
    }
    let water=(a.i===2&&y<.1)||a.i===5
    let cc=water?[.49,.70,.78]:a.i===4?[.74,.83,.87]:[.99,.99,.966]
    colors.push(...cc.map(u=>u*ao))
    if(j<zz-1&&i<xx-1)idx.push(n,n+1,n+xx,n+xx,n+1,n+xx+1)
  }
  let material=mat(0xffffff).clone();material.vertexColors=true;material.flatShading=false
  if(a.i<3)relief(material)
  if(a.i===0)contactSnow.material(material)
  if(a.i===0)knuckleShadow(material)
  if(a.i<3)snowTrack(material,a)
  add(g,geo(v,idx,colors),material)
  for(const rows of a.apron||[]){
    const [u,q,d]=rows.map(x=>decode(x)),w=u.length,r=q.length
    const points=new Float32Array(w*r*3),ids=[],colors=new Float32Array(w*r*3)
    const flip=(u[0]>u.at(-1))!==(q[0]>q.at(-1))
    for(let j=0;j<r;j++)for(let i=0;i<w;i++){
      const n=j*w+i
      points.set([q[j],d[n],u[i]],3*n);colors.set([.99,.99,.966],3*n)
      if(i*j){
        if(flip)ids.push(n-w-1,n-1,n-w,n-1,n,n-w)
        else ids.push(n-w-1,n-w,n-1,n-1,n-w,n)
      }
    }
    a.open.push(add(g,geo(points,ids,colors),material))
  }
  delete a.apron
  let rim=[...Array(xx).keys(),...Array.from({length:zz-1},(_,j)=>(j+2)*xx-1),...Array.from({length:xx-1},(_,i)=>zz*xx-i-2),...Array.from({length:zz-2},(_,j)=>(zz-2-j)*xx),0]
  let sides=[],faces=[]
  rim.forEach((n,k)=>{let off=n*3;sides.push(v[off],v[off+1],v[off+2],v[off],floor,v[off+2]);let r=k*2;if(k)faces.push(r-2,r-1,r,r-1,r+1,r)})
  const wall=add(g,geo(sides,faces),0xdce3e3)
  if(a.i===0||a.i===3)a.trays.push(wall)
  for(const data of a.range||[]){
    const [x,z,h]=data.map(v=>decode(v))
    const v=[],indices=[]
    for(let j=0;j<z.length;j++)for(let i=0;i<x.length;i++){
      const n=j*x.length+i
      v.push(z[j],h[n],x[i])
      if(i*j)indices.push(n-x.length-1,n-x.length,n-1,n-1,n-x.length,n)
    }
    const m=mat(0xe1e6e5).clone();relief(m)
    a.open.push(add(g,geo(v,indices),m))
  }
  delete a.range
  let {mid,w,height}=a
  let plinth=box(scene,mid.x,-.287,mid.z,w+.005,.121,height+.005,0xfafafa)
  a.base=[plinth,box(scene,mid.x,-.364,mid.z,w-.04,.04,height-.04,0x8195a0)]
  const plane=new T.PlaneGeometry(w+1.7,height+1.7)
  const shade=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{size:{value:new T.Vector2(w,height)}},
  vertexShader:'varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:'varying vec2 p;uniform vec2 size;void main(){vec2 d=max(abs(p-vec2(0.06,-.08))-.5*size,vec2(0.));float k=length(d);gl_FragColor=vec4(.22,.31,.36,.25*exp(-4.5*k)+.08*exp(-34.*k*k));}'})
  const shadow=add(scene,plane,shade,new V(mid.x,-.395,mid.z));shadow.rotation.x=-Math.PI/2;shadow.renderOrder=-4;a.base.push(shadow)
  for(const [name,clr] of [['ice',0xe1e6e5],['hills',0xe7eff1],['deck',0xaebcc1],['stems',0x9cafb7],['tops',0xced9d9],['arch',0xeceee9],['cliffs',0xf5f5f2]])model(a,name,clr)
  if(!a.i){
    // Sectioned ship outside the headset view. Closed shell and iris in the cabin view.
    a.shipShell=model(a,'ship',0xb8c9d0)
    a.cut=new T.Group();g.add(a.cut)
    const arch=new T.TorusGeometry(3.48,.128,8,32,2.10).rotateZ(-.52)
    const skin=new T.CylinderGeometry(3.57,3.57,20,54,1,true,Math.PI/2,2.09)
    const wall=add(a.cut,skin,0xb4c6cd,new V(-10,1.69,0))
    wall.rotation.z=Math.PI/2
    for(const phi of [.11,.73,1.21]){
      let ridge=box(a.cut,-10,1.69+Math.sin(phi)*3.42,-Math.cos(phi)*3.42,20,.056,.087,0xd2fbff)
      ridge.rotation.x=phi
    }
    for(let z=-18;z<=.01;z+=1.8){
      const frame=add(a.cut,arch,0x819ca8,new V(z,1.69,0));frame.rotation.y=Math.PI*.5
      for(let side of [-1,1])box(a.cut,z,.075,side*2.26,.127,.119,1.58,0x899fa9)
    }
    for(let side of [-1,1])box(a.cut,-10,.083,side*1.413,20,.059,.084,0xb6f0f4)
    box(a.cut,-19.9,2.22,0,.3,5,7.6,0xacc2cc)
    let ring=add(a.cut,new T.TorusGeometry(3.52,.24,7,36),0x9cb0ba,new V(.14,1.72,0));ring.rotation.y=Math.PI*.5
    // The two leaves retract into the ring, never outside its silhouette.
    a.doors=[-1,1].map(j=>{
      const disk=new T.PlaneGeometry(1,1,1,48)
      const leaf=add(g,disk,j<0?0x8ba3ae:0x778d9a,new V(-.04,1.72,0))
      leaf.rotation.y=Math.PI/2;leaf.frustumCulled=false
      leaf.updateGap=u=>{
        leaf.visible=u<.994
        if(!leaf.visible||leaf.userData.last===u)return
        const p=disk.attributes.position,r=3.52,ang=Math.acos(Math.max(.001,u))
        for(let i=0;i<49;i++){
          const t=ang*(2*i/48-1),y=r*Math.sin(t)
          p.setXYZ(2*i,-j*r*Math.max(.001,u),y,0)
          p.setXYZ(2*i+1,-j*r*Math.cos(t),y,0)
        }
        p.needsUpdate=true;disk.computeVertexNormals();leaf.userData.last=u
      }
      return leaf
    })
    a.shipProxy=new T.Group();g.add(a.shipProxy)
    batch(a.shipProxy,[[-80,41,0,168,110,144],[-88,76,0,118,80,104]],0xb3c3ca,lobe)
    batch(a.shipProxy,[-1,1].map(j=>[-88,47,j*69,194,53,84]),0xb7c5cd,lobe)
  }
  if(a.i===1){
    // Acacia crowns, stems and grazing herds share compact instanced meshes.
    const crowns=[],stems=[]
    for(let i=0;i<107;i++){
      let x=-470+rnd()*1010,z=rnd()*1450,sz=7+rnd()*29
      if(Math.abs(x-30)<65)continue
      let ix=xIndex(a.x,x),iz=xIndex(a.z,z),y=h[iz*xx+ix]
      stems.push([z,y+sz*.44,x,sz*.17,sz,sz*.18])
      crowns.push([z,y+sz*.94,x,sz*1.12,sz*.33,sz*.99,rnd()*1.8])
      for(let j=0;j<5;j++){
        let u=j*2.45,d=sz*.34
        crowns.push([z+d*Math.cos(u),y+sz*(.89+.13*rnd()),x+d*Math.sin(u),sz*.72,sz*(.22+.14*rnd()),sz*.54,u])
      }
    }
    a.groves=[batch(g,crowns,0xc2d0cd,lobe),batch(g,stems,0x98aeb6,stem)]
    a.herd=prairieHerd(a,window.FlightData.herd,decode)
    // Keep the seeded ocean scatter independent of the grassland detail.
    for(let i=0;i<292;i++)rnd()
  }
  if(a.i===2){
    a.spray=spindrift(a)
    let foam=[]
    for(let i=0;i<420;i++){
      let z=475+rnd()*1270,x=(rnd()-.5)*1300
      if(Math.abs(x)<19)continue
      foam.push([z,.13,x,.7+rnd()*3,.32,7+rnd()*35,(rnd()-.5)*.37])
    }
    batch(g,foam,0xf8ffff,lobe)
  }
  if(a.i===4){
    // A continuous sculpted deck for the global miniature. Close views
    // see the optical cloud layers, never an isolated group of spheres.
    let points=[],faces=[],shades=[]
    const n=85,m=82
    for(let i=0;i<=n;i++)for(let j=0;j<=m;j++){
      const z=a.zl+i*(a.zr-a.zl)/n,x=a.xl+j*(a.xr-a.xl)/m
      let f=0
      for(let k=0;k<5;k++){
        const t=Math.pow(1.94,k)/4350
        f+=Math.pow(.54,k)*Math.abs(Math.sin(t*z+.8*Math.cos(t*x))+Math.sin(.9*t*x+.65*Math.sin(t*z)))
      }
      const y=1475+168*f-185*Math.exp(-(x*x+z*z)/7400000)
      const c=clamp(.57+(y-1580)*.0012,.47,1)
      shades.push(c*.91,c*.961,c)
      points.push(z,y,x)
      const v=i*(m+1)+j
      if(i*j)faces.push(v-m-2,v-m-1,v-1,v-1,v-m-1,v)
    }
    const matDeck=mat(0xf7fbff).clone();matDeck.flatShading=false;matDeck.vertexColors=true
    add(g,geo(points,faces,shades),matDeck)
  }
  if(a.i===5){
    const arc=(x,z)=>a.wpos(x,Math.sqrt(EARTH**2-x*x-z*z)-EARTH+55,z)
    // The top and foot share their geocentric angle. Map metres to
    // scene units after the spherical transform, at the true radius.
    const lineEnd=a.route(0,0,q[a.f*24+2]),lineStart=pts[a.f]
    a.radial=line([lineEnd,lineStart],0x90ebff,1.9,true,1,.94)
    a.radial.frustumCulled=false
    a.radial.visible=false
    a.surveyor=line([lineEnd,lineStart],0x006e85,3,false,1,.85)
    a.surveyor.frustumCulled=false
    a.surveyor.visible=false
    a.arcs=[]
    for(let u=0;u<11;u++){
      let ps=[],rs=[]
      for(let j=0;j<=60;j++){
        ps.push(arc(a.xl+(a.xr-a.xl)*u/10,a.zl+(a.zr-a.zl)*j/60))
        rs.push(arc(a.xl+(a.xr-a.xl)*j/60,a.zl+(a.zr-a.zl)*u/10))
      }
      a.arcs.push(line(ps,0xf6ffff,.94,false,0,.77,true),line(rs,0xf6ffff,.94,false,0,.77,true))
    }
  }
}
function xIndex(arr,val){let i=0,j=arr.length-1;while(i+1<j){let m=(i+j)>>1;if(arr[m]<val)i=m;else j=m}return Math.abs(arr[j]-val)<Math.abs(arr[i]-val)?j:i}


function pose(){
  const {rig,body,bones,tails,cloak,halo,head,shadow}=camActor
  rig.visible=mode!=='eye';halo.visible=shadow.visible=false
  const q=trackNow(),f=simFrame
  const a=sets[s],i=viewFrame*24,squat=q[i+11],t=q[i+22],speed=atSpeed(viewFrame)
  let angle=q[i+8],yaw=q[i+4],roll=q[i+6]
  const scl=a.scale,dir=cam.position.distanceTo(atPoint())
  const perPixel=2*dir*Math.tan(.5*cam.fov*radians)/h
  // Keep the physical scale in a near orbit. Only the distant locator is
  // magnified. Its eye is the same point as the first-person camera.
  let scale=Math.max(scl,perPixel*(mode==='all'?clamp(h*.0164,12,17):mode==='follow'?26:section?clamp(h*.045,10,20):s===4&&f>=4690?clamp(h*.043,9,18):18))
  // Do not magnify the locator until its boots leave the visible bore.
  // Keep the eye position unchanged as the view follows the exit.
  if(mode==='local'&&section&&simFrame<=1967){
    const pass=gate(1938,1951,simFrame)*gate(1967,1958,simFrame)
    scale+=pass*(Math.min(scale,2.08*scl)-scale)
  }
  if(windingUp())scale=scl
  if(jumping&&mode!=='all')scale=Math.min(scale,scl*Math.max(1,jumps.height(f)/1.76))
  const sample={f,eye:atPoint(),scale,visible:rig.visible,cutaway:mode==='all'||(section&&!basin&&cutaway&&mode!=='sector')}
  const actorEye=mode==='eye'&&suitPose
  if(suitPose){
    suitPose.head.visible=suitPose.neck.visible=!actorEye
    suitPose.model.rotation.z=s>=4?-q[i+2]/EARTH:0
  }
  const suited=suitPose?.(actorEye?{...sample,visible:true,cutaway:false,scale:scl}:sample)
  const lit=suited&&(sample.visible||actorEye)&&!s&&!sample.cutaway&&mode!=='sector'&&mode!=='all'&&
    (f<1473||f>=1977&&f<3240)
  const amount=lit?gate(1.7,1.08,scale/scl)*gate(2.89,2.1,q[i+1]-q[i+15]):0
  contactSnow.frame(suitPose,f,snowEye.copy(sample.eye).sub(a.off).divideScalar(scl),amount)
  basinDraw?.plantPads(suitPose,f,snowEye,amount)
  const captured=capturePose?.({...sample,visible:sample.visible&&!suited})
  if(!rig.visible||suited||captured){rig.visible=false;return}
  const ratio=scale/scl,flight=f>=1472&&f<1977||f>=3227&&f<4590||f>4694
  const dive=gate(1846,1875,f)*gate(1948,1925,f)
  const down=gate(1974,1977,f)*gate(2306,2163,f)
  const jolt=gate(1976,1978,f)*gate(1987,1979,f)
  const motion=gate(3,48,speed),wind=Math.max(.12,q[i+14])
  if(flight&&speed>1){
    const first=Math.max(a.f,Math.floor(f)-2),last=Math.min(a.e-1,Math.ceil(f)+2)
    const v=pts[last].clone().sub(pts[first]).normalize()
    yaw=Math.atan2(v.z,v.x)
    angle=Math.acos(clamp(v.y,-1,1))
    if(f>=1849&&f<1946){
      // A complete tumble with eased angular velocity, then align to entry.
      angle+=Math.PI*2*gate(1849,1946,f)
      roll+=dive*(.31*Math.sin(t*4.4)+.44)
    }
  }
  if(down){
    angle+=(1.481+.064*jolt-angle)*down;roll*=1-down
  }
  const ground=q[i+1]-q[i+15]
  rig.scale.setScalar(scale);rig.position.copy(atPoint())
  if(ratio>1&&(!flight||ground<ratio)){
    const clearance=down*.245+(1-down)*(flight?.25:1.76-1.03*squat)
    rig.position.y+=Math.max(0,clearance*scale-ground*scl)
  }
  rig.rotation.set(0,-yaw,0,'YXZ')
  body.rotation.set(-roll,0,-angle,q[i+3]>=4686?'XYZ':'ZYX')
  const reach=flight?1:down
  head.rotation.z=reach*(1.15-.65*dive-.67*down)+(1-reach)*Math.min(.48,angle*.67)
  head.rotation.y=.09*Math.sin(2.1*t)+(roll-q[i+23])*.24
  for(const {side,arm,elbow,leg,shin,foot} of bones){
    const walk=side*Math.sin(q[i+13])*q[i+12],wave=Math.sin(t*4+side)
    const amp=q[i+9],struggle=dive*(.44*wave+side*.22)
    const forward=2.91+.16*amp+(side<0?-.17:.02)-dive*.97+struggle
    const neutral=amp*.76-.09-walk*.46+angle*(1-.56*squat)+(side<0?.28:-.31)*squat
    const air=forward+(2.78+.13*side-forward)*down
    arm.rotation.set(-side*(.092+.092*amp+.72*dive+.12*down),0,neutral+(air-neutral)*reach)
    elbow.rotation.z=(.12+.36*amp+.064*walk)*(1-reach)+(.13+.71*dive+.24*down+.074*side)*reach
    const lift=squat*1.56+angle+walk*.48
    leg.rotation.set(-side*(.02+.096*dive+.04*down+.22*squat*(1-reach)),0,
      lift*(1-reach)+reach*(side*.064+.05*wave+.034+dive*(.53+.27*side)))
    shin.rotation.z=(-Math.max(0,-walk)*.67-2.13*squat)*(1-reach)-
      reach*(.102+.096*down+.42*dive*(1+.57*side)+.12*wave+.47*jolt)
    foot.rotation.z=(.51*squat-.14*walk)*(1-reach)-1.13*reach
    if(f>=1977&&f<2392){
      // Keep the ankle grounded as the chest rises. Bend a two-link leg
      // about the knee and transfer the weight to the lead foot first.
      const kneel=gate(2194+side*14,2329+side*14,f)
      const hip=ground+.083*Math.sin(angle)-.792*Math.cos(angle)
      const extent=clamp((hip-.11)/.846,.02,1)
      const shinAngle=Math.acos(extent)
      const absolute=shinAngle*(2*kneel-1),blend=gate(2392,2314,f)
      leg.rotation.z+=(absolute+angle-leg.rotation.z)*blend
      shin.rotation.z+=(-shinAngle-absolute-shin.rotation.z)*blend
      foot.rotation.z+=(shinAngle*kneel-.14*(1-kneel)-foot.rotation.z)*blend
    }
  }
  cloak.rotation.z=(-.17-.36*Math.abs(Math.sin(angle))-.14*wind)*(1-reach)-.053*reach+.07*down
  tails.forEach((b,j)=>{
    const flap=.052+wind*.088+.058*dive
    b.rotation.z=(j===0?-.147:.041)*(1-.85*down)+(flap*Math.sin(t*(flight?10:5)-.83*j))*(1-down*.84)
    b.rotation.x=.046*Math.sin(t*5.5-.64*j)*(1-down)
    b.rotation.y=.042*Math.sin(t*3.5-.81*j)*wind
  })
  camActor.drape(tails)
  camActor.wake.visible=flight&&motion>.04&&!section&&mode!=='all'
  camActor.wake.material.opacity=.76*motion*(1-dive)
  halo.visible=ratio>1.8&&!section
  halo.position.copy(atPoint());halo.quaternion.copy(cam.quaternion);halo.scale.setScalar(8.3*perPixel)
  shadow.visible=ratio<1.75&&ground>=0&&ground<4&&s<4&&mode!=='all'
  if(shadow.visible){
    shadow.position.copy(atPoint());shadow.position.y-=(ground-.009)*scl
    const long=Math.abs(Math.sin(angle))
    shadow.position.x+=(-.69*long+.04)*scl
    shadow.position.z+=.021*scl
    shadow.rotation.set(-Math.PI/2,-yaw,0,'YXZ')
    shadow.scale.set((.84+long*1.13)*scale,.73*scale,scale)
    shadow.material.uniforms.alpha.value=gate(4,1.7,ground)*gate(1.75,1.1,ratio)
  }
}
function pin(title,point,frame,event=false){
  let el=document.createElement('button');el.className='pin '+(event?'event':'arrow');el.innerHTML=title
  el.addEventListener('click',()=>{jump(frame);choose(event?'local':'sector')})
  el.title='转到 '+tc(frame)+' · '+stages[frameStage[frame]].label
  $('marks').append(el)
  let pin={el,point,frame,event,n:q[frame*24+7]};markers.push(pin);return pin
}
function buildScene(){
  gl=new T.WebGLRenderer({canvas:A,alpha:true,antialias:true,stencil:true,powerPreference:'high-performance'})
  gl.setClearColor(0x000000,0);gl.outputColorSpace=T.SRGBColorSpace
  ctl=new OrbitControls(cam,A)
  ctl.minPolarAngle=.012;ctl.maxPolarAngle=Math.PI*.57
  ctl.minDistance=.000008;ctl.maxDistance=150;ctl.enableDamping=false;ctl.rotateSpeed=.71;ctl.zoomSpeed=1.15
  ctl.addEventListener('change',()=>{dirty=true})
  ctl.addEventListener('start',()=>{orientation='custom';dirty=true})
  const amb=new T.HemisphereLight(0xf7fbff,0xadb8c3,1.52);scene.add(amb);actors.add(amb.clone())
  let sun=new T.DirectionalLight(0xfff9f2,1.88);sun.position.set(-14,10,1.3);scene.add(sun);actors.add(sun.clone())
  let key=new T.DirectionalLight(0xe4f4ff,.45);key.position.set(12,5,-12);scene.add(key);actors.add(key.clone())
  const rim=new T.DirectionalLight(0xa2d5ff,1.16)
  rim.position.set(6,4,8);actors.add(rim)
  // Sunlit cape remains visible against deep space in the diagram.
  planetRim=new T.HemisphereLight(0xfff8ed,0x9adfff,0);scene.add(planetRim)
  skyDraw=atmosphere(scene,sets,q,()=>{dirty=true})
  grid=new T.GridHelper(130,130,0x829da9,0x8aa2ad);grid.material.transparent=true;grid.material.opacity=.113;grid.position.y=-.408;grid.material.depthWrite=false;grid.renderOrder=-5;scene.add(grid)
  for(let a of sets){
    let i=a.i;scene.add(a.group);pavement(a)
    let coords=pts.slice(a.f,a.e)
    // Keep the entire 4,881 point path. Never spline across a cut.
    a.under=line(coords,0xffffff,5.5,false,1,.9)
    a.line=line(coords,0xf45b27,3.1,false,2,.92)
    a.travel=line(coords,0xbb311a,3.7,false,3,.96)
    for(const stroke of [a.under,a.line,a.travel]){
      const m=stroke.material
      // The orange path can be closer than the current cape or hands. Even
      // then, break it at the visible silhouette, without a gap in empty air.
      Object.assign(m,{stencilWrite:true,stencilRef:1,stencilFunc:T.NotEqualStencilFunc})
      m.uniforms.faceMask=faceMask
      m.fragmentShader='uniform vec4 faceMask;\n'+m.fragmentShader.replace('#include <premultiplied_alpha_fragment>',
        'if(faceMask.z>0.) gl_FragColor.a*=faceMask.w*smoothstep(faceMask.z*.47,faceMask.z,distance(gl_FragCoord.xy,faceMask.xy));\n#include <premultiplied_alpha_fragment>')
    }
    a.travel.geometry.instanceCount=0
    if(i){
      a.cutLine=line([pts[a.f-1],pts[a.f]],0x587990,1.85,true,1,.94)
      strokes.push(a.cutLine)
    }
    let anchor=a.mid.clone();anchor.y=-.31;anchor.z+=a.height*.5
    scenePin.push(pin('<b>'+fmt(i+1)+'</b>'+a.name,anchor,a.f))
  }
  for(let [x,title] of [[1817,'失速'],[3439,'越峰'],[1264,'初跃'],[1952,'入冰'],[1958,'破冰'],[1977,'触雪'],[2016,'滑停'],[3225,'二次起飞'],[3343,'加速'],[3659,'长颈鹿'],[3741,'兽群'],[3864,'海崖'],[3996,'破浪'],[4526,'贴崖'],[4559,'石拱'],[4647,'悬停'],[4690,'冲向太空'],[4719,'地球弧面'],[4852,'再次加速'],[0,'船舱'],[1321,'第一落点'],[1378,'第二落点'],[1462,'第三落点'],[1470,'起飞']])pin(title,pts[x],x,true)
  sets[0].terrainParts=[...sets[0].group.children]
  sets[0].crystals=crystals(sets[0].group)
  sets[0].crystals.layer.position.set(2528+dZ,280,0)
  ridgeDraw=iceRidge(sets[0],line,pts,rnd,dZ)
  const data=window.FlightData
  jumps=jumpStudy({data:data.jumps,decode,q,points:pts,set:sets[0],scene,line,pin})
  basinDraw=impactBasin(sets[0],data.landing,decode,data.bones,contactSnow,pts[2016])
  camActor=figure(actors,scene)
  const firstCapture=actors.children.length
  capturePose=capturedFigure({actors,scene,head:camActor.head,data:data.bones,decode,q})
  suitPose=detailedSuit({T,actors,scene,data,decode,q,refresh:()=>{dirty=true}})
  // Only opaque, depth-tested fragments of the active figure protect the
  // silhouette. The renderer clears the mask with the main scene each frame.
  const figureRoot=suitPose?.model??actors.children[firstCapture]
  figureRoot?.traverse(o=>{
    if(!o.isMesh)return
    for(const m of [o.material].flat())if(!m.transparent)
      Object.assign(m,{stencilWrite:true,stencilRef:1,stencilZPass:T.ReplaceStencilOp})
  })
  A.dataset.model=suitPose?'suit':capturePose?'capture':'proxy'
  A.dataset.revision=document.querySelector('meta[name="flight-revision"]')?.content||''
  $('buildVersion').textContent='05 · '+({suit:'精细服装',capture:'骨骼预演',proxy:'基础人形'})[A.dataset.model]+'  '+A.dataset.revision
  if(basinDraw){
    const {depth,stopGap,stopDrop,eyeDrop}=basinDraw
    const landing=markers.find(marker=>marker.event&&marker.frame===2016)
    landing.el.textContent='贴沿滑停'
    landing.el.title='F2016 · 滑停时视点距坑沿水平约 '+stopGap.toFixed(2)+' m，低于坑沿 '+eyeDrop.toFixed(2)+' m'
    const info=$('landingInfo')
    info.dataset.overview='坑最深 '+depth.toFixed(1)+' m　停点雪面低于坑沿 '+stopDrop.toFixed(1)+' m'
    info.dataset.detail='停点视点距坑沿水平 '+stopGap.toFixed(2)+' m　低 '+eyeDrop.toFixed(2)+' m'
    info.title=landing.el.title
    for(const [name,value] of Object.entries({depth,stopGap,stopDrop,eyeDrop}))A.dataset[name]=value.toFixed(3)
    for(const [title,point,frame] of [[basinDraw.label,basinDraw.midpoint,2108],[basinDraw.stopLabel,basinDraw.stopMid,2109]]){
      const measure=pin(title,point,frame,true)
      measure.el.title='模型中心剖面 · '+title
      measure.el.tabIndex=-1
      measure.el.classList.add('depth')
      if(frame===2109)measure.el.classList.add('stopDepth')
    }
  }
  resize();choose('all')
}
// Arrange the six actual projected sets either along the track or next
// to it. Decide from the map rectangle, not the surrounding window.
const stackedMap=()=>w<615&&(w<345||w/h<1.30)
const smallMap=()=>h<398||w<720
function labelLayout(){
  let blocked=[]
  const stopping=basin&&mode==='local'&&simFrame<2047
  const global=mode==='all', standard=global&&orientation==='3d'
  const stack=standard&&stackedMap(), compact=standard&&smallMap()&&!stack
  const leap=jumping&&mode==='local'
  if(stopping||global||leap){
    const box=map.getBoundingClientRect()
    for(const el of [map.querySelector('.hud'),map.querySelector('.axes'),$('scale'),...(global?[$('legend'),$('hints')]:[])]){
      const b=el.getBoundingClientRect()
      if(b.width)blocked.push([b.left-box.left,b.top-box.top,b.right-box.left,b.bottom-box.top])
    }
  }
  for(let pin of markers){
    let {el,event,n,point,frame}=pin,visible=mode!=='eye'
    if(global&&event&&(![1817,3439].includes(frame)||w<740||h<355))visible=false
    if(mode!=='all'&&s!==n)visible=false
    if(!event&&mode!=='all')visible=false
    if(mode==='follow'&&event&&Math.abs(frame-f)>150)visible=false
    if(mode!=='all'&&mode!=='sector'&&f>=2047&&f<2900&&frame<=3225)visible=false
    if(mode==='local'&&f>=4510&&f<=4589&&frame===4559)visible=false
    if(mode==='local'&&f>=4690&&frame===4647)visible=false
    if(mode!=='all'&&Math.abs(frame-f)<12&&event)visible=false
    if(section&&mode!=='all')visible=mode==='local'&&event&&[1952,1958,1977,2016].includes(frame)
    else if([1952,1958,1977,2016].includes(frame)&&event&&Math.abs(f-frame)<18)visible=false
    if(jumping&&mode==='local'){
      visible=pin.peak||w>630&&[1264,1321,1378,1462].includes(frame)
    }else if(pin.peak||frame===1462)visible=false
    if(frame===2108||frame===2109)visible=false
    if(basin&&mode==='local'&&event){
      visible=[1977,2016,2108,2109].includes(frame)&&simFrame<2047&&bankExposure>.45
      if(frame===2108||frame===2109)visible=visible&&simFrame>=1991&&w>=425&&h>=300
    }
    if(!visible||windingUp()){el.hidden=true;continue}
    let cp=point.clone().project(cam)
    if(cp.z>1||cp.z<-1||Math.abs(cp.x)>1||Math.abs(cp.y)>1){el.hidden=true;continue}
    let x=w*(cp.x+1)/2,y=h*(1-cp.y)/2+(event?(global?-48:-24):29)
    if(jumping&&mode==='local'&&event&&!pin.peak)y+=50
    if(jumping&&mode==='local'&&pin.peak)y-=6
    if(section&&mode==='local'&&event)y-=frame===2016?28:12
    if(basin&&mode==='local'&&event){
      if(frame===2108||frame===2109)y=h*(1-cp.y)/2
      else if(frame===2016)y+=h<275?25:13
    }
    el.hidden=false;el.classList.toggle('here',!event&&s===n)
    el.classList.toggle('arrow',!event&&!stack&&!compact&&w>=615)
    let ww=el.offsetWidth,hh=el.offsetHeight
    if(stopping&&frame===2109){
      const stopX=w*(pts[2016].clone().project(cam).x+1)*.5
      x=stopX+Math.sign(x-stopX)*Math.max(Math.abs(x-stopX),ww*.5+Math.min(24,w*.051))
    }
    if(!event&&(stack||compact)){
      const projected=sets[n].mid.clone().project(cam)
      const px=w*(1+projected.x)/2,py=h*(1-projected.y)/2
      const side=n%2?1:-1
      if(stack){
        x=px+side*(ww*.5+clamp(h*.12,29,74))
        y=py
        if(n===5&&px+ww+33>w)x=px-ww*.5-clamp(h*.12,29,74)
      }else{
        x=px
        y=py+clamp(h*.168,32,51)
        if(w<475)x=w*(n+.5)/6
        else if(n===5)x+=13
        else if(n===0)x-=10
      }
      x=clamp(x,ww*.5+5,w-ww*.5-5)
      const bottom=embedded?37:compact?24:26
      y=clamp(y,hh*.5+(embedded?38:4),h-hh*.5-bottom)
    }else if(!event&&w<615){
      if(n%2===1)y+=35
      x=clamp(x,ww*.5+5,w-ww*.5-5)
    }
    let bx=x-ww/2,by=y-hh/2
    const obscured=(left,top)=>blocked.some(([a,b,c,d])=>left+ww+3>a&&left<c+3&&top+hh+2>b&&top<d+2)
    if(leap&&pin.peak){
      // Keep all three spans on compact split screens. Move a caption a
      // few pixels before resorting to placing it below its measured arc.
      const ceiling=embedded?37:4
      const baseline=h*(1-point.clone().setY(sets[0].off.y).project(cam).y)*.5
      const candidates=[Math.max(ceiling,by),baseline+8]
      let free=false
      for(const top of candidates){
        if(top+hh>h-(embedded?37:4))continue
        for(const dx of [0,4,-4,8,-8,14,-14]){
          const left=bx+dx
          if(left<1||left+ww>w-1||obscured(left,top))continue
          bx=left;by=top;free=true;break
        }
        if(free)break
      }
    }
    if((mode==='follow'&&Math.abs(x-w*.5)<56&&Math.abs(y-h*.5)<55)||bx<1||by<(embedded?35:3)||bx+ww>w-1||by+hh>h-(global?2:leap&&!embedded?4:37)||(!global&&!embedded&&!leap&&(by<(section?67:119)&&bx<(section?130:173)||bx+ww>w-60&&by<255))||
       obscured(bx,by)){el.hidden=true;continue}
    blocked.push([bx,by,bx+ww,by+hh])
    el.style.transform='translate3d('+Math.round(bx)+'px,'+Math.round(by)+'px,0)'
  }
}
function camDistance(){return cam.position.distanceTo(ctl.target)}
function resize(){
  w=Math.max(1,map.clientWidth);h=Math.max(1,map.clientHeight);dpr=Math.min(2,window.devicePixelRatio||1)
  if(gl){
    gl.setPixelRatio(dpr);gl.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix()
    if(routes?.active)routes.invalidate()
    if(mode!=='eye'&&orientation!=='custom')fit(orientation)
  }
  dirty=true;graphDirty=true
}
const closeFigure=f=>f<1264||f>=2047&&f<3225
const gate=(a,b,f)=>{let t=clamp((f-a)/(b-a),0,1);return t*t*(3-2*t)}
// The close study stays on the source clock. Do not refit if the viewer
// has taken over the camera by rotating, panning or pinching.
function ridgeBounds(a){
  // Begin tracking after the exit. At F1975 these bounds and the
  // cut-plane camera exactly meet basinBounds(), including its manual zoom.
  if(basinDraw&&simFrame>=1958){
    const t=gate(1958,1975,simFrame)
    const outer=1-sectionAmount
    const u=(simFrame-1958)/17
    const x=-15.5*(1-t)
    const z=dZ+2336+171.4*(u*.76+t*.24)
    const h=362+(280.08+.46*outer-362)*(u*.75+t*.25)
    const width=82+(53.2*(1+.11*outer)-82)*t
    const height=54+(15.2*(1+.19*outer)-54)*t
    return new T.Box3().setFromCenterAndSize(a.wpos(x,h,z),
      new V(width,height,7-6.27*t).multiplyScalar(a.scale))
  }
  const approach=gate(1929,1952,simFrame)
  const zoom=gate(1943,1952,simFrame)
  const z0=dZ+2082+198*approach+15*zoom,z1=dZ+2420-28*approach-15*zoom
  const y0=284+41*approach+10*zoom,y1=495-96*approach-10*zoom
  return new T.Box3().setFromPoints([a.wpos(-19,y0,z0),a.wpos(-12,y1,z1)])
}
function basinBounds(a){
  // The wide approach settles into the eye-height longitudinal section.
  // The next film cuts bring the hand, torso and then the planted boot closer.
  const t=simFrame,q=trackNow(),index=viewFrame*24
  const eyeY=q[index+1],eyeZ=q[index+2]
  const near=gate(1975,1999,t),stand=gate(2218,2305,t)
  const ly=gate(1975,1992,t)
  // Hold the wide section until the original cut. Both the deep trough and
  // the uphill stop remain visible while the figure catches his breath.
  let z=dZ+2507.4+(basinDraw.stopZ-1.54-2507.4-dZ)*near,y=280.08+(basinDraw.centerY-280)*ly
  let width=53.2-44.1*near,height=15.2+(basinDraw.depth+2.25-15.2)*ly
  if(t>=2047){
    const reach=gate(2058,2107,t)
    z=eyeZ-.18+.23*reach
    y=eyeY-.28-.14*reach-.3*stand
    width=3.55+.32*stand
    height=2.56+.15*reach+.49*stand
  }
  const fwd=gate(2091,2110,t)*gate(2249,2217,t)
  z+=.06*fwd
  const outer=1-sectionAmount
  y+=.46*outer; width*=1+.11*outer;height*=1+.19*outer
  return new T.Box3().setFromCenterAndSize(a.wpos(0,y,z),new V(width,height,.73).multiplyScalar(a.scale))
}
function focusBox(){
  if(mode==='all')return world.clone()
  if(mode==='sector')return sets[s].bounds.clone()
  let a=sets[s],st=stages[k]
  if(jumping&&mode==='local')return jumps.limits.clone()
  if(basin&&mode==='local')return basinBounds(a)
  if(section&&mode==='local')return ridgeBounds(a)
  if(mode==='follow')return new T.Box3().setFromCenterAndSize(atPoint(),new V().setScalar(followSize()*a.scale))
  let b=new T.Box3().setFromPoints(pts.slice(st.f,st.e)),extra=1
  if(closeFigure(f))extra=2.2
  b.expandByScalar(extra*a.scale)
  if(k===0)b.expandByPoint(a.wpos(2,4,-8))
  // Include the projected surface point throughout the final ascent so
  // the altitude gauge stays in shot even on a wide desktop layout.
  if(s===5&&mode==='local'){
    b.expandByPoint(a.route(q[st.f*24],0,q[st.f*24+2]))
    b.expandByPoint(a.route(q[(st.e-1)*24],0,q[(st.e-1)*24+2]))
  }
  if(st.f<=4559&&st.e>4559)b.expandByPoint(pts[4559].clone().add(new V(0,42*a.scale,0)))
  return b
}
// The airborne approach and the skid share one shot. Keep the camera on
// the far bank until the cut to the hand, easing the dolly in physical time.
const followBrake=()=>gate(1962,2012,simFrame)
// Lift the default follow camera over the near rim as the wrist settles.
const followGrip=()=>gate(2047,2085,simFrame)*gate(2252,2182,simFrame)
function followSize(){
  if(s===5)return 2.25
  if(s===4)return 10
  if(section&&simFrame<2047&&orientation==='3d'){
    const near=1.95*Math.max(1,.97/Math.max(.47,cam.aspect))
    return 5.5*(near/5.5)**followBrake()
  }
  if(basin)return 1.95
  if(closeFigure(f))return 3
  if(section)return simFrame>=1977?3.8:5.5
  return [7.7,7.6,7.3,8.2][s]||13
}
// The pose is reconstructed before the camera is placed. model.matrixWorld
// would still contain the previous frame's origin and display magnification.
const rightHand=new V(),lowPoint=new V(),contactPad={value:new T.Vector4(0,0,0,0)}
const pressureMap=knuckleMap(T)
let handFrame=-1
function handTarget(){
  if(handFrame===simFrame)return rightHand
  handFrame=simFrame
  suitPose.pose(simFrame)
  const {st,n}=suitPose.handRanges[1],p=suitPose.body.geometry.attributes.position.array
  const a=sets[0],end=3*(st+n)
  let x=0,y=0,z=0,low=Infinity
  for(let i=3*st;i<end;i+=3){
    x+=p[i];y+=p[i+1];z+=p[i+2];low=Math.min(low,p[i+1])
  }
  rightHand.set(x/n,y/n+.031,z/n).applyMatrix4(suitPose.rig.matrix).multiplyScalar(a.scale).add(atPoint())
  // Average the underside, not the thumb or the anatomical wrist pivot.
  // A single lowest vertex would switch abruptly between finger joints.
  let X=0,Z=0,sum=0
  for(let i=3*st;i<end;i+=3){
    const weight=Math.max(0,low+.019-p[i+1])**2
    X+=weight*p[i];Z+=weight*p[i+2];sum+=weight
  }
  lowPoint.set(X/sum,low,Z/sum).applyMatrix4(suitPose.rig.matrix).multiplyScalar(a.scale).add(atPoint())
  const clearance=(lowPoint.y-snowFloor(lowPoint))/a.scale
  lowPoint.sub(a.off).divideScalar(a.scale)
  contactPad.value.set(lowPoint.x,lowPoint.y,lowPoint.z,gate(.027,.001,clearance))
  if(contactPad.value.w>0){
    const o=new V().copy(atPoint()).sub(a.off).divideScalar(a.scale)
    pressureMap.project(suitPose,o.x-2528-dZ,o.y-280,o.z,(x,z)=>localSnow(a,x+2528+dZ,z)-280)
  }
  return rightHand
}
// Add the contact detail smaller than the 24 mm voxels in the main pose
// field. The shadow is evaluated on the snow itself, not a floating quad.
function knuckleShadow(material){
  const before=material.onBeforeCompile,prior=material.customProgramCacheKey()
  material.customProgramCacheKey=()=>prior+'-knuckles2'
  material.onBeforeCompile=function(shader,gl){
    before.call(this,shader,gl)
    shader.uniforms.knucklePad=contactPad
    shader.uniforms.contactPrint={value:pressureMap.texture}
    shader.uniforms.contactArea={value:pressureMap.region}
    shader.fragmentShader='uniform sampler2D contactPrint;uniform vec3 contactArea;uniform vec4 knucklePad;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
      if(knucklePad.w>0.){
        vec2 uvTouch=(surfacePoint.xz-vec2(3428.,0.)-contactArea.xy)*contactArea.z;
        if(all(greaterThan(uvTouch,vec2(0.)))&&all(lessThan(uvTouch,vec2(1.)))){
          float ink=texture2D(contactPrint,uvTouch).r;
          outgoingLight*=exp(-vec3(1.79,1.67,1.56)*ink*knucklePad.w);
        }
      }
      #include <opaque_fragment>`)
  }
}
// Sample the two actual deck triangles, also on the high side of the rim.
function snowFloor(pos){
  const {scale,off}=sets[0]
  return off.y+scale*localSnow(sets[0],(pos.x-off.x)/scale,(pos.z-off.z)/scale)
}
function localSnow({x,z,h},travel,lateral){
  function cell(a,t){
    let l=0,r=a.length-1
    while(l+1<r){const k=(l+r)>>1;if(a[k]<=t)l=k;else r=k}
    return [l,clamp((t-a[l])/(a[r]-a[l]),0,1)]
  }
  const [i,u]=cell(x,lateral),[j,v]=cell(z,travel)
  const n=j*x.length+i,w=x.length
  const y=u+v<1?h[n]*(1-u-v)+h[n+1]*u+h[n+w]*v:
    h[n+w+1]*(u+v-1)+h[n+w]*(1-u)+h[n+1]*(1-v)
  return y
}
const sightline=new V()
function launchClearance(){
  const sc=sets[0].scale
  if(!handView)return snowFloor(cam.position)+.11*sc
  // At the rear of the rim a low camera can sit above the snow yet look
  // straight into a ridge. Clear the whole line to the lower knuckles.
  const foot=Math.max(ctl.target.y-.067*sc,snowFloor(ctl.target)+.009*sc)
  let clear=snowFloor(cam.position)+.042*sc
  for(let i=1;i<64;i++){
    const t=i/64
    sightline.lerpVectors(ctl.target,cam.position,t)
    clear=Math.max(clear,foot+(snowFloor(sightline)-foot)/t+.042*sc)
  }
  return clear
}
function fit(which='3d'){
  if(!gl||mode==='eye')return
  orientation=which;cam.fov=mode==='follow'?49:32;cam.updateProjectionMatrix()
  if(handView){
    const az=(which==='side'?90:146)*radians,tilt=(which==='top'?89:10)*radians
    const dir=new V(Math.cos(az)*Math.cos(tilt),Math.sin(tilt),Math.sin(az)*Math.cos(tilt))
    ctl.minDistance=.22*aScale();ctl.maxDistance=2.2*aScale()
    ctl.target.copy(handTarget())
    cam.position.copy(ctl.target).addScaledVector(dir,.463*aScale()*Math.max(1,.83/Math.max(.44,cam.aspect)))
    ctl.update();dirty=true;return
  }
  let b=focusBox(),center=b.getCenter(new V()),size=b.getSize(new V())
  // Round the incoming pan into the stop. This moves the camera only.
  // The film cut, the contact frame and the actor stay at their measured points.
  if(section&&mode==='local'&&which==='3d'){
    const brake=Math.max(0,3-Math.abs(simFrame-1975))**2/12
    center.x-=7.663*brake*aScale()
    center.y+=3.614*brake*aScale()
  }
  const gorge=s===3&&mode==='local'&&which==='3d'
  if(gorge){
    // A fixed metre span keeps moving cliffs legible when the physical
    // canyon length changes. The complete line remains available in sector.
    const a=sets[s],first=pts[a.f],last=pts[a.e-1],sc=a.scale
    const extent=Math.min(710*sc,last.x-first.x)
    const x=clamp(pts[f].x+extent*.108,first.x+extent*.5,last.x-extent*.5)
    let i=a.f
    while(i<a.e-2&&pts[i+1].x<x)i++
    const u=clamp((x-pts[i].x)/Math.max(.000001,pts[i+1].x-pts[i].x),0,1)
    center.copy(pts[i]).lerp(pts[i+1],u)
    center.y+=17*sc
    size.set(extent,150*sc,225*sc)
  }
  let mobile=mode==='all'?stackedMap():w<610,dir=which==='top'?new V(0,1,.014):which==='side'?new V(0,.018,1):
   mode==='all'?(mobile?new V(.96,1.19,.93):new V(.248,.606,1.08)):
   mode==='follow'?new V(-.82,.28,.59):new V(.25,.50,1)
  if(mode==='all'&&mobile&&which==='3d')dir.set(1.64,1.38,.485)
  // On the exterior wide shot the figure enters upper right and exits
  // lower left. Look from the far bank, without mirroring any geometry.
  if(section&&mode==='local'&&which==='3d')cutaway?dir.set(-.054,.24,-1.):dir.set(.29,.28,-1.)
  if(section&&!basin&&mode==='local'&&which==='3d'&&simFrame>=1958){
    const bank=new V(-.105,.126,-1).lerp(new V(-.55,1.16,-.74),1-sectionAmount)
    dir.lerp(bank,gate(1958,1975,simFrame))
  }
  if(section&&mode==='follow'&&which==='3d'){
    const grip=followGrip()
    dir.set(-.63,.24,-.92).lerp(new V(-.35+.105*grip,.22+.425*grip,simFrame<2047?-1:1),followBrake())
  }
  if(jumping&&mode==='local'&&which==='3d')dir.set(.03,.085,1)
  if(s===4&&f>=4690&&mode==='local'&&which==='3d')dir.set(.12,.095,1)
  if(s===5&&mode==='local'&&which==='3d')dir.set(.11,.15,1)
  if(s===5&&mode==='follow'&&which==='3d')dir.set(.52,.31,1)
  if(windingUp()&&which==='3d')dir.set(1,.43,1)
  if(gorge)dir.set(.14,.89,1)
  if(basin&&mode==='local'&&which==='3d'){
    // The source wide shot moves right to left. Reverse the bank only on
    // its actual cut to the rim close-up, then arc toward the planted hand.
    let bank=simFrame<2047?-1:1
    const grip=gate(2047,2090,simFrame)*gate(2215,2154,simFrame)
    const push=gate(2154,2215,simFrame)*gate(2357,2318,simFrame)
    // Separate the rising boot from the hand in projection as he steps up.
    const plant=gate(2257,2293,simFrame)*gate(2353,2313,simFrame)
    dir.set(-.105-.13*grip-.116*push-.335*plant,.126+.54*grip+.136*push+.114*plant,bank)
    dir.lerp(new V(-.55,1.16,bank*.74),1-sectionAmount)
  }
  dir.normalize()
  let right=new V().crossVectors(new V(0,1,0),dir).normalize()
  let up=new V().crossVectors(dir,right),tan=Math.tan(cam.fov*radians/2),dist=0
  let margin=mode==='all'?.97:mode==='follow'?1.3:.81
  const vertical=mode==='local'&&s===4&&f>=4690?clamp(1-(embedded?141:164)/h,.43,.705):mobile?.735:.76
  for(let x of [-.5,.5])for(let y of [-.5,.5])for(let z of [-.5,.5]){
    let c=size.clone().multiply(new V(x,y,z))
    dist=Math.max(dist,c.dot(dir)+Math.max(Math.abs(c.dot(right))/cam.aspect/ (tan*margin),Math.abs(c.dot(up))/(tan*vertical)))
  }
  if(mode==='all'){center.addScaledVector(up,(mobile?-.04:-.015)*dist*tan);if(!mobile)center.addScaledVector(right,.028*dist*tan*cam.aspect)}
  else if(mode==='follow'){
    if(s===5){
      center.x-=.52*aScale()
      center.y+=.135*aScale()
      dist=(3.32+.52*gate(410,202,h))*aScale()*Math.max(1,1.08/cam.aspect)
    }else center.y-=.16*aScale()
  }
  else if(k<3&&mode==='local')center.y-=.26*aScale()
  if(windingUp()){
    // One fixed axis, a slow push into the crouch, then a steady hold
    // across the stage boundary until the hand has lifted off the snow.
    const t=gate(2918,3003,f),i=2918*24
    center.copy(sets[0].wpos(q[i],q[i+15]+.91-.45*t,q[i+2]-.39*t))
    dist=(4.85-1.21*t)*aScale()*Math.max(1,1.12/cam.aspect)
  }
  if(gorge&&f>=4480){
    const t=gate(4480,4542,f),lift=gate(4561,4589,f)
    const c=pts[4559].clone()
    const ahead=pts[4562].clone().sub(pts[4556])
    const course=Math.atan2(ahead.z,ahead.x)-.13
    if(f<4559)c.lerp(pts[f],.59*gate(4559,4516,f))
    c.y-=5.5*aScale()
    if(f>4559)c.lerp(pts[f],.74*gate(4559,4579,f))
    center.lerp(c,t)
    dir.lerp(new V(-Math.cos(course),.40,-Math.sin(course)).normalize(),t).normalize()
    const span=pts[f].distanceTo(c)/aScale()
    const wide=332+154*lift+Math.max(0,span-44)*.8
    dist+=(Math.max(1,1.42/cam.aspect)*wide*aScale()-dist)*t
  }
  ctl.minDistance=mode==='all'?.65:Math.max(.000008,Math.min(dist*.39,aScale()*(basin?.54:mode==='follow'?1.35:3.6)))
  if(s===5&&mode==='follow')ctl.minDistance=.55*aScale()
  ctl.maxDistance=Math.max(dist*.8,Math.min(150,dist*(mode==='all'?2.8:mode==='follow'?7:5)))
  cam.position.copy(center).addScaledVector(dir,dist);ctl.target.copy(center)
  prevFocus=atPoint().clone();ctl.update();dirty=true
}
const aScale=()=>sets[s].scale
function setHand(on){
  handView=on
  ctl.maxPolarAngle=on?Math.PI*.49:Math.PI*.57
  const button=$('hand')
  button.setAttribute('aria-pressed',String(on))
  button.setAttribute('aria-label',on?'回到全身':'看右拳')
  button.title=on?'返回全身构图，保持当前帧 · H':'贴近右拳，跟随落拳和离地 · H'
  button.querySelector('span').textContent=on?'全身':'右拳'
}
$('hand').onclick=()=>{
  if(!canInspectHand())return
  setHand(!handView);choose('local')
}
function choose(m){
  if(routes?.active)endRoute(false)
  mode=m;fx=fy=0;lockFov=86
  if(handView&&!canInspectHand())setHand(false)
  qa('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===(m==='sector'?'local':m))))
  A.dataset.mode=mode
  $('drag').textContent=handView?'拖动绕右拳旋转 · 滚轮缩放':m==='eye'?'拖动环顾 · 滚轮调整视野':m==='follow'?'拖动绕人物旋转 · 滚轮缩放':'拖动旋转 · 滚轮缩放 · 右键平移'
  $('legend').classList.toggle('hidden',m!=='all')
  $('scale').classList.toggle('hidden',m==='all'||m==='eye')
  if(!gl)return
  ctl.enabled=m!=='eye';ctl.enablePan=m!=='follow'&&!handView
  if(m!=='eye')fit('3d')
  dirty=true
}
$('section').onclick=()=>{
  cutaway=!cutaway
  const button=$('section')
  button.setAttribute('aria-pressed',String(cutaway))
  button.title=cutaway?'隐藏剖面，观察雪面外观':'展开剖面，观察冰层内的路径'
  button.setAttribute('aria-label',button.title)
  cancelAnimationFrame(sectionAnim)
  const initial=sectionAmount,open=Number(cutaway),start=performance.now()
  const animate=t=>{
    const u=basin?gate(start,start+330,t):1
    sectionAmount=initial+(open-initial)*u
    if(orientation==='3d'&&mode==='local')fit('3d')
    dirty=true
    if(u<1)sectionAnim=requestAnimationFrame(animate)
  }
  animate(start)
  dirty=true
}
function zoom(mult){
  if(routes?.active)return routes.zoom(mult)
  if(!gl)return
  if(mode==='eye'){lockFov=clamp(lockFov*mult,39,114)}
  else{let d=camDistance();cam.position.sub(ctl.target).multiplyScalar(clamp(d*mult,ctl.minDistance,ctl.maxDistance)/d).add(ctl.target);orientation='custom';ctl.update()}
  dirty=true
}
function draw(){
  if(!gl||!dirty)return
  const q=trackNow()
  let a=sets[s],i=viewFrame*24,eye=mode==='eye'
  map.classList.toggle('contrastHUD',mode!=='all'&&(eye||mode==='follow'||s===5||f<249))
  map.classList.toggle('smallMap',mode==='all'&&smallMap())
  map.classList.toggle('wideMap',mode==='all'&&smallMap()&&!stackedMap())
  map.classList.toggle('spacious',w>=686)
  map.classList.toggle('tinyFlight',!embedded&&mode==='local'&&(jumping||s===5)&&(w<530||h<370))
  map.classList.toggle('miniMap',mode==='all'&&(h<377||w<360))
  map.classList.toggle('shallowMap',mode==='all'&&h<550)
  map.classList.toggle('thinMap',mode==='all'&&w<475)
  // The offline, follow and first-person cameras do not expose the orbit
  // button. They still need the same under-knuckle penumbra on close shots.
  const nearFist=f>=3012&&f<=3232&&s===0&&mode!=='sector'&&mode!=='all'&&!!suitPose?.handRanges[1]
  if(canInspectHand()||nearFist)handTarget()
  else{contactPad.value.w=0;handFrame=-1}
  if(handView){
    // Preserve the user's orbit and zoom as the fingers close and lift.
    cam.position.sub(ctl.target).add(rightHand)
    ctl.target.copy(rightHand)
    ctl.update()
  }else if(eye){
    cam.position.copy(atPoint());cam.up.set(0,1,0)
    aimEye(cam,q[i+4],q[i+5],q[i+6],fx,fy)
    if(s>=4)cam.rotateOnWorldAxis(new V(0,0,1),-q[i+2]/EARTH)
    cam.fov=lockFov
  }else if(mode==='follow'&&prevFocus){
    let df=atPoint().clone().sub(prevFocus);ctl.target.add(df);cam.position.add(df);prevFocus.copy(atPoint());ctl.update()
  }
  let d=eye?2*a.scale:camDistance()
  const sectionView=section&&!['all','sector'].includes(mode)
  const basinView=sectionView&&basin
  // Turning toward the face or the back unrolls the cut bank. Keep the
  // user's independent orbit untouched while clearing the restored snow.
  let restore
  bankExposure=0
  if(windingUp()){
    const clear=launchClearance()
    if(cam.position.y<clear){
      restore=[cam.position.clone(),cam.quaternion.clone()]
      cam.position.y=clear;cam.lookAt(ctl.target)
      d=camDistance()
    }
  }
  if(sectionView&&!eye){
    const lateral=Math.abs(cam.position.z-a.off.z)
    const visible=gate(.17,.79,lateral/Math.max(.00001,cam.position.distanceTo(atPoint())))
    bankExposure=sectionAmount*visible*gate(.21,.87,lateral/a.scale)
    const clear=basinDraw.surfaceY(cam.position)+Math.min(.22*a.scale,.18*d)
    if(basinView&&cam.position.y<clear&&bankExposure<.99){
      restore=[cam.position.clone(),cam.quaternion.clone()]
      cam.position.y+=(clear-cam.position.y)*gate(.99,.68,bankExposure)
      cam.lookAt(ctl.target)
    }
  }
  // Preserve depth precision across metres and orbital distances. The
  // far plane covers the full far bank, even when following the helmet.
  const close=mode==='eye'||mode==='follow'
  const minEye=[.047,.065,.062,.081,.048,.048][s]*a.scale
  if(a.flyby)a.flyby.value.set(q[i+2],q[i+1],q[i],simFrame*1001/24000)
  cam.near=eye?(suitPose && suitPose.body.visible ? .048*a.scale : minEye):Math.min(.13*d,Math.max(minEye*.5,Math.min(d*.007,.03)))
  cam.far=mode==='all'?230:Math.max(d*6,25,s===5?128:a.scale*17500)
  cam.updateProjectionMatrix();cam.updateMatrixWorld(true)
  A.dataset.radius=(d/a.scale).toFixed(3)
  planetRim.intensity=s===5&&!eye&&mode!=='all'&&mode!=='sector'?3.4:0
  grid.visible=mode==='all'||mode==='sector'&&d>8
  scene.background=null
  skyDraw?.(a,window.studyClose?'follow':mode,cam,simFrame)
  // Restore before this frame's view switches. This keeps the first frame
  // after a cut in the right camera mode, including the open terrain band.
  for(const part of sets[0].terrainParts)if(part.userData.temporarilyCut){
    part.visible=part.userData.was;part.userData.temporarilyCut=false
  }
  for(let j of sets){
    let pick=mode==='all'||j===a
    const board=mode==='all'||mode==='sector'
    j.group.visible=pick&&(j.i<4||board)
    for(const m of j.trays)m.visible=board
    for(const m of j.open)m.visible=!board
    j.line.visible=j.under.visible=j.travel.visible=pick&&!eye&&!windingUp()&&!(j.i===5&&mode==='follow')
    j.travel.geometry.instanceCount=clamp(f-j.f,0,j.e-j.f-1)
    j.line.material.color.setHex(mode==='all'?0xe7a27a:0xf45b27)
    j.travel.material.color.setHex(mode==='all'?0xd7451c:0xbb311a)
    if(j.cutLine)j.cutLine.visible=mode==='all'
    j.base.forEach(b=>b.visible=pick&&!close&&(board||!section&&!jumping&&j.i<3))
    j.arcs?.forEach(b=>b.visible=pick&&board)
    if(j.radial){
      j.radial.visible=j.surveyor.visible=pick&&mode==='local'&&!window.studyClose
      if(j.radial.visible){
        const z=q[i+2],foot=j.route(q[i],0,z),head=atPoint(),pixel=2*d*Math.tan(cam.fov*.5*radians)/h
        const width=7*pixel,axis=new V(Math.cos(z/EARTH),-Math.sin(z/EARTH),0)
        const bar=j.surveyor.geometry.attributes.instanceStart.data
        foot.clone().addScaledVector(axis,-width).toArray(bar.array,0)
        foot.clone().addScaledVector(axis,width).toArray(bar.array,3)
        bar.needsUpdate=true
        const g=j.radial.geometry.attributes
        const segment=g.instanceStart.data
        foot.toArray(segment.array,0);head.toArray(segment.array,3);segment.needsUpdate=true
        g.instanceDistanceEnd.setX(0,head.distanceTo(foot));g.instanceDistanceEnd.data.needsUpdate=true
        j.radial.material.dashSize=5*pixel
        j.radial.material.gapSize=3.3*pixel
      }
    }
    j.groves?.forEach(b=>b.visible=pick&&!eye&&(mode==='all'||d>1))
  }
  let g=sets[0]
  const throughShip=eye||window.cabinInterior||(mode==='follow'&&s===0&&f<240&&
    cam.position.x>g.off.x-17.5*g.scale&&cam.position.x<g.off.x&&
    Math.hypot(cam.position.z-g.off.z,cam.position.y-g.off.y-1.72*g.scale)<2.78*g.scale)
  g.shipShell.visible=!!throughShip
  g.cut.visible=!throughShip;g.shipProxy.visible=!throughShip&&d>.84&&(!jumping||mode==='all'||mode==='sector')
  let u=clamp((f-4)/132,0,1),gap=u*u*(3-2*u);g.doors.forEach(door=>door.updateGap(gap))
  jumps?.draw(f,mode,cam,gl)
  // In section, show the approach to the stop and reveal each subsequent
  // movement only as it happens. A prediction above the resting actor's
  // head would read as an extra climb.
  const end=jumping&&mode==='local'?1470:sectionView?(basin?Math.max(2016,f):2016):g.e-1
  faceMask.value.z=0
  if(!eye&&mode!=='sector'&&mode!=='all'){
    // The trajectory passes exactly through the eyes. When orbiting at
    // arm's length, keep the line from extending out of the hair or chin.
    // Use optical depth instead of orbit radius for off-centre portraits.
    const v=atPoint().clone().applyMatrix4(cam.matrixWorldInverse)
    const depth=-v.z
    if(depth>cam.near){
      const size=.5*a.scale/(Math.tan(cam.fov*.5*radians)*depth)
      const unit=size*A.height
      v.applyMatrix4(cam.projectionMatrix)
      const strength=gate(.044,.27,size)
      const radius=unit*(.43+.23*strength)
      const proximity=1.-gate(.13,.41,size)
      // Extreme close-ups prioritise the performer only when in the shot.
      const framed=gate(1.38,.83,Math.max(Math.abs(v.x),Math.abs(v.y)))
      faceMask.value.set((v.x+1)*A.width*.5,(v.y+1)*A.height*.5,radius,1.-framed*(1.-proximity))
    }
  }
  const nearSnow=gate(1965,1976,simFrame)
  for(const [layer,width,opacity] of [[g.line,3.1,.92],[g.travel,3.7,.96],[g.under,5.5,.9]]){
    layer.material.linewidth=width*(sectionView?(f>=2047?.52:1-.26*nearSnow):1)
    layer.material.opacity=opacity*(sectionView?(f>=2047?.43*bankExposure:1-nearSnow*(1-.84*bankExposure)):1)
    if(basinView&&bankExposure<.01)layer.visible=false
    layer.material.depthTest=basinView&&f>=2047
  }
  // Omit the much later vertical take-off only in this magnified section.
  for(let route of [g.line,g.under])route.geometry.instanceCount=end-g.f
  g.travel.geometry.instanceCount=Math.min(end,g.travel.geometry.instanceCount)
  if(sectionView)for(const part of g.terrainParts){
    part.userData.was=part.visible;part.visible=false;part.userData.temporarilyCut=true
  }
  $('section').hidden=!sectionView||eye
  $('hand').hidden=!canInspectHand()
  if(mode==='all'){
    const density=clamp(h/690,.89,1.62)
    for(const z of sets){
      z.under.material.linewidth=6.1*density
      z.line.material.linewidth=2.7*density
      z.travel.material.linewidth=4.15*density
      if(z.cutLine)z.cutLine.material.linewidth=1.85*density
    }
  }else if(densityActive){
    for(let z of sets.slice(1)){
      z.under.material.linewidth=5.5;z.line.material.linewidth=3.1;z.travel.material.linewidth=3.7
    }
  }
  densityActive=mode==='all'
  const info=$('landingInfo')
  info.hidden=embedded||eye||mode==='all'||!basinDraw||f<1991||f>=2137||w<290||h<210
  if(!info.hidden){
    const text=mode==='local'&&bankExposure>.45&&f<2047&&w>=425&&h>=300?info.dataset.detail:info.dataset.overview
    if(info.textContent!==text)info.textContent=text
  }
  // The falling figure, both ice faces, the post-impact slide and the
  // distant skyline occupy the same space throughout the exterior shot.
  if(ridgeDraw)ridgeDraw(simFrame,mode,cam,sectionView,cutaway)
  basinDraw?.({active:sectionView,strength:bankExposure,cam,frame:simFrame,eye:atPoint()})
  if(s===1||mode==='all')sets[1].herd?.(simFrame)
  sets[2].spray(s===2?simFrame:-1,q[i+2],q[i+23])
  g.crystals(sectionView&&!basinView||mode==='all'||mode==='sector'?-1:simFrame)
  A.dataset.section=basinView?'basin':sectionView?'ridge':'none'
  pose()
  if(!eye&&mode!=='all'){
    let perPix=2*d*Math.tan(.5*cam.fov*radians)/h/a.scale
    let m=10**Math.floor(Math.log10(perPix*93)),kk=perPix*93/m
    m*=kk>=5?5:kk>=2?2:1
    $('scale').firstChild.style.width=m/perPix+'px';$('scale').lastChild.textContent=m>=1000?m/1000+' km':m<1?Math.round(m*100)+' cm':m+' m'
  }
  // A real-height subject can be less than a pixel tall on the snow.
  // Use a locator at the eye, dissolving it as the silhouette separates.
  const contact=$('contactMarker'),broad=mode==='local'&&s===0&&!section&&!routes?.active
  const anchor=broad&&(jumping||f>=1471&&f<1929||f>=3225&&f<3542)
  contact.hidden=true
  if(anchor){
    const p=atPoint().clone().applyMatrix4(cam.matrixWorldInverse)
    const projected=h*a.scale/(Math.max(-p.z,cam.near)*2*Math.tan(cam.fov*.5*radians))
    let opacity=gate(8,2,projected)
    if(jumping)opacity*=gate(23,10,jumps.height(f)*projected)
    if(p.z< -cam.near&&opacity>.01){
      p.applyMatrix4(cam.projectionMatrix)
      if(Math.abs(p.x)<1&&Math.abs(p.y)<1&&Math.abs(p.z)<1){
        contact.hidden=false
        contact.style.opacity=String(opacity)
        contact.style.transform='translate3d('+(w*(p.x+1)*.5-6)+'px,'+(h*(1-p.y)*.5-6)+'px,0)'
      }
    }
  }
  const marker=$('flightMarker')
  marker.hidden=mode!=='all'||!!routes?.active
  if(!marker.hidden){
    const point=atPoint().clone().project(cam)
    marker.hidden=Math.abs(point.x)>1||Math.abs(point.y)>1||Math.abs(point.z)>1
    const scale=clamp(Math.min(w,h)/475,.62,1)
    marker.style.transform='translate3d('+(w*(point.x+1)*.5-20)+'px,'+(h*(1-point.y)*.5-20)+'px,0) scale('+scale+')'
  }
  labelLayout()
  gl.autoClear=true;gl.render(scene,cam);gl.clippingPlanes=[]
  if(!eye){
    gl.autoClear=false;gl.clearDepth();gl.render(actors,cam);gl.autoClear=true
  }
  if(restore){
    cam.position.copy(restore[0]);cam.quaternion.copy(restore[1]);cam.updateMatrixWorld(true)
  }
  dirty=false
}


let closeTime=false
function timeRange(){
  let u=stages[k]
  return closeTime?[toScreen(u.f),toScreen(u.e-1)]:[0,screenLast()]
}
$('timeMode').onclick=()=>{
  closeTime=!closeTime
  $('timeMode').setAttribute('aria-pressed',String(closeTime))
  $('timeTxt').textContent=closeTime?'本段':'全程'
  $('kind').textContent=closeTime?'线性速度':'对数速度'
  move(f,true);graphDirty=true
}
function graph(){
  if(!graphDirty)return
  let c=$('chart'),cw=c.clientWidth,ch=c.clientHeight
  if(cw<1||ch<1)return
  c.width=cw*dpr;c.height=ch*dpr
  let ctx=c.getContext('2d');ctx.scale(dpr,dpr)
  let [lo,hi]=timeRange(),X=n=>(n-lo)/(hi-lo)*cw,Y=v=>ch-2-(ch-8)*(closeTime?v/Math.max(.00001,stages[k].peak):Math.log1p(v)/Math.log1p(globalPeak))
  ctx.fillStyle='#f2f6f7';ctx.fillRect(0,0,cw,ch)
  for(let a of sets){
    if(toScreen(a.f)>hi||toScreen(a.e)<=lo)continue
    if(a.i%2===1){ctx.fillStyle='#e8eef0';ctx.fillRect(X(toScreen(a.f)),0,X(toScreen(a.e))-X(toScreen(a.f)),ch)}
    let start=Math.max(lo,toScreen(a.f)),end=Math.min(toScreen(a.e-1),hi)
    ctx.beginPath()
    for(let ii=start;ii<=end;ii++)ctx.lineTo(X(ii),Y(atSpeed(ii)))
    ctx.strokeStyle='#64859a';ctx.lineWidth=1.45;ctx.stroke()
    ctx.lineTo(X(end),ch);ctx.lineTo(X(start),ch);ctx.closePath()
    ctx.fillStyle='rgba(83,127,151,.22)';ctx.fill()
  }
  let st=stages[k]
  ctx.fillStyle='rgba(236,83,38,.13)';ctx.fillRect(X(toScreen(st.f)),0,X(toScreen(st.e))-X(toScreen(st.f)),ch)
  ctx.beginPath()
  for(let ii=toScreen(st.f);ii<toScreen(st.e);ii++)ctx.lineTo(X(ii),Y(atSpeed(ii)))
  ctx.lineWidth=1.8;ctx.strokeStyle='#da4725';ctx.stroke()
  if(fillIce&&lo<=HOLD&&hi>=HOLD+EXTRA){
    ctx.fillStyle='rgba(1,140,151,.22)';ctx.fillRect(X(HOLD),0,X(HOLD+EXTRA)-X(HOLD),ch)
    ctx.beginPath()
    for(let ii=HOLD;ii<=HOLD+EXTRA;ii++)ctx.lineTo(X(ii),Y(atSpeed(ii)))
    ctx.lineWidth=2.2;ctx.strokeStyle='#007886';ctx.stroke()
  }
  ctx.setLineDash([3,3])
  for(let a of sets.slice(1)){
    ctx.beginPath();ctx.moveTo(X(toScreen(a.f)),0);ctx.lineTo(X(toScreen(a.f)),ch);ctx.lineWidth=1;ctx.strokeStyle='#7b929d';ctx.stroke()
  }
  $('tick').replaceChildren()
  if(closeTime){
    let tickCount=Math.max(1,Math.min(9,hi-lo,Math.floor(cw/76)))
    for(let n=0;n<=tickCount;n++){
      let b=document.createElement('b'),i=Math.round(lo+(hi-lo)*n/tickCount)
      b.textContent=fillIce&&i>HOLD&&i<=HOLD+EXTRA?'补 '+(i-HOLD):'F '+toFilm(i);b.style.left=X(i)+'px';b.style.transform='translateX('+(n===0?'0':n===tickCount?'-100%':'-50%')+')';$('tick').append(b)
    }
  }else for(let n=0;n<=200;n+=cw<500?40:20){
    if(n===200&&cw<400)continue
    let b=document.createElement('b');b.textContent=fmt(Math.floor(n/60))+':'+fmt(n%60)
    b.style.left=X(n*F)+'px';b.style.transform='translateX('+(n>0?(n===200?'-75%':'-50%'):'0')+')';$('tick').append(b)
  }
  graphDirty=false
}
let cutTimer
function move(n,jump=false){
  n=clamp(Math.round(n),0,last)
  let prevK=k,prevS=s,prevF=f,priorBrake=followBrake(),priorGrip=followGrip()
  f=n;k=frameStage[f];s=stages[k].scene
  viewFrame=toScreen(f)+(fillIce&&f===HOLD?subframe:0);simFrame=toSim(viewFrame)
  if(handView&&!canInspectHand()){setHand(false);choose(mode)}
  const priorSection=section,priorBasin=basin,priorJump=jumping
  jumping=!!jumps&&f>=1264&&f<=1470
  if(priorJump!==jumping&&mode==='local')fit('3d')
  basin=!!basinDraw&&simFrame>=1975&&simFrame<2358
  section=simFrame>=1929&&simFrame<2047||basin
  const sectionChange=section!==priorSection
  if(mode==='follow'&&orientation!=='custom'&&
    (basin!==priorBasin||section&&orientation==='3d'&&
     (priorBrake!==followBrake()||priorGrip!==followGrip())))fit('3d')
  if(mode==='local'&&orientation==='3d'&&(s===3||prevS===3))fit('3d')
  if(!handView&&(windingUp(prevF)!==windingUp()||windingUp()&&orientation==='3d'&&Math.min(f,prevF)<3003))fit('3d')
  if(mode==='local'&&(sectionChange||section&&orientation!=='custom'))fit(sectionChange?'3d':orientation)
  else if(mode==='follow'&&sectionChange)fit('3d')
  let st=stages[k],shot=score.groups[frameShot[f]]
  let shift=prevS!==s
  if(shift&&Math.abs(prevF-f)<9&&playing){
    $('cut').textContent=sets[prevS].name+'   →   '+sets[s].name+'　切场'
    $('cut').style.opacity='1';clearTimeout(cutTimer);cutTimer=setTimeout(()=>$('cut').style.opacity='0',1150)
  }
  if(shift||k!==prevK||jump){
    if(mode==='local'&&!section&&!jumping&&!handView&&!windingUp()&&(k!==prevK||jump&&orientation!=='custom')||mode==='sector'&&shift||
       mode==='follow'&&(shift||closeFigure(f)!==closeFigure(prevF)&&
         !(basin&&priorBasin&&orientation==='custom')))fit(orientation==='custom'?'3d':orientation)
    graphDirty=true
    for(let i of qa('.row'))i.setAttribute('aria-current',String(+i.dataset.k===k))
    let b=$('row'+k),vl=$('list')
    if(b&&vl.offsetHeight&&(b.offsetTop-vl.offsetTop<vl.scrollTop||b.offsetTop-vl.offsetTop+40>vl.scrollTop+vl.clientHeight)){
      vl.scrollTop=b.offsetTop-vl.offsetTop-vl.clientHeight*.32
    }
    $('stageIndex').textContent=fmt(k+1);$('stageName').textContent=st.label
    $('avg').textContent=val(s,st.mean)+' '+unit(s);$('peak').textContent=val(s,st.peak)+' '+unit(s)
    $('length').textContent=meters(st.length)
  }
  $('speed').textContent=val(s,atSpeed(viewFrame));$('unit').textContent=unit(s)
  $('alt').textContent=meters(jumping?jumps.height(f):trackNow()[24*viewFrame+1])
  $('heightRef').textContent=jumping?'视点离地':s>=4?'海拔':'场内高度'
  document.body.classList.toggle('jumping',jumping)
  document.body.classList.toggle('orbiting',s===5||s===4&&f>=4686)
  const span=$('jumpSpan')
  if(jumping){
    const jump=f<=1321?0:f<=1378?1:2, start=[1269,1321,1378][jump],end=[1321,1378,1462][jump]
    const n=24*clamp(f,start,end),j=24*start
    const travelled=Math.hypot(q[n]-q[j],q[n+2]-q[j+2])
    const limit=window.FlightData.jumps.distances[jump]
    span.textContent='水平 '+Math.round(travelled)+' / '+Math.round(limit)+' m'
    span.title='本次起跳到当前的水平直线距离 / 本跳总跨度'
    A.dataset.leap=String(jump+1);A.dataset.range=travelled.toFixed(2)
  }else{
    span.textContent=s===5?'地表弧长 '+meters(trackNow()[24*viewFrame+2]):''
    span.title=s===5?'视点正下方沿球面前进的距离，从云顶场景原点量起。半径 6,371 千米。':''
    delete A.dataset.leap;delete A.dataset.range
  }
  A.dataset.mode=mode;A.dataset.origin=s===0&&f>=1632?String(dZ):'0'
  A.dataset.arc=s>=4?String(trackNow()[24*viewFrame+2]):''
  const tilt=-trackNow()[24*viewFrame+6]*180/Math.PI
  if(s>=4&&f>=4686){
    A.dataset.roll=tilt.toFixed(3)
    const turn=Math.max(0,Math.min(180,Math.round(tilt)))
    const pos=turn>=180?'背朝地球':Math.abs(turn-90)<2?'侧身':'翻身'
    span.textContent=pos+' '+turn+'°'
    span.title='视线绕前进方向旋转的角度 · 地表弧长 '+meters(trackNow()[24*viewFrame+2])
  }else delete A.dataset.roll
  A.dataset.altitude=String(trackNow()[24*viewFrame+1])
  A.dataset.speed=String(atSpeed(viewFrame))
  $('shot').textContent='镜头 '+fmt(shot.i)+' / 46 · '+shot.title
  $('sceneName').textContent=sets[s].name;$('shotDesc').textContent=shot.shot
  $('cue').textContent=st.label
  $('filmTime').textContent='F '+fmt(f,4)
  $('syncStage').textContent=fmt(k+1)+'　'+st.label
  $('stageBack').disabled=k<1;$('stageNext').disabled=k===stages.length-1
  $('filmStamp').textContent='全片 '+tc(70432+f)
  let inGap=fillIce&&holding,activeLabel=subframe<6?'撞入冰脊':subframe<76?'穿越山体':subframe<90?'冲破背坡':'脱离冰脊'
  document.body.classList.toggle('holding',inGap)
  $('insertUI').hidden=!inGap
  $('linkedText').textContent=inGap?'原片停帧':'同步'
  $('scrubIce').value=Math.max(1,subframe)
  $('insertTitle').textContent=activeLabel
  $('insertTime').textContent=fmt(subframe)+' / 96'
  $('stageName').textContent=inGap?activeLabel:st.label
  $('speedSource').textContent=inGap?'模型估速 · 慢放中':'模型估速'
  if(inGap){
    $('shotDesc').textContent='山体内的青色路线依据入冰和穿出的位置推测。'
    $('shot').textContent='穿山剖面 · '+(subframe/F).toFixed(2)+' s'
  }
  $('tc').textContent=tc(viewFrame);$('tc').title='全片 '+tc(f+70432)+' · F'+(f+70432)
  let [lo,hi]=timeRange();$('seek').min=lo;$('seek').max=hi;$('seek').value=viewFrame;$('seek').setAttribute('aria-valuetext',tc(viewFrame)+' '+st.label)
  if(document.activeElement!==$('frame'))$('frame').value=fmt(f,4)
  $('head').style.left=((viewFrame-lo)/(hi-lo)*100)+'%'
  dirty=true
}
// All standalone playback uses the movie clock. Only a legacy host or
// offline recorder can pass an expanded 96-sample simulation to this view.
let playStarted=0,playFrame=0,needResume=false,mediaOK=true,requested=null,holding=false
function cue(n){
  if(!mediaOK)return
  let t=(n+.16)/F
  if(movie.readyState>=1)movie.currentTime=t
  else requested=n
}
function jump(n,stop=true){
  if(!Number.isFinite(n))return
  if(embedded){parent.postMessage({type:'flight-seek',frame:n},'*');return}
  seekView(toScreen(n),stop)
}
function seekView(n,stop=true){
  if(!Number.isFinite(n))return
  if(routes?.active)routes.close()
  if(stop&&playing)pause(false)
  n=clamp(Math.round(n),0,screenLast())
  let src=toFilm(n)
  holding=fillIce&&n>HOLD&&n<=HOLD+EXTRA
  subframe=holding?n-HOLD:0
  move(src,true)
  if(holding)movie.pause()
  if(!holding||Math.abs(movie.currentTime*F-HOLD)>.6)cue(src)
  playUI()
  playStarted=performance.now();playFrame=f
}
movie.onloadedmetadata=()=>{if(requested!=null){cue(requested);requested=null}}
movie.onerror=()=>{mediaOK=false;$('sound').disabled=true;document.querySelector('.filmTag').textContent='当前浏览器无法解码原片'}
function playUI(){
  let label=playing?'暂停':routes?.active?(routes.atEnd?'重播推演':'继续推演'):holding?'继续慢放':'同步播放'
  $('play').innerHTML=icon(playing?'pause':'play')+'<span>'+label+'</span>'
  $('play').setAttribute('aria-label',label);$('play').title=label+' · 空格'
  document.body.classList.toggle('playing',playing)
  if(routes?.active)routes.sync()
}
function pause(lock=true){
  // Audio and the last submitted video frame can straddle a frame boundary,
  // especially at high speed. Freeze the exact frame shown on the 3D clock.
  const settle=lock&&playing&&mediaOK&&!movie.ended&&!holding&&!routes?.active
  playing=false;movie.pause()
  if(settle)cue(f)
  playUI()
}
function mediaPlay(){
  if(mediaOK)movie.play().catch(e=>{
    if(e.name==='NotAllowedError')pause()
    else if(e.name!=='AbortError'&&playing&&!holding)mediaOK=false
  })
}
function resume(){
  if(routes?.active){playing=true;playUI();return}
  if(f===last)jump(loop?stages[k].f:0)
  playStarted=performance.now();playFrame=f;playing=true
  mediaPlay()
  playUI()
}
function toggle(){if(playing)pause();else resume()}
function advance(n){
  if(!playing||holding||routes?.active)return
  if(loop&&(n>=stages[k].e||n<stages[k].f)){
    jump(stages[k].f,false);if(movie.paused&&mediaOK)resume();return
  }
  if(routes?.enabled&&s<sets.length-1&&n>=sets[s].e){
    startRoute(s,true);return
  }
  if(n!==f&&n>=f)move(n)
}
// Optional geographic studies have their own clock at the outgoing cut.
function startRoute(index,auto){
  if(!routes)return
  pause(false)
  if(!auto&&innerWidth<=950)toggleList(false)
  if(movie.parentElement.classList.contains('enlarge'))$('expand').click()
  jump(sets[index].e-1)
  routes.open(index,auto);resume()
}
function endRoute(continueFilm){
  if(!routes?.active)return
  const dest=routes.next-(continueFilm?0:1)
  pause(false);routes.close();jump(dest)
  if(continueFilm)resume()
}
function onFrame(now,props){
  if(playing&&mediaOK&&!holding&&!movie.seeking&&Math.abs(props.mediaTime-movie.currentTime)<.23)advance(Math.round(props.mediaTime*F))
  movie.requestVideoFrameCallback(onFrame)
}
if(movie.requestVideoFrameCallback)movie.requestVideoFrameCallback(onFrame)
movie.onended=()=>{if(loop){jump(stages[k].f,false);resume()}else{pause();move(last)}}
function raf(t){
  if(playing&&!routes?.active){
    if(mediaOK){
      if(!movie.seeking&&(!movie.requestVideoFrameCallback||Math.abs(movie.currentTime*F-f)>2.1))advance(Math.floor(movie.currentTime*F))
    }else{
      let n=Math.floor(playFrame+(t-playStarted)*F/1000*(+$('rate').value));if(n>=N&&!loop)pause();else advance(n)
    }
  }
  if(!embedded)graph()
  if(routes?.active)routes.draw(t);else draw()
  requestAnimationFrame(raf)
}
function playRate(rate){
  playFrame=f;playStarted=performance.now()
  $('rate').value=String(rate)
  movie.preservesPitch=true
  movie.playbackRate=rate
  $('toggleIce').setAttribute('aria-pressed',String(rate===.25))
  $('toggleIce').title=rate===.25?'恢复原速':'原片、白模与原声同步慢放至 ¼ 速'
}
$('toggleIce').onclick=()=>playRate(movie.playbackRate===.25?1:.25)
function watchSection(frame){
  pause(false)
  if(!document.body.classList.contains('compare'))$('compare').click()
  if(innerWidth<=950)toggleList(false)
  if(loop)$('loop').click()
  cancelAnimationFrame(sectionAnim);sectionAmount=1
  cutaway=true;$('section').setAttribute('aria-pressed','true')
  jump(frame);choose('local');resume()
}
$('watchIce').onclick=()=>watchSection(1929)
$('watchBasin').onclick=()=>watchSection(1975)
function toggleList(open){
  document.body.classList.toggle('collapse',!open);$('listToggle').setAttribute('aria-expanded',String(open))
  if(open)requestAnimationFrame(()=>move(f,true))
}
function setStage(j){
  jump(stages[clamp(j,0,stages.length-1)].f)
  if(mode!=='follow'&&mode!=='eye')choose('local')
  if(window.innerWidth<=950)toggleList(false)
}
stages.forEach((st,j)=>{
  let item=document.createElement('button')
  item.className='row'+(inKm(st.scene,st.f)?' kilometres':'')+(st.scene>0&&sets[st.scene].f===st.f?' start':'')
  item.dataset.k=j;item.id='row'+j
  item.innerHTML='<span><b>'+fmt(j+1)+'</b>'+st.label+'</span><div>'+val(st.scene,st.mean,st.f)+'</div><div>'+val(st.scene,st.peak,st.f)+'</div>'
  item.title=sets[st.scene].name+'　'+tc(st.f)+' – '+tc(st.e)+'　'+meters(st.length)+'　'+unit(st.scene,st.f)
  item.setAttribute('aria-label',st.label+'　均速 '+val(st.scene,st.mean,st.f)+unit(st.scene,st.f)+'　峰速 '+val(st.scene,st.peak,st.f)+unit(st.scene,st.f))
  item.onclick=()=>setStage(j);$('list').append(item)
})
$('seek').onpointerdown=()=>{needResume=playing;pause()}
$('seek').oninput=e=>seekView(+e.target.value)
$('seek').onpointerup=$('seek').onpointercancel=()=>{if(needResume){needResume=false;resume()}}
$('seek').onpointermove=e=>{
  let [lo,hi]=timeRange(),bb=$('seek').getBoundingClientRect(),pct=clamp((e.clientX-bb.left)/bb.width,0,1),j=Math.round((hi-lo)*pct+lo)
  let o=$('hover'),st=stages[frameStage[toFilm(j)]];o.hidden=false
  o.textContent=tc(j)+'　'+(fillIce&&j>HOLD&&j<=HOLD+EXTRA?'穿山剖面':st.label)+'　'+val(st.scene,atSpeed(j),st.f)+' '+unit(st.scene,st.f)
  let half=o.offsetWidth/2;o.style.left=clamp(pct*bb.width,half,bb.width-half)+'px'
}
$('seek').onpointerleave=()=>$('hover').hidden=true
$('frame').onchange=()=>jump(+$('frame').value)
$('frame').onblur=()=>$('frame').value=fmt(f,4)
$('frame').onkeydown=e=>{if(e.key==='Enter')$('frame').blur()}
$('frame').onfocus=()=>{if(playing)pause();$('frame').select()}
const frameStep=d=>routes?.active?routes.step(d):seekView(viewFrame+d)
$('prev').onclick=()=>frameStep(-1);$('next').onclick=()=>frameStep(1)
$('play').onclick=toggle;movie.onclick=toggle
$('sound').onclick=()=>{
  movie.muted=!movie.muted;$('sound').innerHTML=icon(movie.muted?'mute':'sound')
  $('sound').title=movie.muted?'开启英语原声':'静音';$('sound').setAttribute('aria-label',$('sound').title)
}
$('expand').onclick=()=>{
  let expanded=movie.parentElement.classList.toggle('enlarge')
  $('expand').innerHTML=icon(expanded?'x':'expand')
  $('expand').title=expanded?'缩小原片':'放大原片';$('expand').setAttribute('aria-label',$('expand').title)
}
$('loop').onclick=()=>{loop=!loop;$('loop').setAttribute('aria-pressed',String(loop))}
$('rate').onchange=e=>{playRate(+e.target.value);e.target.blur()}
$('about').onclick=()=>{
  pause()
  const x=new URLSearchParams({view:'triple',frame:String(f)})
  if(routes?.active||routes?.enabled)x.set('routes','1')
  if(!routes?.active&&!routes?.enabled)x.set('native','1')
  if(movie.playbackRate===.25)x.set('slow','1')
  if(holding&&subframe>0)x.set('sub',String(subframe))
  if(routes?.active){
    const idx=+$('routeView').dataset.index
    x.set('sub',String(1+Math.round(+$('routeSlide').value/3600*([86,87,86,86,87][idx]-1))))
  }
  const version=Date.now().toString(36)
  $('joinTheater').href='FirstFlight_05_Review.html?v='+version+'#'+x
  $('joinTheater').textContent='在三屏联播打开 F'+f+' ↗'
  $('guide').showModal()
}
$('close').onclick=()=>$('guide').close()
$('shut').onclick=()=>toggleList(false)
$('listToggle').onclick=()=>toggleList(document.body.classList.contains('collapse'))
$('now').onclick=()=>{if(document.body.classList.contains('collapse'))toggleList(true);else setStage(k)}
qa('[data-mode]').forEach(b=>b.onclick=()=>choose(b.dataset.mode))
function preset(v){if(routes?.active)return routes.fit(v);if(mode==='eye')choose('local');fit(v)}
$('fit').onclick=()=>routes?.active?routes.fit():choose(mode)
$('top').onclick=()=>preset('top')
$('side').onclick=()=>preset('side')
$('plus').onclick=()=>zoom(.68);$('minus').onclick=()=>zoom(1/.68)
A.addEventListener('pointerdown',e=>{if(mode==='eye'&&!routes?.active){eyeheld=[e.clientX,e.clientY,fx,fy];A.setPointerCapture(e.pointerId)}})
A.addEventListener('pointermove',e=>{if(eyeheld&&mode==='eye'){
  let p=lockFov*radians/h;fx=eyeheld[2]-(e.clientX-eyeheld[0])*p;fy=clamp(eyeheld[3]+(e.clientY-eyeheld[1])*p,-Math.PI*.5,Math.PI*.5)
  dirty=true
}})
A.addEventListener('pointerup',()=>eyeheld=null);A.addEventListener('pointercancel',()=>eyeheld=null)
A.addEventListener('wheel',e=>{if(mode==='eye'&&!routes?.active){e.preventDefault();zoom(Math.exp(e.deltaY*.001))}},{passive:false})
A.addEventListener('dblclick',()=>routes?.active?routes.fit():choose(mode==='all'?'follow':'all'))
document.addEventListener('keydown',e=>{
  if(e.metaKey||e.ctrlKey||e.altKey||$('guide').open)return
  if(embedded){
    if([' ','1','2','3','4',',','.','，','。','j','k','i','g','l','r','b','d','v','m','f','[',']','h','?', 'Escape','ArrowRight','ArrowLeft','ArrowUp','ArrowDown','Home','End'].includes(e.key)){
      e.preventDefault();parent.postMessage({type:'flight-key',key:e.key,repeat:e.repeat},'*')
    }else if(e.key.toLowerCase()==='s')preset('side')
    else if(e.key.toLowerCase()==='t')preset('top')
    return
  }
  if(routes?.menu)return
  if(e.code==='Escape'){if(movie.parentElement.classList.contains('enlarge'))$('expand').click();else if(routes?.active)endRoute(false);else if(handView)$('hand').click();else if(innerWidth<=850)toggleList(false);return}
  if(e.target.matches('input[type=number],select'))return
  if(!e.repeat&&e.code==='KeyH'&&canInspectHand()&&!e.metaKey&&!e.ctrlKey&&!e.altKey){e.preventDefault();$('hand').click();return}
  if(!e.repeat&&['KeyJ','KeyK','KeyI'].includes(e.code)){
    e.preventDefault()
    $(({KeyJ:'watchIce',KeyK:'watchBasin',KeyI:'toggleIce'})[e.code]).click()
    return
  }
  if(e.code==='Space'){e.preventDefault();if(!e.repeat)toggle()}
  if(e.code==='ArrowLeft'||e.code==='ArrowRight'){
    e.preventDefault();let d=e.code==='ArrowLeft'?-1:1
    if(e.shiftKey)setStage(k+d);else frameStep(d)
  }
  if('1234'.includes(e.key))choose(['all','local','follow','eye'][+e.key-1])
  if(e.key.toLowerCase()==='s')preset('side')
  if(e.key.toLowerCase()==='t')preset('top')
  if(e.key.toLowerCase()==='c')$('compare').click()
  if(e.key.toLowerCase()==='r')routes?.active?routes.fit():choose(mode)
  if(e.key==='-'||e.key==='=')zoom(e.key==='-'?1.28:.78)
})
toggleList(innerWidth>950)
let divider=null,percent=44
const setPct=pct=>{
  percent=clamp(pct,28,62)
  document.body.style.setProperty('--compareWidth',percent+'%')
  $('split').setAttribute('aria-valuenow',Math.round(percent))
}
$('split').onpointerdown=e=>{
  divider=e.pointerId;$('split').setPointerCapture(divider)
  document.body.classList.add('sizing')
}
$('split').onpointermove=e=>{if(divider===e.pointerId)setPct(100*(1-e.clientX/innerWidth))}
$('split').onlostpointercapture=()=>{divider=null;document.body.classList.remove('sizing')}
$('split').onkeydown=e=>{
  if(['ArrowLeft','ArrowRight'].includes(e.key)){
    setPct(percent+(e.key==='ArrowLeft'?3:-3));e.stopPropagation();e.preventDefault()
  }
}
$('split').ondblclick=()=>setPct(44)
$('compare').onclick=()=>{
  let on=document.body.classList.toggle('compare')
  $('compare').setAttribute('aria-pressed',String(on))
  if(on&&innerWidth<=950)toggleList(false)
  if(!on&&innerWidth<=850)toggleList(false)
  playUI();requestAnimationFrame(()=>{resize();move(f,true)})
}
$('stageBack').onclick=()=>setStage(k-1)
$('stageNext').onclick=()=>setStage(k+1)
$('stagePick').onclick=()=>toggleList(true)
let packed=$('embeddedMovie')
let bytes=decode(packed.textContent.trim(),Uint8Array)
if(!embedded)movie.src=URL.createObjectURL(new Blob([bytes],{type:'video/mp4'}))
bytes=null;packed.remove();packed=null
const ratio=matchMedia('(max-width:950px)')
ratio.addEventListener('change',e=>{if(document.body.classList.contains('compare'))toggleList(!e.matches)})
playUI()
try{buildScene()}catch(e){console.error(e);$('oops').hidden=false;gl=null}
if(!embedded&&gl){
  routes=createRoutes({sets,pts,keys:q,actor:camActor,gl,mainControls:ctl,icon,start:startRoute,
    finish:endRoute,pause,resume,toggle,isPlaying:()=>playing})
}
new ResizeObserver(resize).observe(map)
move(0,true);requestAnimationFrame(raf)
if(embedded){
  $('now').tabIndex=-1
  $('viewer').title='拖动旋转 · 滚轮缩放 · 双击切换全局和跟随'
  choose('all')
  // The host owns this optional clock. Recording uses a different controller
  // and the standalone route menu is never constructed for this viewport.
  let study=null
  A.dataset.route=-1;A.dataset.phase=0
  window.addEventListener('message',e=>{
    if(e.source!==parent||e.data?.type!=='flight-tick')return
    const {at,expanded,reset,route,phase,detail}=e.data
    if(!Number.isInteger(at)||typeof expanded!=='boolean'||at<0||at>last+(expanded?EXTRA:0))return
    const index=gl&&Number.isInteger(route)&&route>=0&&route<5?route:-1
    const fraction=index>=0&&Number.isFinite(phase)?clamp(phase,0,1):0
    if(study?.active && index<0){study.close();routes=null;dirty=true}
    fillIce=expanded
    holding=fillIce&&at>HOLD&&at<=HOLD+EXTRA
    subframe=holding?at-HOLD:0
    if(!study?.active||viewFrame!==at||f!==toFilm(at))move(toFilm(at))
    if(index>=0){
      if(!study)study=inlineStudy({sets,pts,keys:q,actor:camActor,gl,mainControls:ctl})
      routes=study
      study.show(index,fraction,reset)
      study.draw()
    }else{
      // Cover shortcuts may request a single local framing. Ordinary
      // subsequent ticks leave the viewer's orbit, panning and zoom alone.
      if(reset||detail===true){
        cancelAnimationFrame(sectionAnim);sectionAmount=1
        cutaway=true;$('section').setAttribute('aria-pressed','true')
        choose(e.data.pilot===true?'follow':detail===true?'local':'all')
      }
      draw()
    }
    A.dataset.at=at
    A.dataset.frame=f
    A.dataset.sub=subframe
    A.dataset.route=index
    A.dataset.phase=fraction
  })
  parent.postMessage({type:'flight-ready',ok:Boolean(gl)},'*')
}
let initial=new URLSearchParams([...new URLSearchParams(location.hash.slice(1)),...new URLSearchParams(location.search)])
if(!embedded&&initial.get('slow')==='1')playRate(.25)
if(routes&&initial.get('routes')==='1'&&!routes.enabled)$('routeAuto').click()
if(initial.has('frame'))jump(clamp(Math.round(Number(initial.get('frame'))||0),0,last))
let startMode=initial.get('view')
choose(['all','local','follow','eye'].includes(startMode)?startMode:initial.get('hand')==='1'?'local':'all')
if(initial.get('hand')==='1'&&canInspectHand())$('hand').click()
if(!embedded&&initial.has('sub')){
  const part=clamp(Math.round(Number(initial.get('sub'))||0),0,EXTRA)
  if(f===HOLD&&part>0)seekView(HOLD+(fillIce?part:Math.round(part*6/EXTRA)))
  else if(routes?.enabled&&s<5&&f===sets[s].e-1&&part>0){
    routes.open(s,true)
    const t=$('routeSlide')
    t.value=Math.round(3600*clamp((part-1)/([86,87,86,86,87][s]-1),0,1))
    t.oninput()
    playUI()
  }
}
if(initial.has('play')&&initial.get('play')!=='0'){if(movie.readyState>=3)resume();else movie.addEventListener('canplay',()=>{if(!playing)resume()},{once:true})}

