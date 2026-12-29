const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),url=require('node:url'),path=require('node:path')
const issues=[],file=url.pathToFileURL(path.resolve('delivery/FirstFlight_Trajectory.html')).href
;(async()=>{
let b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader','--disable-extensions']})
try{
let p=await b.newPage({viewport:{width:1440,height:878},offline:true})
p.setDefaultTimeout(15000)
p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.type(),m.text().slice(0,450))})
p.on('pageerror',m=>{issues.push(m.toString());console.error(m.toString().slice(0,350))})
p.on('request',a=>{if(/^https?:/.test(a.url()))issues.push(a.url())})
let st=Date.now()
await p.goto(file+(process.argv[2]==='qa'?'?native=1':''),{waitUntil:'domcontentloaded',timeout:50000})
let pp=async n=>{await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));await p.waitForTimeout(120);await p.screenshot({path:'work/orbits/'+n+'.jpg',type:'jpeg',quality:92})}
let click=async x=>p.locator(x).click()
let mode=async m=>click('[data-mode='+m+']')
let jump=async f=>{await p.locator('#frame').fill(''+f);await p.locator('#frame').press('Enter');await p.waitForFunction(()=>!movie.seeking)}
await p.waitForFunction(()=>document.getElementById('stageName').textContent&&movie.readyState>=2)
console.log(Date.now()-st,await p.evaluate(()=>[movie.duration,viewer.width,viewer.height,[...document.querySelectorAll('.pin:not([hidden])')].map(e=>e.textContent).join(' ')]))
await pp('overview')
assert(await p.evaluate(()=>document.querySelector('[data-mode="all"]').getAttribute('aria-pressed')==='true'&&!flightMarker.hidden&&flightMarker.getBoundingClientRect().width>20))
assert.equal(await p.locator('#oops').isVisible(),false)
if(process.argv[2]==='first')return
if(process.argv[2]==='qa'){
const send=async(e,s)=>await p.evaluate(([id,v])=>{let el=document.getElementById(id);el.value=v;el.dispatchEvent(new Event('input'))},[e,s])
let state=async()=>p.evaluate(()=>[+frame.value,movie.currentTime*24000/1001,document.querySelector('[aria-pressed=true][data-mode]').dataset.mode,stageName.textContent,unit.textContent, +seek.min,+seek.max, +speed.textContent])
let data=await p.evaluate(()=>window.FlightData.stages)
await require('./landing_check.cjs')(p)
for(let [i,st] of data.entries()){
  await click('#row'+i)
  await p.waitForFunction(()=>!movie.seeking)
  let [n,t,m,title,u]=await state()
  assert.equal(n,st.f);assert.equal(title,st.label);assert(Math.abs(t-n)<.7);assert.equal(u,st.scene===5?'km/s':'m/s')
}
let box=await p.locator('#viewer').boundingBox(),X=box.x+box.width/2,Y=box.y+box.height/2
let shot=async()=>await p.locator('#viewer').screenshot()
for(let mo of ['follow','eye','all','local']){
 await mode(mo)
 let a=await shot()
 await p.mouse.move(X,Y);await p.mouse.down()
 await p.mouse.move(X+135,Y-35,{steps:8});await p.mouse.up()
 let c=await shot()
 assert.notEqual(Buffer.compare(a,c),0)
 await p.mouse.wheel(0,-199);await p.waitForTimeout(100)
 let d=await shot();assert.notEqual(Buffer.compare(c,d),0)
}
await click('#row5');await click('#timeMode')
let res=await state();assert.equal(res[5],1378);assert.equal(res[6],1469)
await send('seek',1402);await click('#next');res=await state();assert.equal(res[0],1403)
await click('#timeMode');await jump(3530)
await mode('follow');await click('#play');await p.waitForTimeout(1420)
res=await state();console.log('playing over cut',res)
assert(res[0]>3542);assert(res[0]<3619)
await click('#play')
await jump(1320);await click('#loop');await click('#play');await p.waitForTimeout(450)
res=await state();assert(res[0]<1321&&res[0]>=1264);await click('#play')
await click('#loop');await jump(4880);await click('#play');await p.waitForTimeout(850);res=await state();assert(res[0]<90)
await click('#play');await click('#sound');assert.equal(await p.locator('#movie').evaluate(el=>el.muted),true)
await click('#sound');assert.equal(await p.locator('#movie').evaluate(el=>el.muted),false)
await click('#expand');await p.keyboard.press('Escape')
await click('#listToggle');await mode('all');await jump(3420);await pp('cinema')
for(let [ww,hh] of [[1280,720],[1080,720],[856,623],[810,615],[667,375],[430,852],[390,844],[320,712]]){
 await p.setViewportSize({width:ww,height:hh});await p.waitForTimeout(80)
 let res=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth,document.documentElement.scrollHeight,innerHeight,document.querySelectorAll('.pin:not([hidden])').length])
 console.log('responsive',res)
 assert(res[0]<=ww&&res[2]<=hh)
}
console.log('PASS',issues);assert.equal(issues.length,0)
return
}

await mode('local');await pp('cabin')
await mode('eye');await pp('eye')
await mode('follow');await jump(830);await pp('walk')
await jump(3291);await pp('ascent')
await mode('local');await jump(1411);await pp('leap')
await jump(4266);await click('#top');await pp('gorge')
await jump(4559);await mode('follow');await pp('arch')
await jump(3865);await mode('local');await pp('coast')
await click('#row22');await pp('orbit')
await click('#row18');await mode('all');await click('#side');await pp('horizontal')
await mode('all');await click('#listToggle');await pp('wide')
await p.setViewportSize({width:390,height:844});await pp('mobile')
await click('#listToggle');await pp('mobileside')
await click('#row4');await pp('mobilelocal')
console.log('issues',issues)
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
