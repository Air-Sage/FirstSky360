const {chromium}=require('playwright'),{pathToFileURL}=require('url'),assert=require('assert'),fs=require('fs')
const dest='work/revision/right/qa', file=process.argv[2]||'delivery/FirstFlight_Performer.html'
fs.mkdirSync(dest,{recursive:true})
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--mute-audio','--use-angle=swiftshader']})
 try{
 const p=await b.newPage({viewport:{width:1428,height:866},deviceScaleFactor:1,offline:true})
 const errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log('page',e.message.slice(0,200))})
 p.on('console',e=>{if(e.type()==='error'){errors.push(e.text());console.log('console',e.text().slice(0,290))}})
 await p.goto(pathToFileURL(file).href+'#fist&frame=3040')
 const tick=async()=>p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
 async function synced(f){
   await p.waitForFunction(n=>window.actorStage?.f===n&&!actorStage.film.seeking&&actorStage.film.readyState>=2&&Math.abs(actorStage.film.currentTime*24000/1001-n)<.4&&String(n)===document.getElementById('time').value,f,{timeout:12000})
   await tick()
 }
 const snap=async name=>p.screenshot({path:dest+'/'+name+'.jpg',type:'jpeg',quality:94})
 await synced(3040)
 await p.waitForFunction(()=>Object.values(actorStage.skin.materials).every(m=>!m.map||!!m.map.image))
 await tick()
 await snap('open')
 for(const [i,n] of [2991,3015,3025,3030,3040,3224,3230].entries()){
   await p.locator('#beats button').nth(i).click()
   await synced(n)
   const info=await p.evaluate(()=>{
      const a=actorStage,o=a.controls.target.clone(),r=a.skin.handRanges[1],g=a.skin.body.geometry.attributes.position
      let x0=2,x1=-2,y0=2,y1=-2
      for(let j=r.st;j<r.st+r.n;j++){
        o.fromBufferAttribute(g,j).applyMatrix4(a.skin.rig.matrix).add(a.skin.model.position).project(a.cam)
        x0=Math.min(x0,o.x);x1=Math.max(x1,o.x);y0=Math.min(y0,o.y);y1=Math.max(y1,o.y)
      }
      return [a.f,a.detail,a.section.bed.visible,Math.round(a.film.currentTime*24000/1001),...[x0,x1,y0,y1].map(x=>Math.round(x*1000)/1000)]
   })
   console.log('contact',info.join(' '));assert(info[1]&&info[2]&&info[3]===n&&info.slice(4).every(v=>Math.abs(v)<1))
   if([2991,3015,3030,3224,3230].includes(n))await snap(n)
 }
 await p.locator('#prev').click();await synced(3229)
 await p.locator('#play').click()
 await p.waitForFunction(()=>!actorStage.running&&actorStage.f===3233)
 await p.locator('#fist').click()
 await synced(3233)
 assert(!(await p.evaluate(()=>actorStage.detail)))
 await p.evaluate(()=>actorStage.chooseFrame(3040));await synced(3040)
 await snap('stance')
 await p.locator('#fist').click();await synced(3040)
 await p.locator('#play').click()
 await p.waitForFunction(()=>actorStage.running&&actorStage.f>2976&&actorStage.f<3010)
 await p.locator('#play').click()
 const d=await p.evaluate(()=>[actorStage.f,actorStage.film.currentTime*24000/1001])
 console.log('Moving to paused source',d)
 assert(Math.abs(d[1]-d[0])<.65)
 await p.locator('#beats button').nth(4).click();await synced(3040)
 for(const [width,height] of [[388,844],[844,388],[1280,717]]){
    await p.setViewportSize({width,height});await tick();await tick();await snap('w'+width)
    const over=await p.evaluate(()=>{
        const r=x=>document.querySelector(x).getBoundingClientRect()
        const b=r('#beats'),a=r('.actions'),t=r('.tools')
        return [document.body.scrollWidth>innerWidth+1,b.height>0&&b.bottom>a.top+1,t.bottom>innerHeight/2,actorStage.detail]
    })
    assert.deepEqual(over,[false,false,false,true],String(width)+'px '+over)
 }
 await p.locator('#continuous').click()
 await p.waitForFunction(()=>actorStage.together&&actorStage.running)
 await p.locator('#play').click()
 assert(await p.locator('#beats').isHidden())
 assert(!errors.length)
 console.log('PASS')
 }finally{await b.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,840));process.exitCode=1})

