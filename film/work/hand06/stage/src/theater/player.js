'use strict';
const $ = id => document.getElementById(id);
const {shots, thumbs, refs} = config;
const body = document.body, poster = $('poster');
const sphere = $('sphere'), original = $('original');
const fps = 24000 / 1001, n = shots.at(-1).e, last = n - 1, rad = Math.PI / 180;
// Both versions use the 4,881 original samples through the entire ice shot.
// Only the optional geographic studies extend the screen clock.
const routes=config.routes||[], hasRoutes=config.layouts.length===2&&routes.length===5;
const films=[$('movie'),$('studies')].slice(0,config.layouts.length);
const routeFrames=routes.reduce((n,g)=>n+g.frames,0);
let useRoutes=false,movie=films[0],end=last;
const routeAt=v=>useRoutes?routes.findIndex(g=>g.from_frame<=v&&v<=g.through_frame):-1;
function toPano(v){
 if(!useRoutes)return v;
 let extra=0;
 for(const g of routes){
  if(v<g.from_frame)break;
  extra+=Math.min(g.frames,v-g.from_frame+1);
 }
 return v-extra;
}
const toFilm=toPano;
const toScreen=f=>f+(useRoutes?routes.reduce((t,g)=>t+(f>=g.source_resume?g.frames:0),0):0);
const clamp = (x, a, b) => Math.min(Math.max(a, x), b);
const pad = (x, width = 2) => String(x).padStart(width, '0');
const stamp = f => Math.round(1000000 * f / fps);
const toFrame = t => clamp(Math.floor(t * fps + .0001), 0, end);
const clock = (f, precise = true) => {
 // Match the shot CSV's nearest-even millisecond rounding.
 const raw = f * 1001;
 const ms = raw % 48 === 12 ? Math.floor(raw / 24) : Math.round(raw / 24);
 return pad(Math.floor(ms / 60000)) + ':' + pad(Math.floor(ms / 1000) % 60) + (precise ? '.' + pad(ms % 1000, 3) : '');
};
const shotAt = f => shots.findIndex(s => f < s.e);
const state = {frame:0, at:0, subframe:0, route:-1, phase:0, shot:-1, mode:'vr', cover:true, ready:false, aim:null, ended:false, seeking:false};
const orbit=$('orbit');
let orbitURL=null,orbitLive=false;
let waitForModel=false,initPose=null,orbitTimer=0;
function unfreezeOrbit(){
 clearTimeout(orbitTimer);
 $('startingOrbit').hidden=true;
 if(!waitForModel)return;
 waitForModel=false;
 if(!state.cover)play();
}
function orbitFallback(){
 if(!config.orbit || orbitLive)return;
 const resumeAfterFallback=waitForModel;
 config.orbit=false;body.classList.remove('withOrbit');
 if(state.mode==='triple')setMode('both');
 waitForModel=resumeAfterFallback;
 notice('三维轨迹加载超时，先看全景和原片。');
 unfreezeOrbit();
}
body.classList.toggle('withOrbit',config.orbit);
function syncModel(reset=false, detail=false){
 if(state.mode!=='triple'||!config.orbit)return;
 if(!orbitLive){
  // The parent alone owns the clock. A frame in the iframe URL would be
  // interpreted as a user seek as soon as that page finished loading.
  if(reset)initPose={reset,detail};
  if(!orbit.hasAttribute('src')&&orbitURL){
   orbit.src=orbitURL;
   orbitTimer=setTimeout(orbitFallback,25000);
  }
  return;
 }
 orbit.contentWindow.postMessage({type:'flight-tick',at:state.frame,expanded:false,route:state.route,phase:state.phase,reset,detail,pilot:!!(reset&&detail&&state.frame>=4590)},'*');
}
window.addEventListener('message',e=>{
 if(e.source!==orbit.contentWindow||!config.orbit||!e.data)return;
 if(e.data.type==='flight-ready'){
  orbitLive=true;
  if(!e.data.ok){
   const resumeAfterFallback=waitForModel;
   if(state.mode==='triple')setMode('both');
   waitForModel=resumeAfterFallback;
   config.orbit=false;body.classList.remove('withOrbit');
   notice('当前浏览器无法绘制三维白模，已切换到双屏对照。');
   unfreezeOrbit();
  }else{
   syncModel(!!initPose?.reset,!!initPose?.detail);
   initPose=null;
   // Keep the loader above the cabin until the first requested pose draws.
   requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(unfreezeOrbit)));
  }
  return;
 }
 if(state.mode!=='triple'||!orbitLive)return;
 const {type,key,repeat,frame}=e.data;
 if(type==='flight-seek'&&Number.isInteger(frame)&&frame>=0&&frame<n){
  movie.pause();jump(frame);wake();
 }else if(type==='flight-key'&&typeof key==='string'&&key.length<=10){
  document.dispatchEvent(new KeyboardEvent('keydown',{key,repeat:!!repeat,bubbles:true,cancelable:true}));
 }
});
function icon(el, name, caption) {
 el.querySelector('use').setAttribute('href', '#i-' + name);
 el.setAttribute('aria-label', caption);
 el.title = caption;
}
let noticeTimer;
function notice(text, permanent = false) {
 clearTimeout(noticeTimer);
 $('notice').textContent = text;
 $('notice').hidden = false;
 if (!permanent) noticeTimer = setTimeout(() => $('notice').hidden = true, 4200);
}

