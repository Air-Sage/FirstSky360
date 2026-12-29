// Offline right-hand regression. Uses the staged trajectory data and reference
// movie without writing a second copy, building a deliverable or requiring a server.
// From film, with NODE_PATH as in build.py, run node src/spatial/fist_check.cjs.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const base=__dirname,root=path.resolve(base,'../..'),out=path.join(root,'work/studies/fist')
fs.mkdirSync(out,{recursive:true})
process.env.TMPDIR=out
const libs=process.env.NODE_PATH||path.resolve(root,'../../icg-studio-vr/node_modules')
const load=name=>require(require.resolve(name,{paths:[libs]}))
const {chromium}=load('playwright-core'),esbuild=load('esbuild')
const read=n=>fs.readFileSync(path.join(base,n),'utf8')
const movieFile=path.join(root,'work/orbits/big.mp4')
const dataFile=path.join(root,'work/orbits/data.js')
const extract=(marker,skip=marker.length)=>{
  const b=fs.readFileSync(path.join(root,'delivery/FirstFlight_Trajectory.html'))
  const offset=b.indexOf(marker)
  assert(offset>0&&b.lastIndexOf(marker)===offset)
  const end=b.indexOf('</script>',offset)
  assert(end-offset>1000)
  return b.subarray(offset+skip,end)
}
const film=fs.existsSync(movieFile)?null:Buffer.from(extract('<script type="application/octet-stream" id="embeddedMovie">').toString('ascii'),'base64')
const dataPayload=fs.existsSync(dataFile)?{path:dataFile}:{body:Buffer.from(extract('<script>window.FlightData=',8))}
const html=read('view.html').replace('/*STYLE*/',read('style.css')).replace('/*MOVIE*/','')
 .replace('<script>/*DATA*/</script>','<script src="/data.js"></script>').replace('<script>/*APP*/</script>','<script src="/app.js"></script>')
// Only redirect loading of the media payload. Preserve the app's real
// video clock, frame callbacks, OrbitControls and scene drawing.
const source=read('view.js').replace("URL.createObjectURL(new Blob([bytes],{type:'video/mp4'}))","'/movie.mp4'")+ `
window.rig=()=>({f,mode,cam,ctl,suitPose,sets,jump,move,V,handView,snowFloor,contactPad,launchClearance})
`
const js=esbuild.buildSync({stdin:{contents:source,resolveDir:base},nodePaths:[libs],format:'iife',bundle:true,write:false,minify:true}).outputFiles[0].text
const studio=html.replace('<html lang="zh-Hans">','<html lang="zh-Hans" data-studio>')
 .replace('<body class="compare">','<body class="studio">').replace('</style>',read('studio.css')+'</style>')
