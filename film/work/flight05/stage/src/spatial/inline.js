// Externally driven cutaway for the review's white-model viewport. No movie,
// autonomous timer or transport is attached to this component.
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {tabletop,flyer} from './routes.js'

const V=T.Vector3
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v))
const level=m=>m>=1000?(m/1000).toFixed(m>=10000?1:2)+' km':m.toFixed(1)+' m'

export function inlineStudy({sets,pts,keys,actor,gl,mainControls}){
  const canvas=gl.domElement
  const savedTitle=canvas.title
  const stage=document.createElement('section')
  stage.id='inlineStudy'
  stage.hidden=true
  stage.innerHTML='<div id="studyTitle"><b>推演</b><strong></strong></div><span class="endpoint"></span><span class="endpoint"></span>'
  canvas.parentElement.append(stage)
  const labels=[...stage.querySelectorAll('.endpoint')]
  const terrain=new T.Scene(),person=new T.Scene(),model=flyer(actor)
  for(const scene of [terrain,person]){
    scene.add(new T.HemisphereLight(0xf7fbff,0xb4c2ca,1.45))
    const sun=new T.DirectionalLight(0xfffbf0,1.82)
    sun.position.set(-14,13,3);scene.add(sun)
    const key=new T.DirectionalLight(0xd9f1ff,.55)
    key.position.set(5,3,-6);scene.add(key)
  }
  person.add(model.rig)
  const camera=new T.PerspectiveCamera(32,1,.03,140)
  let controls=null,restore=true,current=null,index=-1,phase=-1
  let width=0,height=0,custom=false,preset='3d',dirty=false
  function invalidate(){dirty=true}
  function close(){
    if(!current)return
    controls.dispose();controls=null
    canvas.style.touchAction='none'
    mainControls.enabled=restore
    terrain.remove(current.root);current.dispose()
    current=null;index=-1;phase=-1
    canvas.title=savedTitle
    document.body.classList.remove('inlineStudy')
    stage.hidden=true
  }
  function show(i,value,reset){
    if(i!==index){
      close()
      index=i
      current=tabletop(index,sets,pts,keys)
      terrain.add(current.root)
      restore=mainControls.enabled
      mainControls.enabled=false
      controls=new OrbitControls(camera,canvas)
      controls.minPolarAngle=.02;controls.maxPolarAngle=Math.PI*.58
      controls.rotateSpeed=.72;controls.zoomSpeed=1.08
      controls.minDistance=1.25;controls.maxDistance=99
      controls.addEventListener('start',()=>custom=true)
      controls.addEventListener('change',invalidate)
      document.body.classList.add('inlineStudy')
      canvas.title='跨场推演 · 拖动旋转，滚轮缩放，双击复位'
      stage.hidden=false
      stage.querySelector('strong').textContent=current.title
      stage.querySelector('b').textContent=i===4?'比例变化':'推演'
      for(const [j,part] of [current.out,current.enter].entries()){
        labels[j].innerHTML='<b>F'+part.frame+'</b><i>'+level(part.height)+'</i>'
      }
      stage.setAttribute('aria-label','跨场推演 '+current.title+'，从 F'+current.out.frame+' 到 F'+current.enter.frame)
      reset=true
    }
    if(reset){width=0;custom=false;preset='3d';dirty=true}
    if(phase!==value){
      phase=value
      current.flown.geometry.instanceCount=Math.floor(phase*180)
      dirty=true
    }
  }
  function fit(which='3d'){
    if(!current||!width||!height)return
    custom=false;preset=which
    const view=which==='top'?new V(0,1,.016):which==='side'?new V(0,.015,1):
      new V((width<330?.33:.23)*(index===0?1:-1),index>=3?.38:.49,1)
    view.normalize()
    const right=new V().crossVectors(new V(0,1,0),view).normalize()
    const up=new V().crossVectors(view,right)
    const center=current.box.getCenter(new V())
    const size=current.box.getSize(new V())
    const half=Math.tan(camera.fov*Math.PI/360)
    // The title bar and axis controls share one row in the small frame.
    const head=Math.min(34,height*.22)
    const vertical=clamp(.934-head/height,.66,.86)
    let distance=1.6
    for(const x of [-.5,.5])for(const y of [-.5,.5])for(const z of [-.5,.5]){
      const p=size.clone().multiply(new V(x,y,z))
      distance=Math.max(distance,p.dot(view)+Math.max(
        Math.abs(p.dot(right))/(half*camera.aspect*.93),Math.abs(p.dot(up))/(half*vertical)))
    }
    center.addScaledVector(up,head/height*distance*half*.82)
    camera.position.copy(center).addScaledVector(view,distance);controls.target.copy(center)
    controls.update();dirty=true
  }
  function zoom(mult){
    const target=controls.target,d=camera.position.distanceTo(target)
    camera.position.sub(target).multiplyScalar(clamp(d*mult,1.25,99)/d).add(target)
    custom=true;controls.update();dirty=true
  }
  function annotate(){
    // Label positions are tied to the real 3D endpoints, with collision checks
    // against both the current figure and the other label.
    const reserved=[]
    const pixel=p=>{
      const q=p.clone().project(camera)
      return [width*(1+q.x)/2,height*(1-q.y)/2,q.z]
    }
    const [cx,cy]=pixel(model.rig.position)
    const pad=clamp(Math.min(width,height)*.06,6,24)
    reserved.push([cx-pad,cy-pad,cx+pad,cy+pad])
    for(const [j,label] of labels.entries()){
      const [x,y,z]=pixel((j?current.enter:current.out).origin)
      label.hidden=false
      const w=label.offsetWidth,h=label.offsetHeight
      let visible=false
      if(Math.abs(z)<1&&x>=0&&x<=width&&y>0&&y<height){
        const offset=clamp(height*.055,6,16)
        const sx=j?1:-1
        for(const [dx,dy] of [[0,-offset-h/2],[0,offset+h/2],
          [sx*(w/2+offset),0],[sx*(w/2-4),-offset-h/2],[sx*(w/2-4),offset+h/2]]){
          const bx=clamp(x+dx-w/2,3,width-w-3),by=y+dy-h/2
          if(by<(height<120?22:34)||by+h>height-2||
              reserved.some(([a,b,c,d])=>bx+w+2>a&&bx<c+2&&by+h>b&&by<d))continue
          label.style.transform='translate('+Math.round(bx)+'px,'+Math.round(by)+'px)'
          reserved.push([bx,by,bx+w,by+h]);visible=true;break
        }
      }
      label.hidden=!visible
    }
  }
  function draw(){
    if(!current||!dirty)return
    const w=stage.clientWidth,h=stage.clientHeight
    if(w<1||h<1)return
    if(w!==width||h!==height){
      width=w;height=h;camera.aspect=w/h;camera.updateProjectionMatrix()
      if(!custom)fit(preset)
    }
    dirty=false
    const scale=2*camera.position.distanceTo(controls.target)*Math.tan(camera.fov*Math.PI/360)/height
    model.pose(current.arc,phase,scale*clamp(Math.min(width,height)*.063,7,28))
    gl.autoClear=true;gl.render(terrain,camera)
    gl.autoClear=false;gl.clearDepth();gl.render(person,camera);gl.autoClear=true
    annotate()
  }
  return {show,close,fit,zoom,invalidate,draw,get active(){return !!current}}
}
