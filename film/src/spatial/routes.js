// Standalone study of the five missing intervals between sets.
// This view never edits a keyed sample or a movie timestamp.
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {Line2} from 'three/addons/lines/Line2.js'
import {LineMaterial} from 'three/addons/lines/LineMaterial.js'
import {LineGeometry} from 'three/addons/lines/LineGeometry.js'

const V=T.Vector3, $=id=>document.getElementById(id), clamp=(v,a=0,b=1)=>Math.max(a,Math.min(v,b))
const num=i=>String(i+1).padStart(2,'0')
const duration=3600
// Each pair has an independent layout and an artist's choice of bank/clearance.
// These dimensions are purely for composition (no implicit distance estimate).
const cuts=[
  ['越峰','草原','沿山脊末段的俯冲方向下降，接上草原上空的降高轨迹。',1.58,-.52,-.68,1.34,1.08,1.22,1.02,23,46],
  ['草原','海岸','离开低空，向侧方爬升，在海崖前重新放平。',-.44,.95,.87,1.53,1.38,1.10,.97,67,35],
  ['海面','峡谷','先顺海面抬头，再转入谷口，沿峡谷内的下倾方向俯冲。',-.57,.31,-.79,1.39,1.51,1.14,1.07,42,48],
  ['峡谷','云顶','延续峡谷出口的陡升，穿过云层，转向近乎垂直的上升段。',-1.58,1.87,.57,1.98,1.56,1.13,.82,41,36],
  ['云顶','近地轨道','沿云顶的上升方向继续拔高，再顺轨道段开头的方向转平。',-1.42,1.62,-.93,2.07,1.74,.48,1.04,27,45]
]
const svg='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M2.5 17h3c5 0 5-10 10-10h5m-3.6-3.5L21 7l-4.1 3.6"/><circle cx="4.5" cy="7" r="2"/><circle cx="19.5" cy="17" r="2"/></svg>'
const alt=y=>(y>=1000?(y/1000).toFixed(y>50000?1:2)+' km':y.toFixed(1)+' m')

function ui(sets,icon){
  $('about').insertAdjacentHTML('beforebegin','<button id="routes" title="五处跨场推演" aria-haspopup="dialog">'+svg+'跨场</button>')
  const rows=cuts.map(([a,b],i)=>{
    const at=sets[i].e
    return '<button data-crossing="'+i+'" class="routeRow"><em>'+num(i)+'</em><strong>'+a+' <i>'+icon('forward')+'</i> '+b+'</strong><span>F'+(at-1)+' → '+at+'</span><i>'+icon('play')+'</i></button>'
  }).join('')
  document.body.insertAdjacentHTML('beforeend',
    '<dialog id="routeMenu" aria-labelledby="routesTitle">'+
      '<button class="close" aria-label="关闭" id="routeClose">'+icon('x')+'</button>'+
      '<small>FIRST FLIGHT　/　02</small><h2 id="routesTitle">跨场推演</h2>'+
      '<p>点选一处，单独看白模如何从上一场飞到下一场。原片没有交代两地之间的距离，青色路线只是一种可能，不计入速度和里程。</p>'+
      '<div class="routeList">'+rows+'</div>'+
      '<button id="routeAuto" aria-pressed="false"><i></i><strong>随片推演</strong><span>关</span></button>'+
      '<p class="routeFine">开启后，原片每到切场前暂停 3.6 秒，推演结束自动续播。影片时间轴保持不变。</p>'+
    '</dialog>')
  $('map').insertAdjacentHTML('beforeend',
    '<section id="routeView" aria-label="跨场推演" hidden>'+
      '<div id="routeTop"><div><button id="routeChoice" title="选择跨场推演"><em></em><strong></strong>'+icon('down')+'</button><button id="routeLeave" title="结束推演，停在原片末帧" aria-label="关闭推演">'+icon('x')+'</button></div>'+
      '<p id="routeNote">标注为场内高度。青线距离未知，不计速度和里程。</p></div>'+
      '<div id="routeOut" class="routeMarker"></div><div id="routeIn" class="routeMarker"></div>'+
      '<div id="routeControls">'+
        '<div><button id="routePause"></button><span id="routeTime"></span><input type="range" min="0" max="3600" step="1" value="0" id="routeSlide" aria-label="推演进度">'+
        '<button id="routeSkip" title="结束推演，从下一场首帧续播">接回原片'+icon('next')+'</button></div>'+
      '</div>'+
    '</section>')
}

