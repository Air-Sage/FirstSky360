const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const {local,link,browserArgs,blocked,snapshot}=require('./fixture.cjs');
const errors=[];
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:browserArgs});
 try{
  const p=await b.newPage({offline:local,viewport:{width:1390,height:841}});
  p.setDefaultTimeout(15000);
  p.on('pageerror',e=>{console.log(e.message.substring(0,320));errors.push(e.message)});
  p.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,320));errors.push(m.text().slice(0,200))}});
  p.on('request',r=>{if(blocked(r.url()))errors.push(r.url())});
  await p.goto(link+(local?'#':'?')+'view=triple&routes=1&frame=3541&sub=44',{timeout:120000});
  await p.waitForFunction(()=>state.ready&&orbitLive&&state.mode==='triple');
  const pane=await p.locator('iframe').elementHandle().then(h=>h.contentFrame());
  async function verify(at,f,r,ph=0){
   await p.waitForFunction(([at,f,r,ph])=>state.at===at&&+sphere.dataset.frame===at&&!movie.seeking&&state.frame===f&&comparison.drawn===f&&state.route===r&&Math.abs(ph-state.phase)<1e-6,[at,f,r,ph]);
   const v=await p.evaluate(()=>toPano(state.at));
   await pane.waitForFunction(([v,f,r,ph])=>{
    const d=document.querySelector('#viewer').dataset;
    return +d.at===v&&+d.frame===f&&+d.sub===0&&+d.route===r&&Math.abs(+d.phase-ph)<1e-5;
   },[v,f,r,ph]);
  }
  await verify(3585,3541,0,43/85);
  assert.ok(await p.evaluate(()=>end===5312&&Math.abs(movie.duration-221.596375)<.002&&$('studyRanges').children.length===5&&movie.paused));
  assert.ok(await p.evaluate(()=>Array.from({length:n},(_,i)=>toFilm(toScreen(i))===i).every(Boolean)));
  const shots=await p.evaluate(()=>routes);
  assert.deepEqual(shots.map(g=>[g.source_hold,g.frames]),[[3541,86],[3792,87],[4049,86],[4589,86],[4718,87]]);
  const table=await p.evaluate(()=>Array.from({length:end+1},(_,v)=>toFilm(v)));
  assert.deepEqual(table.slice(0,3542),Array.from({length:3542},(_,i)=>i));
  assert.equal(table.filter((v,i)=>i&&v===table[i-1]).length,432);
  for(const [idx,g] of shots.entries()){
   assert(table.slice(g.from_frame-1,g.through_frame+1).every(v=>v===g.source_hold));
   assert.equal(table[g.through_frame+1],g.source_resume);
   const seek=async s=>p.evaluate(pos=>seekView(pos),s);
   await seek(g.from_frame-1);await verify(g.from_frame-1,g.source_hold,-1);
   await p.keyboard.press('Period');await verify(g.from_frame,g.source_hold,idx,0);
   const mid=Math.floor(g.frames/2);
   await p.evaluate(mid=>{const el=$('scrubIce'); el.value=mid+1;el.dispatchEvent(new Event('input'))},mid);
   await verify(g.from_frame+mid,g.source_hold,idx,mid/(g.frames-1));
   await pane.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   await snapshot(p,'studio_route'+idx);
   await seek(g.through_frame);await verify(g.through_frame,g.source_hold,idx,1);
   await p.keyboard.press('Period');await verify(g.through_frame+1,g.source_resume,-1);
   await p.keyboard.press('Comma');await verify(g.through_frame,g.source_hold,idx,1);
   console.log('Route',idx,'ok',g.source_hold,g.source_resume);
  }
  await p.click('#routeSwitch');await verify(4718,4718,-1);
  await p.keyboard.press('g');await verify(5063,4718,-1);
  for(const f of [1929,1952,1953,1955,1958,1977,2016,2046]){
   await p.evaluate(f=>seekView(f),f);await verify(f,f,-1);
  }
  await p.keyboard.press('i');
  await p.click('#routeSwitch');await verify(2046,2046,-1);
  assert(await p.evaluate(()=>movie.playbackRate===.25&&!movie.muted&&end===4880));
  await p.click('#routeSwitch');await verify(2046,2046,-1);
  assert(await p.evaluate(()=>movie.playbackRate===.25&&!movie.muted&&end===5312));
  await p.keyboard.press('i');
  await p.evaluate(()=>{seekView(3535);play()});
  await p.waitForFunction(()=>state.route===0&&state.phase>.27);
  await p.click('#play');await p.waitForFunction(()=>movie.paused&&!movie.seeking&&state.route===0);
  assert(await p.evaluate(()=>state.frame===3541&&comparison.drawn===3541&&!movie.muted));
  await p.click('#play');await p.waitForFunction(()=>state.frame>3543);
  await p.click('#play');
  assert(await p.evaluate(()=>state.route===-1&&state.frame<3580));
  await p.evaluate(()=>seekView(3888));await verify(3888,3792,1,9/86);
  await p.click('#skipIce');await p.waitForFunction(()=>state.frame>=3793&&!movie.paused&&state.route===-1);
  await p.click('#play');
  await p.evaluate(()=>seekView(4308));await verify(4308,4049,2,1);
  await p.keyboard.press('2');
  await p.waitForFunction(()=>state.mode==='both'&&!useRoutes&&state.at===4049&&state.frame===4049);
  assert.deepEqual(errors,[]);
  console.log('PASS. All source frame inverses, five holds, scrubbing, keys, toggling, real-time playback and skip.');
 }catch(e){console.log(e.stack);process.exitCode=1}finally{await b.close()}
})()
