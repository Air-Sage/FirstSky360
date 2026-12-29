// Inspect the offline trajectory scene at known film frames. No player clock.
const {chromium}=require('playwright-core'),fs=require('node:fs'),url=require('node:url'),path=require('node:path');
const sources='0 80 165 199 249 336 687 965 977 1011 1355 1395 1462 1547 1801 1929 1955 1959 1977 2016 2074 2086 2107 2137 2169 2216 2232 2252 2264 2285 2301 2312 2336 2355 2445 2532 2668 2818 2930 2975 3043 3150 3223 3237 3302 3367 3476 3485 3498 3530 3542 3659 3783 3849 3954 4050 4150 4321 4559 4589 4590 4650 4719 4825 4880 0:182 125:-67 977:0:-65 2252:101:0 2285:0:-77 2355:0:-75 3400:0:-40 3490:80 3490:180 3670:90 4021:-96 4512:96 4610:175 4719:20:-47 4880:0:-55'
const dir=path.resolve('work/revision/eyeWhite')
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--disable-background-timer-throttling','--disable-renderer-backgrounding']});
 try{
  const p=await b.newPage({viewport:{width:864,height:508},deviceScaleFactor:1,offline:true})
  const errors=[]
  p.on('pageerror',m=>errors.push(String(m)))
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  await p.goto(url.pathToFileURL(path.resolve(process.env.FLIGHT_REEL_DIR||'work/reel','scene.html')).href,{waitUntil:'load'})
  await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
  let n=0
  for(const item of (process.argv[2]||sources).split(' ')){
    const [at,theta,tilt,fov]=item.split(':').map(Number)
    const raw=Buffer.from(await p.evaluate(v=>walkEyes(v),{at,theta,tilt,fov}),'base64')
    if(raw.length<1120)errors.push('Empty frame '+item)
    fs.writeFileSync(path.join(dir,item.replaceAll(':','_')+'.jpg'),raw);n++
  }
  if(errors.length){console.log(errors.slice(0,3).join('\n').slice(0,1400));throw Error('Errors '+errors.length)}
  console.log(n,'views checked')
 }finally{await b.close()}
})().catch(err=>{console.error(err.message.slice(0,400));process.exitCode=1})