// Miniatures are clones of the existing maquettes and share the terrain buffers.
// Translate each end into its own frame BEFORE arranging it on the study table.
export function tabletop(i,sets,pts,keys){
  const root=new T.Group(),owned=[],materials=[]
  const [a,b,description,y0,y1,bend,leave,arrive,scaleA,scaleB,lead,tail]=cuts[i]
  const A=new V(-2.04,y0,-.27*bend),B=new V(2.04,y1,.27*bend)
  function stroke(samples,color,width,dash=false,layer=5){
    let g=new LineGeometry()
    g.setPositions(samples.flatMap(p=>[p.x,p.y,p.z]))
    let m=new LineMaterial({color,linewidth:width,depthWrite:false,depthTest:false,transparent:true,dashed:dash,dashSize:.106,gapSize:.068})
    let o=new Line2(g,m)
    o.computeLineDistances();o.renderOrder=layer
    owned.push(g);materials.push(m);root.add(o)
    return o
  }
  function place(n,origin,exiting,factor,context){
    const s=sets[n], end=exiting?s.e-1:s.f
    const axis=new T.Group(), mini=new T.Group()
    const gain=(4.04/s.w)*factor
    // In the display the independent local +Z axes point roughly to the right.
    // Only a small schematic heading change is introduced at either side.
    const yaw=(exiting?-.114:.128)*bend
    axis.scale.setScalar(gain);axis.rotation.y=yaw
    axis.position.copy(origin)
    mini.position.copy(pts[end]).negate()
    const terrain=s.group.clone(false)
    terrain.visible=true
    for(const part of s.terrainParts||s.group.children){
      // The cutaway display already has the full foreground. Extra distant
      // terrain for an eye-level camera would spill into adjacent locations.
      if(part===s.shipShell||part===s.cut||s.doors?.includes(part)||s.open.includes(part))continue
      const copy=part.clone()
      copy.visible=true
      terrain.add(copy)
    }
    mini.add(terrain)
    for(const base of s.base){
      const copy=base.clone();copy.visible=true;mini.add(copy)
    }
    if(s.arcs)for(const arc of s.arcs){
      const copy=arc.clone();copy.visible=true;mini.add(copy)
    }
    root.add(axis);axis.add(mini)
    const transform=k=>pts[k].clone().sub(pts[end]).multiplyScalar(gain).applyAxisAngle(new V(0,1,0),yaw).add(origin)
    let samples=[]
    const start=exiting?Math.max(s.f,end-context):end,stop=exiting?end:Math.min(end+context,s.e-1)
    for(let j=start;j<=stop;j++)samples.push(transform(j))
    stroke(samples,0xffffff,6,false,2)
    stroke(samples,0xea552a,3.1,false,3)
    const dir=transform(exiting?end:end+2).sub(transform(exiting?end-2:end)).normalize()
    return {dir,frame:end,height:keys[end*24+1],origin,axis,samples}
  }
  const out=place(i,A,true,scaleA,lead),enter=place(i+1,B,false,scaleB,tail)
  // End tangents are taken from actual samples. A quartic lateral offset bends
  // the route without altering either tangent or either destination.
  const cubic=new T.CubicBezierCurve3(A,A.clone().addScaledVector(out.dir,leave),
      B.clone().addScaledVector(enter.dir,-arrive),B)
  const arc=new T.Curve()
  arc.getPoint=(t,target=new V())=>{
    cubic.getPoint(t,target)
    const e=16*t*t*(1-t)*(1-t)
    target.z+=e*bend
    target.y+=e*[.27,.42,.48,.12,.35][i]
    return target
  }
  const path=arc.getSpacedPoints(180)
  stroke(path,0xf7ffff,6.1,false,4)
  stroke(path,0x138894,2.4,true,5)
  const flown=stroke(path,0x027581,3.8,false,6)
  const markGeo=new T.SphereGeometry(.077,18,14)
  const markMat=new T.MeshBasicMaterial({color:0x006977,depthTest:false,transparent:true})
  owned.push(markGeo);materials.push(markMat)
  for(const p of [A,B]){
    const point=new T.Mesh(markGeo,markMat)
    point.position.copy(p);point.renderOrder=8;root.add(point)
  }
  const box=new T.Box3().setFromPoints([...path,...out.samples,...enter.samples])
  for(const item of [out,enter]){
    const m=item.axis
    const s=sets[item===out?i:i+1]
    m.updateMatrixWorld()
    // Fit only the physical terrain and the short observed runs, excluding
    // distant points on the same track (especially the upper end of orbit).
    const bb=new T.Box3().setFromPoints([s.wpos(s.xl,s.bottom,s.zl),
       s.wpos(s.xr,[900,40,150,170,2160,0][s.i],s.zr)])
    bb.translate(m.children[0].position).applyMatrix4(m.matrixWorld)
    box.union(bb)
  }
  return {root,box,out,enter,arc,flown,title:a+' → '+b,description,
    dispose(){for(const item of [...owned,...materials])item.dispose()}}
}