// The same rectilinear camera is used for both the movable jacket and the film.
const camera = {
 yaw:0, pitch:0, zoom:1,
 home() { this.yaw=0; this.pitch=0; this.zoom=1; this.redraw(); },
 scale() {
  const ratio = sphere.width / sphere.height;
  const tw = 1.235 * Math.pow(ratio / (16/9), .61) * this.zoom;
  return [tw, tw/ratio];
 },
 redraw() {
  this.pitch = clamp(this.pitch,-90,90);
  this.yaw = ((this.yaw % 360) + 540) % 360 - 180;
  this.zoom = clamp(this.zoom,.45,1.49);
  $('heading').textContent = (Math.round(this.yaw)+360)%360 + '°';
  projector?.draw();followCaption();
 }
};
// Captions are already printed in the forward sphere. Add a separate line only
// when the complete printed subtitle has moved out of sight after a head turn.
function followCaption(){
 const el=$('lookCaption'), cue=config.captions.find(([a,b])=>state.frame>=a&&state.frame<b);
 if(state.cover||!cue||state.mode==='flat'){el.hidden=true;return}
 const a=camera.yaw*rad,b=camera.pitch*rad, [sx,sy]=camera.scale();
 const hw=Math.min(.53,cue[2].length*.0225);
 let drawn=false;
 for(const x of [-hw,-hw/2,0,hw/2,hw])for(const t of [-.027,0,.027]){
  const z=Math.cos(.324)+t*Math.sin(.324), y=t*Math.cos(.324)-Math.sin(.324);
  const u=x*Math.cos(a)-z*Math.sin(a), f=x*Math.sin(a)+z*Math.cos(a);
  const v=y*Math.cos(b)-f*Math.sin(b),d=y*Math.sin(b)+f*Math.cos(b);
  if(d>0&&Math.abs(u)<sx*d&&Math.abs(v)<sy*d)drawn=true;
 }
 if(!drawn&&el.textContent!==cue[2])el.textContent=cue[2];
 el.hidden=drawn;
}

function createProjector() {
 const options = {alpha:false, antialias:false, depth:false, stencil:false};
 const gl = sphere.getContext('webgl2', options) || sphere.getContext('webgl', options);
 if (!gl) return softwareProjector();
 const v2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
 const program = gl.createProgram();
 const compile = (type, body) => {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, (v2 ? '#version 300 es\n' : '') + body);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
  gl.attachShader(program, shader);
 };
 compile(gl.VERTEX_SHADER, (v2?'in':'attribute') + ' vec2 corner; ' + (v2?'out':'varying') +
  ' vec2 ray; void main(){ gl_Position=vec4(corner,0.,1.); ray=corner; }');
 compile(gl.FRAGMENT_SHADER, 'precision highp float;\n' + (v2?'in vec2 ray; out vec4 screen;':'varying vec2 ray;') +
  ' uniform vec2 angle, scale; uniform sampler2D globe; void main(){' +
  ' vec2 xy=ray*scale; float cz=cos(angle.y)-xy.y*sin(angle.y);' +
  ' float height=sin(angle.y)+xy.y*cos(angle.y);' +
  ' float phi=atan(xy.x,cz)+angle.x; float theta=atan(height,length(vec2(xy.x,cz)));' +
  ' vec2 st=vec2(fract(.5+phi*.15915494309),.5-theta*.31830988618);' +
  (v2?' screen=texture':' gl_FragColor=texture2D') + '(globe,st); }');
 gl.linkProgram(program);
 if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);
 const pos = gl.getAttribLocation(program, 'corner');
 gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1, 3,-1, -1,3]),gl.STATIC_DRAW);
 gl.vertexAttribPointer(pos,2,gl.FLOAT,false,0,0);
 gl.enableVertexAttribArray(pos);
 const texture = gl.createTexture();
 gl.bindTexture(gl.TEXTURE_2D,texture);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,v2 ? gl.REPEAT : gl.CLAMP_TO_EDGE);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 const angle = gl.getUniformLocation(program,'angle'), scale = gl.getUniformLocation(program,'scale');
 let valid = false;
 return {
  upload(source) {
   if (gl.isContextLost()) return;
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,source);
   valid = true;
   this.draw();
  },
  draw() {
   if (!valid || !sphere.clientWidth || gl.isContextLost()) return;
   const dpr = Math.min(window.devicePixelRatio || 1, 2, 2560/sphere.clientWidth, 2048/sphere.clientHeight);
   const w = Math.round(sphere.clientWidth*dpr), h = Math.round(sphere.clientHeight*dpr);
   if (w!==sphere.width || h!==sphere.height) { sphere.width=w; sphere.height=h; }
   gl.viewport(0,0,w,h);
   gl.uniform2f(angle,camera.yaw*rad,camera.pitch*rad);
   gl.uniform2fv(scale,camera.scale());
   gl.drawArrays(gl.TRIANGLES,0,3);
  }
 };
}

// When GPU acceleration is disabled, cache the rays and re-sample with the CPU.
function softwareProjector() {
 const source = document.createElement('canvas');
 source.width=1280; source.height=640;
 const src=source.getContext('2d',{willReadFrequently:true,alpha:false});
 const dst=sphere.getContext('2d',{alpha:false});
 let pixels, map, output, key;
 return {
  upload(image) {
   src.drawImage(image,0,0,1280,640);
   pixels = new Uint32Array(src.getImageData(0,0,1280,640).data.buffer);
   this.draw();
  },
  draw() {
   if (!pixels || !sphere.clientWidth) return;
   const ratio=sphere.clientWidth/sphere.clientHeight;
   const w=Math.round(Math.min(832,660*ratio)), h=Math.round(w/ratio);
   const next=[w,h,camera.yaw,camera.pitch,camera.zoom].join('/');
   if (key!==next) {
    key=next; sphere.width=w; sphere.height=h;
    map=new Uint32Array(w*h);
    output=dst.createImageData(w,h);
    const [sx,sy]=camera.scale(), c=Math.cos(camera.pitch*rad), s=Math.sin(camera.pitch*rad);
    for(let j=0,k=0;j<h;j++) {
     const y=(1-2*(j+.5)/h)*sy, z=c-y*s;
     for(let i=0;i<w;i++,k++){
      const x=(2*(i+.5)/w-1)*sx;
      const u=Math.floor(1920 + 1280*(Math.atan2(x,z)+camera.yaw*rad)/(Math.PI*2))%1280;
      const v=clamp(Math.floor(320-640*Math.atan2(s+y*c,Math.sqrt(x*x+z*z))/Math.PI),0,639);
      map[k]=v*1280+u;
     }
    }
   }
   const out = new Uint32Array(output.data.buffer);
   for(let i=0;i<map.length;i++) out[i]=pixels[map[i]];
   dst.putImageData(output,0,0);
  }
 };
}

