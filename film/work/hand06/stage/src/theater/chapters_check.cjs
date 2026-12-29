// Verify the two base files, each media fragment, the browser seek and
// the first frame it presents, both offline and via the loopback server.
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict'),path=require('node:path'),url=require('node:url')
const file=url.pathToFileURL(path.resolve('delivery/00_初次飞行.html')).href
const port=Number(process.argv[2]||8680)
const expected=[1253,1929,2016,3217,4050,4692]
const fps=24000/1001
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--mute-audio']})
 try {
  for(const source of [file,'http://127.0.0.1:'+port+'/guide']){
   const page=await b.newPage({offline:source===file,viewport:{width:source===file?1366:390,height:847}})
   const errors=[],frames=[]
   page.on('pageerror',e=>errors.push(e.message.slice(0,240)))
   page.on('request',r=>{if(/^http/.test(r.url())&&new URL(r.url()).origin!=='http://127.0.0.1:'+port)errors.push(r.url().slice(0,95))})
   await page.addInitScript(()=>{
    window.seekAt=[]
    document.addEventListener('seeked',e=>{
     if(e.target.tagName!=='VIDEO')return
     const v=e.target
     window.seekAt.push(v.currentTime)
     v.pause()
    },true)
   })
   for(const panel of ['Global','Studio']){
    for(let i=0;i<expected.length;i++){
     await page.goto(source,{waitUntil:'domcontentloaded'})
     if(panel==='Studio')await page.click('[data-clip="Studio"]')
     assert.equal(await page.locator('.cuts button[aria-pressed="true"]').getAttribute('data-clip'),panel)
     const a=page.locator('.cuts a').nth(i)
     const href=await a.getAttribute('href')
     assert(href.startsWith('FirstFlight_'+panel+'_1080p.mp4#t='))
     assert.equal(Math.floor(Number(href.split('=')[1])*fps),expected[i])
     await a.click()
     await page.waitForURL('**/*_'+panel+'_1080p.mp4#t=*',{timeout:6500,waitUntil:'domcontentloaded'})
     await page.waitForFunction(()=>window.seekAt?.length&&document.querySelector('video')?.readyState>=2,null,{timeout:6500})
     const info=await page.evaluate(()=>{
      const v=document.querySelector('video')
      return [v.videoWidth,v.videoHeight,v.duration,window.seekAt[0],v.currentTime]
     })
     assert.deepEqual(info.slice(0,2),[1920,1080]);assert(Math.abs(info[2]-4881*1001/24000)<.002)
     const n=Math.floor(info[3]*fps)
     console.log(source===file?'offline':'http',panel,expected[i],n,info[3].toFixed(4))
     assert.equal(n,expected[i]);frames.push(n)
    }
   }
   assert.deepEqual(errors,[]);await page.close()
   console.log('PASS',frames.length,'chapter links')
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,580));process.exitCode=1})

