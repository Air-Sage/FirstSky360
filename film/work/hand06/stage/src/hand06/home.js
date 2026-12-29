'use strict';
const data=%%INFO%%;
const $=id=>document.getElementById(id), film=$('film'),range=$('seek'),group=$('chapters'), tabs=[...document.querySelectorAll('[data-mode]')];
const fps=24000/1001, fmt=(t,m=true)=>{let ms=Math.round(t*1000),sec=Math.floor(ms/1000);return String(Math.floor(sec/60)).padStart(2,'0')+':'+String(sec%60).padStart(2,'0')+(m?'.'+String(ms%1000).padStart(3,'0'):'')};
const all=[[0,'舱门打开'],[960,'张掌与握拳'],[1254,'三连跳'],[1536,'云下加速'],[1732,'失速与穿山'],[2070,'撑冰起身'],[2982,'右拳触雪'],[3210,'二次起飞'],[3542,'低掠草原'],[3793,'贴海破浪'],[4050,'峡谷穿拱'],[4590,'云顶松拳'],[4686,'翻身掠地']];
const plans={
 smooth:{src:'FirstFlight_06_PICO_Preview_48fps_1080p.mp4',rate:fps*2,count:9762,step:2,chapters:all.map(([a,n])=>[a*2,n])},
 pov:{src:'FirstFlight_06_PICO_Preview_1080p.mp4',rate:fps,count:4881,step:1,chapters:all},
 quad:{src:'FirstFlight_06_Quad_4K.mp4',rate:fps,count:4881,step:1,chapters:all},
 reel:{src:'FirstFlight_06_Hand_Comparison_1080p.mp4',rate:fps*2,count:960,step:2,chapters:[[0,'张掌与握拳'],[144,'双拳向前'],[336,'手掌撑冰'],[528,'右拳触雪'],[720,'高空松手'],[816,'翻身掠地']],title:'手部动作'},
 contact:{src:'FirstFlight_06_Contact_Slow_1080p.mp4',rate:fps,count:192,step:2,chapters:[[0,'右手下落'],[62,'四指收拢'],[88,'拳峰触雪'],[108,'拇指内收'],[122,'拇指扣合'],[136,'握紧蓄力']],title:'侧面慢放'},
 studio:{src:'FirstFlight_06_Hand_Studio.mp4',rate:24,count:288,step:1,chapters:[[0,'手背'],[56,'四指弯曲'],[103,'握紧'],[145,'虎口与指甲'],[194,'舒展'],[243,'掌心']],title:'摄影棚环拍'}
};
const cut=data.cut, clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), sl=(v,max)=>Math.floor(clamp(v,0,max)),where=(a,x)=>a.reduce((p,[k],j)=>x>=k?j:p,0);
let mode='smooth',plan=plans.smooth,active=-1,frame=0,pos=0,stored=0,ready=false,loop=false,ticket=0,stick=false,resume=false,stops=[],chart=[],currentHash='';
const sourceAt=j=>mode==='reel'?cut[j]/2:mode==='contact'?2982+j/2:mode==='studio'?null:j/plan.step;
function inPlan(f){
 if(mode==='reel'){
  let k=cut.indexOf(Math.round(f*2));return k<0?0:k;
 }
 if(mode==='contact')return f<2982||f>=3078?0:Math.floor((f-2982)*2);
 return mode==='studio'?0:Math.floor(f*plan.step);
}
function fill(){
 active=-1;$('sideTitle').textContent=plan.title||'飞行章节';range.max=plan.count-1;
 group.replaceChildren();
 stops=plan.chapters.map(([j,title])=>{
  const b=document.createElement('button');b.className='jump';b.dataset.step=j;
  b.innerHTML='<time>'+fmt(j/plan.rate,false)+'</time><strong>'+title+'</strong>';
  let t=sourceAt(j);b.title=t===null?'环拍 '+fmt(j/24):'F'+t+'　'+fmt(t/fps);b.onclick=()=>seek(j,true);group.append(b);return b;
 });
 tabs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
 const vals=Array.from({length:plan.count},(_,j)=>{
  if(mode==='studio')return data.grip[j]*1.0;
  if(mode==='contact')return data.touch[j];
  return Math.log1p(data.speed[sourceAt(j)*2]/20)
 });
 let yMax=Math.max(1,...vals);
 chart=vals.map(v=>64-58*v/yMax);
 const n=Math.min(plan.count,1501), coords=Array.from({length:n},(_,j)=>{
  const i=Math.round(j*(plan.count-1)/(n-1));return [(j*1600/(n-1)).toFixed(1),chart[i].toFixed(2)].join(' ');
 });
 const line='M'+coords.join(' L');
 $('shape').setAttribute('d',line);$('area').setAttribute('d',line+' L1600 70 H0 Z');
 $('ruler').innerHTML=Array.from({length:9},(_,k)=>'<span>'+fmt((plan.count/plan.rate)*k/8,false)+'</span>').join('');
 $('basis').textContent=mode==='contact'?'原片时间 · 半速':mode==='studio'?'环拍时间':'原片时间';
 $('parameter').textContent=mode==='contact'?'距雪面 1 mm 内的顶点':mode==='studio'?'握拳幅度':'飞行速度';
 $('scope').title=mode==='contact'?'网格接触范围，仅供动作检查':mode==='studio'?'握拳幅度':'模型速度，纵轴为对数刻度';
}
function display(j,manual=false){
 j=sl(j,plan.count-1);pos=j;
 const f=sourceAt(j),key=where(plan.chapters,j);
 if(f!==null){frame=f;stored=f}
 const fi=Math.floor(frame);
 if(key!==active){
  active=key;
  stops.forEach((el,i)=>el.setAttribute('aria-current',String(i===key)));
  const el=stops[key],wrapper=group.getBoundingClientRect(),r=el.getBoundingClientRect();
  if(r.top<wrapper.top||r.bottom>wrapper.bottom)group.scrollTop+=r.top-wrapper.top-(wrapper.height-r.height)*.37;
  if(r.left<wrapper.left||r.right>wrapper.right)group.scrollLeft+=r.left-wrapper.left-(wrapper.width-r.width)*.42;
 }
 const mark=mode==='studio'?'#'+String(j+1).padStart(3,'0'):'F'+String(fi).padStart(4,'0')+(f%1?'.5':'');
 $('code').textContent=mark;
 const t=fmt(f===null?j/24:f/fps);
 $('clock').textContent=t;
 const v=data.speed[frame*2];
 let label=plan.chapters[active][1];
 $('speed').textContent=mode==='studio'?Math.round(data.grip[j]*100)+'%':mode==='contact'?data.touch[j]+' 个':v>=1000?(v/1000).toFixed(2)+' km/s':v.toFixed(1)+' m/s';
 if(!plan.title){
  if(frame>=1269&&frame<=1462){
   const hop=frame<=1321?0:frame<=1378?1:2;
   label='第'+['一','二','三'][hop]+'跳　'+data.leaps[2*(frame-1269)]+' / '+[200,360,801][hop]+' m';
  }
  if(frame>=4686){
   const n=2*(frame-4686), angle=Math.round(data.turn[n]);
   label=(angle===180?'背朝地球':'翻身 '+angle+'°')+'　海拔 '+data.alt[n].toFixed(1)+' km';
  }
 }
 $('event').textContent=label;
 $('marker').style.left=(j*100/(plan.count-1))+'%';
 $('marker').style.setProperty('--h',(chart[j]/.70)+'%');
 range.value=j;range.setAttribute('aria-valuetext',mark+' '+t);
 const vr='FirstFlight_06_Review.html#frame='+fi+'&native=1&yaw='+data.head[fi][0]+'&pitch='+data.head[fi][1]+'&view=';
 $('triple').href=vr+'triple';$('free').href=vr+'vr';
 $('model').href='FirstFlight_06_Trajectory.html#frame='+fi+'&view='+(fi>=4590?'follow':'local');
 if(manual&&ready)bookmark();
}
function bookmark(){
 const h='#frame='+stored+'&view='+mode+(mode==='studio'?'&index='+pos:'');
 if(h===currentHash)return;
 try{history.replaceState(null,'',h);currentHash=h}catch{}
}
function reveal(){ready=true;$('start').hidden=true;film.controls=true;}
function seek(j,play){
 const now=++ticket;
 reveal();film.pause();display(j,true);
 const begin=()=>{
  if(now!==ticket)return;
  film.currentTime=(pos+.04)/plan.rate;
  if(play)film.play().catch(()=>{});
 };
 if(film.readyState>=1)begin();else film.addEventListener('loadedmetadata',begin,{once:true});
}
function setMode(name,requested,play){
 if(!Object.hasOwn(plans,name))name='smooth';
 const target=requested??stored, run=play??!film.paused;
 if(name!==mode){
   ++ticket;film.pause();mode=name;plan=plans[name];$('error').hidden=true;
   film.src=plan.src;film.load();fill();
 }
 let j=inPlan(target);
 if(name==='studio'&&requested!==undefined)j=Number(new URLSearchParams(location.hash.slice(1)).get('index'))||0;
 seek(j,run);
}
function sync(seconds){
 if(!ready||film.seeking||stick)return;
 const q=Math.floor(seconds*plan.rate+.0002);
 if(loop&&!film.paused&&active>=0){
  const next=plan.chapters[active+1]?.[0]??plan.count;
  if(pos<next&&q>=next&&q-next<13){seek(plan.chapters[active][0],true);return}
 }
 display(q);
}
function route(){
 const h=new URLSearchParams(location.hash.slice(1)),a=Number(h.get('frame')||0);
 const f=Number.isFinite(a)?clamp(a,0,4880.5):0;
 stored=f;
 if(h.has('frame')||h.has('view'))setMode(h.get('view')||'smooth',f,false);else display(0);
}
$('start').onclick=()=>seek(0,true);
function toggle(){if(!ready||film.ended)seek(0,true);else if(film.paused)film.play().catch(()=>{});else film.pause()}
$('loop').onclick=()=>{loop=!loop;$('loop').setAttribute('aria-pressed',String(loop))};
$('next').onclick=()=>seek(pos+1,false);$('prev').onclick=()=>seek(pos-1,false);
for(const b of tabs)b.onclick=()=>{if(b.dataset.mode!==mode)setMode(b.dataset.mode)};
range.onpointerdown=()=>{stick=true;resume=!film.paused;film.pause()};
range.oninput=()=>seek(+range.value,false);
function finish(){if(!stick)return;stick=false;seek(+range.value,resume)}
window.addEventListener('pointerup',finish);window.addEventListener('pointercancel',finish);
range.onchange=finish;
document.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey||e.target===range||e.target===film||e.target.tagName==='INPUT')return;
 if(e.code==='Space'&&!e.target.closest('button,a')){e.preventDefault();toggle()}
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();seek(pos+(e.key==='ArrowRight'?1:-1)*(e.shiftKey?Math.round(plan.rate):1),false)}
 if(e.key.toLowerCase()==='l')$('loop').click();
});
film.onplay=reveal;
film.onpause=()=>{if(ready&&!film.seeking&&!stick)bookmark()};
film.onseeked=()=>sync(film.currentTime);
film.onended=()=>loop?seek(plan.chapters[active][0],true):display(plan.count-1,true);
film.onerror=()=>{$('error').hidden=false};
if(film.requestVideoFrameCallback){
 const draw=(_,meta)=>{if(!film.paused)sync(meta.mediaTime);film.requestVideoFrameCallback(draw)};
 film.requestVideoFrameCallback(draw);
}else film.ontimeupdate=()=>sync(film.currentTime);
window.addEventListener('hashchange',route);
fill();route();
