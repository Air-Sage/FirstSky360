// Read-only verification of the loopback viewer, including byte-range seeks.
const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const base='http://127.0.0.1:'+Number(process.argv[2]||8680);
const fail=[];
(async()=>{
  for (const [old,current] of [['/continuous.mp4','/original.mp4'],['/FirstFlight_IcePass_8K_360.mp4','/FirstFlight_8K_360.mp4'],['/FirstFlight_IcePass.zh-Hans.srt','/FirstFlight.zh-Hans.srt']]){
    const reply=await fetch(base+old,{method:'HEAD',redirect:'manual'});
    assert.equal(reply.status,307);assert.equal(reply.headers.get('location'),current);
    const head=await fetch(base+old,{method:'HEAD'});
    assert.equal(head.status,200);assert.equal(head.url,base+current);
  }
  for (const resource of ['/original.mp4','/studio.mp4','/reference.mp4']){
    const a=await fetch(base+resource,{method:'HEAD'});
    const n=Number(a.headers.get('Content-Length'));
    assert.equal(a.status,200);assert(n>100000);
    const ranges=['0-15','-88',Math.floor(n/2)+'-'+(Math.floor(n/2)+183),'786415-786489'];
    for(let i=0;i<ranges.length;i++){
      const r=await fetch(base+resource,{headers:{Range:'bytes='+ranges[i]}});
      assert.equal(r.status,206);
      const left=[0,n-88,Math.floor(n/2),786415][i],right=[15,n-1,left+183,786489][i];
      assert.equal(r.headers.get('content-range'),'bytes '+left+'-'+right+'/'+n);
      const bytes=Buffer.from(await r.arrayBuffer());
      assert.equal(bytes.length,[16,88,184,75][i]);
      if(i===0)assert.equal(bytes.subarray(4,8).toString(),'ftyp');
    }
    assert.equal((await fetch(base+resource,{headers:{Range:'bytes='+n+'-'}})).status,416);
    console.log(resource, n);
  }
  assert.equal((await fetch(base+'/other')).status,404);
  assert.equal((await fetch(base+'/FirstFlight_Trajectory.html',{method:'HEAD'})).status,200);
  if(process.env.RELEASE==='1')for(const page of ['FirstFlight_Frames.html','FirstFlight_Performer.html','guide']){
    const fresh=await fetch(base+'/'+page,{method:'HEAD'});
    assert.equal(fresh.status,200,page);assert.match(fresh.headers.get('content-type'),/^text\/html/);
  }
  const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader']});
  try{
   const p=await b.newPage({viewport:{width:1400,height:860}});
   p.setDefaultTimeout(30000);
   p.on('pageerror',e=>{fail.push(e.message.slice(0,200));console.log(e.message.slice(0,190))});
   p.on('console',e=>{if(e.type()==='error'){console.log(e.text().slice(0,230));fail.push(e.text().slice(0,230))}});
   p.on('request',q=>{if(/^https?:/.test(q.url())&&!q.url().startsWith(base+'/'))fail.push('external request')});
   const now=Date.now();
   await p.goto(base+'/?view=triple&frame=1952&sub=54&slow=1',{waitUntil:'domcontentloaded'});
   await p.waitForFunction(()=>state.ready&&!movie.seeking&&+sphere.dataset.frame===1955&&comparison.drawn===1955&&state.subframe===0&&!useRoutes&&end===4880);
   await p.waitForFunction(()=>orbitLive);
   const pane=await p.locator('iframe').elementHandle().then(h=>h.contentFrame());
   await pane.waitForFunction(()=>+viewer.dataset.at===1955&&+viewer.dataset.sub===0&&viewer.dataset.section==='none'&&document.querySelector('[data-mode="all"]').getAttribute('aria-pressed')==='true'&&!flightMarker.hidden);
   await pane.click('button[data-mode="local"]');
   await pane.waitForFunction(()=>+viewer.dataset.at===1955&&+viewer.dataset.sub===0&&viewer.dataset.section==='ridge'&&flightMarker.hidden);
   await pane.click('button[data-mode="all"]');
   await pane.waitForFunction(()=>+viewer.dataset.at===1955&&!flightMarker.hidden&&viewer.dataset.section==='none');
   assert(await p.evaluate(()=>movie.playbackRate===.25&&!movie.muted&&movie.paused));
   console.log('3 views ready', Date.now()-now, 'ms');
   if(process.env.SNAPSHOTS!=='0')await p.screenshot({path:'work/theater/stream.jpg',type:'jpeg',quality:90});
   await p.selectOption('#rate','0.5'.slice(1));await p.click('#play');
   await p.waitForFunction(()=>state.at>=1959);
   assert.equal(await p.evaluate(()=>movie.playbackRate),.5);
   await p.click('#play');
   await p.selectOption('#rate','1');
   await p.click('#play');await p.waitForFunction(()=>!movie.paused&&!movie.muted&&state.frame>1978);
   await p.click('#play');await p.waitForFunction(()=>movie.paused&&!movie.seeking&&state.at===state.frame);
   for(const i of [0,71,1321,1378,1462,1958,1977,2016,2107,2232,2355,3520,4432,4879,1805,1952]){
    await p.evaluate(n=>jump(n),i);
    await p.waitForFunction(n=>!movie.seeking&&state.frame===n&&comparison.drawn===n&&+sphere.dataset.frame===n,i);
    await pane.waitForFunction(n=>Number(viewer.dataset.at)===n,i);
   }
   const size=await p.evaluate(()=>[movie.videoWidth,movie.videoHeight,config.orbit,!!comparison.decoder]);
   console.log('size, orbit, WebCodecs',size);
   assert.deepEqual(fail,[]);
   console.log('PASS. Byte ranges, redirects, moving legacy links, quarter and half speed, native sound, random seeks.');
  }finally{await b.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,700));process.exitCode=1})
