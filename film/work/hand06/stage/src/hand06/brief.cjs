const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright-core'),assert=require('node:assert/strict'),{pathToFileURL,fileURLToPath}=require('node:url');
const file=path.resolve('../../../delivery/06_手部重制/03_手部建模记录.html'),url=pathToFileURL(file).href;
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
 const errors=[],checks=[];
 try{
  const p=await b.newPage({viewport:{width:1344,height:845},deviceScaleFactor:1});
  p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  await p.goto(url);
  await p.evaluate(async()=>Promise.all([...document.images].map(x=>x.decode())));
  await p.screenshot({path:'work/qa/note_main.jpg',quality:91});
  for(const btn of await p.locator('[data-src]').all()){
   await btn.click();await p.locator('#photo').evaluate(a=>a.decode());
   assert.equal(await btn.getAttribute('aria-pressed'),'true');
   assert.equal(await btn.getAttribute('data-src'),await p.locator('#photo').getAttribute('src'));
   assert.equal(await p.locator('#photo').evaluate(x=>x.naturalWidth),2112);
   checks.push(await btn.innerText());
  }
  for(const v of await p.locator('video').all()){
   assert(await v.evaluate(async e=>{e.muted=true;await e.play();let ok=e.videoWidth===1920;e.pause();return ok}));checks.push('video');
  }
  if(await p.locator('#side').count()){
   for(const value of [2,1]){
    const btn=p.locator('[data-speed="'+value+'"]');
    await btn.click();
    await p.waitForFunction(v=>{const film=document.getElementById('side');return film.playbackRate===v&&!film.paused&&document.querySelector('[data-speed="'+v+'"]').getAttribute('aria-pressed')==='true'},value);
    assert((await p.locator('#actualSpeed').innerText()).includes((value/2).toFixed(2)+'×'));
    checks.push('rate '+value);
   }
   for(const t of [3013,3026,3036,3043]){
    if(t===3036)assert((await p.locator('[data-land="3036"]').innerText()).includes('拇指内收'));
    await p.locator('[data-land="'+t+'"]').click();
    await p.waitForFunction(t=>{const v=document.getElementById('side');return v.paused&&!v.seeking&&Math.floor(v.currentTime*24000/1001)===(t-2982)*2},t);
    if(t===3026)await p.screenshot({path:'work/qa/note_side.jpg',quality:91});
    checks.push('contact '+t)
   }
  }
  const links=await p.locator('a').evaluateAll(a=>a.map(x=>x.href));
  for(const link of links.filter(k=>k.startsWith('file:')))assert(fs.existsSync(fileURLToPath(link)),link);
  await p.locator('#motion').scrollIntoViewIfNeeded();
  await p.screenshot({path:'work/qa/note_all.jpg',quality:90,fullPage:true});
  for(const width of [1536,1024,900,820,780,615,435,390,375,320]){
   await p.setViewportSize({width,height:844});
   const o=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);assert(o[0]<=o[1],o.join(', '));checks.push(width);
   if(width===390){await p.goto(url+'#top');await p.screenshot({path:'work/qa/note_mobile.jpg',quality:86})}
  }
  assert(!errors.length,JSON.stringify(errors));console.log('PASS',checks.length,links.length,'links');fs.writeFileSync('work/qa/brief.json',JSON.stringify({checks,errors,links},null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
