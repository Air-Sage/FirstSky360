const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const {link,browserArgs,blocked,snapshot}=require('./fixture.cjs');
const fs=require("node:fs"),path=require('node:path');
(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true,args:browserArgs});
const errors=[],samples=[];
try{
 const page=await b.newPage({offline:true,viewport:{width:1440,height:840}});
 page.setDefaultTimeout(24000);
 page.on('pageerror',e=>{console.log('pageerror',e.message.slice(0,180));errors.push(e.message.slice(0,150));});
 page.on('console',x=>{if(x.type()==='error'){console.log('issue',x.text().slice(0,180));errors.push(x.text().slice(0,155));}});
 page.on('request',r=>{if(blocked(r.url()))errors.push(r.url().slice(0,160));});
 await page.goto(link,{timeout:125000});await page.waitForFunction(()=>state.ready);
 const info=await page.evaluate(()=>[document.title,config.orbit,shots.length,refs.samples.length,movie.duration,movie.videoWidth,movie.videoHeight,typeof VideoDecoder==='function']);
 console.log('ready',info);
 assert(info[0].includes('06')&&info[1]&&info[2]===46&&info[3]===4881&&Math.abs(info[4]-4881*1001/24000)<.005&&info[5]===info[6]*2);
 if(!link.includes('test04'))assert.equal(info[5],3840);
 const settle=async()=>await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))));
 let no=0;
 for(let [width,height] of [[1440,840],[390,844],[375,667],[844,390],[1280,768]]){
    await page.setViewportSize({width,height});await settle();
    const geom=await page.evaluate(()=>['#start','#compare','#studio','#farLeap','#farEarth','#toggleIce'].map(k=>{
      let b=document.querySelector(k).getBoundingClientRect();return [Math.round(b.x),Math.round(b.y),Math.round(b.right),Math.round(b.bottom)];}));
    for(let i=0;i<geom.length;i++){
      let [x,y,r,d]=geom[i];
      if(x<0||y<0||r>width||d>height||x===r||y===d)errors.push('cover '+[width,height,i,geom[i]]);
      for(let j=i+1;j<geom.length;j++){
        let [x1,y1,r1,d1]=geom[j];
        if(Math.min(r,r1)-Math.max(x,x1)>1&&Math.min(d,d1)-Math.max(y,y1)>1)errors.push('cover overlap '+[width,height,i,j]);
      }
    }
    if(no<4)await snapshot(page,'05_cover'+no);no++;
 }
 console.log('cover',errors);
 await page.click('#farLeap');await page.waitForFunction(()=>orbitLive&&state.mode==='triple'&&state.frame>1248&&!movie.paused);
 const f1=await page.evaluate(()=>{movie.pause();return state.frame});console.log('T',f1);assert(f1<1270);
 const pane=await page.locator('iframe').elementHandle().then(h=>h.contentFrame());
 await pane.waitForFunction(()=>window.FlightData&&document.querySelector('#viewer'));
 const detail=async()=>await pane.waitForFunction(()=>document.querySelector('#viewer').dataset.mode==='local');
 await detail();
 const pose=async f=>{
    await page.evaluate(f=>{movie.pause();jump(f);},f);
    await page.waitForFunction(f=>state.frame===f&&state.at===f&&+sphere.dataset.frame===f&&comparison.drawn===f&&!movie.seeking&&state.mode==='triple',f);
    await pane.waitForFunction(f=>{
      const d=document.querySelector('#viewer').dataset;
      return +d.frame===f&&+d.at===f&&+d.sub===0&&+d.route===-1;
    },f);
    await settle();samples.push(f);
    if([1424,3343,4719,4789,4854,4880].includes(f))await snapshot(page,'05_sync'+f);
 };
 for(let f of [1264,1296,1321,1349,1378,1424,1462,1631,1632,1823,1896,1952,1958,1977,2256,3225,3343,3542,3793,3997,4050,4410,4572,4590])await pose(f);
 await page.keyboard.press('o');await page.waitForFunction(()=>state.mode==='triple'&&state.frame>4656&&!movie.paused);
 const f2=await page.evaluate(()=>{movie.pause();return state.frame});
 console.log('O',f2);assert(f2<4690);await pane.waitForFunction(()=>document.querySelector('#viewer').dataset.mode==='follow');
 for(let f of [4688,4718,4719,4789,4847,4854,4880])await pose(f);
 const completion=await pane.evaluate(()=>[viewer.dataset.mode,+viewer.dataset.roll,jumpSpan.innerText]);
 assert(completion[0]==='follow'&&completion[1]===180&&completion[2].includes('背朝地球'));
 console.log('Rotating hero',completion);
 await page.keyboard.press('t');await page.waitForFunction(()=>state.frame>1248&&state.frame<1400&&!movie.paused);
 await page.keyboard.press('1');await page.waitForFunction(()=>state.mode==='vr');
 await page.evaluate(()=>movie.pause());
 await page.keyboard.press('4');await page.waitForFunction(()=>state.mode==='triple');
 await pose(1424);
 await page.click('#keys');
 await page.waitForFunction(()=>$('help').open);
 const refs04=await page.evaluate(()=>['seeMap','seeActor','seeGuide'].map(id=>decodeURI(new URL($(id).href).pathname)));
 console.log('links',refs04.map(x=>path.basename(x)));
 if(!link.includes('test04'))assert(refs04.every(x=>fs.existsSync(x)),JSON.stringify(refs04));
 assert(refs04[0].includes('05_Trajectory')&&refs04.slice(1).every(x=>x.includes('06_')));
 await snapshot(page,'05_help');
 let record={info,samples,errors,refs04};
 fs.writeFileSync('work/theater/check04'+(link.includes('test04')?'_dry':'')+'.json',JSON.stringify(record,null,2));
 assert.deepEqual(errors,[]);console.log('PASS',samples.length,'synchronised 360, film and interactive model samples');
} finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
