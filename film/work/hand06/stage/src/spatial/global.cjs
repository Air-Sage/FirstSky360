// Shared global shot for the standalone map and the left-hand film review.
// From film/ run NODE_PATH=... node src/spatial/global.cjs [--samples].
'use strict'
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict'),os=require('node:os')
const {spawn,execFileSync}=require('node:child_process'),{once}=require('node:events')
const libs=process.env.NODE_PATH||path.resolve(__dirname,'../../../icg-studio-vr/node_modules')
const dep=p=>require(require.resolve(p,{paths:[libs]}))
const {chromium}=dep('playwright-core'),esbuild=dep('esbuild')
const root=path.resolve(__dirname,'../..')
process.chdir(root)
const work='work/revision/global',dest='delivery/FirstFlight_Global_1080p.mp4',aux='work/reel/white.mp4'
const picture=work+'/FirstFlight_Global_1080p.mp4',panel=work+'/white.mp4'
const read=n=>fs.readFileSync(path.join(__dirname,n),'utf8')
const opt=process.argv.slice(2),samples=opt.includes('--samples'),keep=opt.includes('--panels')
const allkeys=[0,249,540,1264,1303,1433,1462,1603,1817,1952,1955,1959,1977,2016,2107,2252,2334,2592,3040,3225,3343,3439,3541,3542,3659,3793,3882,4000,4050,4210,4342,4559,4590,4647,4719,4800,4880]
const sampleIds=opt.find(a=>a.startsWith('--at='))?.slice(5).split(',').map(Number)||allkeys
const getFree=()=>{const v=fs.statfsSync(work);return Math.floor(v.bsize*v.bavail/1048576)}
const time=s=>{const [h,m,r]=s.split(':');return Math.round((+h*3600+ +m*60+ +r.replace(',','.'))*24000/1001)}
const source=fs.readFileSync('delivery/FirstFlight.zh-Hans.srt','utf8').trim().split(/\r?\n\s*\r?\n/).map(p=>{
  const [i,range,...text]=p.trim().split(/\r?\n/)
  return [...range.split(' --> ').map(time),text.join('')]
})
assert.equal(source.length,15)
assert.deepEqual(source,JSON.parse(fs.readFileSync('work/score.json','utf8')).captions)
function payload(){
  if(fs.existsSync('work/orbits/data.js'))return fs.readFileSync('work/orbits/data.js')
  const html=fs.readFileSync('delivery/FirstFlight_Trajectory.html')
  const i=html.indexOf('<script>window.FlightData=')
  assert(i>0)
  const j=html.indexOf('</script>',i)
  assert(j-i>1000000)
  return Buffer.from(html.subarray(i+8,j))
}
function pageSource(){
  // The only changes from the app are manual frame advancement and the
  // export hook. Draw all six of the original sets, not a cached background.
  const s=read('view.js').replace('move(0,true);requestAnimationFrame(raf)','move(0,true);')+
    '\n;window.globalCues='+JSON.stringify(source)+';\n'+read('global.js')
  const out=esbuild.buildSync({stdin:{contents:s,resolveDir:__dirname},nodePaths:[libs],bundle:true,write:false,format:'iife',minify:true}).outputFiles[0]
  return read('view.html').replace('<html lang="zh-Hans">','<html lang="zh-Hans" data-studio>').replace('<body class="compare">','<body class="studio">')
  .replace('/*MOVIE*/','').replace('/*STYLE*/',read('style.css')+read('studio.css'))
  .replace('<script>/*DATA*/</script>','<script src="/motion.js"></script>').replace('/*APP*/',()=>out.text.replace(/<\/script>/g,'<\\/script>'))
}
const encoders=[]
const encoder=(file,sound)=>{
  const input=['-threads','2','-f','image2pipe','-c:v','mjpeg','-framerate','24000/1001','-i','pipe:0']
  const sync=sound?['-i',work+'/mix.m4a','-map','0:v:0','-map','1:a:0','-c:a','copy','-metadata:s:a:0','language=eng']:['-an']
  const a=spawn('ffmpeg',['-y','-nostdin','-v','error',...input,...sync,'-filter_threads','2','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1',
    '-map_metadata','-1','-c:v','libx264','-preset','fast','-threads:v',sound?'5':'3','-crf',sound?'15':'14','-maxrate',sound?'9M':'5M','-bufsize','12M','-g','48',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','48000','-movie_timescale','48000','-movflags','+faststart',file],{stdio:['pipe','ignore','inherit']})
  encoders.push(a)
  a.stdin.on('error',error=>{a.err=error})
  return a
}
async function send(stream,buf){
  if(stream.exitCode!==null||stream.err)throw stream.err||Error('encoder exited')
  if(!stream.stdin.write(buf))await Promise.race([once(stream.stdin,'drain'),new Promise((_,fail)=>{
    const stop=setTimeout(()=>fail(new Error('encoder timeout')),45000)
    stop.unref();stream.stdin.once('drain',()=>clearTimeout(stop))
  })])
}
async function main(){
  fs.mkdirSync(work,{recursive:true})
  assert(getFree()>(samples?1800:2110),'insufficient workspace')
  if(!samples){
    if(!opt.includes('--replace'))assert(![dest,picture,panel,aux].some(n=>fs.existsSync(n)),'export already exists')
    execFileSync('ffmpeg',['-y','-nostdin','-v','error','-i','delivery/FirstFlight_8K_360.mp4','-map','0:a:0','-vn','-c:a','copy','-movie_timescale','48000','-metadata:s:a:0','language=eng',work+'/mix.m4a'])
  }
  const html=pageSource(),data=payload()
  const faults=[]
  let b
  try{
    b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--disable-background-timer-throttling','--disable-renderer-backgrounding']})
    const page=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1,offline:true})
    page.on('pageerror',err=>{console.error(err.message.slice(0,210));faults.push(String(err))})
    page.on('console',m=>{if(m.type()==='error'){console.error(m.text().slice(0,210));faults.push(m.text())}})
    await page.route('**/*',r=>{
      const tail=new URL(r.request().url()).pathname
      if(tail==='/')return r.fulfill({contentType:'text/html; charset=utf-8',body:html})
      if(tail==='/motion.js')return r.fulfill({contentType:'text/javascript; charset=utf-8',body:data})
      return r.abort()
    })
    await page.goto('http://flight.invalid/?view=all',{waitUntil:'load'})
    const info=await page.evaluate(async()=>{
      await document.fonts.ready
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
      return [typeof window.captureGlobal,viewer.width,viewer.height,viewer.dataset.model]
    })
    console.log(info,getFree())
    assert.deepEqual(info.slice(0,3),['function',1920,1080])
    const start=Date.now(),records=[],profiles=[]
    const frames=samples?sampleIds:Array.from({length:4881},(_,i)=>i)
    if(!samples){encoder(work+'/film.writing.mp4',true);encoder(work+'/map.writing.mp4',false)}
    for(const f of frames){
      if(records.length%48===0)assert(getFree()>1760,'disk reserve')
      if(faults.length)throw Error('WebGL or script errors')
      const {full,panel:part,key,profile}=await page.evaluate(frame=>window.captureGlobal(frame),f)
      const image=Buffer.from(full,'base64'),panelImage=Buffer.from(part,'base64')
      assert(image.length>25000&&panelImage.length>13500,'empty image at '+f)
      assert.equal(key[0],f)
      if(samples||[0,525,1433,1817,1952,2252,3040,3439,3659,4000,4342,4647,4800,4880].includes(f)){
        fs.writeFileSync(work+'/map'+f+'.jpg',image)
        if(keep||!samples)fs.writeFileSync(work+'/panel'+f+'.jpg',panelImage)
      }
      if(!samples)await Promise.all([send(encoders[0],image),send(encoders[1],panelImage)])
      if(profile)profiles.push(profile)
      records.push(key)
      if(records.length%120===0||records.length===1)console.log(f,records.length,(records.length*1000/(Date.now()-start)).toFixed(1)+' fps',getFree()+' MiB')
    }
    assert.equal(faults.length,0)
    if(!samples){
      await Promise.all(encoders.map(async p=>{const done=once(p,'exit');p.stdin.end();assert.equal((await done)[0],0)}))
      assert.equal(records.length,4881)
      require('./plate.cjs')(work+'/film.writing.mp4',picture,4881,[1920,1080])
      require('./plate.cjs')(work+'/map.writing.mp4',panel,4881,[1120,772])
    }
    fs.writeFileSync(work+'/'+(samples?'samples':'frames')+'.json',JSON.stringify({cues:source,frames:records,profiles}))
    console.log('PASS',records.length,'frames',((Date.now()-start)/1000).toFixed(2)+' s',getFree()+' MiB')
  }finally{
    for(let p of encoders)if(p.exitCode===null)p.kill()
    if(b)await b.close()
  }
}
main().catch(e=>{console.error((e.stack||String(e)).slice(0,1000));process.exitCode=1})