let projector;
function refresh() {
 if (state.cover) {
  if (poster.complete && poster.naturalWidth) projector?.upload(poster);
 } else if (movie.readyState>=2 && state.mode!=='flat') projector?.upload(movie);
}
try { projector=createProjector(); refresh(); } catch (error) {
 console.error(error); notice('全景渲染未能启动，请用新版 Chrome 或 Safari 重新打开。',true);
}
poster.onload=refresh;
new ResizeObserver(() => {projector?.draw();followCaption()}).observe(sphere);
sphere.addEventListener('webglcontextlost',e=>{e.preventDefault(); movie.pause();});
sphere.addEventListener('webglcontextrestored',()=>{projector=createProjector(); refresh();});

// The VR stream is the sole playback and audio clock. For each of its presented
// frames decode the corresponding H.264 packet by timestamp, including B frames.
original.width=refs.width; original.height=refs.height;
const paper=original.getContext('2d',{alpha:false});
const comparison={
 bytes:null, decoder:null, pending:new Map(), cursor:-1, target:-1, drawn:-1, draining:false, backup:null,
 release(){
  for(const vf of this.pending.values()) vf.close();
  this.pending.clear();
  if(this.decoder && this.decoder.state!=='closed') this.decoder.close();
  this.decoder=null;
  this.cursor=this.target=-1;
  this.drawn=-1;
  this.draining=false;
 },
 restart(f){
  this.release();
  let cursor=f;
  while(cursor>0 && (!refs.samples[cursor][3] || refs.samples[cursor][0]>f)) cursor--;
  const dec=new VideoDecoder({
   output: frame=>{
    const id=Math.round(frame.timestamp*fps/1000000);
    if(dec!==this.decoder || id<this.target){frame.close();return;}
    if(id===this.target){this.paint(frame,id);frame.close();}
    else {this.pending.get(id)?.close();this.pending.set(id,frame);}
   },
   error:err=>{if(dec===this.decoder)this.fallback(err);}
  });
  this.decoder=dec;
  dec.configure({codec:refs.codec,description:new Uint8Array(refs.description),
   codedWidth:refs.width,codedHeight:refs.height,optimizeForLatency:true});
  this.cursor=cursor;
 },
 paint(src,id){
  paper.drawImage(src,0,0,original.width,original.height);
  this.drawn=id;
  original.dataset.frame=id;
 },
 display(f) {
  // After the first comparison, keep the reference in step even while hidden.
  // Showing it again should never wait for the start of a long GOP to decode.
  if(!this.bytes || state.cover || (state.mode==='vr'&&!this.decoder&&!this.backup))return;
  if(this.backup){this.syncBackup(f);return;}
  if(typeof VideoDecoder==='undefined'){this.fallback();return;}
  try{
   if(!this.decoder || f<this.target || f>this.cursor+8) this.restart(f);
   this.target=f;
   for(const [id,frame] of this.pending){
    if(id<=f){ if(id===f)this.paint(frame,id); frame.close(); this.pending.delete(id); }
   }
   const limit=Math.min(n,f+15);
   while(this.cursor<limit){
    const [id,offset,length,key]=refs.samples[this.cursor++];
    this.decoder.decode(new EncodedVideoChunk({type:key?'key':'delta',timestamp:stamp(id),
     duration:stamp(id+1)-stamp(id),data:this.bytes.subarray(offset,offset+length)}));
   }
   if(this.cursor===n && !this.draining){
    const dec=this.decoder;
    this.draining=true;
    dec.flush().catch(err=>{if(dec===this.decoder)this.fallback(err);});
   }
  }catch(err){this.fallback(err);}
 },
 fallback(err) {
  if(this.backup) return;
  this.release();
  if(err) console.warn('Using the browser’s MP4 decoder.',err);
  const v=document.createElement('video');
  this.backup=v;
  v.playsInline=true;v.muted=true;v.className='backupVideo';v.preload='auto';
  v.onloadeddata=()=>this.syncBackup(state.frame);
  v.onseeked=()=>{if(v.readyState>=2)this.paint(v,toFrame(v.currentTime));};
  v.src=URL.createObjectURL(new Blob([this.bytes],{type:'video/mp4'}));
  document.body.append(v);
 },
 syncBackup(f){
  const v=this.backup;
  if(!v || v.readyState<1 || state.cover)return;
  if(movie.paused || movie.seeking || state.route!==-1){
   v.pause();
   if(toFrame(v.currentTime)!==f) v.currentTime=(f+.25)/fps;
   else if(v.readyState>=2)this.paint(v,f);
  }else{
   const time=movie.currentTime-(toScreen(f)-f)/fps;
   const drift=time-v.currentTime;
   if(!v.seeking && Math.abs(drift)>.085)v.currentTime=time;
   else v.playbackRate=clamp(movie.playbackRate+drift*.9,Math.max(.25,movie.playbackRate-.06),movie.playbackRate+.06);
   if(v.paused)v.play().catch(()=>{});
   if(v.readyState>=2)this.paint(v,toFrame(v.currentTime));
  }
 }
};

