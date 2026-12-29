// Offline regression test for a generated comparison page, using a fresh
// headless Chrome. Keeps only the latest report and selected review images.
'use strict';
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const crypto=require('node:crypto');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const file=path.resolve(process.argv[2]||'review.html');
const url=pathToFileURL(file).href;
const directory=__dirname;
const local=name=>path.join(directory,'qa-'+name+'.jpg');
const report={file:path.basename(file),sha256:digest(fs.readFileSync(file)),checks:[],layouts:[],errors:[],requests:[]};
const ok=(criterion,msg)=>{assert.ok(criterion,msg);report.checks.push(msg)};
const state=p=>p.locator('#stage').evaluate(a=>({...a.dataset}));
const same=({model,frame,settled,playing,clay,...keep})=>keep;
async function settled(p,was=0){
  await p.waitForFunction(frame=>{
    const s=document.querySelector('#stage').dataset;
    return s.settled==='true'&&Number(s.frame)>frame;
  },was,{timeout:30000});
  return state(p);
}
async function step(p,action){
  const pre=await state(p);
  await action();
  return settled(p,Number(pre.frame));
}
async function capture(p,name){
  await p.screenshot({path:local(name),type:'jpeg',quality:96});
}
async function verifyLayout(p){
  const layout=await p.evaluate(()=>{
    const visible=[...document.querySelectorAll('button, input, a')].filter(x=>x.offsetWidth);
    const outside=[],blocked=[];
    for(const el of visible){
      const r=el.getBoundingClientRect(),id=el.id||el.textContent.trim();
      if(r.left<-.5||r.top<-.5||r.bottom>innerHeight+.5||r.right>innerWidth+.5)outside.push(id);
      const under=document.elementFromPoint((r.x+r.right)/2,(r.y+r.bottom)/2);
      if(!under||!(under===el||el.contains(under)))blocked.push(id);
    }
    const b=document.getElementById('hand').getBoundingClientRect();
    return {width:innerWidth,height:innerHeight,stage:[Math.round(b.width),Math.round(b.height)],buttons:visible.length,
            outside,blocked,scroll:[document.documentElement.scrollWidth-innerWidth,document.documentElement.scrollHeight-innerHeight]};
  });
  report.layouts.push(layout);
  const bad=layout.outside.length||layout.blocked.length||layout.scroll.some(x=>x>1);
  if(bad)throw new Error('Layout failure '+JSON.stringify(layout));
}
async function setupPage(browser,opt={},fragment=''){
  const p=await browser.newPage({offline:true,viewport:{width:1460,height:926},...opt});
  p.setDefaultTimeout(30000);
  p.on('pageerror',e=>report.errors.push(String(e.message).slice(0,360)));
  p.on('console',e=>{
    if(e.type()==='error'||(e.type()==='warning'&&/webgl|gl_|texture|framebuffer/i.test(e.text())))report.errors.push(e.text().slice(0,360));
  });
  p.on('request',r=>{if(!r.url().startsWith('file:')&&!r.url().startsWith('data:'))report.requests.push(r.url().slice(0,180))});
  await p.goto(url+fragment);
  await settled(p);
  return p;
}
async function desktop(browser){
  const p=await setupPage(browser);
  report.metadata=await p.evaluate(()=>manifest);
  const home=await state(p);
  ok(home.model==='new'&&home.view==='tilt'&&home.playing==='false'&&home.ready==='1','Default to the relaxed new hand');
  await verifyLayout(p);
  await capture(p,'default');
  const press=key=>step(p,()=>p.keyboard.press(key)),click=id=>step(p,()=>p.locator(id).click());
  const compare=async()=>{
    const {x,y,width,height}=await p.locator('#hand').boundingBox();
    const clip={x:x+width*.25,y:y+height*.17,width:.5*width,height:.66*height};
    const capture=d=>p.screenshot({clip,type:'png'}).then(digest);
    const current=await state(p),image=await capture();
    const then=await click('button[data-model="old"]'),prevImage=await capture();
    ok(then.model==='old'&&image!==prevImage,'Different 05 and 06 image at '+current.view);
    assert.deepEqual(same(then),same(current));
    const restored=await press('c');
    assert.deepEqual(same(restored),same(current));
    ok(restored.model==='new'&&await capture()===image,'A/B round trip preserves the exact camera, pose and image at '+current.view);
  };
  await compare();
  const f=await click('button[data-view="flight"]');
  ok(f.view==='flight'&&+f.pose===1,'Flight preset closes the hand');
  await capture(p,'fist');
  await compare();
  const palmed=await click('button[data-view="palm"]');
  ok(palmed.view==='palm'&&+palmed.pose===1,'Palm turn preserves grip');
  await capture(p,'palm');
  const open=await click('button[data-grip="0"]');
  ok(+open.pose===0,'Open-hand keyframe');
  const back=await press('2');
  ok(back.view==='back'&&+back.pose===0,'Dorsal preset preserves open pose');
  const white=await click('#white');
  ok(white.clay==='true'&&white.camera===back.camera,'Clay comparison preserves lighting and viewpoint');
  await capture(p,'clay');
  const skin=await press('w');
  ok(skin.clay==='false','Skin restored from clay');
  const half=await click('button[data-grip=".5"]');
  ok(+half.pose===.5,'Half grip keyframe');
  const partial=await step(p,()=>p.locator('#grip').evaluate(el=>{el.value='653';el.dispatchEvent(new Event('input'))}));
  ok(+partial.pose===.653,'Arbitrary precision scrubbing');
  const next=await press('ArrowRight'),fast=await press('Shift+ArrowLeft');
  ok(+next.pose===.663&&+fast.pose===.613,'Fine and coarse keyboard adjustment');
  const {x,y,width,height}=await p.locator('#hand').boundingBox();
  const mx=x+width*.5,my=y+height*.52;
  const drag=async (button,dx,dy)=>{
    await p.mouse.move(mx,my);await p.mouse.down({button});await p.mouse.move(mx+dx,my+dy,{steps:5});await p.mouse.up({button});
  };
  const orbit=await step(p,()=>drag('left',173,97));
  ok(orbit.view==='custom'&&orbit.camera!==fast.camera,'Mouse orbit');
  const pan=await step(p,()=>drag('right',49,-54));
  ok(pan.shift!==orbit.shift&&orbit.camera===pan.camera,'Right-button pan without orbit');
  const zoom=await step(p,()=>p.mouse.wheel(0,-193));
  ok(+zoom.zoom>1,'Anchored wheel zoom');
  await compare();
  const z1=await click('#plus'),z2=await click('#minus');
  ok(+z1.zoom>+zoom.zoom&&Math.abs(+z2.zoom- +zoom.zoom)<.002,'Zoom controls');
  const re=await click('#reset');
  ok(+re.zoom===1&&re.shift===home.shift&&re.view==='tilt'&&+re.pose===.613,'Reset view without changing hand pose');
  const full=await p.locator('#full').isVisible();
  if(full){
    await p.click('#full');await p.waitForFunction(()=>!!document.fullscreenElement);
    await p.click('#full');await p.waitForFunction(()=>!document.fullscreenElement);
    ok(true,'Fullscreen enter and exit');
  }
  await press('Home');
  for(const expected of ['0.5×','0.25×','1.5×']){await p.click('#speed');assert.equal(await p.locator('#speed').textContent(),expected)}
  await p.click('#play');
  await p.waitForFunction(()=>document.getElementById('stage').dataset.playing==='true');
  await p.waitForFunction(()=>+document.getElementById('stage').dataset.pose>.98,null,{timeout:29000});
  await p.waitForFunction(()=>+document.getElementById('stage').dataset.pose<.12,null,{timeout:29000});
  await p.keyboard.press('Space');const paused=await settled(p);
  ok(paused.playing==='false','Animation completes a closing and reopening cycle, then pauses');
  await p.waitForTimeout(180);ok(paused.pose===(await state(p)).pose,'Pause holds the exact pose');
  await p.keyboard.press('Space');await p.click('button[data-grip=".5"]');const override=await settled(p);
  ok(override.playing==='false'&&+override.pose===.5,'Manual pose selection interrupts playback');
  await p.click('#speed');ok(await p.locator('#speed').textContent()==='1×','Playback speed cycles back to normal');
  const m=await p.locator('#grip').boundingBox();
  await step(p,async()=>{await p.mouse.move(m.x+m.width*.5,m.y+m.height*.5);await p.mouse.down();await p.mouse.move(m.x+m.width*.27,m.y+m.height*.5,{steps:6});await p.mouse.up()});
  const afterDrag=await state(p);ok(+afterDrag.pose>.25&&+afterDrag.pose<.29,'Pointer scrubbing');
  for(const [width,height] of [[1280,720],[944,744],[640,720],[390,844],[320,568],[280,568],[844,390],[568,320]]){
    await step(p,()=>p.setViewportSize({width,height}));await verifyLayout(p);
  }
  ok(await p.evaluate(()=>document.getElementById('hand').getContext('webgl2').getError())===0,'WebGL2 desktop context clean');
  await p.close();
}
async function mobile(browser){
  const p=await setupPage(browser,{viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:2},'#view=palm&grip=0.61&model=old&clay=1');
  const start=await state(p);
  ok(start.model==='old'&&start.view==='palm'&&start.pose==='0.6100'&&start.clay==='true','Review fragment on an offline touch viewport');
  await step(p,()=>p.tap('button[data-model="new"]'));
  await step(p,()=>p.tap('#white'));
  await step(p,()=>p.tap('button[data-view="tilt"]'));
  await step(p,()=>p.tap('button[data-grip="0"]'));
  await verifyLayout(p);await capture(p,'mobile');
  const cdp=await p.context().newCDPSession(p);
  const touch=(type,points)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:points.map(([x,y],i)=>({x,y,id:i+1}))});
  const touchDrag=async(a,b)=>{await touch('touchStart',a);await touch('touchMove',b);await touch('touchEnd',[])};
  const pinch=await step(p,()=>touchDrag([[132,365],[255,365]],[[89,356],[302,356]]));
  ok(+pinch.zoom>1.6&&+pinch.zoom<1.9,'Two-finger pinch and translation');
  const single=await step(p,()=>touchDrag([[195,400]],[[270,438]]));
  ok(single.camera!==pinch.camera&&single.view==='custom','Single-finger orbit');
  const reset=await step(p,async()=>{await p.touchscreen.tap(185,410);await p.touchscreen.tap(185,410)});
  ok(+reset.zoom===1&&reset.view==='tilt','Double tap restores the view');
  ok(await p.evaluate(()=>document.getElementById('hand').getContext('webgl2').getError())===0,'WebGL2 mobile viewport clean');
  await p.close();
}
(async()=>{
  let browser;
  try{
    browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
    report.browser='Chrome '+browser.version();
    await desktop(browser);
    await mobile(browser);
    assert.deepEqual(report.errors,[]);assert.deepEqual(report.requests,[]);
    ok(true,'No script or WebGL errors and no external requests');
    report.passed=true;
  }catch(e){report.passed=false;report.failure=String(e.stack||e).slice(0,1200);console.error(report.failure);process.exitCode=1}
  finally{
    if(browser)await browser.close();
    fs.writeFileSync(path.join(directory,'qa.json'),JSON.stringify(report,null,2)+'\n');
    console.log('checks',report.checks.length,'viewports',report.layouts.length,'passed',report.passed,'last',report.checks.at(-1),'errors',report.errors.length);
  }
})();
