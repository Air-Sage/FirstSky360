const {chromium}=require('playwright'),{pathToFileURL}=require('url'),assert=require('assert'),fs=require('fs')
const file=process.argv[2]||'work/hero/test.html'
;(async()=>{
 const browser=await chromium.launch({headless:true,channel:'chrome',args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--mute-audio']})
 const path='work/hero/continuous/'
 fs.mkdirSync(path,{recursive:true})
 try{
   const p=await browser.newPage({viewport:{width:1344,height:854},deviceScaleFactor:1,offline:true})
   let errors=[]
   p.on('pageerror',e=>{console.error(String(e).slice(0,470));errors.push(String(e))})
   p.on('console',e=>{if(e.type()==='error'){console.error(e.text().slice(0,470));errors.push(e.text())}})
   await p.goto(pathToFileURL(file).href+'#climb&frame=2252')
   await p.waitForFunction(()=>window.actorStage?.f===2252&&actorStage.film.readyState>=2&&!actorStage.film.seeking)
   const tick=()=>p.evaluate(()=>new Promise(o=>requestAnimationFrame(()=>requestAnimationFrame(o))))
   const seek=async f=>{
     await p.evaluate(v=>actorStage.chooseFrame(v),f)
     await p.waitForFunction(f=>Math.abs(actorStage.film.currentTime*24000/1001-f)<.4&&actorStage.film.readyState>=2&&!actorStage.film.seeking,f,{timeout:4700})
     await tick()
   }
   const dims=await p.evaluate(()=>[actorStage.film.videoWidth,actorStage.film.duration,actorStage.together])
   console.log('Source',dims)
   // At real speed these two states are only ten frames apart.
   for (const [f,name] of [[1977,'触雪滑行'],[1994,'触雪滑行'],[1995,'贴坡减速'],[2015,'贴坡减速'],[2016,'贴沿缓气'],[2084,'伸手探沿'],[2107,'右手扣沿'],[2252,'双掌撑起'],[2345,'伸展起身'],[2354,'伸展起身'],[2355,'站稳望远'],[2252,'双掌撑起']]){
     await seek(f)
     assert.equal(await p.locator('#title').textContent(),name,'F'+f)
   }
   if(!process.env.NO_IMAGES){
     for(let f of [1977,1981,1985,1994,1998,2003,2008,2012,2016,2034,2044,2050,2057,2064,2072,2084,2107,2146,2169,2182,2203,2221,2232,2244,2252,2263,2271,2286,2298,2305,2316,2324,2336,2346,2355,2364]){
       await seek(f)
       await p.screenshot({path:path+f+'.jpg',type:'jpeg',quality:86})
     }
   }
   const audit=async()=>p.evaluate(()=>{
     let s=actorStage,m=s.film
     return [Math.round(s.f*100)/100,Math.floor(m.currentTime*24000/1001),s.running,s.together,m.muted,m.playbackRate,document.body.scrollWidth,innerWidth,m.paused]
   })
   const pause=async()=>{
     await p.locator('#play').click()
     await p.waitForFunction(()=>!actorStage.running&&!actorStage.film.seeking&&actorStage.film.readyState>=2,{},{timeout:3800})
     await tick()
     let a=await audit()
     console.log('paused',a)
     assert(a[0]===a[1]&&!a[2]&&a[8])
   }
   if(!process.env.NO_RUN){
     await seek(2065)
     await p.locator('#loop').click()
     await p.locator('#play').click()
     await p.waitForFunction(()=>actorStage.f>2087,{},{timeout:4000})
     let a=await audit()
     console.log('work',a)
     assert(a[2]&&a[3]&&!a[4]&&a[5]===1&&!a[8])
     await pause()
     await p.locator('#speed').click()
     await p.locator('#voice').click()
     await seek(2250);await p.locator('#play').click()
     await p.waitForFunction(()=>actorStage.f>2254,{},{timeout:4200})
     console.log('slow',await audit())
     await pause()
     await seek(2363);await p.locator('#play').click()
     await p.waitForFunction(()=>actorStage.f<1991&&actorStage.f>1977,{},{timeout:4900})
     await pause()
     await p.locator('#loop').click()
     await p.locator('#continuous').click()
     let q=await audit()
     assert(!q[3])
     await p.locator('#continuous').click();await p.waitForFunction(()=>actorStage.f>1982)
     await pause()
   }
   await seek(2252)
   for(let [w,h] of [[1376,768],[985,718],[811,672],[704,584],[835,390],[393,840],[360,728],[320,584]]){
     await p.setViewportSize({width:w,height:h})
     await tick()
     let info=await p.evaluate(()=>['#continuous','#play','#voice','#loop','#time','#angles','#ice','#reset','#poses'].map(k=>{
       const el=document.querySelector(k),r=el.getBoundingClientRect()
       return [k,Math.round(r.left),Math.round(r.right),Math.round(r.top),Math.round(r.bottom),Math.round(r.height)]
     }))
     const bad=info.filter(([id,l,r,t,b,y])=>id!=='#poses'&&(l<0||r>w||t<0||b>h||y<2));const height=await p.locator('#stage').evaluate(el=>el.clientHeight);console.log(w,h,bad,'GL',height);if(bad.length||height<140)errors.push('Layout '+w+'x'+h)
     if(!process.env.NO_IMAGES)await p.screenshot({path:path+'w'+w+'.jpg',type:'jpeg',quality:88})
   }
   if(errors.length)throw Error(errors.join('\n').slice(0,710))
   console.log('PASS')
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e).slice(0,470),e.stack?.slice(-240));process.exitCode=1})