// Timeline and annotated scene navigation.
const items=shots.map((s,i)=>{
 const button=document.createElement('button');
 button.className='item';
 button.innerHTML='<span class="num">'+pad(s.i)+'</span><img alt="全景" src="'+config.cards[i]+'"><img alt="原片" src="'+thumbs[i]+'"><span><b></b><small>'+clock(s.f)+'</small></span>';
 button.querySelector('b').textContent=s.title;
 button.title='跳到 F'+s.f+'，缩略图取自 F'+config.anchors[i]+'（左全景，右原片）';
 button.onclick=()=>{movie.pause();goScene(i)};
 $('indexList').append(button);
 if(i) {
  const tick=document.createElement('i');
  tick.style.left=(s.f/end)*100+'%';
  $('cuts').append(tick);
 }
 return button;
});
for(const button of $('quick').children){
 const frame=Number(button.dataset.frame);
 button.title='定位并暂停在 F'+frame;
 button.onclick=()=>{
  if(!state.ready)return;
  movie.pause();showPanel(false);
  if(state.cover)setMode(config.orbit?'triple':'both');
  jump(frame);camera.home();syncModel(true,frame>=4590||frame===1264);
 };
}
function updateTimeline(){
 $('coverEnd').textContent=$('clockEnd').textContent=clock(end+1);
 $('seek').max=end;
 $('routeSwitch').hidden=!hasRoutes||!config.orbit;
 $('studyHelp').hidden=!hasRoutes||!config.orbit;
 $('routeSwitch').setAttribute('aria-pressed',String(useRoutes));
 $('routeSwitch').title=useRoutes?'关闭五段跨场推演（G）':'加入五段跨场白模推演（G）';
 $('studyRanges').replaceChildren();
 if(useRoutes)for(const g of routes){
  const mark=document.createElement('i');
  mark.style.left=g.from_frame*100/end+'%';
  mark.style.width=g.frames*100/end+'%';
  $('studyRanges').append(mark);
 }
 for(const [i,shot] of shots.entries()){
  const v=toScreen(shot.f);
  items[i].querySelector('small').textContent=clock(v);
  if(i)$('cuts').children[i-1].style.left=(v/end)*100+'%';
 }
}
$('total').textContent=shots.length+' 段 · 左全景 / 右原片';
$('counter').textContent=shots.length;
function revealScene(){
 const row=items[state.shot], list=$('indexList');
 if(!row || $('panel').hidden)return;
 const r=row.getBoundingClientRect(), box=list.getBoundingClientRect();
 if(r.top<box.top || r.bottom>box.bottom)list.scrollTop+=r.top-box.top-(box.height-r.height)/2;
}
function showShot(i){
 if(i===state.shot)return;
 if(state.shot>=0)items[state.shot].removeAttribute('aria-current');
 state.shot=i;
 const shot=shots[i];
 items[i].setAttribute('aria-current','true');
 $('segNo').textContent=pad(shot.i);
 $('segTitle').textContent=shot.title;
 $('povNote').textContent=$('descVR').textContent=shot.pov;
 $('shotNote').textContent=$('descFilm').textContent=shot.shot;
 $('range').textContent=pad(shot.i)+'  '+shot.title+'    ·    F'+pad(shot.f,4)+' – '+pad(shot.e-1,4);
 $('moments').replaceChildren();
 for(const [frame,action] of config.actions){
  if(frame<shot.f || frame>=shot.e)continue;
  const button=document.createElement('button'), marker=document.createElement('i');
  marker.textContent='F'+pad(frame,4);
  button.append(marker,action);
  button.title='定位并暂停在 '+clock(toScreen(frame));
  button.onclick=()=>{
   movie.pause();
   if(state.cover || innerWidth<1050)showPanel(false);
   jump(frame);
  };
  $('moments').append(button);
 }
 if(!$('indexList').matches(':hover'))revealScene();
}
function tick(v){
 const f=toFilm(v), previous=state.route,which=routeAt(v),gap=routes[which];
 state.frame=f;state.at=v;state.route=which;
 state.phase=gap?(v-gap.from_frame)/(gap.frames-1):0;
 syncModel();followCaption();
 showShot(shotAt(f));
 if(previous!==which){
  body.classList.toggle('holding',!!gap);
  body.classList.toggle('studying',!!gap);
  $('insertUI').hidden=!gap;
  if(gap){
   $('filmBadge').dataset.hold='停在 F'+f;
   $('frozen').textContent='原片停在 F'+f;
   $('skipIce').title='跳至下一场的首帧 F'+gap.source_resume;
   $('scrubIce').max=gap.frames;
   $('insertTitle').textContent=['雪峰 → 草原','草原 → 海岸','海岸 → 峡谷','峡谷 → 云顶','云顶 → 轨道'][which];
   $('shotNote').textContent=$('descFilm').textContent='停在 F'+f+'，推演结束后从 F'+gap.source_resume+' 续播。';
   $('povNote').textContent=$('descVR').textContent='白模推演 · '+gap.reason+'。';
  }else{
   const shot=shots[state.shot];
   delete $('filmBadge').dataset.hold;
   $('povNote').textContent=$('descVR').textContent=shot.pov;
   $('shotNote').textContent=$('descFilm').textContent=shot.shot;
  }
 }
 if(gap){
  const index=v-gap.from_frame+1;
  $('scrubIce').value=index;
  $('scrubIce').style.setProperty('--percent',state.phase*100+'%');
  $('insertTime').textContent=pad(index)+' / '+gap.frames;
 }
 $('now').textContent=clock(state.ended?end+1:v);
 const source=config.sourceStart+f;
 $('origin').textContent='全片  '+clock(source)+'  ·  F'+source;
 if(document.activeElement!==$('frame'))$('frame').value=pad(f,4);
 $('seek').value=v;
 $('seek').setAttribute('aria-valuetext',clock(v)+'，原片帧号 '+f+(gap?'，跨场推演第 '+(v-gap.from_frame+1)+' 帧':''));
 $('transport').style.setProperty('--progress',(100*v/end)+'%');
}
function showPanel(show){
 $('panel').hidden=!show;
 $('index').setAttribute('aria-expanded',show);
 body.classList.toggle('list',show);
 if(show) revealScene();
 wake();
}
function setMode(mode){
 if(!state.ready)return;
 if(mode==='triple'&&!config.orbit)mode='both';
 if(mode!=='triple'&&useRoutes)selectClock(false);
 if(mode!=='triple'){waitForModel=false;initPose=null;}
 if(state.cover){
  state.cover=false;
  body.classList.remove('cover','dragging');
  $('toolDock').append($('iceTools'));
  $('brand').tabIndex=0;
 }
 state.mode=mode; body.dataset.mode=mode;playbackIcon();
 syncModel();
 for(const el of document.querySelectorAll('[data-view]'))el.setAttribute('aria-pressed',el.dataset.view===mode);
 if(mode!=='vr')comparison.display(state.frame);
 refresh();followCaption();wake();
}
function goScene(i){
 if(!state.ready)return;
 const shot=shots[clamp(i,0,shots.length-1)];
 if(state.cover){setMode('vr');showPanel(false);}
 if(innerWidth<1050)showPanel(false);
 jump(shot.f);if(shot.f>=4590)syncModel(true,true);
}
function display(v){
 if(state.cover || movie.seeking || movie.readyState<2)return;
 if(state.aim!==null && v!==state.aim)return;
 if(state.mode!=='flat')projector?.upload(movie);
 sphere.dataset.frame=v;
 if(v!==state.at)tick(v);
 comparison.display(state.frame);
}
if('requestVideoFrameCallback' in movie){
 for(const clip of films){
  const videoFrame=(now,meta)=>{
   const v=clamp(Math.round(meta.mediaTime*fps),0,end);
   if(clip===movie && (!movie.paused || v===state.at))display(v);
   clip.requestVideoFrameCallback(videoFrame);
  };
  clip.requestVideoFrameCallback(videoFrame);
 }
}else {
 const animate=()=>{
  if(!movie.paused && !movie.seeking){
   const f=toFrame(movie.currentTime);
   if(f!==state.at)display(f);
  }
  requestAnimationFrame(animate);
 };
 animate();
}
function jump(f){seekView(toScreen(clamp(Math.round(f),0,last)));}
function seekView(f){
 if(!state.ready)return;
 waitForModel=false;
 if(state.cover)setMode('vr');
 f=clamp(Math.round(f),0,end);
 state.ended=false;
 // Seek into a frame interval, never onto the edge of a decoded sample.
 state.aim=f;
 tick(f);
 movie.currentTime=(f+.25)/fps;
 comparison.display(state.frame);
 playbackIcon();wake();
}
function onActive(type,fn){
 for(const clip of films)clip.addEventListener(type,e=>{if(clip===movie)fn(e);});
}
onActive('seeked',()=>{
 if(movie.seeking)return;
 const f=state.aim??toFrame(movie.currentTime);
 state.aim=null;
 display(f);
});
function step(by){
 if(!state.ready)return;
 movie.pause();
 seekView(state.at+by);
}
function playbackIcon(){
 if(waitForModel)icon($('play'),'pause','暂停等待中的联播（空格）');
 else if(state.ended)icon($('play'),'repeat','重新播放（空格）');
 else if(movie.paused)icon($('play'),'play','播放（空格）');
 else icon($('play'),'pause','暂停（空格）');
}
function play(){
 if(!state.ready)return;
 if(state.cover)setMode('vr');
 if(state.ended || movie.ended)jump(0);
 // Never spend the first jump's audio or pictures while the miniature scene is still loading.
 if(state.mode==='triple'&&config.orbit&&!orbitLive){
  waitForModel=true;playbackIcon();wake();return;
 }
 waitForModel=false;
 movie.play().catch(e=>{if(e.name!=='AbortError')notice('浏览器暂未播放，请再按一次播放键。');});
}
function togglePlayback(){
 if(waitForModel){waitForModel=false;playbackIcon();wake();return;}
 if(movie.paused)play();else movie.pause();
}
onActive('play',()=>{playbackIcon();wake();});
onActive('pause',()=>{
 if(!movie.paused)return;
 playbackIcon();wake();
 if(!state.cover && !movie.ended && state.aim===null && !state.seeking) {
  // Freeze the exact sample already visible on screen, even after a long decode.
  const f=state.at;
  if(toFrame(movie.currentTime)!==f)seekView(f);
  else comparison.syncBackup(state.frame);
 }
});
onActive('ended',()=>{
 state.ended=true;
 tick(end);display(end);playbackIcon();wake();
});
for(const film of films)film.addEventListener('error',()=>notice(location.protocol==='http:'?
 '影片读取中断。如果已更新审片文件，请刷新页面重新载入。':
 '浏览器无法解码本地 MP4。请用支持 H.264 和 AAC 的新版 Chrome 或 Safari 打开。',true));
