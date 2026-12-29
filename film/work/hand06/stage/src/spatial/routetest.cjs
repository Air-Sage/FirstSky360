// NODE_PATH=... node src/spatial/routetest.cjs [path to standalone HTML] [embedded HTML]
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const local=p=>require('node:url').pathToFileURL(require('node:path').resolve(p)).href
;(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader','--disable-extensions']})
  try {
    const p=await browser.newPage({viewport:{width:1440,height:878},offline:true})
    const errors=[]
    p.on('pageerror',err=>errors.push(err.toString()))
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())})
    await p.goto(local(process.argv[2]||'delivery/FirstFlight_Trajectory.html'),{timeout:60000})
    await p.waitForFunction(()=>movie.readyState>=2&&document.getElementById('routes'))
    p.setDefaultTimeout(9500)
    const click=x=>p.locator(x).click()
    const down=(v)=>p.keyboard.press(v)
    const cuts=[3542,3793,4050,4590,4719]
    const wait=n=>p.waitForFunction(i=>!routeView.hidden&&!movie.seeking&&+routeView.dataset.index===i&&+routeView.dataset.progress>10,n)
    const status=()=>p.evaluate(()=>({
      f:+frame.value,v:+seek.value,max:+seek.max,media:movie.currentTime*24000/1001,paused:movie.paused,
      ms:+routeView.dataset.progress,visible:!routeView.hidden,playing:document.body.classList.contains('playing'),
      label:linkedText.textContent
    }))
    const frozen=async(i,extra)=>{
      const snap=await status()
      assert(snap.visible&&snap.paused&&snap.f===cuts[i]-1&&Math.abs(snap.f-snap.media)<.6,JSON.stringify(snap))
      assert.equal(snap.f+extra,snap.v)
      assert.equal(snap.max,4880+extra)
      assert.equal(snap.label,'原片停帧')
      return snap
    }
    await click('#routes')
    assert.equal(await p.locator('[data-crossing]').count(),5)
    assert.equal(await p.getAttribute('#routeAuto','aria-pressed'),'false')
    for(let i=0;i<5;i++){
      if(i)await click('#routes')
      await click('[data-crossing="'+i+'"]');await wait(i)
      await down('Space')
      const snap=await frozen(i,0)
      await p.waitForTimeout(90)
      assert.equal((await status()).ms,snap.ms)
      await down('ArrowRight');assert.equal((await status()).ms,snap.ms+50)
      await p.evaluate(()=>{routeSlide.value=1600;routeSlide.dispatchEvent(new Event('input'))})
      assert.equal((await status()).ms,1600)
      if(i===2){
        const canvas=p.locator('#viewer')
        let r=await canvas.boundingBox()
        let a=await canvas.screenshot()
        await p.mouse.move(r.x+r.width*.5,r.y+r.height*.5)
        await p.mouse.down();await p.mouse.move(r.x+r.width*.67,r.y+r.height*.31,{steps:6});await p.mouse.up()
        assert.notEqual(Buffer.compare(a,await canvas.screenshot()),0)
        await click('#top');await click('#side');await click('#fit')
      }
      await click('#routeSkip')
      await p.waitForFunction(at=>routeView.hidden&&!movie.paused&&+frame.value>=at,cuts[i])
      await click('#play')
      console.log('manual',cuts[i],snap.ms,'ms, resumed', (await status()).f)
    }
    await click('#routes');await click('#routeAuto');await down('Escape')
    assert.equal(await p.getAttribute('#routeAuto','aria-pressed'),'true')
    for(let i=0;i<5;i++){
      await p.fill('#frame',String(cuts[i]-6));await down('Enter')
      await p.waitForFunction(()=>!movie.seeking)
      await click('#play');await wait(i)
      const start=Date.now()
      await frozen(i,0)
      if(i===1){
        await down('Space')
        await p.waitForTimeout(130)
        assert.equal((await status()).playing,false)
        await down('Space')
      }
      await p.waitForFunction(at=>routeView.hidden&&+frame.value>=at&&!movie.paused,cuts[i])
      const elapsed=Date.now()-start
      assert(elapsed>2650&&elapsed<6100,String(elapsed))
      await click('#play')
      console.log('automatic',cuts[i],elapsed,'ms, resumed',(await status()).f)
    }
    await click('#routes');await click('[data-crossing="1"]');await wait(1)
    await p.evaluate(()=>{seek.value=1951;seek.dispatchEvent(new Event('input'))})
    await p.waitForFunction(()=>routeView.hidden&&!movie.seeking)
    let s=await status()
    assert.equal(s.f,1951);assert.equal(s.v,1951);assert(!s.playing)
    await click('#toggleIce');await click('#play')
    await p.waitForFunction(()=>+frame.value>=1958)
    assert(await p.evaluate(()=>insertUI.hidden&&!movie.paused&&movie.playbackRate===.25))
    await click('#toggleIce');await click('#play')
    for(const [ww,hh] of [[1500,900],[1184,688],[1053,680],[851,600],[738,620],[667,375],[390,844],[320,712]]){
      await p.setViewportSize({width:ww,height:hh});await p.waitForTimeout(110)
      const issue=await p.evaluate(()=>{
        const rect=s=>document.querySelector(s).getBoundingClientRect()
        const tabs=rect('#tabs'),tools=rect('.tools'),brand=rect('.brand')
        return {x:document.documentElement.scrollWidth>innerWidth,y:document.documentElement.scrollHeight>innerHeight,
          overlap:tabs.y<tools.bottom-2&&(tabs.right>tools.left+1||brand.right>tabs.left+1)}
      })
      assert(!Object.values(issue).some(Boolean),JSON.stringify({ww,hh,issue}))
    }
    if(process.argv[3]){
      await p.goto(local(process.argv[3]))
      await p.waitForFunction(()=>!!viewer.width)
      assert.equal(await p.locator('#routes,#routeView,#routeMenu').count(),0)
      await p.evaluate(()=>postMessage({type:'flight-tick',at:2040,expanded:true,reset:true},'*'))
      await p.waitForFunction(()=>+viewer.dataset.at===2040)
      assert.equal(await p.getAttribute('#viewer','data-frame'),'1952')
    }
    assert.deepEqual(errors,[])
    console.log('PASS. Manual and automatic studies, playback, camera, legacy embedded clock, native ice pass, layout.')
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
