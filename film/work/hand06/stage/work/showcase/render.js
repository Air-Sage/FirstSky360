'use strict';
(() => {
const $ = id=>document.getElementById(id), all = q=>[...document.querySelectorAll(q)];
const art=$('hand'), stage=$('stage'), state=$('state'), slider=$('grip');
const pi=Math.PI, rad=d=>d*pi/180, clamp=(v,min=0,max=1)=>Math.max(min,Math.min(max,v));
const mix=(a,b,t)=>a+(b-a)*t, lerp=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t));
const mul=(v,l)=>v.map(x=>x*l), sum=(a,...b)=>b.reduce((u,v)=>u.map((x,i)=>x+v[i]),a);
const norm=v=>mul(v,1/Math.max(1e-7,Math.hypot(...v)));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const vec=(a,b,t)=>sum(mul(a,Math.cos(t)),mul(b,Math.sin(t)));
const icon=(node,id)=>node.querySelector('use').setAttribute('href','#'+id);
const now=()=>performance.now();
const clampZoom=z=>clamp(z,.63,3.2);
const reduceMotion=matchMedia('(prefers-reduced-motion: reduce)');
let gl, models={}, scene, shadow, depthTex, fbo, noiseTexture, depthSide=1536;
let pose=.10, chosen='new', playing=false, phase=0, speed=1, clay=false;
let camera=[-21,15,35], preset='tilt', zoom=1, ox=0, oy=0, travel=null;
let lastT=0, frameId=0, pass=0, ready=false, dynUntil=0, pendingQuality=0;
let pointers=new Map(), pinch=null, lastTap=0, lastXY=[0,0];
const angles={tilt:[-21,15,35],back:[0,0,0],palm:[-180,0,0],flight:[-23,44,46]};
const projectSource=`#version 300 es
precision highp float;
layout(location=0) in vec3 p0;
layout(location=1) in vec4 n0;
layout(location=2) in vec3 p1;
layout(location=3) in vec4 n1;
layout(location=4) in vec3 rest;
layout(location=5) in vec4 attrs;
layout(location=6) in vec2 param;
layout(location=7) in vec3 tint;
uniform float uLerp, uDist;
uniform mat3 uBasis;
uniform vec3 uCentre;
uniform vec2 uHalf, uShift;
uniform mat3 uSun;
out vec3 vP, vRest, vNormal, vAlbedo;
out vec4 vMask;
out vec2 vUV;
out float vAmbient;
void main(){
  vP=mix(p0,p1,uLerp)*.01;
  vec4 normal=mix(n0,n1,uLerp);
  vNormal=normal.xyz/12287.;
  vAmbient=normal.w/2047.;
  vRest=rest;vMask=attrs;vUV=param;vAlbedo=tint;
  // Keep the cropped sleeve from floating in a zoomed-out or end-on view.
  // Only the distal end of the preview sleeve is extended into the backdrop.
  if(attrs.w < -1.5 && rest.y > 253.) {
    float d=(rest.y-253.)/50.;
    vP.z-=d*d*1010.;
    vRest.y+=d*d*1010.;
  }
#ifdef SHADOW
  vec3 coord=transpose(uSun)*(vP-vec3(0.,-12.,55.));
  gl_Position=vec4(coord.xy/182.,-coord.z/426.,1.);
#else
  vec3 c=transpose(uBasis)*(vP-uCentre);
  float z=uDist-c.z;
  const float near=18., far=2100.;
  gl_Position=vec4(c.xy*uDist/uHalf+uShift*z,((far+near)*z-2.*far*near)/(far-near),z);
#endif
}`;
function program(vertexSource,fragmentSource){
  const program=gl.createProgram();
  for (const [mode,source] of [[gl.VERTEX_SHADER,vertexSource],[gl.FRAGMENT_SHADER,fragmentSource]]){
    const shader=gl.createShader(mode);gl.shaderSource(shader,source);gl.compileShader(shader);
    if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program,shader);gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(program));
  const u={program};
  for(let i=0;i<gl.getProgramParameter(program,gl.ACTIVE_UNIFORMS);i++){
    const name=gl.getActiveUniform(program,i).name;u[name]=gl.getUniformLocation(program,name);
  }
  return u;
}
function setup(){
  gl=art.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true,depth:true,preserveDrawingBuffer:false,powerPreference:'low-power'});
  if(!gl)throw new Error('WebGL2 unavailable');
  depthSide=Math.min(depthSide,gl.getParameter(gl.MAX_TEXTURE_SIZE));
  shadow=program(projectSource.replace('precision highp float;','#define SHADOW\nprecision highp float;'),
    '#version 300 es\nprecision highp float;void main(){}');
  scene=program(projectSource,$('materialSource').textContent);
  gl.useProgram(scene.program);
  gl.uniform1i(scene.uShadow,0);gl.uniform1i(scene.uNoise,1);gl.uniform1i(scene.uRaw,2);
  gl.uniform1f(scene.uRes,depthSide);
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  depthTex=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,depthTex);
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,depthSide,depthSide);
  const sampler=(unit,pcf)=>{
    gl.activeTexture(gl.TEXTURE0+unit);
    gl.bindTexture(gl.TEXTURE_2D,depthTex);
    let s=gl.createSampler();
    for(const param of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.samplerParameteri(s,param,gl.CLAMP_TO_EDGE);
    for(const param of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.samplerParameteri(s,param,pcf?gl.LINEAR:gl.NEAREST);
    gl.samplerParameteri(s,gl.TEXTURE_COMPARE_MODE,pcf?gl.COMPARE_REF_TO_TEXTURE:gl.NONE);
    if(pcf)gl.samplerParameteri(s,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
    gl.bindSampler(unit,s);
  };
  sampler(0,true);sampler(2,false);
  fbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,depthTex,0);
  gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw new Error('Cannot create shadow buffer');
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  // Frozen material-space noise. Mip levels suppress crawl when the hand recedes.
  noiseTexture=gl.createTexture();gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_3D,noiseTexture);
  let bytes=new Uint8Array(64*64*64*4),state=2634769;
  for(let i=0;i<bytes.length;i++){state^=state<<13;state^=state>>>17;state^=state<<5;bytes[i]=state>>>24}
  gl.texImage3D(gl.TEXTURE_3D,0,gl.RGBA8,64,64,64,0,gl.RGBA,gl.UNSIGNED_BYTE,bytes);
  gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.generateMipmap(gl.TEXTURE_3D);
}
async function unpack(id){
  let data=$(id).textContent,packed;
  if(Uint8Array.fromBase64)packed=Uint8Array.fromBase64(data);
  else {
    let s=atob(data);packed=new Uint8Array(s.length);
    for(let i=0;i<s.length;i++)packed[i]=s.charCodeAt(i);
  }
  data=null;
  const raw=await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const m=manifest[id],d=m.vertices*(m.steps+1),len=m.faces*3;
  if(m.bytes!==raw.byteLength||raw.byteLength!==4*len+m.vertices*48+d*14)throw new Error('Geometry size mismatch');
  const index=new Uint32Array(raw,0,len),rest=new Float32Array(raw,4*len,m.vertices*12);
  const enc=new Int16Array(raw,4*len+m.vertices*48),poses=new Int16Array(d*7);
  for(let k=0;k<7;k++){
    for(let i=0;i<d;i++)poses[7*i+k]=enc[k*d+i]+(i>=m.vertices?poses[7*(i-m.vertices)+k]:0);
  }
  return {index,rest,poses,m};
}
function mesh({index,rest,poses,m}){
  const vao=gl.createVertexArray();gl.bindVertexArray(vao);
  function upload(type,array){
    const b=gl.createBuffer();gl.bindBuffer(type,b);gl.bufferData(type,array,gl.STATIC_DRAW);return b;
  }
  upload(gl.ELEMENT_ARRAY_BUFFER,index);upload(gl.ARRAY_BUFFER,rest);
  for(let [i,size,start] of [[4,3,0],[5,4,3],[6,2,7],[7,3,9]]){
    gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,size,gl.FLOAT,false,48,start*4);
  }
  const track=upload(gl.ARRAY_BUFFER,poses);for(let i=0;i<4;i++)gl.enableVertexAttribArray(i);
  gl.bindVertexArray(null);
  let last=-1;
  return (uniforms,t)=>{
    const x=clamp(t)*m.steps,i=Math.floor(x),j=Math.min(i+1,m.steps);
    gl.bindVertexArray(vao);
    if(i!==last){
      gl.bindBuffer(gl.ARRAY_BUFFER,track);
      for(let [a,frame] of [[0,i],[2,j]]){
        const off=frame*m.vertices*14;
        gl.vertexAttribPointer(a,3,gl.SHORT,false,14,off);
        gl.vertexAttribPointer(a+1,4,gl.SHORT,false,14,off+6);
      }
      last=i;
    }
    gl.uniform1f(uniforms.uLerp,x-i);
    gl.drawElements(gl.TRIANGLES,index.length,gl.UNSIGNED_INT,0);
    gl.bindVertexArray(null);
  }
}
function draw(t){
  const css=art.getBoundingClientRect();
  if(!css.width||!css.height)return;
  const moving=playing||travel||pointers.size||t<dynUntil;
  const pixelRatio=Math.min(Math.max(devicePixelRatio||1,1.2),moving?1.27:2.1,Math.sqrt((moving?1600000:4350000)/(css.width*css.height)));
  const W=Math.max(1,Math.round(css.width*pixelRatio)),H=Math.max(1,Math.round(css.height*pixelRatio));
  if(art.width!==W||art.height!==H){art.width=W;art.height=H;}
  const aspect=W/H;
  let [yaw,elev,roll]=camera.map(rad);
  roll*=mix(.47,1,clamp((aspect-.57)/.75));
  const A=[Math.sin(yaw),Math.cos(yaw),0],B=[Math.cos(yaw),-Math.sin(yaw),0],Z=[0,0,1];
  const F=vec(A,Z,elev),Y=vec(Z,A,-elev);
  const R=vec(B,Y,-roll),U=vec(Y,B,roll);
  const centre=lerp([-10,-4,69],[-5,-16,42],Math.sqrt(pose));
  const vy=mix(129,97,Math.pow(pose,.76));
  const vx=mix(99,81,Math.pow(pose,.69));
  const half=Math.max(vy,vx/aspect)/zoom;
  const dist=Math.max(half*3.85,295);
  const key=norm(sum(mul(R,-1.07),mul(U,1.56),mul(F,.91)));
  const sunX=norm(cross(key,U)),sunY=norm(cross(sunX,key));
  const sunBasis=[...sunX,...sunY,...key];
  gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
  gl.viewport(0,0,depthSide,depthSide);
  gl.clear(gl.DEPTH_BUFFER_BIT);gl.useProgram(shadow.program);
  gl.uniformMatrix3fv(shadow.uSun,false,sunBasis);
  models[chosen](shadow,pose);models.sleeve(shadow,0);
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,W,H);
  gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.useProgram(scene.program);
  gl.uniformMatrix3fv(scene.uBasis,false,[...R,...U,...F]);
  gl.uniformMatrix3fv(scene.uSun,false,sunBasis);
  gl.uniform3fv(scene.uCentre,centre);gl.uniform1f(scene.uDist,dist);
  gl.uniform2f(scene.uHalf,half*aspect,half);gl.uniform2f(scene.uShift,ox,oy);
  gl.uniform1f(scene.uFlex,pose);gl.uniform1i(scene.uClay,clay?1:0);
  gl.uniform1i(scene.uHasNails,manifest[chosen].customNails?1:0);
  gl.uniform1i(scene.uCuff,0);models[chosen](scene,pose);
  gl.uniform1i(scene.uCuff,1);models.sleeve(scene,0);
  stage.dataset.frame=String(++pass);stage.dataset.playing=String(playing);stage.dataset.settled=String(!moving);
  stage.dataset.clay=String(clay);stage.dataset.shift=[ox,oy].map(x=>x.toFixed(4)).join(',');
  stage.dataset.model=chosen;stage.dataset.view=preset;stage.dataset.pose=pose.toFixed(4);
  stage.dataset.zoom=zoom.toFixed(3);stage.dataset.camera=camera.map(x=>x.toFixed(1)).join(',');
}
function paint(){if(ready&&!frameId)frameId=requestAnimationFrame(frame)}
function active(){
  dynUntil=now()+110;clearTimeout(pendingQuality);pendingQuality=setTimeout(paint,130);
  paint();
}
function frame(t){
  frameId=0;if(!ready)return;
  if(playing){
    const seconds=clamp((t-lastT)/1000,0,.06);
    phase=(phase+seconds*speed/4.6)%1;
    setPose(.5-.5*Math.cos(phase*2*pi));
  }
  if(travel){
    const m=travel,tau=clamp((t-m.start)/m.period),u=tau*tau*(3-2*tau);
    camera=lerp(m.from,m.to,u);zoom=mix(m.z,1,u);ox=m.x*(1-u);oy=m.y*(1-u);
    if(m.endPose!==null)setPose(mix(m.p,m.endPose,u));
    if(tau>=1)travel=null;
  }
  lastT=t;
  $('scale').textContent=Math.round(zoom*100)+'%';
  draw(t);
  if(playing||travel)paint();
}
function setPose(t){
  pose=clamp(t);const label=Math.round(100*pose)+'%';
  slider.value=Math.round(1000*pose);slider.setAttribute('aria-valuetext',label);
  $('flex').textContent=label;slider.parentNode.style.setProperty('--amount',pose*100+'%');
  for(const x of all('[data-grip]'))x.setAttribute('aria-pressed',Math.abs(+x.dataset.grip-pose)<.0006);
}
function playback(go){
  if(!ready&&go)return;
  if(go){
    if(travel)travel.endPose=null;
    const f=Math.acos(1-2*pose)/(2*pi);
    phase=phase>.5&&pose>0?1-f:f;
    lastT=now();
  }
  playing=go;icon($('play'),go?'pauseIcon':'playIcon');
  $('play').setAttribute('aria-label',go?'暂停':'播放握拳与松开');
  $('play').title=(go?'暂停':'播放握拳与松开')+'（空格）';
  stage.dataset.playing=String(go);paint();
}
function grip(t){
  playback(false);phase=0;if(travel)travel.endPose=null;setPose(t);paint();
}
function choose(name){
  chosen=name;
  for(const el of all('button[data-model]'))el.setAttribute('aria-pressed',el.dataset.model===name);
  paint();
}
function select(name){
  preset=name;
  for(const x of all('button[data-view]'))x.setAttribute('aria-pressed',x.dataset.view===name);
}
function goto(name,instant=false){
  const target=angles[name].slice();
  target[0]+=Math.round((camera[0]-target[0])/360)*360;
  if(name==='flight')playback(false);
  select(name);
  travel={from:camera.slice(),to:target,start:now(),x:ox,y:oy,z:zoom,p:pose,endPose:name==='flight'?1:null,period:instant||reduceMotion.matches?1:410};
  paint();
}
function resizeBy(factor,px=0,py=0){
  travel=null;
  let next=clampZoom(zoom*factor);
  ox=clamp(px+(ox-px)*next/zoom,-1.27,1.27);
  oy=clamp(py+(oy-py)*next/zoom,-1.27,1.27);
  zoom=next;active();
}
function reset(){goto('tilt')}
function xy(e){return [e.clientX,e.clientY]}
function center2(){
  const [a,b]=[...pointers.values()];
  return {x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,d:Math.max(8,Math.hypot(a[0]-b[0],a[1]-b[1]))};
}
function coords(p){
  const d=art.getBoundingClientRect();
  return [(p.x-d.left)*2/d.width-1,1-(p.y-d.top)*2/d.height];
}
function turn(dx,dy){
  select('custom');travel=null;
  camera[0]-=dx;camera[1]=clamp(camera[1]+dy,-49,76);
  active();
}
function linkUI(){
  for(const x of all('button[data-model]'))x.onclick=()=>choose(x.dataset.model);
  for(const x of all('button[data-view]'))x.onclick=()=>goto(x.dataset.view);
  for(const x of all('[data-grip]'))x.onclick=()=>grip(+x.dataset.grip);
  $('play').onclick=()=>playback(!playing);
  slider.oninput=()=>{grip(+slider.value/1000);active()};
  $('white').onclick=()=>{clay=!clay;$('white').setAttribute('aria-pressed',clay);paint()};
  $('speed').onclick=()=>{
    const speeds=[1,.5,.25,1.5];
    speed=speeds[(speeds.indexOf(speed)+1)%speeds.length];
    $('speed').textContent=speed+'×';
  };
  $('minus').onclick=()=>resizeBy(1/1.22);
  $('plus').onclick=()=>resizeBy(1.22);
  $('reset').onclick=reset;
  art.addEventListener('contextmenu',e=>e.preventDefault());
  art.addEventListener('wheel',e=>{
    e.preventDefault();
    const pos=coords({x:e.clientX,y:e.clientY});
    const dy=e.deltaMode===1?e.deltaY*18:e.deltaY;
    resizeBy(Math.exp(-clamp(dy*(e.ctrlKey?.012:.0016),-.55,.55)),...pos);
  },{passive:false});
  let down=0,centroid=[0,0],moved=false;
  art.onpointerdown=e=>{
    if(pointers.size>=2)return;
    e.preventDefault();travel=null;
    art.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,xy(e));
    if(pointers.size===2){pinch=center2();moved=true}
    else{down=e.timeStamp;centroid=xy(e);moved=false}
  };
  art.onpointermove=e=>{
    const prev=pointers.get(e.pointerId);if(!prev)return;
    const dx=e.clientX-prev[0],dy=e.clientY-prev[1],w=art.clientWidth,h=art.clientHeight;
    if(Math.abs(e.clientX-centroid[0])+Math.abs(e.clientY-centroid[1])>4)moved=true;
    pointers.set(e.pointerId,xy(e));
    if(pointers.size===2){
      const n=center2();
      const before=coords(pinch),after=coords(n),next=clampZoom(zoom*n.d/pinch.d);
      ox=clamp(after[0]+(ox-before[0])*next/zoom,-1.27,1.27);
      oy=clamp(after[1]+(oy-before[1])*next/zoom,-1.27,1.27);
      zoom=next;pinch=n;active();
    }else if(e.shiftKey||(e.buttons&6)){
      ox=clamp(ox+dx*2/w,-1.27,1.27);oy=clamp(oy-dy*2/h,-1.27,1.27);active();
    }else if(dx||dy){
      turn(230*dx/Math.min(w,h),146*dy/Math.min(w,h));
    }
  };
  const release=e=>{
    if(!pointers.has(e.pointerId))return;
    pointers.delete(e.pointerId);pinch=null;
    if(e.type==='pointerup'&&!moved&&e.timeStamp-down<260){
      if(e.timeStamp-lastTap<340&&Math.hypot(lastXY[0]-e.clientX,lastXY[1]-e.clientY)<28){reset();lastTap=0}
      else{lastTap=e.timeStamp;lastXY=xy(e)}
    }
    active();
  };
  for(const k of ['pointerup','pointercancel','lostpointercapture'])art.addEventListener(k,release);
  window.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return;
    const k=e.key.toLowerCase();
    if(e.code==='Space'){
      e.preventDefault();if(!e.repeat)playback(!playing);
    }else if(k==='c'&&!e.repeat)choose(chosen==='new'?'old':'new');
    else if(k==='r')reset();
    else if(k==='w')$('white').click();
    else if(k==='+'||k==='=')resizeBy(1.13);
    else if(k==='-')resizeBy(1/1.13);
    else if(k==='arrowleft'||k==='arrowright'){
      e.preventDefault();grip(pose+(k==='arrowright'?1:-1)*(e.shiftKey?.05:.01));
    }else if(k==='home'||k==='end'){e.preventDefault();grip(k==='end'?1:0)}
    else if(['1','2','3','4'].includes(k))goto(['tilt','back','palm','flight'][+k-1]);
  });
  $('full').hidden=!document.fullscreenEnabled;
  $('full').onclick=async()=>{
    try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
    catch{$('full').hidden=true}
  };
  document.addEventListener('fullscreenchange',()=>{
    const on=!!document.fullscreenElement;icon($('full'),on?'reduce':'expand');
    $('full').title=on?'退出全屏':'全屏';$('full').setAttribute('aria-label',$('full').title);paint();
  });
  new ResizeObserver(()=>paint()).observe(stage);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden){lastT=now();paint()}});
  art.addEventListener('webglcontextlost',e=>{
    e.preventDefault();ready=false;state.hidden=false;state.textContent='正在恢复画面';
  });
  art.addEventListener('webglcontextrestored',()=>init().catch(fail));
}
function fail(e){
  state.textContent='手模未能载入。请用支持 WebGL 2 的新版浏览器打开本地网页。';
  state.hidden=false;console.error(e);
}
async function init(){
  const names=['new','sleeve','old'],pending=Promise.all(names.map(unpack));
  setup();
  const buffers=await pending;
  for(let i=0;i<names.length;i++)models[names[i]]=mesh(buffers[i]);
  setPose(pose);ready=true;state.hidden=true;stage.dataset.ready='1';stage.dataset.playing=String(playing);
  paint();
}
function startPosition(){
  // Optional fragment links to a review pose. Opening the file without a
  // fragment always starts from the same relaxed, three-quarter view.
  const q=new URLSearchParams(location.hash.slice(1));
  if(q.get('model')==='old')choose('old');
  const view=q.get('view');
  if(Object.hasOwn(angles,view)){select(view);camera=angles[view].slice();if(view==='flight')pose=1;}
  if(q.has('grip')&&Number.isFinite(+q.get('grip')))pose=clamp(+q.get('grip'));
  if(q.has('zoom')&&Number.isFinite(+q.get('zoom')))zoom=clampZoom(+q.get('zoom'));
  if(q.get('clay')==='1')$('white').click();
}
linkUI();startPosition();init().catch(fail);
})();