function openWith(mode){
 if(!state.ready)return;
 showPanel(false);setMode(mode);play();
}
function selectClock(enabled){
 const next=!!(enabled&&hasRoutes&&config.orbit&&state.mode==='triple');
 if(!state.ready||next===useRoutes)return;
 // Preserve the source frame, audio preferences, speed and gaze. Inside a
 // study the pause belongs to the last image of the preceding location.
 const previous=movie,wasPlaying=!previous.paused,f=state.frame;
 previous.pause();
 useRoutes=next;
 movie=films[Number(next)];
 movie.muted=previous.muted;
 movie.volume=previous.volume;
 movie.preservesPitch=true;
 movie.playbackRate=previous.playbackRate;
 end=last+(useRoutes?routeFrames:0);
 updateTimeline();
 if(state.shot>=0)items[state.shot].removeAttribute('aria-current');
 state.shot=-1;
 seekView(toScreen(f));
 if(wasPlaying)play();
}
function toggleRoutes(){
 if(!hasRoutes||!state.ready||!config.orbit)return;
 if(state.mode!=='triple'||state.cover)setMode('triple');
 selectClock(!useRoutes);
}
$('routeSwitch').onclick=toggleRoutes;
function watchSection(frame){
 if(!state.ready)return;
 movie.pause();
 showPanel(false);
 setMode(config.orbit?'triple':'both');
 camera.home();jump(frame);syncModel(true,frame===1254||frame===4656);play();
}
function setRate(speed){
 for(const clip of films){
  clip.preservesPitch=true;
  clip.playbackRate=speed;
 }
 if(comparison.backup)comparison.backup.playbackRate=speed;
 const slow=speed===.25;
 $('toggleIce').setAttribute('aria-pressed',String(slow));
 $('toggleIce').title=slow?'恢复原速（I）':'全景、原片与原声同步慢放（I）';
 $('rate').value=[...$('rate').options].find(o=>Number(o.value)===speed).value;
}
function toggleSlow(){
 if(!state.ready)return;
 setRate(movie.playbackRate===.25?1:.25);
 wake();
}
$('toggleIce').onclick=toggleSlow;
$('farLeap').onclick=()=>watchSection(1254);
$('farEarth').onclick=()=>watchSection(4656);
$('watchIce').onclick=()=>watchSection(1885);
$('watchBasin').onclick=()=>watchSection(1975);
$('skipIce').onclick=()=>{
 if(state.route<0)return;
 jump(routes[state.route].source_resume);play();
};
let studyResume=false;
$('scrubIce').onpointerdown=e=>{
 state.seeking=true;studyResume=!movie.paused;
 movie.pause();e.target.setPointerCapture(e.pointerId);
};
$('scrubIce').oninput=e=>{
 const route=routes[state.route];
 if(route)seekView(route.from_frame-1+Number(e.target.value));
};
$('scrubIce').onlostpointercapture=()=>{
 state.seeking=false;
 if(studyResume)play();
 studyResume=false;
};
$('start').onclick=()=>openWith('vr');
$('compare').onclick=()=>openWith('both');
$('studio').onclick=()=>openWith('triple');
$('play').onclick=togglePlayback;
$('rate').onchange=e=>{
 setRate(Number(e.target.value));
 e.target.blur();wake();
};
$('back').onclick=()=>step(-1);
$('next').onclick=()=>step(1);
$('reset').onclick=()=>camera.home();
$('brand').tabIndex=-1;
$('brand').onclick=()=>{
 if(state.cover)return;
 movie.pause();
 jump(0);
 setMode('vr');
 showPanel(false);
 state.cover=true; body.classList.add('cover');
 comparison.backup?.pause();comparison.release();
 $('lockup').append($('iceTools'));
 $('brand').tabIndex=-1;
 camera.home();refresh();
};
function focusLinks(){
 const options=new URLSearchParams({view:state.frame>=4590?'follow':'all',frame:String(state.frame)});
 if(!useRoutes)options.set('native','1');
 if(movie.playbackRate===.25)options.set('slow','1');
 if(useRoutes)options.set('routes','1');
 if(state.route>=0)options.set('sub',String(state.at-routes[state.route].from_frame+1));
 $('seeMap').href='../05_翻身掠地/FirstFlight_05_Trajectory.html?v='+Date.now().toString(36)+'#'+options;
 $('seeActor').href='FirstFlight_06_Hand_Comparison_1080p.mp4';
 $('seeGuide').href='FirstFlight_06_8K_360.mp4';
}
$('keys').onclick=()=>{ focusLinks();$('help').showModal();wake(); };
$('seeMap').onclick=$('seeGuide').onclick=$('seeActor').onclick=()=>{movie.pause();focusLinks();};
$('closeHelp').onclick=()=>$('help').close();
$('help').onclick=e=>{
 if(e.target!==$('help'))return;
 const r=e.target.getBoundingClientRect();
 if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)e.target.close();
};
$('help').onclose=wake;
$('index').onclick=$('segment').onclick=()=>showPanel($('panel').hidden);
$('closePanel').onclick=()=>showPanel(false);
for(const el of document.querySelectorAll('[data-view]'))el.onclick=()=>setMode(el.dataset.view);
function mute(){
 if(movie.volume===0){movie.volume=.65;movie.muted=false;}
 else movie.muted=!movie.muted;
}
$('mute').onclick=mute;
$('volume').oninput=e=>{ movie.volume=+e.target.value/100;movie.muted=false; };
onActive('volumechange',()=>{
 const level=movie.muted?0:Math.round(movie.volume*100);
 $('volume').value=level;
 $('volume').style.setProperty('--level',level+'%');
 icon($('mute'),level?'sound':'mute',level?'静音（M）':'打开声音（M）');
});
function full(){return document.fullscreenElement||document.webkitFullscreenElement;}
async function fullscreen(){
 try{
  if(full())await (document.exitFullscreen||document.webkitExitFullscreen).call(document);
  else{
   const root=document.documentElement;
   await (root.requestFullscreen||root.webkitRequestFullscreen).call(root);
  }
 }catch(e){notice('当前浏览器不允许网页全屏，可从浏览器菜单进入全屏。');}
}
for(const el of document.querySelectorAll('.maximize'))el.onclick=fullscreen;
function changed(){
 for(const el of document.querySelectorAll('.maximize'))icon(el,full()?'exit':'full',full()?'退出全屏（F）':'全屏（F）');
 wake();
}
document.addEventListener('fullscreenchange',changed);
document.addEventListener('webkitfullscreenchange',changed);
const seek=$('seek'),scrubber=$('scrubber');
let resume=false;
function peek(f){
 const i=shotAt(toFilm(f)), shot=shots[i];
 const gap=routes[routeAt(f)];
 $('peekShot').textContent=gap?'跨场 '+pad(f-gap.from_frame+1)+' / '+gap.frames:pad(shot.i)+'  '+shot.title;
 $('peekTime').textContent=clock(f);
 if($('thumb').dataset.index!==String(i)) {
  $('thumb').src=thumbs[i];$('thumb').dataset.index=i;
 }
 const w=scrubber.clientWidth, inset=Math.min(w*.45,98);
 $('peek').style.left=clamp(w*f/end,inset,w-inset)+'px';
 scrubber.classList.add('peeking');
}
seek.onpointerdown=e=>{
 state.seeking=true;resume=!movie.paused;movie.pause();
 seek.setPointerCapture(e.pointerId);
};
seek.oninput=()=>{seekView(+seek.value);peek(+seek.value);};
seek.onpointermove=e=>{
 if(state.seeking)peek(+seek.value);
 else peek(clamp(Math.round((e.clientX-seek.getBoundingClientRect().left)*end/seek.clientWidth),0,end));
};
seek.onpointerleave=seek.onblur=()=>scrubber.classList.remove('peeking');
seek.onlostpointercapture=()=>{
 if(!state.seeking)return;
 state.seeking=false;
 scrubber.classList.remove('peeking');
 if(resume)play();
 resume=false;
};
const frameNumber=s=>Number(String(s??'').normalize('NFKC').trim().replace(/^f\s*/i,''));
$('frame').onfocus=e=>{movie.pause();e.target.select();};
$('frame').onblur=e=>{
 const s=e.target.value.trim();
 const value=frameNumber(s);
 if(s&&/^f?\s*\d+$/i.test(s.normalize('NFKC'))&&value>=0&&value<=last){
  if(value!==state.frame)jump(value);
 }else if(s)notice('请输入原片帧号 F0 到 F'+last+'，例如 F1955。');
 e.target.value=pad(state.frame,4);
};
$('frame').onkeydown=e=>{
 if(e.key==='Escape')e.target.value=pad(state.frame,4);
 if(e.key==='Escape'||e.key==='Enter'){e.preventDefault();e.target.blur();}
 e.stopPropagation();
};
updateTimeline();tick(0);

