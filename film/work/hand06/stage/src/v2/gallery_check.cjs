const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-extensions','--disable-background-networking','--mute-audio','--disable-gpu']})
 const errors=[]
 try{
   const file=pathToFileURL(path.resolve(process.argv[2]||'delivery/FirstFlight_Frames.html')).href
   const p=await b.newPage({offline:true,viewport:{width:1376,height:866}})
   p.on('pageerror',m=>errors.push(String(m).slice(-200)))
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(-300))})
   p.on('request',r=>{if(/^https?/.test(r.url()))errors.push(r.url())})
   await p.goto(file+'#frame=2252')
   await p.waitForFunction(()=>document.querySelector('#frame').textContent==='F 2252')
   const shot=async n=>{
    await p.evaluate(()=>Promise.all(['film','left','right'].map(id=>document.getElementById(id).decode())))
    return p.screenshot({path:'work/views/split_'+n+'.jpg',quality:90,type:'jpeg'})
   }
   await shot('cover')
   assert.equal(await p.locator('#strip button').count(),87)
   const slider=await p.locator('#slide').boundingBox()
   await p.mouse.move(slider.x+slider.width*.38,slider.y+slider.height*.5);await p.mouse.down()
   await p.mouse.move(slider.x+slider.width*.82,slider.y+slider.height*.53,{steps:10});await p.mouse.up()
   assert(Math.abs(+await p.inputValue('#slide')-82)<3)
   await p.keyboard.press('1');assert.equal(await p.getAttribute('#light','data-view'),'prev')
   await p.keyboard.press('3');assert.equal(await p.getAttribute('#light','data-view'),'now')
   await p.keyboard.press('2');assert.equal(await p.getAttribute('#light','data-view'),'mix')
   await p.click('#zoom')
   assert.equal(await p.getAttribute('#zoom','aria-pressed'),'true')
   await p.keyboard.press('Escape')
   assert.equal(await p.getAttribute('#zoom','aria-pressed'),'false')
   await p.click('[data-set="shots"]')
   assert.equal(await p.locator('#strip button').count(),46)
   assert.equal(await p.textContent('#frame'),'F 2324')
   await p.selectOption('#jump','3497')
   assert.equal(await p.textContent('#frame'),'F 3497')
   assert.equal(await p.locator('#strip button').count(),87)
   await p.keyboard.press('ArrowLeft');assert.equal(await p.textContent('#frame'),'F 3496')
   await p.keyboard.press('ArrowRight');assert.equal(await p.textContent('#frame'),'F 3497')
   const result=await p.evaluate(async()=>{
     let distinct=0
     for(let i=0;i<active.length;i++){
       choose(i)
       const n=active[i].f,sub=n>=1977&&n<=2364?'climb&':n>=2975&&n<=3233?'fist&':''
       const model=document.getElementById('model')
       if(sub&&(model.hidden||model.hash!=='#'+sub+'frame='+n))throw new Error('Missing pose at F'+n)
       if(![...document.querySelectorAll('#refLink,#open,#eye,#route')].every(a=>a.href.endsWith('frame='+active[i].f)))throw new Error('Deep link missing')
       await Promise.all(['film','left','right'].map(id=>document.getElementById(id).decode()))
       if(document.getElementById('right').naturalWidth!==1280||document.getElementById('left').naturalWidth!==1280)throw Error('Missing projection')
       if(active[i].now!==active[i].prev)distinct++
     }
     return distinct
   })
   console.log('Distinct pairs',result);if(!process.argv[2])assert(result>=86)
   await p.selectOption('#jump','4559')
   for(const [w,h] of [[1520,880],[1180,668],[920,666],[852,710],[700,800],[620,900],[430,840],[375,740],[320,640]]){
     await p.setViewportSize({width:w,height:h})
     const rest=await p.evaluate(()=>[document.documentElement.scrollWidth,document.body.scrollWidth,strip.clientWidth])
     assert(Math.max(...rest)<=w,'overflow '+w+' '+rest)
     if([920,700,375].includes(w))await shot(w)
   }
   assert.deepEqual(errors,[])
   console.log('PASS 87 stops / 46 shots. Offline images, links, wipe, zoom, keyboard and nine screen widths.')
 }finally{await b.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,600));process.exitCode=1})

