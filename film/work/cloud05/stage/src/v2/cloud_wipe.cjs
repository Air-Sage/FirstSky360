const {chromium}=require('playwright-core'), fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path'),url=require('node:url');
(async()=>{
 const tag=process.argv[2]||'../../../delivery/.cloud05/05_云层修复对照.html';
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
 const errors=[];
 try{
  const p=await b.newPage({offline:true,viewport:{width:1460,height:922}});
  p.on('pageerror',e=>errors.push(e.message.slice(0,160)));
  p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url().slice(0,172))});
  await p.goto(url.pathToFileURL(path.resolve(tag)).href);
  await p.waitForFunction(()=>v.paused&&v.readyState>=2&&shown===92&&!v.seeking);
  assert.deepEqual(await p.evaluate(()=>[v.videoWidth,v.videoHeight,$('time').innerText]),[3840,1080,'01:05.983']);
  for(const [width,height] of [[1460,922],[920,600],[395,820],[320,598],[852,393]]){
   await p.setViewportSize({width,height});
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   if(width===1460||width===395)await p.screenshot({path:'work/pair/player'+width+'.jpg',type:'jpeg',fullPage:true,quality:92});
  }
  await p.setViewportSize({width:1400,height:906});
  const read=async val=>{
   await p.click('[data-size="'+val+'"]');
   return p.evaluate(()=>[...c.getImageData(580,580,1,1).data,...c.getImageData(1270,509,1,1).data])
  };
  const l=await read('1000'),r=await read('0'),both=await read('470');
  assert.notDeepEqual(l,r);
  assert.deepEqual(both,[...l.slice(0,4),...r.slice(4)]);
  const box=await p.locator('#split').boundingBox(),y=box.y+box.height/2;
  await p.mouse.move(box.x+box.width*.47,y);await p.mouse.down();await p.mouse.move(box.x+box.width*.81,y,{steps:9});await p.mouse.up();
  assert(await p.evaluate(()=>Number(line.value)>750&&!$('bar').hidden));
  await p.click('#play');await p.waitForFunction(()=>!v.paused&&shown>158);
  await p.waitForFunction(()=>!v.paused&&shown>1&&shown<50);
  await p.click('#reset');await p.waitForFunction(()=>v.paused&&!v.seeking&&shown===92&&+line.value===470);
  await p.keyboard.press('ArrowRight');await p.waitForFunction(()=>shown===93&&!v.seeking);
  await p.keyboard.press('ArrowLeft');await p.waitForFunction(()=>shown===92&&!v.seeking);
  assert.deepEqual(errors,[]);
  console.log('PASS. A/B pixels, precise movie clock at F1582, drag, 5 layouts, step, playback, repeat and reset.');
 }finally{if(errors.length)console.log(errors);await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