// Gestures, keyboard access, and unobtrusive controls during playback.
let idleTimer,dragTimer,tapTimer,lastTap=0;
function wake(){
 clearTimeout(idleTimer);
 body.classList.remove('idle');
 if(!state.cover && state.mode!=='triple' && !movie.paused) idleTimer=setTimeout(()=>{
  if(movie.paused||state.seeking||!$('panel').hidden||$('help').open)return;
  scrubber.classList.remove('peeking');
  body.classList.add('idle');
 },2600);
}
function glimpse() {
 if(!state.cover)return;
 clearTimeout(dragTimer);
 body.classList.add('dragging');
 dragTimer=setTimeout(()=>{if(!points.size)body.classList.remove('dragging');},850);
}
const points=new Map();
const dist=()=>{
 const [a,b]=points.values();
 return Math.hypot(a.x-b.x,a.y-b.y);
};
let moved=false;
sphere.onpointerdown=e=>{
 if(e.button!==0)return;
 if(!$('panel').hidden && innerWidth<1050){showPanel(false);return;}
 sphere.setPointerCapture(e.pointerId);
 points.set(e.pointerId,{x:e.clientX,y:e.clientY});
 moved=points.size>1;
};
sphere.onpointermove=e=>{
 const old=points.get(e.pointerId);
 if(!old)return;
 const dx=e.clientX-old.x, dy=e.clientY-old.y;
 if(!moved && Math.abs(dx)+Math.abs(dy)<3)return;
 moved=true;
 const startDist=points.size===2?dist():0;
 points.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(points.size===2)camera.zoom*=Math.max(1,startDist)/Math.max(1,dist());
 else{
  const [w,h]=camera.scale();
  camera.yaw-=Math.atan2(2*dx*w,sphere.clientWidth)/rad;
  camera.pitch+=Math.atan2(2*dy*h,sphere.clientHeight)/rad;
 }
 camera.redraw();glimpse();
};
function release(e){
 if(!points.delete(e.pointerId))return;
 if(points.size)return;
 if(moved || e.type!=='pointerup'){glimpse();return;}
 if(performance.now()-lastTap<300 && lastTap){
  clearTimeout(tapTimer);camera.home();lastTap=0;
 }else{
  lastTap=performance.now();
  if(!state.cover)tapTimer=setTimeout(togglePlayback,305);
 }
}
sphere.onpointerup=sphere.onpointercancel=sphere.onlostpointercapture=release;
sphere.addEventListener('wheel',e=>{
 e.preventDefault();
 camera.zoom*=Math.exp(clamp(e.deltaY*(e.deltaMode? .036 : .00145),-.25,.25));
 camera.redraw();glimpse();wake();
},{passive:false});
original.onclick=togglePlayback;
document.addEventListener('pointermove',wake,{passive:true});
document.addEventListener('pointerdown',wake,{passive:true});
document.addEventListener('focusin',wake);
document.addEventListener('keydown',e=>{
 wake();
 if(e.altKey||e.ctrlKey||e.metaKey||$('help').open)return;
 if(e.key==='Escape'){showPanel(false);return;}
 if(e.key==='?'){$('keys').click();return;}
 if(e.target.tagName==='SELECT'||(e.target.tagName==='INPUT' && e.key.startsWith('Arrow')))return;
 const k=e.key.toLowerCase();
 if(e.repeat&&!['arrowleft','arrowright','arrowup','arrowdown',',','.'].includes(k))return;
 switch(k){
  case ' ':togglePlayback();break;
  case '1':setMode('vr');break;
  case '2':setMode('both');break;
  case '3':setMode('flat');break;
  case '4':setMode('triple');break;
  case 'v':setMode(state.mode==='flat'?'vr':'flat');break;
  case 'i':toggleSlow();break;
  case 'h':$('seeMap').click();break;
  case 't':watchSection(1254);break;
  case 'o':watchSection(4656);break;
  case 'j':watchSection(1885);break;
  case 'k':watchSection(1975);break;
  case 'g':toggleRoutes();break;
  case 'l':showPanel($('panel').hidden);break;
  case 'm':mute();break;
  case 'f':fullscreen();break;
  case 'r':camera.home();break;
  case 'b':case 'd':
   if(state.mode==='flat')setMode('both');
   camera.yaw=k==='b'?-180:0;camera.pitch=k==='d'?-79:0;camera.zoom=1;camera.redraw();glimpse();break;
  case ',':case '，':step(-1);break;
  case '.':case '。':step(1);break;
  case '[':goScene(state.shot-1);break;
  case ']':goScene(state.shot+1);break;
  case 'home':jump(0);break;
  case 'end':movie.pause();jump(last);break;
  case 'arrowleft':case 'arrowright':case 'arrowup':case 'arrowdown':
   if(state.mode==='flat')return;
   camera.yaw+=k==='arrowleft'?-6:k==='arrowright'?6:0;
   camera.pitch+=k==='arrowup'?5:k==='arrowdown'?-5:0;
   camera.redraw();glimpse();break;
  default:return;
 }
 e.preventDefault();
});

