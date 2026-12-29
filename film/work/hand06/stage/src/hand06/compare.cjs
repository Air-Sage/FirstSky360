const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright-core'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const file=path.resolve('../../../delivery/06_手部重制/02_同帧对照.html'),url=pathToFileURL(file).href;
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
 const errors=[],checks=[];
 try{
   const p=await b.newPage({viewport:{width:1344,height:847},deviceScaleFactor:1});
   p.on('pageerror',e=>errors.push(e.message));
   p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push('network')});
   await p.goto(url);
   const loaded=async()=>p.evaluate(async()=>{await Promise.all([...document.images].map(x=>x.decode()));return [...document.images].every(x=>x.naturalWidth>0)});
   const shot=tag=>p.screenshot({path:'work/qa/wipe_'+tag+'.jpg',quality:94,fullPage:true});
   assert(await loaded());
   assert.equal(await p.locator('#index').innerText(),'F1582');
   await shot('main');
   for(let i=0;i<8;i++){
     await p.locator('[data-page="'+i+'"]').click();
     for(const kind of ['head','right','left']){
        const btn=p.locator('[data-key="'+kind+'"]');
        if(await btn.isDisabled()){assert.equal(kind,'left');continue}
        await btn.click();assert(await loaded());
        assert.equal(await btn.getAttribute('aria-pressed'),'true');
        const stats=await p.evaluate(()=>{
           const a=document.querySelector('#fresh'),o=document.querySelector('#old');
           const r=document.querySelector('#stage').getBoundingClientRect();
           return {ratio:a.naturalWidth/a.naturalHeight,before:o.naturalWidth/o.naturalHeight,clip:r.width/r.height};
        });
        assert.equal(stats.ratio,stats.before);assert(Math.abs(stats.clip/stats.ratio-1)<.03,JSON.stringify(stats));
        if(i===4&&kind==='right')await shot('right');
        checks.push(i+' '+kind);
     }
   }
   await p.locator('[data-cut="100"]').click();assert.equal(await p.locator('#range').inputValue(),'100');
   await p.locator('[data-cut="0"]').click();assert.equal(await p.locator('#range').inputValue(),'0');
   const view=await p.locator('#stage').boundingBox();await p.mouse.click(view.x+view.width*.32,view.y+view.height*.55);
   assert(Math.abs(Number(await p.locator('#range').inputValue())-32)<2);
   await p.locator('[data-cut="50"]').click();await p.locator('#next').click();assert.equal(await p.locator('#index').innerText(),'F975');
   await p.keyboard.press('ArrowLeft');assert.equal(await p.locator('#index').innerText(),'F4634');
   await p.locator('[data-key="head"]').click();await p.locator('[data-page="3"]').click();
   for (const [width,height] of [[1440,900],[1024,748],[810,1050],[600,740],[390,844],[340,703]]){
      await p.setViewportSize({width,height});
      const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
      assert(overflow<3,'overflow '+width+'px '+overflow);if(width===390)await shot('mobile');
   }
   const links=await p.locator('a').evaluateAll(a=>a.map(x=>x.href));
   const {fileURLToPath}=require('node:url');
   for(const l of links)assert(fs.existsSync(fileURLToPath(l)),l);
   assert.equal(checks.length,22);assert.deepEqual(errors,[]);
   fs.writeFileSync('work/qa/wipe.json',JSON.stringify({checks,links,errors,tested:true},null,2));
   console.log('Wipe views',checks.length,'links',links.length,'6 layouts verified.');
 } finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
