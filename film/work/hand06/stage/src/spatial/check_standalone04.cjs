// Open the same offline file a viewer gets, in an isolated Chromium profile.
// Chromium software WebGL keeps QA independent of the production render.
const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url')
const folder='work/spatial04', file=path.resolve('work/orbits/FirstFlight_05_Trajectory.html')
const issues=[],url=pathToFileURL(file).href
async function run(){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-extensions','--mute-audio','--no-default-browser-check','--disk-cache-size=1048576','--media-cache-size=1048576','--disable-gpu-shader-disk-cache']})
 try{
  const p=await browser.newPage({viewport:{width:1316,height:785},deviceScaleFactor:1})
  p.setDefaultTimeout(45000)
  p.on('pageerror',m=>{issues.push(m.toString());console.log('Page error',m.toString().slice(0,500))})
  p.on('console',m=>{if(m.type()==='error'){console.log(m.type(),m.text().slice(0,350));issues.push(m.text().slice(0,350))}})
  await p.route(/^https?:/,route=>{issues.push(route.request().url());return route.abort()})
  await p.goto(url+'#frame=1296&view=local',{waitUntil:'load',timeout:85000})
  await p.waitForFunction(()=>document.querySelector('#viewer')?.dataset.model==='suit'&&movie.readyState>=2&&!movie.seeking,null,{timeout:80000})
  let summary=await p.evaluate(()=>({revision:viewer.dataset.revision,release:FlightData.release,sha:FlightData.poseSHA['work/path.bin'],stagecount:FlightData.stages.length,duration:movie.duration,w:movie.videoWidth,h:movie.videoHeight,links:[...document.links].map(e=>e.getAttribute('href'))}))
  console.log('Standalone summary',summary)
  assert(summary.release==='05'&&summary.stagecount===31&&summary.w===960&&summary.h===540&&Math.abs(summary.duration-203.578375)<.025)
  assert(summary.links.every(s=>s.startsWith('FirstFlight_05_Review.html')))
  const wait=async n=>{
    await p.waitForFunction(n=>+seek.value===n&&!movie.seeking&&Math.abs(movie.currentTime*24000/1001-n)<.95,n)
    await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))))
  }
  const jump=async n=>{
    await p.evaluate(n=>{seek.value=n;seek.dispatchEvent(new Event('input'))},n)
    await wait(n)
  }
  const image=async (name,movieFrame)=>{
    const data=await p.evaluate(()=>{
       let hud=document.querySelector('.hud'),b=hud.getBoundingClientRect(),m=document.getElementById('map').getBoundingClientRect()
       return [Number(seek.value),Number((movie.currentTime*24000/1001).toFixed(2)),viewer.dataset.mode,speed.textContent+' '+unit.textContent,alt.textContent,jumpSpan.textContent,[...document.querySelectorAll('.pin:not([hidden])')].map(b=>b.innerText.replaceAll('\n','/')).join(','),m.width,b.right-m.right]
    })
    console.log(name,JSON.stringify(data))
    assert(data[0]===movieFrame&&Math.abs(data[1]-movieFrame)<.95)
    if(data[8]>2)issues.push('Wide HUD '+name)
    await p.screenshot({type:'jpeg',quality:87,path:folder+'/desk_'+name+'.jpg'})
  }
  await wait(1296);await image('jump',1296)
  await p.click('#next');await wait(1297)
  await p.click('#prev');await wait(1296)
  await p.click('#play')
  await p.waitForFunction(()=>+seek.value>1302)
  await p.click('#play')
  const last=await p.evaluate(()=>+seek.value)
  await wait(last)
  console.log('Playback and step seek passed.',last)
  for(const [at,name] of [[1424,'jump3'],[1955,'ridge'],[2016,'landing'],[4690,'climb'],[4718,'exit'],[4719,'space'],[4852,'accel'],[4880,'end']]){
    await jump(at);await image(name,at)
  }
  await p.click('#about')
  const target=await p.evaluate(()=>joinTheater.href)
  await p.screenshot({type:'jpeg',quality:85,path:folder+'/desk_help.jpg'})
  console.log('Link',target);assert(target.includes('FirstFlight_05_Review.html')&&target.includes('frame=4880'))
  await p.click('#close')
  for(const [w,h] of [[1440,855],[1052,761],[808,641],[430,762],[780,412]]){
    await p.setViewportSize({width:w,height:h})
    for(const [n,key] of [[1349,'jump'],[4852,'orbit']]){
      await jump(n);await image(key+'_'+w,n)
    }
  }
  if(issues.length)throw Error(JSON.stringify(issues))
  console.log('Standalone checks passed.')
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
