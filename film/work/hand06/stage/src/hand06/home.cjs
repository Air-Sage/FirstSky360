const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright-core'),assert=require('node:assert/strict'),{pathToFileURL,fileURLToPath}=require('node:url');
const test=process.argv.includes('--test');
const file=path.resolve(test?'work/site-test':'../../../delivery','06_手部重制/00_初次飞行_06.html'),url=pathToFileURL(file).href;
const dir=(test?'work/site-test/':'work/qa/')+'viewer_';
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
 const errors=[],checks=[];
 try{
  const p=await b.newPage({viewport:{width:1480,height:974},deviceScaleFactor:1,offline:true});
  // Verify the picture actually handed to the compositor, independently
  // of the UI clock. Check both halves of an original-frame interval.
  const exposures=[];
  await p.addInitScript(()=>{
    document.addEventListener('DOMContentLoaded',()=>{
      const video=document.getElementById('film');
      const sample=(_,m)=>{
        window.presented={src:video.currentSrc,time:m.mediaTime};
        video.requestVideoFrameCallback(sample);
      };
      video.requestVideoFrameCallback(sample);
    });
  });
  p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  p.setDefaultTimeout(18000);
  const wait=()=>p.waitForFunction(()=>film.readyState>=2&&!film.seeking&&!film.error);
  const nav=async (hash)=>{await p.goto(url+hash);await wait()};
  const proof=async(label,fullPage=false)=>{await p.screenshot({path:dir+label+'.jpg',quality:90,fullPage})};
  const read=async key=>p.locator('#'+key).textContent();
  const mode=async name=>{await p.locator('[data-mode='+name+']').click();await wait();assert.equal(await p.locator('[data-mode='+name+']').getAttribute('aria-pressed'),'true')};
  const code=async value=>{
    await wait();
    await p.waitForFunction(v=>document.getElementById('code').textContent===v,value);
    await p.waitForFunction(()=>window.presented?.src===film.currentSrc&&Math.abs(presented.time*plan.rate-pos)<.01);
    const row=await p.evaluate(()=>({mode,pos,seconds:presented.time,code:document.getElementById('code').textContent,
      speed:document.getElementById('speed').textContent,event:document.getElementById('event').textContent}));
    assert.equal(row.code,value);
    assert(!/NaN|undefined/.test(row.speed+row.event));
    exposures.push(row);checks.push(value)
  };
  await p.goto(url);
  await p.evaluate(async()=>{document.querySelector('video').muted=true;await Promise.all([...document.images].map(x=>x.decode()));await document.fonts.ready});
  await proof('cover',true);
  let links=await p.locator('a').evaluateAll(a=>a.map(x=>x.href));
  for(const link of links){assert(link.startsWith('file:'));assert(fs.existsSync(fileURLToPath(link)),link)}
  await p.locator('#start').click();await p.waitForFunction(()=>film.currentTime>.15 &&!film.paused);await p.evaluate(()=>film.pause());checks.push('Play');
  await nav('#frame=1582&view=smooth');await code('F1582');
  assert.equal(await read('clock'),'01:05.983');
  assert.match(await p.locator('#free').getAttribute('href'),/frame=1582.*view=vr/);
  await proof('sky');await p.locator('#next').click();await code('F1582.5');
  await p.keyboard.press('ArrowLeft');await code('F1582');
  await mode('pov');await code('F1582');await mode('quad');await code('F1582');
  if(!test)assert.equal(await p.evaluate(()=>film.videoWidth),3840);
  await mode('reel');await code('F1582');
  await p.locator('#chapters .jump').nth(3).click();await p.waitForFunction(()=>!film.paused);await p.evaluate(()=>film.pause());
  await nav('#frame=3026&view=contact');await code('F3026');
  assert.equal(await read('speed'),'12 个');assert.equal(await read('event'),'拳峰触雪');await proof('snow');
  await p.locator('#prev').click();await code('F3025.5');assert.equal(await read('speed'),'0 个');
  await p.keyboard.press('ArrowRight');await code('F3026');
  await p.locator('#loop').click();assert.equal(await p.locator('#loop').getAttribute('aria-pressed'),'true');
  await p.evaluate(()=>{seek(104,true)});await p.waitForFunction(()=>!film.paused&&pos>=88&&pos<103);await p.evaluate(()=>film.pause());checks.push('loop');
  await p.keyboard.press('l');assert.equal(await p.locator('#loop').getAttribute('aria-pressed'),'false');
  await mode('studio');await code('#001');await p.locator('#next').click();await code('#002');
  await nav('#frame=3050&view=studio&index=144');await code('#145');await mode('smooth');await code('F3050');
  for(const [i,end] of [[1321,'200 / 200'],[1321.5,'第二跳'],[1378,'360 / 360'],[1378.5,'第三跳'],[1462,'801 / 801'],[4634,'云顶松拳'],[4686,'翻身'],[4789,'90°'],[4880,'背朝地球'],[4880.5,'海拔 410.2 km']]){
   await nav('#frame='+i+'&view=smooth');await code('F'+i);assert((await read('event')).includes(end));checks.push(end)
  }
  await proof('roll');
  for(const width of [1720,1536,1239,1134,1024,986,900,820,760,660,580,480,390,348,320]){
   await p.setViewportSize({width,height:844});
   const o=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);assert(o[0]<=o[1],o.join(', '));checks.push(width);
   if(width===390){await nav('#frame=3026&view=contact');await code('F3026');await proof('mobile',true)}
  }
  assert(await p.locator('#error').isHidden());
  assert(!errors.length,JSON.stringify(errors));console.log('PASS',checks.length,links.length,'links',exposures.length,'displayed frames');fs.writeFileSync(dir+'checks.json',JSON.stringify({checks,exposures,errors,links},null,2))
 }catch(e){console.error(errors,e);process.exitCode=1}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
