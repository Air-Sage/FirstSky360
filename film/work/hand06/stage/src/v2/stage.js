import {contactSection} from './stage_ice.js'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
import {detailedSuit} from '../spatial/performer.js'
const $=id=>document.getElementById(id),mount=$('stage')
const decode=(s,type=Float32Array)=>{
 const src=Uint8Array.fromBase64?Uint8Array.fromBase64(s):Uint8Array.from(atob(s),c=>c.charCodeAt(0))
 return new type(src.buffer)
}
const scene=new T.Scene(),cam=new T.PerspectiveCamera(35,1,.014,60)
const r=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:false,powerPreference:'high-performance'})
r.setPixelRatio(Math.min(window.devicePixelRatio||1,2));r.outputColorSpace=T.SRGBColorSpace
r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.08
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
mount.appendChild(r.domElement)
const controls=new OrbitControls(cam,r.domElement)
controls.enableDamping=true;controls.dampingFactor=.14
controls.target.set(0,-.73,0);cam.position.set(3.34,-.36,.24);controls.update()
controls.minDistance=.25;controls.maxDistance=8;controls.autoRotateSpeed=1.45
let dirty=true
const refresh=()=>dirty=true
controls.addEventListener('change',refresh)
const pm=new T.PMREMGenerator(r),env=new RoomEnvironment()
scene.environment=pm.fromScene(env,.053).texture
scene.environmentIntensity=.23;env.dispose();pm.dispose()
const amb=new T.HemisphereLight(0xeef5fc,0xe1d3c1,1.22);scene.add(amb)
function light(col,amount,x,y,z){
 let a=new T.DirectionalLight(col,amount);a.position.set(x,y,z);scene.add(a);return a
}
let sun=light(0xfff2da,2.51,3.9,4.5,2.6)
sun.castShadow=true;sun.shadow.normalBias=.0026;sun.shadow.bias=-.00019;sun.shadow.mapSize.set(1536,1536)
Object.assign(sun.shadow.camera,{left:-2.45,right:2.45,bottom:-2.55,top:2.55,near:.3,far:14});sun.shadow.camera.updateProjectionMatrix()
light(0xd4ebff,2.35,-3,2.6,-2.4);light(0xe4f1ff,.42,2.5,.7,-4)
const skin=detailedSuit({T,scene,actors:scene,data:capture,decode,refresh})
for(const id of ['jersey','leg','sleeve','boot'])skin.materials[id].roughness+=.086
const white=new T.MeshStandardMaterial({color:0xdadad7,roughness:.8,metalness:.01,side:T.DoubleSide})
const plane=new T.Mesh(new T.PlaneGeometry(18,18),new T.ShadowMaterial({color:0x294353,opacity:.165,transparent:true}))
plane.rotation.x=-Math.PI/2;plane.receiveShadow=true;scene.add(plane)
const ground=new T.GridHelper(16,80,0x61879d,0x4f8093)
ground.material.transparent=true;ground.material.opacity=.071;ground.material.depthWrite=false;scene.add(ground)
const section=contactSection({T,scene,data:capture.ice,decode,refresh})
let showIce=true
let list=capture.poses,cur=-1,f=0,played=0,run=false,loop=false,lightMode=false,speed=.5
const pad=n=>('0000'+n).slice(-4)
const nameOf=n=>'F '+pad(n)
let together=false,startFrame=0,lastFrame=4880,hasAudio=true,freePlay=false,generation=0,sectionIndex=-1,rewind=false
const film=$('original'),fps=24000/1001,ref=$('ref')
const filmURL=URL.createObjectURL(new Blob([decode(capture.original,Uint8Array)],{type:'video/mp4'}))
capture.original=null
film.src=filmURL;film.preload='auto'
window.addEventListener('pagehide',e=>{if(!e.persisted)URL.revokeObjectURL(filmURL)})
const atFrame=n=>(n+.18)/fps
function seekFilm(n){
  if(!hasAudio)return
  if(Math.abs(film.currentTime-atFrame(n))>.004)film.currentTime=atFrame(n)
}
function setSpeed(v){
  speed=v;film.playbackRate=v
  $('speed').textContent=(speed===.25?'¼':speed===.5?'½':String(speed))+'×'
}
function receive(){
  // While paused on a marked pose, always prefer its exact source still.
  // A seek completion may precede the compositor's first updated video frame.
  const n=Math.floor(f+.00001)
  if(!run&&capture.film[n]){
    if($('photo').src!==capture.film[n])$('photo').src=capture.film[n]
    ref.removeAttribute('data-live')
    return
  }
  if(film.readyState>=2&&!film.seeking&&hasAudio)ref.setAttribute('data-live','')
}
for(let ev of ['seeked','loadeddata','playing'])film.addEventListener(ev,receive)
film.addEventListener('loadedmetadata',()=>{if(!run)seekFilm(Math.round(f))})
document.addEventListener('visibilitychange',()=>{if(document.hidden&&run)play(false)})
function lost(){
 hasAudio=false;freePlay=true;ref.removeAttribute('data-live')
 $('voice').textContent='定格';$('voice').disabled=true
 $('still').textContent='原片参考 '+nameOf(list[cur][0]);played=performance.now()
}
film.addEventListener('error',lost)
$('voice').onclick=()=>{
 film.muted=!film.muted
 $('voice').setAttribute('aria-pressed',!film.muted)
 $('voice').textContent=film.muted?'原声关':'原声开'
}
const notes=[
  [1977,12,'触雪滑行','冲击的余势带着身体滑向雪沿。雪雾挡住了落点，这段轨迹为推演。'],
  [1995,12,'贴坡减速','双手顺着斜面卸力，身体贴着坡面滑到雪沿下。'],
  [2016,12,'贴沿缓气','滑动已停，离平坦雪沿约 43 厘米。在原处缓一口气。'],
  [2047,12,'抬眼看沿','视线落在近处的雪沿，左掌和双脚留在原位。'],
  [2058,13,'伸手探沿','右手从身前抬起，指尖在第 2084 帧露出雪沿。'],
  [2107,14,'右手扣沿','右手扣稳，右脚仍踩在滑停时的支点上。'],
  [2158,15,'屈肘上拉','右脚蹬住斜坡，左膝顺势收起。右肩抬高，视线越过雪沿。'],
  [2208,16,'左手找支点','右手继续承重，左手向前伸出，分开五指。'],
  [2232,17,'双掌撑起','掌根压住雪沿，肩膀前移，左膝接替手臂承重。'],
  [2268,18,'双膝承重','后膝跟上，双手逐渐卸力，再抬起胸口。'],
  [2281,18,'跪直抬眼','上身直起，短暂停稳，目光回到远处。'],
  [2295,19,'提膝站起','重心留在左膝，右膝从外侧抬起，靴尖越过雪沿。'],
  [2312,20,'前脚落稳','右靴踏实，重心前移，左膝离开雪面。'],
  [2325,21,'后脚跟进','左臂向前摆，稳住重心。左脚从右腿后方跟上，披风随之扬起。'],
  [2345,21,'伸展起身','左脚在右脚前方落下，双臂放松。'],
  [2355,22,'站稳望远','伸直双腿，抬眼望向山谷。']
]
function showNote(n){
 let j=notes.length-1
 while(j>0&&notes[j][0]>n)j--
 if(j===sectionIndex)return
 sectionIndex=j
 let [,i,title,desc]=notes[j]
 cur=i;$('title').textContent=title;$('text').textContent=desc;$('photo').src=capture.film[list[i][0]]
 $('label').textContent='起身 '+String(j+1).padStart(2,'0')+' / '+notes.length
 $('subtitle').textContent='起身  ·  '+title
 mark(i)
}
function mark(i){
 for(let j=0;j<buttons.length;j++)buttons[j].setAttribute('aria-pressed',j===i)
 const item=buttons[i],box=$('poses')
 if(item&&box.clientHeight>0){
   const lo=item.getBoundingClientRect(),hi=box.getBoundingClientRect()
   if(lo.top<hi.top||lo.bottom>hi.bottom)box.scrollTop+=lo.top-hi.top-(hi.height-lo.height)*.5
 }
}
function range(start,end){
 startFrame=start;lastFrame=end
 $('segment').textContent=nameOf(start)+' – '+pad(end)
 $('time').min=start;$('time').max=end
}

