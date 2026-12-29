// The exterior shot remains a continuous, audible 4881-frame source.
// No independent ice clock is started, even when 1/4 speed is active.
const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
const file=require('node:url').pathToFileURL(require('node:path').resolve('delivery/FirstFlight_Trajectory.html')).href
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader','--disable-extensions']})
 try{
  const p=await b.newPage({viewport:{width:1350,height:810},offline:true})
  const issues=[]
  p.on('pageerror',e=>issues.push(e.message))
  p.on('request',r=>{if(/^https?:/.test(r.url()))issues.push(r.url())})
  await p.goto(file,{timeout:50000})
  await p.waitForFunction(()=>movie.readyState>=2)
  await p.evaluate(()=>{
    window.stops=[]
    for(const event of ['pause','volumechange','seeking'])movie.addEventListener(event,()=>{
      if(+frame.value>=1944&&+frame.value<=2016)stops.push([event,+frame.value])
    })
  })
  const state=()=>p.evaluate(()=>[+frame.value,+seek.value,+seek.max,movie.playbackRate,movie.muted,movie.paused,movie.currentTime*24000/1001,insertUI.hidden])
  assert.deepEqual((await state()).slice(0,6),[0,0,4880,1,false,true])
  await p.click('#watchIce')
  await p.waitForFunction(()=>+frame.value>=1956)
  const crossing=await state()
  assert.equal(crossing[0],crossing[1]);assert(crossing[7])
  assert(!crossing[4]&&!crossing[5]);assert(Math.abs(crossing[0]-crossing[6])<4)
  await p.waitForFunction(()=>+frame.value>2016)
  assert.deepEqual(await p.evaluate(()=>stops),[])
  console.log('continuous shot',crossing,await state())
  await p.click('#play')
  await p.fill('#frame','1947');await p.press('#frame','Enter')
  await p.waitForFunction(()=>!movie.seeking)
  await p.evaluate(()=>stops.length=0)
  await p.click('#toggleIce');await p.click('#play')
  await p.waitForFunction(()=>+frame.value>=1954)
  const slow=await state()
  assert.deepEqual(slow.slice(2,6),[4880,.25,false,false])
  assert(slow[7]&&Math.abs(slow[0]-slow[6])<1.5)
  await p.waitForFunction(()=>+frame.value>=1959)
  await p.click('#toggleIce')
  assert.deepEqual((await state()).slice(2,6),[4880,1,false,false])
  assert.deepEqual(await p.evaluate(()=>stops),[])
  console.log('quarter rate',slow,'normal rate',await state())
  await p.click('#play')
  const old=await state()
  await p.click('#next');await p.waitForFunction(()=>!movie.seeking)
  const next=await state()
  assert.equal(old[0]+1,next[0]);assert.equal(next[0],next[1]);assert(Math.abs(next[0]-next[6])<.5)
  await p.fill('#frame','1955');await p.press('#frame','Enter')
  await p.click('#timeMode')
  assert.deepEqual((await state()).slice(0,3),[1955,1955,1957])
  for(let mode of ['local','eye','follow']){
    await p.click('[data-mode='+mode+']')
    assert.equal((await state())[0],1955)
  }
  assert.deepEqual(issues,[])
  console.log('PASS. Native audio, slow motion, frame step and 3D view changes.')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