// A separate articulated copy leaves the original flight animation untouched.
export function flyer(actor){
  const rig=actor.rig.clone()
  const find=o=>{
    if(o===actor.rig)return rig
    return find(o.parent).children[o.parent.children.indexOf(o)]
  }
  const body=find(actor.body),bones=actor.bones.map(b=>({...b,arm:find(b.arm),leg:find(b.leg),shin:find(b.shin)}))
  const tails=actor.tails.map(find)
  find(actor.head).rotation.set(0,0,1.15)
  actor.bones.forEach(b=>{
    find(b.elbow).rotation.z=.14
    find(b.foot).rotation.z=-1.12
  })
  rig.visible=true
  find(actor.cloak).rotation.z=-.056
  return {rig,pose(path,u,scale){
    const p=path.getPointAt(u),t=path.getTangentAt(u)
    const L=path.getTangentAt(clamp(u-.04)),R=path.getTangentAt(clamp(u+.04))
    const roll=clamp(2.5*(L.z*R.x-R.z*L.x),-.55,.55)
    rig.position.copy(p);rig.scale.setScalar(scale)
    rig.rotation.set(0,-Math.atan2(t.z,t.x),0,'YXZ')
    body.rotation.set(roll,0,Math.asin(clamp(t.y,-1,1))-Math.PI*.5,'ZYX')
    for(let b of bones){
      b.arm.rotation.set(-b.side*.27,0,2.99+(b.side>0?-.24:0))
      b.leg.rotation.z=b.side*.065;b.shin.rotation.z=-.064
    }
    tails.forEach((b,j)=>b.rotation.z=(j===0?-.126:.052)+.125*Math.sin(19*u-j*.85))
    actor.drape(tails)
  }}
}