let detail=false
const handNow=new T.Vector3(),handLast=new T.Vector3(),handShift=new T.Vector3()
const beats=[[2991,'垂手'],[3015,'收指'],[3025,'握紧'],[3030,'触雪'],[3040,'压稳'],[3224,'蓄力'],[3230,'离地']]
const framesForFist=list.findIndex(a=>a[0]===3040)
const markLink=()=>history.replaceState({},'','#'+(detail?'fist&':together?'climb&':'')+'frame='+Math.floor(f))
function followHand(){
  const {st,n}=skin.handRanges[1],p=skin.body.geometry.attributes.position.array
  let x=0,y=0,z=0
  for(let j=3*st;j<3*(st+n);j+=3){x+=p[j];y+=p[j+1];z+=p[j+2]}
  handNow.set(x/n,y/n+.031,z/n).applyMatrix4(skin.rig.matrix).add(skin.model.position)
  handShift.subVectors(handNow,handLast)
  controls.target.add(handShift);cam.position.add(handShift)
  handLast.copy(handNow)
}
function detailMode(on){
  detail=on
  $('fist').setAttribute('aria-pressed',on)
  $('beats').hidden=!on
  $('fist').title=on?'回到全身，保留当前帧':'从右后方跟随右拳，查看落拳和离地'
}
function reviewHand(key=3040,replace=false){
  if(cur!==framesForFist||together)select(framesForFist,false,key)
  else play(false)
  detailMode(true);handLast.copy(controls.target)
  range(2975,3233)
  chooseFrame(key);reframe()
  rewind=key===3040
  if(replace)markLink()
}
for(const [key,label] of beats){
  const b=document.createElement('button')
  b.type='button';b.innerHTML=label+'<small>'+nameOf(key)+'</small>'
  b.title=label+' · '+nameOf(key)
  b.onclick=()=>{play(false);rewind=false;chooseFrame(key);markLink()}
  $('beats').append(b)
}
const chooseFrame=(val)=>{
 let a=list[cur]
 f=Math.max(startFrame,Math.min(lastFrame,Number.isFinite(val)?val:startFrame))
 let n=Math.floor(f+.00001)
 $('time').value=n;$('frame').textContent=nameOf(n)
 $('time').setAttribute('aria-valuetext',nameOf(n))
 if(together)showNote(n)
 if(hasAudio)$('still').textContent='原片  '+nameOf(n)
 if(!run){seekFilm(n);receive()}
 else if(hasAudio&&!ref.hasAttribute('data-live'))receive()
 const eye=section.solve(f,a[0],showIce,together)
 skin({f,eye})
 if(section.root.visible||section.bed.visible)section.shade(skin,f)
 $('fist').hidden=together||(a[0]!==3040&&a[0]!==3233)
 if(detail){
   followHand()
   let index=0
   while(index<beats.length-1&&beats[index+1][0]<=n)index++
   for(const [i,b] of Array.from($('beats').children).entries())b.setAttribute('aria-pressed',i===index)
   $('subtitle').textContent='右拳  ·  '+beats[index][1]
 }
 $('ice').hidden=!(n>=1977&&n<=2366)
 const stand=(n<1276||n>1316&&n<1328||n>1372&&n<1386||n>1456&&n<1471||n>2347&&n<=3233)&&!section.root.visible
 plane.visible=ground.visible=stand
 if(stand)plane.position.y=ground.position.y=section.elevation(f)
 refresh()
}
const buttons=[]
for(const [i,a] of list.entries()){
 let e=document.createElement('button')
 e.type='button'
 e.innerHTML='<small>'+String(i+1).padStart(2,'0')+'</small><span>'+a[3]+'</span><small>'+nameOf(a[0])+'</small>'
 e.onclick=()=>select(i,true)
 $('poses').append(e);buttons.push(e)
}
$('count').textContent=list.length+' 项'
const camdir=new T.Vector3()
function reframe(angle='auto'){
 const a=together?[2200,1977,2364,'','',82,12,4.29]:list[cur]
 let alpha=(angle==='auto'?a[5]:Number(angle))*Math.PI/180
 let beta=(angle==='auto'?a[6]:2)*Math.PI/180
 const b=a[0],p=skin.body.geometry.attributes.position
 const bbox=new T.Box3().setFromBufferAttribute(p).applyMatrix4(skin.rig.matrix).translate(skin.model.position)
 bbox.expandByPoint(camdir.copy(skin.model.position).addScalar(.113))
 bbox.expandByPoint(camdir.copy(skin.model.position).subScalar(.113))
 const isWide=a[7]>=3
 let pivot=controls.target
 pivot.copy(bbox.getCenter(camdir))
 if(!isWide&&b<1150)pivot.set(.018,-.269,0)
 if(b>=1945&&b<1960)pivot.set(-.24,-.16,0)
 if(b>2070&&b<=2107)pivot.set(.055,-.214,0)
 if(b>2107&&b<=2255)pivot.set(-.12,-.365,0)
 if(b===2252)pivot.set(-.299,-.56,0)
 if(b===3040)pivot.set(-.35,-.39,.08)
 if(detail){
   pivot.copy(handNow)
   if(angle==='auto'){alpha=146*Math.PI/180;beta=.157}
   else beta=.147
 }
 const sight=new T.Vector3(Math.cos(alpha)*Math.cos(beta),Math.sin(beta),Math.sin(alpha)*Math.cos(beta))
 let D=a[7]*Math.max(.976,1.1/Math.max(.48,cam.aspect)**.54)
 if(detail)D=.463*Math.max(1,.83/Math.max(.44,cam.aspect))
 else if(together)pivot.set(0,0,0)
 else if(isWide&&b!==2252){
    const horizontal=new T.Vector3().crossVectors(cam.up,sight).normalize()
    const vertical=new T.Vector3().crossVectors(sight,horizontal).normalize()
    const h=Math.tan(cam.fov*Math.PI/360),pt=new T.Vector3()
    const minDist=(v)=>{
       v.sub(pivot)
       return v.dot(sight)+Math.max(Math.abs(v.dot(horizontal))/(.93*h*cam.aspect),Math.abs(v.dot(vertical))/(.885*h))
    }
    let required=0
    for(let k=0;k<p.count;k+=5){
       pt.fromBufferAttribute(p,k).applyMatrix4(skin.rig.matrix).add(skin.model.position)
       required=Math.max(required,minDist(pt))
    }
    for(let i of [-1,1])for(let j of [-1,1])for(let k of [-1,1])
       required=Math.max(required,minDist(pt.set(.107*i,.132*j,.092*k).add(skin.model.position)))
    D=Math.max(D*.92,required)
 }
 controls.autoRotate=false;$('spin').setAttribute('aria-pressed','false')
 cam.position.copy(pivot).addScaledVector(sight,D)
 cam.lookAt(pivot);controls.update()
 for(let b of $('angles').children)b.setAttribute('aria-pressed',b.dataset.a===String(angle))
 refresh()
}
function play(on){
 const seq=++generation
 run=on;played=performance.now();freePlay=!hasAudio
 if(on){
    if(f>=lastFrame-.1||rewind)chooseFrame(startFrame)
    rewind=false
    if(hasAudio){
       film.playbackRate=speed
       seekFilm(Math.floor(f))
       film.play().catch(e=>{
          if(seq!==generation||!run||e.name==='AbortError')return
          if(!film.muted&&e.name==='NotAllowedError'){
             $('voice').click()
             film.play().catch(()=>{if(seq===generation)lost()})
          }else lost()
       })
    }
 }else{
    film.pause()
    if(cur>=0)chooseFrame(Math.min(lastFrame,Math.floor(f+.00001)))
 }
 $('play').textContent=on?'暂停':'播放动作'
}
function select(idx,replace=false,exact=null){
 play(false);detailMode(false);together=false;sectionIndex=-1
 cur=Math.max(0,Math.min(list.length-1,idx))
 const a=list[cur],key=exact===null?a[0]:exact
 $('continuous').setAttribute('aria-pressed','false');$('continuous').textContent='连看起身';$('continuous').title='从触雪滑行连看至站稳，与原片同步'
 mark(cur)
 $('label').textContent='姿势 '+String(cur+1).padStart(2,'0')
 $('title').textContent=a[3];$('text').textContent=a[4];$('photo').src=capture.film[a[0]]
 if(!hasAudio)$('still').textContent='原片参考  '+nameOf(a[0])
 range(Math.min(a[1],key),Math.max(a[2],key))
 $('subtitle').textContent= a[0]>1944&&a[0]<1980?'遮挡姿势推演':a[0]===2016?'贴沿滑停  ·  视点低于沿口约 34 厘米':a[0]>2050&&a[0]<2340?'与坑沿接触的动作':'试飞  /  '+a[3]
 chooseFrame(key);reframe();rewind=key===a[0]
 if(replace)history.replaceState({},'','#frame='+key)
}
function entire(n=1977,autoplay=false){
 play(false);detailMode(false);cur=12;sectionIndex=-1;together=true;rewind=false
 $('continuous').setAttribute('aria-pressed','true');$('continuous').textContent='退出连看';$('continuous').title='切回当前独立姿势'
 range(1977,2364)
 chooseFrame(n);reframe()
 if(autoplay){history.replaceState({},'','#climb&frame='+n);play(true)}
}
function step(d){play(false);rewind=false;chooseFrame(Math.round(f)+d)}
for(let b of $('angles').children)b.onclick=()=>reframe(b.dataset.a)
$('play').onclick=()=>play(!run)
$('next').onclick=()=>step(1);$('prev').onclick=()=>step(-1)
$('time').oninput=e=>{let v=+e.target.value;play(false);rewind=false;chooseFrame(v)}
$('time').onchange=markLink
$('speed').onclick=()=>setSpeed(speed===.5?1:speed===1?.25:.5)
$('reset').onclick=()=>{if(together||detail)reframe();else select(cur)}
$('fist').onclick=()=>{
  if(detail){select(framesForFist,false,Math.floor(f));markLink();rewind=false}
  else reviewHand(Math.max(2975,Math.min(3233,Math.floor(f))),true)
}
$('loop').onclick=()=>{$('loop').setAttribute('aria-pressed',loop=!loop)}
$('continuous').onclick=()=>{if(together){select(cur,true)}else{setSpeed(1);entire(1977,true)}}
$('spin').onclick=()=>{$('spin').setAttribute('aria-pressed',controls.autoRotate=!controls.autoRotate);refresh()}
$('ice').onclick=()=>{$('ice').setAttribute('aria-pressed',showIce=!showIce);chooseFrame(f)}
$('clay').onclick=()=>{
 lightMode=!lightMode
 skin.rig.traverse(mesh=>{if(mesh.isMesh){
    mesh.userData.orig||=mesh.material
    mesh.material=lightMode?white:mesh.userData.orig
 }})
 $('clay').setAttribute('aria-pressed',lightMode);refresh()
}
window.addEventListener('keydown',e=>{
 if(['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)&&!['Space','ArrowUp','ArrowDown'].includes(e.code))return
 if(e.key==='ArrowLeft')step(-1)
 else if(e.key==='ArrowRight')step(1)
 else if(e.key==='ArrowDown')select(cur+1,true)
 else if(e.key==='ArrowUp')select(cur-1,true)
 else if(e.code==='Space')play(!run)
 else return
 e.preventDefault()
})
function fit(){
 const {clientWidth:w,clientHeight:h}=mount
 cam.aspect=w/h;cam.updateProjectionMatrix();r.setSize(w,h)
 if(cur>=0){reframe();mark(cur)}
 refresh()
}
fit()
new ResizeObserver(fit).observe(mount)
function read(){
 const query=new URLSearchParams(location.hash.slice(1)||location.search)
 const linked=query.has('climb')
 const raw=Number(query.get('frame')??(linked?1977:query.has('fist')?3040:2252))
 const n=Number.isFinite(raw)?Math.max(0,Math.min(4880,Math.floor(raw))):2252
 if(linked){setSpeed(1);entire(n);return}
 if(query.has('fist')){reviewHand(Math.min(3233,Math.max(n,2975)));return}
 const nearest=list.reduce((i,x,j)=>{
   const score=a=>Math.abs(a[0]-n)+(n<a[1]||n>a[2]?200:0)
   return score(x)<score(list[i])?j:i
 },0)
 select(nearest,false,n)
}
setSpeed(.5)
read();window.addEventListener('hashchange',read)
$('state').textContent=''
let renderCount=0
function tick(t){
 if(run){
    const next=freePlay?f+Math.max(0,Math.min(.18,(t-played)*.001))*fps*speed:film.currentTime*fps
    played=t
    if(freePlay||!film.seeking&&film.readyState>=2){
      if(next>=lastFrame+1){
         if(loop){chooseFrame(startFrame);seekFilm(startFrame);if(film.paused&&hasAudio)play(true)}
         else{play(false);chooseFrame(lastFrame)}
      }else if(next>=startFrame-.25)chooseFrame(Math.min(lastFrame,next))
    }

 }
 controls.update()
 if(dirty){r.render(scene,cam);renderCount++;dirty=false}
 requestAnimationFrame(tick)
}
requestAnimationFrame(tick)
window.actorStage={select,reframe,chooseFrame,entire,reviewHand,get detail(){return detail},section,film,get running(){return run},get together(){return together},skin,cam,controls,r,scene,get frames(){return renderCount},get f(){return f}}

