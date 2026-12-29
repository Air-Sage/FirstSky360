// Optional offline integration test. Node.js + playwright-core + installed Chrome.
// node src/theater/check.cjs [path-to-FirstFlight_Review.html]
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const {local,link,browserArgs,blocked}=require('./fixture.cjs');
const soft = process.env.SOFTWARE === '1';
const issues = [];

(async function () {
  const browser = await chromium.launch({
    channel: 'chrome', headless: true,
    args: [...browserArgs, ...(soft?['--disable-webgl']:[])]
  });
  try {
    const page = await browser.newPage({viewport:{width:1360,height:798}, offline:local});
    page.setDefaultTimeout(10000);
    page.on('pageerror', e => issues.push(String(e)));
    page.on('console', e => {if(e.type()==='error')issues.push(e.text().slice(0,300));});
    page.on('request', request => {if(blocked(request.url()))issues.push(request.url());});
    if(soft)await page.addInitScript(()=>{window.VideoDecoder=undefined;Uint8Array.fromBase64=undefined;});
    const start = Date.now();
    await page.goto(link,{timeout:90000});
    await page.waitForFunction(()=>state.ready);
    console.log('Ready after',Date.now()-start,'ms', await page.evaluate(()=>({
      duration:movie.duration, samples:refs.samples.length, shots:shots.length, size:config.size,
      webGL2:!!sphere.getContext('webgl2'), webCodecs:typeof VideoDecoder==='function'
    })));
    assert.equal(await page.locator('.item').count(),46);
    assert(await page.evaluate(()=>n===4881&&refs.samples.length===n&&config.extra===0&&
      films.every((film,i)=>Math.abs(film.duration-(i?5313:n)/fps)<.055 && film.videoWidth/film.videoHeight===2)&&
      !useRoutes&&end===4880&&$('coverEnd').textContent==='03:23.578'&&movie.playbackRate===1&&!movie.muted));
    await page.click('#toggleIce');
    assert(await page.evaluate(()=>state.cover&&movie.playbackRate===.25&&$('seek').max==='4880'));
    await page.keyboard.press('i');
    assert(await page.evaluate(()=>state.cover&&movie.playbackRate===1));
    await page.click('#compare');
    await page.waitForFunction(()=>state.frame>5&&comparison.drawn>3);
    await page.keyboard.press('Space');
    await page.waitForFunction(()=>movie.paused&&!movie.seeking&&comparison.drawn===state.frame);
    await page.click('#mute');assert(await page.evaluate(()=>movie.muted));
    await page.keyboard.press('m');assert(await page.evaluate(()=>!movie.muted));
    const move=async (x,y,dx,dy)=>{
      await page.mouse.move(x,y);
      await page.mouse.down();
      await page.mouse.move(x+dx,y+dy,{steps:7});
      await page.mouse.up();
    };
    const cameraState=()=>page.evaluate(()=>[camera.yaw,camera.pitch,camera.zoom]);
    await move(345,360,110,60);
    await page.mouse.wheel(0,-170);await page.waitForTimeout(100);
    const [yaw,pitch,zoom]=await cameraState();
    assert(yaw<-10 && pitch>5 && zoom<1,JSON.stringify({yaw,pitch,zoom}));
    await page.keyboard.press('r');
    assert.deepEqual(await cameraState(),[0,0,1]);
    await page.click('#index');await page.locator('.item').nth(33).click();
    const verify=async f=>{
      try {
        await page.waitForFunction(target=>state.frame===target&&state.at===target&&state.subframe===0&&
          state.route===-1&&+sphere.dataset.frame===target&&!movie.seeking&&comparison.drawn===target&&
          Math.abs(movie.currentTime*fps-target)<1,f,{timeout:7000});
      }catch(err){
        console.log('Frame check failed',f,await page.evaluate(()=>({state,original:comparison.drawn,
          sphere:sphere.dataset.frame,mediaFrame:movie.currentTime*fps,paused:movie.paused})));
        throw err;
      }
    };
    await verify(3370);
    await page.locator('#moments button').first().click();await verify(3430);
    await page.locator('.item').nth(33).click();await verify(3370);
    await page.click('#closePanel');
    await page.locator('#next').click();await verify(3371);
    await page.keyboard.press(',');await verify(3370);
    await page.keyboard.press(']');await verify(3473);
    await page.keyboard.press('[');await verify(3370);
    const seek = await page.locator('#seek').boundingBox();
    await move(seek.x+seek.width*.35,seek.y+14,seek.width*.27,0);
    await page.waitForFunction(()=>!state.seeking&&!movie.seeking&&comparison.drawn===state.frame);
    assert(Math.abs(await page.evaluate(()=>state.at/end)-.62)<.005);
    await page.fill('#frame','2047');await page.keyboard.press('Enter');await verify(2047);
    const probes = soft ? [607,1498,3473,4880,0] : await page.evaluate(()=>[
      ...shots.map(s=>s.f), ...shots.map(s=>s.e-1).reverse(), 14,1271,1378,1650,1955,2806,3234,3430,3996,4526,4704,4858,4880,0
    ]);
    for(const f of probes){
      await page.evaluate(t=>jump(t),f);await verify(f);
    }
    console.log(probes.length,'seek checks passed.');
    const ridge=soft?[1929,1951,1952,1953,1955,1958,1977,2016,2046]:Array.from({length:118},(_,i)=>1929+i);
    const distinct=new Set();
    for(const f of ridge){
      await page.evaluate(f=>jump(f),f);await verify(f);
      distinct.add(await page.evaluate(()=>{
        const pixels=paper.getImageData(0,0,original.width,original.height).data;
        let h=1;
        for(let i=0;i<pixels.length;i+=197)h=Math.imul(h^pixels[i],16777619);
        return h;
      }));
    }
    assert.equal(distinct.size,ridge.length,'Reference unexpectedly frozen during the ridge shot');
    await page.evaluate(()=>jump(1952));await verify(1952);
    await page.keyboard.press('i');await verify(1952);
    assert(await page.evaluate(()=>movie.playbackRate===.25&&!movie.muted&&$('insertUI').hidden&&end===4880));
    await page.keyboard.press('.');await verify(1953);
    await page.keyboard.press(',');await verify(1952);
    await page.keyboard.press('i');
    await page.evaluate(()=>{
      window.faults=[];
      for(const name of ['pause','seeking','volumechange'])movie.addEventListener(name,()=>{
        if(state.frame>=1929&&state.frame<2047)faults.push([state.frame,name]);
      });
    });
    await page.keyboard.press('j');
    await page.waitForFunction(()=>!movie.paused&&state.frame>=1885&&state.frame<1952);
    await page.waitForFunction(()=>state.frame>=2047,null,{timeout:14000});
    assert.deepEqual(await page.evaluate(()=>[movie.paused,movie.muted,movie.playbackRate,state.at===state.frame,...faults]),
                     [false,false,1,true]);
    await page.keyboard.press('Space');
    await page.keyboard.press('2');
    await page.evaluate(()=>jump(0));await verify(0);
    console.log(ridge.length,'uninterrupted source motion checks, native sound, J, I and frame stepping passed.');
    await page.keyboard.press('Space');
    await page.waitForFunction(()=>state.frame>=4);
    for (const key of ['1','3','v','2']) {
      const previous=await page.evaluate(()=>movie.currentTime);
      await page.keyboard.press(key);
      await page.waitForTimeout(225);
      assert(await page.evaluate(t=>!movie.paused&&!movie.muted&&movie.currentTime>t,previous));
    }
    const stats=await page.evaluate(async()=>{
      const samples=[];
      for(let i=0;i<72;i++){
        await new Promise(r=>requestAnimationFrame(r));
        samples.push([state.frame,comparison.drawn]);
      }
      const delta=samples.map(([a,b])=>Math.abs(a-b));
      return {first:samples[0],last:samples.at(-1),maxError:Math.max(...delta),inSync:delta.filter(d=>d===0).length};
    });
    console.log('Playback',stats);
    assert(stats.last[0]>stats.first[0]);
    if(!soft)assert(stats.maxError<=1);
    await page.waitForSelector('body.idle',{state:'attached'});
    await page.keyboard.press('Space');
    await page.keyboard.press('f');
    await page.waitForFunction(()=>!!document.fullscreenElement);
    await page.keyboard.press('f');
    await page.waitForFunction(()=>!document.fullscreenElement);
    await page.keyboard.press('End');await verify(4880);
    await page.keyboard.press('Space');
    await page.waitForFunction(()=>state.ended);
    await page.keyboard.press('Space');
    await page.waitForFunction(()=>state.frame<100&&!movie.paused);
    await page.keyboard.press('Space');
    await page.setViewportSize({width:390,height:844});
    await page.waitForTimeout(250);
    assert(await page.evaluate(()=>$('vr').getBoundingClientRect().bottom<=$('flat').getBoundingClientRect().top));
    await page.click('#index');await page.locator('.item').nth(45).click();
    await verify(4719);
    assert(await page.locator('#panel').isHidden());
    assert.deepEqual(issues,[]);
    console.log('PASS ',local?'file://':'loopback', 'panorama, controls, clock, frame stepping, scene jumps, comparison, fullscreen, replay, narrow layout.');
  } finally {await browser.close();}
})().catch(err=>{console.error(err,issues);process.exitCode=1;});
