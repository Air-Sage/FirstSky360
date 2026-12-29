// There is one source clock. During the insert the picture and its audio stay at the
// last visible entrance frame. Only the simulation clock and the viewer advance.
let playStarted=0,playFrame=0,needResume=false,mediaOK=true,requested=null,holding=false,holdBase=0
function cue(n){
  if(!mediaOK)return
  let t=(n+.16)/F
  if(movie.readyState>=1)movie.currentTime=t
  else requested=n
}
function jump(n,stop=true){ if(Number.isFinite(n))seekView(toScreen(n),stop) }
function seekView(n,stop=true){
  if(!Number.isFinite(n))return
  if(stop&&playing)pause()
  n=clamp(Math.round(n),0,screenLast())
  let src=toFilm(n)
  holding=fillIce&&n>HOLD&&n<=HOLD+EXTRA
  subframe=holding?n-HOLD:0
  move(src,true)
  if(holding)movie.pause()
  if(!holding||Math.abs(movie.currentTime*F-HOLD)>.6)cue(src)
  playStarted=performance.now();playFrame=f;holdBase=subframe
}
movie.onloadedmetadata=()=>{if(requested!=null){cue(requested);requested=null}}
movie.onerror=()=>{mediaOK=false;$('sound').disabled=true;document.querySelector('.filmTag').textContent='当前浏览器无法解码原片'}
function playUI(){
  let label=playing?'暂停':holding?'继续补演':'同步播放'
  $('play').innerHTML=icon(playing?'pause':'play')+'<span>'+label+'</span>'
  $('play').setAttribute('aria-label',label);$('play').title=label+' · 空格'
  document.body.classList.toggle('playing',playing)
}
function pause(){
  playing=false;movie.pause();playUI()
}
function mediaPlay(){
  if(mediaOK)movie.play().catch(e=>{if(e.name!=='AbortError'&&playing&&!holding){movie.muted=true;movie.play().catch(()=>{mediaOK=false})}})
}
function resume(){
  if(f===last)jump(loop?stages[k].f:0)
  playStarted=performance.now();playFrame=f;playing=true
  if(fillIce&&f===HOLD){holding=true;holdBase=subframe;movie.pause();cue(HOLD)}
  else mediaPlay()
  playUI()
}
function toggle(){if(playing)pause();else resume()}
function advance(n){
  if(!playing||holding)return
  if(loop&&(n>=stages[k].e||n<stages[k].f)){
    jump(stages[k].f,false);if(movie.paused&&mediaOK)resume();return
  }
  if(fillIce&&f<=HOLD&&n>=HOLD){
    movie.pause();holding=true;subframe=holdBase=0;playStarted=performance.now()
    cue(HOLD);move(HOLD);return
  }
  if(n!==f&&n>=f)move(n)
}
function finishInsert(){
  holding=false;subframe=holdBase=0;playFrame=HOLD+1;playStarted=performance.now()
  cue(HOLD+1);move(HOLD+1)
  if(playing)mediaPlay()
  playUI()
}
function onFrame(now,props){
  if(playing&&mediaOK&&!holding&&!movie.seeking&&Math.abs(props.mediaTime-movie.currentTime)<.23)advance(Math.round(props.mediaTime*F))
  movie.requestVideoFrameCallback(onFrame)
}
if(movie.requestVideoFrameCallback)movie.requestVideoFrameCallback(onFrame)
movie.onended=()=>{if(loop){jump(stages[k].f,false);resume()}else{pause();move(last)}}
function raf(t){
  if(playing){
    if(holding){
      let n=holdBase+Math.floor(Math.max(0,t-playStarted)*F/1000*(+$('rate').value))
      if(n>EXTRA)finishInsert()
      else if(n!==subframe){subframe=n;move(HOLD)}
    }else if(mediaOK){
      if(!movie.seeking&&(!movie.requestVideoFrameCallback||Math.abs(movie.currentTime*F-f)>2.1))advance(Math.floor(movie.currentTime*F))
    }else{
      let n=Math.floor(playFrame+(t-playStarted)*F/1000*(+$('rate').value));if(n>=N&&!loop)pause();else advance(n)
    }
  }
  graph();draw();requestAnimationFrame(raf)
}
function useFill(x){
  let was=playing;pause()
  fillIce=x;holding=false;subframe=0
  $('toggleIce').setAttribute('aria-pressed',String(fillIce))
  $('toggleIce').title=fillIce?'关闭补演，按原片时长播放':'开启补演，原片停在第 1952 帧'
  $('clockEnd').textContent='/ '+tc(screenLast()+1)
  $('toggleLabel').textContent=x?'补演开':'原时长'
  graphDirty=true
  jump(f)
  if(was)resume()
}
$('toggleIce').onclick=()=>useFill(!fillIce)
$('watchIce').onclick=()=>{
  pause()
  if(!fillIce)useFill(true)
  if(!document.body.classList.contains('compare'))$('compare').click()
  if(innerWidth<=950)toggleList(false)
  if(loop)$('loop').click()
  $('rate').value='1';movie.playbackRate=1
  jump(1885);choose('local');resume()
}
$('skipIce').onclick=()=>{finishInsert();if(!playing)resume()}
$('scrubIce').oninput=e=>seekView(HOLD+Math.round(+e.target.value))
$('scrubIce').onpointerdown=()=>{needResume=playing;pause()}
$('scrubIce').onpointerup=$('scrubIce').onpointercancel=()=>{if(needResume){needResume=false;resume()}}

