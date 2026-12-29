const {chromium}=require('playwright'),{pathToFileURL}=require('url'), assert=require('assert')
;(async()=>{
 const b=await chromium.launch({headless:true,channel:"chrome",args:['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions']})
 try{
  let p=await b.newPage({viewport:{width:1336,height:850},deviceScaleFactor:1})
  const errors=[]
  p.on('pageerror',e=>{console.error('page',String(e).slice(0,500));errors.push(String(e))})
  p.on('console',e=>{if(e.type()==='error'){console.error(e.text().slice(0,750));errors.push(e.text())}})
  await p.goto(pathToFileURL(process.argv[2]||'delivery/FirstFlight_Performer.html').href)
  await p.waitForFunction(()=>window.actorStage?.frames>0,{},{timeout:10000})
  const tick=()=>p.evaluate(()=>new Promise(o=>requestAnimationFrame(()=>requestAnimationFrame(o))))
  await tick()
  const snap=async(i,name,view='auto')=>{
    await p.evaluate(([i,view])=>{actorStage.select(i);actorStage.reframe(view)},[i,view]);await tick()
    await p.screenshot({path:'work/hero/ui'+name+'.jpg',type:'jpeg',quality:92})
    console.log(name,await p.evaluate(()=>[actorStage.f,actorStage.frames,document.body.scrollWidth,innerWidth,document.querySelector('#stage').getBoundingClientRect().height]))
  }
  await snap(1,'front');await snap(3,'chest')
  if(process.env.BRIEF)return
  await snap(1,'side','90');await snap(0,'walk');await snap(10,'guard');await snap(12,'rest')
  await snap(13,'reach');await snap(14,'rim');await snap(15,'pull');await snap(16,'left');await snap(17,'push');await p.locator('#ice').click();await snap(17,'bare');await p.locator('#ice').click();await snap(18,'kneel');await snap(19,'knee');await snap(20,'foot');await snap(21,'stride');await snap(22,'rise');await snap(24,'fist')
  await snap(26,'sonic');await snap(27,'ocean');await snap(30,'rise');await snap(31,'brake');await snap(33,'boost');await snap(34,'earth');await snap(1,'back','180')
  await p.locator('#clay').click();await snap(1,'clay')
  await p.locator('#spin').click();await tick();await p.locator('#spin').click()
  await p.locator('#play').click();await tick();await p.locator('#play').click()
  await p.setViewportSize({width:393,height:852});await p.locator('#clay').click();await snap(2,'mobile');await snap(17,'mobilepush')
  assert(!errors.length)
  console.log('OK')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