export function createRoutes({sets,pts,keys,actor,gl,mainControls,icon,start,finish,pause,resume,toggle,isPlaying}){
  ui(sets,icon)
  const button=$('routes'),menu=$('routeMenu'),view=$('routeView'),slide=$('routeSlide')
  const camera=new T.PerspectiveCamera(32,1,.03,140)
  const world=new T.Scene(),figure=new T.Scene(),pilot=flyer(actor)
  for(const dest of [world,figure]){
    dest.add(new T.HemisphereLight(0xf7fbff,0xb4c2ca,1.45))
    let sun=new T.DirectionalLight(0xfffbf0,1.82);sun.position.set(-14,13,3);dest.add(sun)
    let bounce=new T.DirectionalLight(0xd9f1ff,.55);bounce.position.set(5,3,-6);dest.add(bounce)
  }
  figure.add(pilot.rig)
  let route=null,index=0,auto=false,enabled=false,controls=null,wasControlled=false,menuPlaying=false
  let pos=0,clock=0,needsDraw=false,width=1,height=1,preset='3d',scrubbing=false
  const markers=[$('routeOut'),$('routeIn')]
  function placeLabels(){
    const blocked=[]
    for(const [j,marker] of markers.entries()){
      const p=(j?route.enter:route.out).origin.clone().project(camera)
      const x=width*(1+p.x)/2,y=height*(1-p.y)/2
      marker.hidden=false
      const w=marker.offsetWidth,h=marker.offsetHeight
      // Prefer an offset on the outer edge, never cover the travelling figure.
      const shift=10+(width<520?12:18)
      let placed=false
      if(Math.abs(p.z)<1&&x>=0&&x<=width){
        for(const dy of [-h-shift,shift]){
          const bx=clamp(x-w/2,6,width-w-6),by=y+dy
          if(by<(height<275?38:68)||by+h>height-(height<275?43:65)||bx+w>width-47&&by<236||
            blocked.some(([a,b,c,d])=>bx+w+6>a&&bx<c+6&&by+h>b&&by<d))continue
          marker.style.transform='translate('+Math.round(bx)+'px,'+Math.round(by)+'px)'
          blocked.push([bx,by,bx+w,by+h]);placed=true;break
        }
      }
      marker.hidden=!placed
    }
  }
  function fit(view='3d'){
    if(!route)return
    preset=view
    let mobile=width<485,dir=view==='side'?new V(0,.025,1):
      view==='top'?new V(0,1,.018):new V((mobile?.42:.23)*(index===0?1:-1),index>=3?.38:.49,1)
    dir.normalize()
    const right=new V().crossVectors(new V(0,1,0),dir).normalize()
    const up=new V().crossVectors(dir,right)
    const center=route.box.getCenter(new V()),dims=route.box.getSize(new V())
    let d=2,half=Math.tan(camera.fov*Math.PI/360)
    for(const x of [-.5,.5])for(const y of [-.5,.5])for(const z of [-.5,.5]){
      const p=dims.clone().multiply(new V(x,y,z))
      d=Math.max(d,p.dot(dir)+Math.max(Math.abs(p.dot(right))/(camera.aspect*half*.907),
                                      Math.abs(p.dot(up))/(half*(height<300?.65:.806))))
    }
    if(width>380)center.addScaledVector(right,.028*half*d*camera.aspect)
    camera.position.copy(center).addScaledVector(dir,d);controls.target.copy(center)
    controls.update();needsDraw=true
  }
  function seek(v){
    if(!route)return
    pos=clamp(v,0,duration)
    slide.value=Math.round(pos)
    $('routeTime').textContent=(pos/1000).toFixed(1)+' / 3.6 s'
    slide.style.setProperty('--amount',(pos/duration*100)+'%')
    route.flown.geometry.instanceCount=Math.floor(180*pos/duration)
    view.dataset.progress=Math.round(pos)
    needsDraw=true
  }
  function close(){
    if(!route)return
    controls.dispose();controls=null;mainControls.enabled=wasControlled
    world.remove(route.root);route.dispose();route=null
    document.body.classList.remove('studying')
    view.hidden=true
    $('linkedText').textContent='同步'
    button.dataset.active=enabled?'true':'false'
  }
  function open(i,continuing){
    close()
    auto=continuing;index=i
    route=tabletop(i,sets,pts,keys)
    world.add(route.root)
    wasControlled=mainControls.enabled;mainControls.enabled=false
    controls=new OrbitControls(camera,gl.domElement)
    controls.rotateSpeed=.74;controls.zoomSpeed=1.12;controls.minPolarAngle=.02;controls.maxPolarAngle=Math.PI*.58
    controls.minDistance=1.5;controls.maxDistance=95
    controls.addEventListener('start',()=>preset='custom')
    controls.addEventListener('change',()=>needsDraw=true)
    document.body.classList.add('studying');view.hidden=false;view.dataset.index=i
    $('routeChoice').querySelector('em').textContent='推演 '+num(i)+' / 05'
    $('routeChoice').querySelector('strong').textContent=route.title
    for(const [j,part] of [route.out,route.enter].entries()){
      const marker=markers[j]
      marker.innerHTML='<b>F'+part.frame+'</b> '+alt(part.height)
    }
    $('routeSkip').innerHTML=(auto?'跳过':'接回原片')+icon('next')
    button.dataset.active='true'
    seek(0);preset='3d';width=0;clock=0
  }
  function sync(){
    if(!route)return
    const active=isPlaying()
    if(active&&pos>=duration)seek(0)
    clock=0
    $('routePause').innerHTML=icon(active?'pause':'play')
    $('routePause').title=active?'暂停推演':pos>=duration?'重播推演':'继续推演'
    $('routePause').setAttribute('aria-label',$('routePause').title)
  }
  function draw(now){
    if(!route)return
    if(isPlaying()){
      if(clock)seek(pos+Math.max(0,now-clock))
      clock=now
      if(pos>=duration){
        if(auto){finish(true);return}
        pause()
      }
    }
    // The film clock remains at the departure sample while the study advances.
    $('linkedText').textContent='原片停帧'
    $('shotDesc').textContent=route.description
    $('shot').textContent='独立推演 · F'+route.out.frame+' → '+route.enter.frame
    const w=view.clientWidth,h=view.clientHeight
    if(width!==w||height!==h){
      width=w;height=h
      camera.aspect=width/Math.max(1,height);camera.updateProjectionMatrix()
      if(preset!=='custom')fit(preset)
      needsDraw=true
    }
    if(!needsDraw)return
    needsDraw=false
    const scale=camera.position.distanceTo(controls.target)*2*Math.tan(camera.fov*Math.PI/360)/Math.max(1,height)
    const size=clamp(Math.min(width,height)*.053,14,33)*scale
    pilot.pose(route.arc,pos/duration,size)
    gl.autoClear=true;gl.render(world,camera)
    gl.autoClear=false;gl.clearDepth();gl.render(figure,camera);gl.autoClear=true
    placeLabels()
  }
  function showMenu(){
    if(menu.open)return
    menuPlaying=isPlaying();pause()
    menu.showModal()
  }
  function dismissMenu(){
    menu.close()
    if(menuPlaying)resume()
    menuPlaying=false
  }
  for(const row of menu.querySelectorAll('[data-crossing]')){
    row.onclick=()=>{
      menuPlaying=false;menu.close();start(+row.dataset.crossing,false)
    }
  }
  button.onclick=$('routeChoice').onclick=showMenu
  menu.addEventListener('cancel',e=>{e.preventDefault();dismissMenu()})
  menu.addEventListener('click',e=>{
    if(e.target!==menu)return
    const r=menu.getBoundingClientRect()
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dismissMenu()
  })
  $('routeClose').onclick=dismissMenu
  $('routeAuto').onclick=()=>{
    enabled=!enabled
    $('routeAuto').setAttribute('aria-pressed',String(enabled))
    $('routeAuto').querySelector('span').textContent=enabled?'开':'关'
    button.dataset.active=enabled||route?'true':'false'
    button.title='跨场推演 · 随片推演'+(enabled?'已开启':'已关闭')
    if(route&&auto&&!enabled)auto=false
  }
  $('routeLeave').onclick=()=>finish(false)
  $('routeSkip').onclick=()=>finish(true)
  $('routePause').onclick=toggle
  slide.onpointerdown=e=>{scrubbing=isPlaying();pause();slide.setPointerCapture(e.pointerId)}
  slide.oninput=()=>{if(isPlaying())pause();seek(+slide.value)}
  slide.onlostpointercapture=()=>{if(scrubbing&&route&&pos<duration)resume();scrubbing=false}
  return {
    get active(){return route!==null},
    get enabled(){return enabled},
    get menu(){return menu.open},
    get atEnd(){return pos>=duration},
    get next(){return sets[index].e},
    open,close,draw,sync,fit,invalidate(){needsDraw=true},
    step(direction){pause();seek(pos+direction*50);sync()},
    zoom(mult){
      let d=camera.position.distanceTo(controls.target)
      camera.position.sub(controls.target).multiplyScalar(clamp(d*mult,1.5,95)/d).add(controls.target)
      preset='custom';controls.update();needsDraw=true
    }
  }
}
