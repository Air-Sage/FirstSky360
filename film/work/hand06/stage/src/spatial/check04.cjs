// Verify the actual embed in a parent-owned blob-URL frame, with a clock
// that follows the same postMessage schema as src/theater/player.js.
const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const folder='work/spatial04', target=path.resolve('work/orbits/embed.html')
const issues=[],mode=process.argv[2]||'smoke'
const sample=async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-extensions','--mute-audio','--no-default-browser-check','--disk-cache-size=1048576','--media-cache-size=1048576','--disable-gpu-shader-disk-cache']})
 try{
  const p=await browser.newPage({viewport:{width:782,height:435},deviceScaleFactor:1})
  p.setDefaultTimeout(30000)
  p.on('pageerror',m=>{issues.push(m.toString());console.log('Page error',m.toString().slice(0,500))})
  p.on('console',m=>{if(m.type()==='error'||m.type()==='warning'){console.log(m.type(),m.text().slice(0,350));if(m.type()==='error')issues.push(m.text().slice(0,350))}})
  await p.route('**/*',route=>{
   const url=route.request().url()
   if(url==='https://viewer.invalid/')return route.fulfill({contentType:'text/html',body:'<!DOCTYPE html><style>body{margin:0}iframe{border:none;height:100vh;width:100vw;display:block}</style><iframe id="pane" sandbox="allow-scripts"></iframe><script>window.last=null;addEventListener("message",e=>{if(e.data.type==="flight-ready")window.last=e.data.ok});fetch("/embed.html").then(r=>r.blob()).then(b=>pane.src=URL.createObjectURL(b))</script>'})
   if(url==='https://viewer.invalid/embed.html')return route.fulfill({contentType:'text/html; charset=UTF-8',path:target})
   issues.push(url);return route.abort()
  })
  await p.goto('https://viewer.invalid/')
  await p.waitForFunction(()=>window.last!==null,null,{timeout:80000})
  assert.equal(await p.evaluate(()=>window.last),true)
  const f=await p.locator('iframe').elementHandle().then(h=>h.contentFrame())
  const title=await f.evaluate(()=>[FlightData.release,viewer.dataset.revision,viewer.dataset.model,FlightData.stages.length,FlightData.poseSHA['work/path.bin']])
  console.log('Ready',title)
  assert(title[0]==='05'&&title[2]==='suit'&&title[3]===31)
  assert.deepEqual(await f.evaluate(()=>[8,9,10,11,45].map(n=>FlightData.score.groups[n].title)),['第一跳','落地再跃','第三跳','蹬地升空','翻身掠地'])
  const values=await f.evaluate(()=>{
    const {keys,sets,jumps,speed,distance}=FlightData
    const decode=x=>new Float32Array(Uint8Array.from(atob(x),b=>b.charCodeAt(0)).buffer)
    const q=decode(keys),levels=decode(jumps.heights),r=FlightData.origins.radius
    let outside=[],altError=0,angularError=0
    for(let n=0;n<4881;n++){
      let i=n*24,a=sets[q[i+7]],p=a.route(q[i],q[i+1],q[i+2]).sub(a.off).divideScalar(a.scale)
      if(!(p.x>a.zl&&p.x<a.zr&&p.z>a.xl&&p.z<a.xr&&isFinite(speed[n])&&isFinite(distance[n])))outside.push(n)
      if(a.i>=4){
        altError=Math.max(altError,Math.abs(Math.hypot(p.x,p.y+r)-r-q[i+1]))
        angularError=Math.max(angularError,Math.abs(Math.atan2(p.x,p.y+r)*r-q[i+2]))
      }
    }
    return {outside:outside.slice(0,20),leaps:jumps.distances,altError,angularError,impact:q[1952*24+2],exit:q[1958*24+2],maxspeed:Math.max(...speed),peak:speed.indexOf(Math.max(...speed)),pad:levels[1462-1264],reset:speed[1632],sides:sets.map(s=>[s.zl,s.zr])}
  })
  console.log('3D bounds and orbit',JSON.stringify(values))
  assert.deepEqual(values.outside,[])
  assert(values.altError<1e-4&&values.angularError<1e-4&&values.reset<400&&values.peak===4852)
  assert(values.leaps[0]>199.95&&values.leaps[1]>359.95&&values.leaps[2]>800)
  await require('./landing_check.cjs')(f)
  const paint=async()=>await f.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))))
  const pose=async(at,route=-1,phase=0,expanded=false,detail=false,reset=false)=>{
    const msg={type:'flight-tick',at,expanded,route,phase,reset}
    if(detail)msg.detail=true
    await p.evaluate(v=>pane.contentWindow.postMessage(v,'*'),msg)
    await f.waitForFunction(([at,route,phase,mode])=>+viewer.dataset.at===at&&+viewer.dataset.route===route&&+viewer.dataset.phase===phase&&(!mode||viewer.dataset.mode===mode),[at,route,phase,detail?'local':reset?'all':''])
    await paint()
  }
  const select=async function(which){await f.click('#tabs button[data-mode='+which+']');await paint()}
  const capture=async function(name){
    await paint()
    const meta=await f.evaluate(()=>{
      const labels=[...document.querySelectorAll('.pin:not([hidden])')].map(i=>i.innerText.replaceAll('\n','/'))
      const hud=document.querySelector('.hud')
      return {range:viewer.dataset.range,alt:alt.textContent,speed:speed.textContent,scene:viewer.dataset.section,labels,rad:viewer.dataset.radius,over:Math.max(0,hud.getBoundingClientRect().right-innerWidth)}
    })
    console.log('Shot',name,JSON.stringify(meta))
    if(meta.over>1)issues.push('HUD overflow '+name)
    return p.screenshot({type:'jpeg',quality:87,path:folder+'/'+name+'.jpg'})
  }
  if(mode==='detail'||mode==='all'){
    const ui=()=>f.evaluate(()=>[viewer.dataset.mode,document.querySelector('#tabs button[aria-pressed=true]').dataset.mode,+viewer.dataset.frame,+viewer.dataset.radius])
    await pose(0,-1,0,false,false,true)
    assert.deepEqual((await ui()).slice(0,3),['all','all',0])
    await pose(1264,-1,0,false,true,true)
    assert.deepEqual((await ui()).slice(0,3),['local','local',1264])
    await capture('jumpShortcut')
    assert(await f.evaluate(()=>!contactMarker.hidden))
    const before=(await ui())[3]
    await f.click('#plus');await paint()
    const after=(await ui())[3]
    assert(after<before*.8)
    await pose(1321)
    assert(Math.abs((await ui())[3]-after)<.01)
    await capture('jumpManual')
    assert(await f.evaluate(()=>!contactMarker.hidden))
    await pose(1321,-1,0,false,false,true)
    assert.deepEqual((await ui()).slice(0,3),['all','all',1321])
    await pose(4690,-1,0,false,true)
    assert.deepEqual((await ui()).slice(0,3),['local','local',4690])
    await capture('spaceShortcut')
    await pose(4718)
    await capture('spaceTransition')
    await pose(4719)
    assert.deepEqual((await ui()).slice(0,3),['local','local',4719])
    await pose(4719+96,-1,0,true,true)
    assert.deepEqual((await ui()).slice(0,3),['local','local',4719])
    await capture('spaceExpanded')
    await pose(4880+96,-1,0,true)
    assert.deepEqual((await ui()).slice(0,3),['local','local',4880])
    await pose(4880,-1,0,false,false,true)
    console.log('Host detail and reset, user zoom, 96-frame extended clock and original clock passed.')
  }
  if(mode==='preroll'){
    const data=()=>f.evaluate(()=>[viewer.dataset.mode,document.querySelector('#tabs button[aria-pressed=true]').dataset.mode,+viewer.dataset.frame,+viewer.dataset.radius])
    for(const [initial,more] of [[1248,[1253,1254,1263,1264,1269,1321,1424,1462]],[4656,[4689,4690,4718,4719,4852,4880]]]){
      await pose(0,-1,0,false,false,true)
      assert.equal((await data())[0],'all')
      await pose(initial,-1,0,false,true,true)
      assert.deepEqual((await data()).slice(0,3),['local','local',initial])
      await capture('pre'+initial)
      for(const n of more){
        await pose(n)
        const state=await data()
        assert.deepEqual(state.slice(0,3),['local','local',n])
        if(n>=1264&&n<=1462){
           assert(state[3]>1450&&state[3]<1900)
           assert.equal(await f.locator('.pin.apex:not([hidden])').count(),3)
        }
        if(n>=4690&&n<4719)assert(state[3]>75000&&state[3]<109000)
        if(n>=4719)assert(state[3]>1400000&&state[3]<2500000)
        if([1253,1254].includes(n))assert.equal(await f.locator('.pin.event:not([hidden])').count(),0)
        if([1253,1254,1264,1462,4690,4719].includes(n))await capture('pre'+n)
      }
    }
  }
  if(mode==='inspect'){
    await pose(1296);await select('local')
    for(const n of [1296,1424,1462,4719,4852,4880]){
       await pose(n);await capture('test'+n)
    }
    await pose(1349)
    for(const w of [405,320,254]){
       await p.setViewportSize({width:w,height:211});await select('local');await capture('testJump'+w)
    }
  }
  if(mode==='smoke'||mode==='all'){
    await pose(1296);await capture('global')
    await select('local')
    for(let n of [1296,1349,1424,1462,1632,1952,1955,1958,2016,2107,3225,3542,3997,4328,4590,4695,4719,4777,4852,4880]){
      await pose(n);await capture('F'+n)
    }
    for(let n of [1296,1349,1424,1955,3997,4328,4690,4705,4718,4719,4777,4825,4852,4880]){
      await pose(n);if(n===1296)await select('eye')
      await capture('E'+n)
    }
    for(let n of [4852,4777,4690,2016,1424]){
      await pose(n);if(n===4852)await select('follow')
      await capture('A'+n)
    }
  }
  if(mode==='controls'||mode==='all'){
    await pose(1349)
    for(let mo of ['all','local','follow','eye']){
      await select(mo)
      const before=await capture('ctrl_'+mo+'0')
      await p.mouse.move(492,212);await p.mouse.down();await p.mouse.move(419,242,{steps:7});await p.mouse.up()
      const dragged=await capture('ctrl_'+mo+'1')
      await p.mouse.wheel(0,-185);await p.waitForTimeout(140)
      const enlarged=await capture('ctrl_'+mo+'2')
      assert.notEqual(Buffer.compare(before,dragged),0)
      assert.notEqual(Buffer.compare(dragged,enlarged),0)
    }
    await select('local')
    for(const f1 of [1952,1980,2010,2048,2060,2112]){
      await pose(f1,-1,0,true);await capture('insert'+f1)
    }
    for(let i=0;i<5;i++){
      await pose([3541,3792,4049,4589,4718][i],i,.45);await capture('bridge'+i)
    }
    await pose(4777)
    for(const [w,h]of [[1120,586],[604,356],[485,319],[405,234],[354,218],[315,201],[254,195]]){
      await p.setViewportSize({width:w,height:h})
      await select('all');await pose(4777);await capture('whole'+w)
      await select('local');await pose(1349);await capture('small'+w)
      await pose(4852);await capture('space'+w)
    }
  }
  if(mode==='chain'||mode==='all'){
    await select('local')
    for(const n of [0,6,59,232,893,1200,1264,1296,1321,1349,1378,1424,1462,1470,1631,1632,1817,1929,1952,1955,1958,1974,1975,1977,2016,2107,2232,2305,2355,2358,3040,3225,3430,3541,3542,3758,3792,3793,3907,3996,4049,4050,4330,4559,4589,4590,4691,4718,4719,4754,4853,4880,0]){
      await pose(n)
      const data=await f.evaluate(()=>[+viewer.dataset.frame,+viewer.dataset.speed,FlightData.speed[+viewer.dataset.frame],viewer.dataset.section,viewer.width,viewer.height])
      assert(data[0]===n&&Math.abs(data[1]-data[2])<.0001)
      assert.equal(data[3],n>=1929&&n<1975?'ridge':n>=1975&&n<2358?'basin':'none')
    }
    console.log('Sequential and reverse seeks passed.')
  }
  if(mode==='roll'||mode==='all'){
    await p.setViewportSize({width:970,height:550})
    for(const look of ['local','follow','eye']){
      await pose(4719,-1,0,false,true,true);await select(look)
      for(const [frame,angle] of [[4719,23.2],[4789,89.8],[4847,145.0],[4880,180]]){
        await pose(frame)
        const [a,label]=await f.evaluate(()=>[+viewer.dataset.roll,jumpSpan.innerText])
        assert(Math.abs(a-angle)<.7,label)
        if(frame===4880)assert(label.includes('背朝地球'))
        await capture('turn-'+look+'-'+frame)
      }
    }
  }
  if(issues.length)throw Error(JSON.stringify(issues))
  console.log(mode,'checks passed.')
 }finally{await browser.close()}
}
sample().catch(e=>{console.error(e);process.exitCode=1})
