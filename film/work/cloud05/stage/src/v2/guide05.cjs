const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),fs=require('node:fs'),url=require('node:url'),path=require('node:path');
const dry=process.argv.includes('--dry'),dir=path.resolve(dry?'work/guide05':(fs.existsSync('../../../delivery/.cloud05/.cloud-build')?'../../../delivery/.cloud05':'../../../delivery/05_翻身掠地')),home=url.pathToFileURL(path.join(dir,'00_初次飞行_05.html')).href;
(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
const errors=[],hits=[];
try{
 const p=await b.newPage({offline:true,viewport:{width:1376,height:852}});
 p.setDefaultTimeout(15000);
 p.on('pageerror',e=>errors.push(e.message.slice(0,165)));p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,165))});
 p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url().slice(0,175))});
 await p.goto(home);await p.waitForFunction(()=>movie.readyState>=1);
 const snap=async n=>p.screenshot({path:'work/guide05/'+(dry?'test_':'final_')+n+'.jpg',quality:90,type:'jpeg',fullPage:true});
 for(const [width,height]of [[1376,852],[390,834],[320,667],[844,390],[1240,760],[1680,1050]]){
   await p.setViewportSize({width,height});
   const size=await p.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.clientWidth,document.querySelectorAll('.chap').length]);
   if(size[0]>size[1]||size[2]!==9)errors.push('viewport '+[width,height,...size]);
   if([1376,390,1240].includes(width))await snap('cover'+width);
 }
 await p.setViewportSize({width:1376,height:852});
 await p.click('#start');
 await p.waitForFunction(()=>!movie.paused&&movie.currentTime>.05);await p.evaluate(()=>movie.pause());
 for(const k of [1254,1732,2070,3210,3542,3793,4050,4656,0]){
    await p.click('[data-frame="'+k+'"]');await p.waitForFunction(k=>!movie.seeking&&!movie.paused&&movie.readyState>=2&&Math.abs(movie.currentTime*fps-k)<30,k);
    hits.push(await p.evaluate(()=>{movie.pause();return [f,Math.round(movie.currentTime*fps),active]}));
 }
 const cue=async j=>{
  await p.evaluate(j=>{timeline.value=j;timeline.dispatchEvent(new Event('input'));},j);
  await p.waitForFunction(j=>!movie.seeking&&f===j&&movie.readyState>=2&&Math.floor(movie.currentTime*fps)===j,j);
 };
 const smooth=await p.evaluate(()=>!!src.smooth);
 const sample=smooth?[1296,1349,1424,1823,1955,3225,3343,3997,4321,4719,4854,4880]:[1424,3343,3997,4789,4854,4880];
 const cycle=()=>view==='pov'?'quad':(view==='quad'&&src.smooth?'smooth':'pov');
 for(const i of sample){
   await cue(i);
   const target=await p.evaluate(cycle);await p.click('[data-view="'+target+'"]');
   await p.waitForFunction(i=>!movie.seeking&&f===i&&movie.readyState>=2&&Math.floor(movie.currentTime*fps)===i&&movie.paused,i);
   assert(await p.evaluate(view=>movie.videoWidth===(view==='quad'?3840:1920),target));
   assert(await p.evaluate(view=>movie.currentSrc.endsWith(src[view]),target));
   assert(await p.evaluate(i=>$('triple').hash==='#frame='+i+'&view=triple'&&$('model').hash==='#frame='+i+'&view='+(i>=4590?'follow':'local'),i));
   if(!dry&&[1424,3343,3997,4854].includes(i))await snap('cue'+i);
 }
 for(const [i,deg] of [[4719,23],[4789,90],[4847,145],[4880,180]]){
    await p.click('[data-pose="'+i+'"]');await p.waitForFunction(k=>!movie.seeking&&movie.paused&&f===k,i);
    const value=await p.evaluate(()=>[document.querySelector('#turnValue').innerText,document.querySelector('#turnBasis').innerText]);
    assert(value[0].includes(String(deg)),value);
    if(i===4880)assert(value[1].includes('背朝地球'));
 }
 await snap('finalpose');
 if(!dry && smooth){
    for(let i=0;i<2;i++){
      await p.click('#cloudCue');
      await p.waitForFunction(()=>f===1582&&view==='smooth'&&movie.paused&&!movie.seeking&&movie.readyState>=2&&Math.floor(movie.currentTime*fps*2)===3164);
      if(!i){await snap('cloud');await cue(1588);}
    }
    assert.equal(await p.evaluate(()=>$('cloudWipe').getAttribute('href')),'05_云层修复对照.html');
 }
 const a=await p.evaluate(()=>Array.from(document.links,x=>x.href));
 if(!dry)for(const dest of a)assert(fs.existsSync(url.fileURLToPath(dest)));
 const scrub=await p.locator('#scrub').boundingBox();
 await p.mouse.move(scrub.x+10,scrub.y+15);await p.mouse.down();await p.mouse.move(scrub.x+scrub.width*.68,scrub.y+15,{steps:8});await p.mouse.up();
 await p.waitForFunction(()=>!manual&&!movie.seeking&&Math.abs(f-3318)<50);
 await p.keyboard.press('ArrowLeft');await p.waitForFunction(()=>!movie.seeking);
 await p.click('[data-frame="4656"]');await p.waitForFunction(()=>!movie.paused&&!movie.seeking&&f>=4656);
 const before=await p.evaluate(()=>f),next=await p.evaluate(cycle);
 await p.click('[data-view="'+next+'"]');await p.waitForFunction(b=>!movie.paused&&!movie.seeking&&movie.readyState>=2&&Math.abs(f-b)<40,before);
 await p.evaluate(()=>movie.pause());
 await p.click('#repeat');
 for(const [i,start] of [[1726,1254],[4044,3793],[4875,4656]]){
   await cue(i);
   await p.evaluate(()=>movie.play());
   await p.waitForFunction(j=>repeating&&!movie.seeking&&!movie.paused&&f>=j&&f<j+36,start);
   await p.evaluate(()=>movie.pause());
 }
 await p.keyboard.press('l');assert.equal(await p.evaluate(()=>repeating),false);
 for(const [code,start] of [['t',1254],['o',4656]]){
   await p.keyboard.press(code);await p.waitForFunction(j=>!movie.seeking&&!movie.paused&&f>=j&&f<j+36,start);
   await p.evaluate(()=>movie.pause());
 }
 for(const [i,mode] of [[1424,'quad'],[4854,'pov'],[1952,smooth?'smooth':'pov']]){
  await p.goto(home+'#frame='+i+'&view='+mode);
  await p.waitForFunction(([j,name])=>movie.paused&&movie.readyState>=2&&!movie.seeking&&f===j&&Math.floor(movie.currentTime*fps)===j&&view===name,[i,mode]);
 }
 assert.deepEqual(errors,[]);
 console.log('Offline guide PASS',hits.length,'chapter seeks,',sample.length,'exact switches, 3 loops, direct links, drag, keyboard and live switch. Issues',errors);
 fs.writeFileSync('work/guide05/'+(dry?'dryqa':'qa')+'.json',JSON.stringify({hits,sample,smooth,errors},null,2));
}finally{if(errors.length)console.log(errors);await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
