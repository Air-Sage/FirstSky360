// Local regression for the actual packaged viewer, offline. Both timelines and every seam.
const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const {local,link,browserArgs,blocked,snapshot,snapshots}=require('./fixture.cjs');
const errors=[];
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:browserArgs});
 try{
  const p=await b.newPage({offline:local,viewport:{width:1390,height:841}});
  p.setDefaultTimeout(13000);
  p.on('pageerror',e=>{console.log(e.message.substring(0,320));errors.push(e.message)});
  p.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,320));errors.push(m.text().slice(0,200))}});
  p.on('request',q=>{if(blocked(q.url()))errors.push(q.url())});
  await p.goto(link,{timeout:120000});
  await p.waitForFunction(()=>state.ready);
  const snap=async(name)=>{
    if(!snapshots)return;
    await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    const child=p.frames().find(x=>x.parentFrame()&&x.url().startsWith('blob:'));
    if(child)await child.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r)))));
    await snapshot(p,'studio_'+name);
  }
  const view=async(width,height)=>await p.setViewportSize({width,height});
  await snap('0cover');
  console.log(await p.title(),await p.evaluate(()=>[config.orbit,!!orbitURL,state.ready,sphere.width]));
  await p.click('#studio');
  await p.waitForFunction(()=>orbitLive&&state.mode==='triple'&&state.frame>0);
  await p.evaluate(()=>movie.pause());
  const pane=await p.locator('iframe').elementHandle().then(h=>h.contentFrame());
  assert.equal(await pane.evaluate(()=>FlightData.stages.length),31);
  const onGlobal=()=>pane.waitForFunction(()=>!flightMarker.hidden&&document.querySelector('button[data-mode="all"]').getAttribute('aria-pressed')==='true');
  await onGlobal();
  await require('../spatial/landing_check.cjs')(pane)
  assert.equal(await p.locator('#quick [data-frame="1975"]').textContent(),'起身')
  assert(await p.evaluate(()=>!useRoutes&&end===4880&&movie.playbackRate===1&&!movie.muted));
  const verify=async(v,f=v)=>{
   await p.waitForFunction(([v,f])=>state.at===v&&+sphere.dataset.frame===v&&!movie.seeking&&state.frame===f&&comparison.drawn===f&&state.route===-1,[v,f]);
   await pane.waitForFunction(f=>{
    const d=document.querySelector('#viewer').dataset;
    return +d.at===f&&+d.frame===f&&+d.sub===0&&+d.route===-1;
   },f);
   assert.deepEqual(await p.evaluate(()=>[state.frame,state.at,state.subframe]),[f,v,0]);
  };
  const pose=async(f)=>{
   await p.evaluate(x=>{movie.pause();jump(x)},f);
   const v=f+((await p.evaluate(()=>useRoutes))?[3542,3793,4050,4590,4719].reduce((t,k,i)=>t+(f>=k?[86,87,86,86,87][i]:0),0):0);
   await verify(v,f);
  };
  const layout=async(w,h)=>{
    await view(w,h);
    await pane.waitForFunction(()=>{const a=document.querySelector('#viewer');return Math.abs(a.width-window.innerWidth*devicePixelRatio)<2 && Math.abs(a.height-window.innerHeight*devicePixelRatio)<2});
    const boxes=await p.evaluate(()=>{
      const read=s=>{const a=document.querySelector(s).getBoundingClientRect();return [a.left,a.top,a.right,a.bottom].map(v=>Math.round(v))};
      return ['#brand','#toolDock','#modes','.actions','#vr','#flat','#model','#transport','#insertUI'].map(read)
    });
    for(let i=0;i<boxes.length;i++){
     const a=boxes[i];
     if(a[0]<-1||a[1]<-1||a[2]>w+1||a[3]>h+1)errors.push('bounds '+JSON.stringify([w,h,i,a]))
     for(let j=i+1;j<boxes.length;j++){
      if(j===8&&i===4||j===8&&i===5)continue;
      const z=boxes[j];
      if(Math.min(a[2],z[2])-Math.max(a[0],z[0])>2&&Math.min(a[3],z[3])-Math.max(a[1],z[1])>2)
       errors.push('overlap '+JSON.stringify([w,h,i,j,a,z]));
     }
    }
  }
  assert.equal(await p.locator('.item img').count(),92);
  await pose(977);
  const turn=async(y,pitch=0)=>p.evaluate(([y,h])=>{camera.yaw=y;camera.pitch=h; camera.redraw()},[y,pitch]);
  await turn(0);
  assert(await p.locator('#lookCaption').isHidden());
  await turn(166);
  assert(await p.locator('#lookCaption').isVisible());
  assert.equal(await p.locator('#lookCaption').textContent(),await p.evaluate(()=>config.captions.find(x=>x[0]<=977&&x[1]>977)[2]));
  await turn(0);await snap('hand');
  await p.click('#index');await snap('list');await p.click('#closePanel');
  await pose(1952);await snap('1ice');
  await p.fill('#frame','F1955');await p.keyboard.press('Enter');await verify(1955);
  await p.fill('#frame','Ｆ１９５２');await p.keyboard.press('Enter');await verify(1952);
  await p.fill('#frame','1952');await p.keyboard.press('Escape');await verify(1952);
  await pane.click('button[data-mode="all"]');
  await snap('2overview');
  await pane.click('button[data-mode="local"]');
  await p.keyboard.press('Period');await verify(1953);
  await p.keyboard.press('Comma');await verify(1952);
  await p.keyboard.press('i');await verify(1952);
  assert(await p.evaluate(()=>movie.playbackRate===.25&&!movie.muted&&$('insertUI').hidden));
  await p.keyboard.press('i');await verify(1952);
  console.log('Iframe keys forwarded. Native F1952 → F1953, return and slow motion.');
  await pose(2016);
  assert.equal(await pane.evaluate(()=>viewer.dataset.section),'basin');
  for(const [i,frame] of [1264,1885,1975,3217,4050,4682].entries()){
    await p.click('#index');
    await p.locator('#quick button').nth(i).click();
    await verify(frame);
    assert(await p.evaluate(()=>movie.paused&&$('panel').hidden));
    const wanted=frame===4682?'follow':frame===1264?'local':'all';
    await pane.waitForFunction(mode=>viewer.dataset.mode===mode,wanted);
  }
  await pose(4789);
  assert(await pane.evaluate(()=>viewer.dataset.mode==='follow'&&Math.abs(+viewer.dataset.roll-90)<.5));
  await pose(4880);
  assert(await pane.evaluate(()=>viewer.dataset.mode==='follow'&&+viewer.dataset.roll===180));
  await pane.click('button[data-mode="all"]');
  await onGlobal();
  await pose(2016);
  for(const [w,h] of [[1680,980],[1400,810],[1280,800],[1161,730],[1060,800],[961,650],[920,780],[808,746],[700,820],[518,760],[430,865],[393,852],[365,740],[320,647],[852,393],[1280,510]]){
   await layout(w,h);
   if([1280,961,393,852].includes(w))await snap('width'+w+'x'+h)
  }
  await view(1390,841);
  const peaks=await pane.evaluate(()=>{
   const decode=s=>new Float32Array(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer);
   const {jumps,keys,sets}=FlightData,xyz=decode(keys),a=sets[3],levels=decode(jumps.heights);
   for(let i=4050;i<=4589;i++){
    const x=xyz[i*24],z=xyz[i*24+2];
    if(!(a.xl<x&&x<a.xr&&a.zl<z&&z<a.zr))throw Error('峡谷轨迹越界 F'+i);
   }
   if(jumps.distances.map(Math.round).join(',')!=='200,360,801')throw Error('Mismatched 04 jump distances');
   if(jumps.apex.join(',')!=='1296,1349,1424')throw Error('04 apex timing mismatch');
   const marks=[1264,1321,1378,1462];
   return marks.slice(0,3).map((left,i)=>{
    const h=levels.slice(left-jumps.first,marks[i+1]-jumps.first);
    const peak=Math.max(...h);
    return [left+h.indexOf(peak),peak];
   });
  });
  assert(peaks[0][1]>0&&peaks[0][1]<peaks[1][1]&&peaks[1][1]<peaks[2][1]);
  console.log('Jump peaks',peaks);
  for(const [f,metres] of peaks){
   await pose(f);
   assert(await pane.evaluate(m=>heightRef.textContent==='视点离地'&&
    Math.abs(parseFloat(alt.textContent)-m/(m>=1000?1000:1))<(m>=1000?.006:.06),metres));
  }
  await onGlobal();
  await pane.click('button[data-mode="local"]');
  await pane.waitForFunction(()=>flightMarker.hidden);
  for(const v of [0,60,924,1825,1929,1952,1955,1958,1974,1977,2016,2107,2232,2305,2355,2358,3430,3542,4051,4559,4590,4719,4880]){
   await pose(v);
   if(v>=1929&&v<=2358)assert.equal(await pane.evaluate(()=>viewer.dataset.section),v<1975?'ridge':v<2358?'basin':'none');
   if([60,1825,1955,1977,2016,2107,2305,3430,4051,4559,4719].includes(v))await snap('f'+v)
  }
  await p.keyboard.press('g');await verify(5312,4880);
  for(const v of [1951,1952,1953,1958,1977,2016,2046,3542,3793,4050,4590,4719])await pose(v);
  await p.keyboard.press('g');await verify(4719);
  await pose(3600);await turn(179,-22);
  await snap('cape');await p.keyboard.press('r');
  await pose(70);await turn(-150,5);await snap('hull');await p.keyboard.press('r');
  await pose(1920);await snap('fall');
  await p.click('#watchIce');
  await p.waitForFunction(()=>!movie.paused&&state.frame>=1885&&state.frame<1952);
  await p.keyboard.press('k');
  await p.waitForFunction(()=>!movie.paused&&state.frame>=1978&&state.frame<2107);
  assert(await p.evaluate(()=>!movie.muted&&movie.playbackRate===1&&state.frame===state.at));
  await p.keyboard.press('Space');
  await p.waitForFunction(()=>movie.paused&&!movie.seeking);
  const res=await p.evaluate(()=>[state.at,state.frame]);
  await verify(...res);
  await p.keyboard.press('1');
  await p.waitForFunction(()=>state.mode==='vr');
  await p.keyboard.press('4');
  await p.waitForFunction(()=>state.mode==='triple');
  await verify(...res);
  await p.evaluate(()=>location.hash='frame=F2252');
  await verify(2252);
  await p.click('#keys');
  const actor=new URL(await p.locator('#seeActor').evaluate(a=>a.href));
  assert(actor.pathname.endsWith('FirstFlight_06_Hand_Comparison_1080p.mp4')&&!actor.hash);
  assert((await p.locator('#seeGuide').evaluate(a=>a.href)).endsWith('FirstFlight_06_8K_360.mp4'));
  await p.click('#closeHelp');
  for(const [f,view] of [[1976,''],[1977,'climb&'],[2364,'climb&'],[2365,''],[2975,'fist&'],[3040,'fist&'],[3233,'fist&'],[3234,'']]){
   await p.evaluate(n=>location.hash='frame=F'+n,f);
   await verify(f);
   await p.click('#keys');
   const routeTarget=new URL(await p.locator('#seeMap').evaluate(a=>a.href));
   assert.equal(new URLSearchParams(routeTarget.hash.slice(1)).get('frame'),String(f));
   assert(routeTarget.pathname.endsWith('FirstFlight_05_Trajectory.html'));
   await p.click('#closeHelp');
  }
  console.log('Climb shortcut, stopped and returned to triple',res);
  console.log('issues',errors.slice(0,26));assert.deepEqual(errors,[]);
  console.log('PASS. Both timelines and 3 views agree at targeted frames, jumps, ridge, climb, orbit shortcuts and responsive layout.');
 }finally{await b.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,750));process.exitCode=1});