;(async()=>{
const err=[]
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-extensions','--disable-background-networking','--enable-unsafe-swiftshader','--use-angle=swiftshader','--mute-audio','--disk-cache-size=1048576','--media-cache-size=1048576','--disable-gpu-shader-disk-cache']})
try{
 const p=await browser.newPage({offline:true,viewport:{width:1080,height:720}})
 p.on('console',m=>{if(m.type()==='error')err.push(m.text())})
 p.on('pageerror',m=>err.push(String(m)))
 await p.route('**/*',route=>{
   const req=route.request(),tail=new URL(req.url()).pathname
   if(tail==='/')return route.fulfill({contentType:'text/html; charset=utf-8',body:html})
   if(tail==='/studio')return route.fulfill({contentType:'text/html; charset=utf-8',body:studio})
   if(tail==='/app.js')return route.fulfill({contentType:'text/javascript; charset=utf-8',body:js})
   if(tail==='/data.js')return route.fulfill({contentType:'text/javascript; charset=utf-8',...dataPayload})
   if(tail==='/movie.mp4'){
     const size=film?film.length:fs.statSync(movieFile).size,range=(req.headers().range||'bytes=0-').slice(6).split('-')
     const start=+range[0],end=Math.min(size-1,+(range[1]||size-1),start+1024*1024-1)
     const body=film?film.subarray(start,end+1):Buffer.alloc(end-start+1)
     if(!film){
       const fd=fs.openSync(movieFile,'r')
       try{fs.readSync(fd,body,0,body.length,start)}finally{fs.closeSync(fd)}
     }
     return route.fulfill({status:206,contentType:'video/mp4',headers:{'Accept-Ranges':'bytes','Content-Range':'bytes '+start+'-'+end+'/'+size,'Content-Length':String(body.length)},body})
   }
   return route.abort()
 })
 const done=()=>p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
 const shot=async name=>{
   if(process.env.SHOTS)await p.screenshot({path:path.join(out,name+'.jpg'),type:'jpeg',quality:90})
 }
 const click=async id=>{await p.locator('#'+id).click();await done()}
 const seek=async f=>{
   await p.evaluate(n=>rig().jump(n),f)
   await p.waitForFunction(n=>rig().f===n&&!movie.seeking&&movie.readyState>=2,f)
   await done()
 }
 const check=async(f,on,visible=true)=>{
   const m=await p.evaluate(()=>{
     const {f,handView,ctl,suitPose,sets,V,cam,snowFloor,contactPad}=rig()
     const a=sets[0],{n,st}=suitPose.handRanges[1],hand=document.querySelector('#hand')
     const delta=cam.position.clone().sub(ctl.target),d=delta.length()/a.scale
     const az=Math.atan2(delta.z,delta.x)*180/Math.PI,tilt=Math.asin(delta.y/delta.length())*180/Math.PI
     const target=new V(),v=new V(),body=suitPose.body
     let gap=Infinity
     // Measure the rendered vertices, independently of the camera's hand anchor.
     for(let i=st;i<st+n;i++){
       v.fromBufferAttribute(body.geometry.attributes.position,i).applyMatrix4(body.matrixWorld)
       target.add(v);gap=Math.min(gap,(v.y-snowFloor(v))/a.scale)
     }
     target.multiplyScalar(1/n);target.y+=.031*a.scale
     return {f,on:handView,pressed:hand.getAttribute('aria-pressed'),visible:!!hand.offsetWidth,
       source:movie.currentTime*24000/1001,pan:ctl.enablePan,gap,shadow:contactPad.value.w,
       error:target.distanceTo(ctl.target)/a.scale,camHeight:(cam.position.y-snowFloor(cam.position))/a.scale,
       az,tilt,d,mode:rig().mode}
   })
   assert.equal(m.f,f);assert.equal(m.on,on);assert.equal(m.visible,visible)
   assert.equal(m.pressed,String(on))
   assert(Math.abs(m.source-f)<.6,'video clock at '+m.source+', expected '+f)
   if(on){
     assert(!m.pan&&m.error<.0001,'anchor at '+f+' '+JSON.stringify(m))
     assert(m.camHeight>.038,'camera intersects deck at '+f)
     assert(m.d>=.219&&m.d<=2.201)
     if(f>=3030&&f<=3225)assert(m.gap<.002&&m.gap>-.004&&m.shadow>.9,'contact at '+f)
     if(f===3231)assert(m.gap>.05&&m.shadow===0)
   }
   return m
 }
 await p.goto('http://trajectory.invalid/?view=local&frame=3040&hand=1&slow=1')
 if(err.length)throw Error(err.join(' / ').slice(0,1200))
 await p.waitForFunction(()=>movie.readyState>=2&&!movie.seeking&&rig().f===3040)
 await done()
 const m=await check(3040,true)
 assert(Math.abs(m.az-146)<.01&&Math.abs(m.tilt-10)<.01&&Math.abs(m.d-.463)<.001)
 console.log('Initial contact',m)
 assert.equal(await p.evaluate(()=>movie.playbackRate),.25)
 await shot('right-hand')
 const clearance=await p.evaluate(()=>{
   const {cam,ctl,sets,snowFloor,launchClearance,V}=rig(),sc=sets[0].scale
   const start=ctl.target.clone(),save=cam.position.clone(),v=new V()
   start.y=snowFloor(start)+.009*sc
   let min=Infinity,maxLift=0
   for(const d of [.22,.463,.86,1,1.5,2.2])for(let i=0;i<360;i++){
     const a=i*Math.PI/180
     cam.position.set(Math.cos(a),.032,Math.sin(a)).normalize().multiplyScalar(d*sc).add(ctl.target)
     const y=launchClearance()
     maxLift=Math.max(maxLift,(y-cam.position.y)/sc)
     cam.position.y=Math.max(cam.position.y,y)
     for(let k=1;k<=128;k++){
       v.lerpVectors(start,cam.position,k/128)
       min=Math.min(min,(v.y-snowFloor(v))/sc)
     }
   }
   cam.position.copy(save)
   return {min,maxLift}
 })
 console.log('2,160 low-angle sightlines',clearance)
 assert(clearance.min>0&&clearance.maxLift>.1)
 await click('hand');assert((await check(3040,false)).d>3)
 await shot('right-body')
 await p.keyboard.press('h');await done();await check(3040,true)
 const b=await p.locator('#viewer').boundingBox(),x=b.x+b.width*.5,y=b.y+b.height*.55
 await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+43,y+20,{steps:3});await p.mouse.up()
 await click('plus')
 const changed=await check(3040,true)
 assert(Math.abs(changed.az-m.az)>5&&changed.d<m.d)
 for(const f of [2975,3015,3030,3040,3190,3224,3225,3227,3231]){
   await seek(f)
   const point=await check(f,true)
   assert(Math.abs(changed.az-point.az)<.01&&Math.abs(changed.d-point.d)<.0001,'orbit reset at '+f)
 }
 await seek(3232);await check(3232,false,false)
 await seek(2975);await check(2975,false)
 await click('hand');await p.keyboard.press('ArrowLeft');await done();await check(2974,false,false)
 await seek(3040);await click('hand');await click('play')
 await p.waitForFunction(()=>rig().f>3040&&movie.playbackRate===.25)
 await click('play');await p.waitForFunction(()=>!movie.seeking)
 const stopped=await p.evaluate(()=>rig().f)
 assert(stopped>3040&&stopped<3225);await check(stopped,true)
 await click('toggleIce');assert.equal(await p.evaluate(()=>movie.playbackRate),1)
 await seek(3040);await click('top');assert((await check(3040,true)).tilt>87)
 await click('side');assert(Math.abs((await check(3040,true)).az-90)<.1)
 await click('fit');assert(Math.abs((await check(3040,true)).az-146)<.1)
 for(const [width,height] of [[390,844],[320,712],[667,375],[568,320],[856,623],[1080,720]]){
   await p.setViewportSize({width,height});await done();await check(3040,true)
   const [button,map,now]=await Promise.all(['#hand','#map','#now'].map(id=>p.locator(id).boundingBox()))
   await shot('right-'+width)
   assert(button.x>=map.x&&button.y>=map.y&&button.x+button.width<=map.x+map.width+1&&button.y+button.height<=map.y+map.height)
   assert(button.x>=now.x+now.width||button.y>=now.y+now.height,'control overlap at '+width+' '+JSON.stringify({button,now}))
   await click('hand');await check(3040,false)
   await click('hand');await check(3040,true)
 }
 await p.keyboard.press('Escape');await done();await check(3040,false)
 await click('hand')
 for(const view of ['eye','follow','all','local']){
   await p.locator('[data-mode='+view+']').click();await done()
   const point=await check(3040,false,view==='local')
   assert.equal(point.mode,view)
 }
 await p.goto('http://trajectory.invalid/studio?view=local&frame=3040&hand=1')
 await p.evaluate(()=>rig().move(3040,true))
 await done()
 assert.equal(await p.locator('#hand').isVisible(),false)
 assert(await p.evaluate(()=>!rig().handView&&rig().cam.position.distanceTo(rig().ctl.target)/rig().sets[0].scale>10))
 assert.deepEqual(err,[])
 console.log('PASS — tracking, contact, scrub, drag, zoom, slow playback, frame limits, layout and reset')
}finally{await browser.close()}
})().catch(e=>{console.error(e.stack.slice(0,1400));process.exitCode=1})