// Streaming local archive. Never construct a monolithic base64 data URL.
function checkReady(){
 if(state.ready || !comparison.bytes || films.some(film=>film.readyState<2))return;
 if(config.orbit&&!sphere.getContext('webgl2')){
  config.orbit=false;body.classList.remove('withOrbit');
 }
 state.ready=true;
 body.classList.remove('loading');
 $('index').disabled=false;
 openLocation();
}
function openLocation(){
 if(!state.ready)return;
 const options=new URLSearchParams([...new URLSearchParams(location.hash.slice(1)),...new URLSearchParams(location.search)]);
 setRate(options.get('slow')==='1'?.25:1);
 const mode=options.get('view')||(options.has('frame')?'triple':null);
 if(['triple','both','flat','vr'].includes(mode)){
  movie.pause();
  showPanel(false);setMode(mode);
  let src=clamp(Math.round(frameNumber(options.get('frame'))||0),0,last);
  selectClock(mode==='triple'&&options.get('routes')==='1'&&!options.has('native'));
  const part=Math.round(Number(options.get('sub'))||0);
  // Archived links used 96 sub-samples to describe the same six-frame
  // displacement. Convert their position to an original source frame once.
  if(src===1952&&part>0)src+=Math.round(6*clamp(part,0,96)/96);
  const segment=useRoutes&&routes.find(x=>x.source_hold===src);
  seekView(toScreen(src)+(segment?clamp(part,0,segment.frames):0));
  camera.yaw=clamp(Number(options.get('yaw'))||0,-180,180);
  camera.pitch=clamp(Number(options.get('pitch'))||0,-90,90);
  camera.zoom=1;camera.redraw();
  if(mode==='triple'&&src>=4590&&options.get('map')!=='all')syncModel(true,true);
  if(options.get('muted')==='1'&&!movie.muted)mute();
  if(options.get('play')==='1')play();
 }
}
window.addEventListener('hashchange',openLocation);
$('index').disabled=true;
for(const film of films){
 film.addEventListener('loadeddata',checkReady);
 film.addEventListener('canplay',checkReady);
}
const archive={
 total:0, used:0, name:'', parts:null, bytes:null, blobs:{},
 begin(name,size){
  this.name=name; this.used=0; this.size=size;
  if(name!=='reference')this.parts=[];
  else this.bytes=new Uint8Array(size);
 },
 part(){
  const node=document.currentScript.previousElementSibling;
  const text=node.textContent;
  let block;
  if(Uint8Array.fromBase64)block=Uint8Array.fromBase64(text);
  else{
   const decoded=atob(text);
   block=new Uint8Array(decoded.length);
   for(let i=0;i<block.length;i++)block[i]=decoded.charCodeAt(i);
  }
  node.remove();
  if(this.parts)this.parts.push(block);
  else this.bytes.set(block,this.used);
  this.used+=block.length;
  this.total+=block.length;
  $('percent').textContent=Math.round(100*this.total/config.size)+'%';
 },
 finish(){
  if(this.used!==this.size){notice('影片文件读取不完整。请重新打开完整的 HTML 文件。',true);return;}
  if(this.parts){
   this.blobs[this.name]=new Blob(this.parts);
   this.parts=null;
  }else{
   comparison.bytes=this.bytes;this.bytes=null;
   for(const [i,layout] of config.layouts.entries()){
    const film=films[i];
    const source=new Blob(layout.map(name=>this.blobs[name]),{type:'video/mp4'});
    film.src=URL.createObjectURL(source);film.load();
   }
   if(this.blobs.orbit)orbitURL=URL.createObjectURL(new Blob([this.blobs.orbit],{type:'text/html;charset=utf-8'}));
   this.blobs=null;
  }
  checkReady();
 }
};
