// Capture only our generated scene, offline. The parent MP4 is composited separately.
const {chromium}=require('playwright-core'),{spawn}=require('node:child_process'),fs=require('node:fs'),url=require('node:url'),path=require('node:path');
const {once}=require('node:events');
const dest=path.resolve(process.env.FLIGHT_REEL_DIR||'work/reel'),file=name=>path.join(dest,name);
const sequence=JSON.parse(fs.readFileSync(file('clock.json'),'utf-8'));
const samples=process.argv.includes('--samples');
const keys=[4740,4789,4847,4879,1321,1349,1378,1424,1462,1823,1952,2084,2160,2252,3043,3226,3343,3658,3997,4526,4719,4811,4854,0,24,55,124,158,181,209,221,245,249,305,346,347,540,558,602,661,662,702,842,897,898,977,1018,1020,1180,1263,1290,1346,1411,1478,1525,1555,1585,1610,1632,1669,1747,1790,1817,1848,1917,1949,1952,1955,1958,1968,1977,1988,2006,2016,2046,2047,2076,2084,2088,2095,2107,2125,2136,2137,2150,2169,2190,2221,2232,2244,2245,2252,2255,2268,2285,2297,2305,2312,2325,2336,2346,2355,2358,2365,2445,2473,2477,2518,2589,2592,2655,2678,2681,2720,2784,2787,2855,2917,2922,2954,2974,2975,2995,3016,3043,3065,3100,3136,3176,3198,3223,3225,3232,3233,3235,3237,3239,3247,3258,3261,3262,3287,3323,3343,3369,3370,3413,3471,3544,3619,3659,3685,3701,3741,3775,3792,3813,3864,3921,3937,3969,3996,4049,4101,4208,4221,4260,4283,4358,4370,4429,4477,4559,4601,4624,4647,4670,4692,4730,4800,4835,4862,4880,4969];
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--disable-background-timer-throttling','--disable-renderer-backgrounding']});
 let e=null,done=false;
 try{
  const p=await b.newPage({viewport:{width:1600,height:900},deviceScaleFactor:1,offline:true});
  p.on('pageerror',x=>{console.error(x.message.slice(0,560));process.exitCode=1});
  p.on('console',m=>{if(m.type()==='error'){console.error(m.text().slice(0,720));process.exitCode=1}});
  await p.goto(url.pathToFileURL(file('scene.html')).href,{waitUntil:'load'});
  const shape=await p.evaluate(()=>[typeof window.captureWhite,viewer.width,viewer.height,!!document.getElementById('routes')]);
  console.log(shape,sequence.length);
  if(shape.join(',')!=='function,1600,900,true')throw Error('No scene');
  const output=file('white.mp4'),start=Date.now();
  if(!samples){
    if(fs.existsSync(output)&&!process.argv.includes('--replace'))throw Error('Already captured');
    e=spawn('ffmpeg',['-y','-v','error','-nostdin','-threads','2','-f','image2pipe','-c:v','mjpeg','-framerate','24000/1001','-i','pipe:0',
      '-an','-filter_threads','3','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1',
      '-c:v','libx264','-preset','fast','-threads:v','4','-crf','15','-maxrate','7M','-bufsize','9M','-g','48','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','48000',file('white_writing.mp4')],{stdio:['pipe','ignore','inherit']});
  }
  let count=0;
  for(const item of sequence){
    if(count%96===0){
      const {bavail,bsize}=fs.statfsSync(dest)
      if(bavail*bsize<480*1024**2)throw Error('Disk reserve reached at frame '+count)
    }
    let [v,idx,ratio]=item;
    const keep=v>=4719&&idx<0?keys.includes(v):(ratio>.49&&ratio<=.501);
    if(samples&&!keep)continue;
    const frame=Buffer.from(await p.evaluate(data=>window.captureWhite(data),item),'base64');
    if(frame.length<2500)throw Error('Empty output '+item);
    if(keep&&samples||[0,190,259,545,977,1424,1823,1952,1955,2084,2160,2252,3043,3226,3343,3658,3997,4526,4719,4811,4854].includes(v))fs.writeFileSync(file('model'+String(v).padStart(4,'0')+(idx===-1?'':'_bridge')+'.jpg'),frame);
    if(e&&!e.stdin.write(frame))await once(e.stdin,'drain');
    count++;
    if(count%192===0)console.log(count,'/',sequence.length,'at',v,'speed',(count*1000/(Date.now()-start)).toFixed(2),'fps');
  }
  if(process.exitCode)throw Error('Capture failed validation');
  if(e){e.stdin.end();const [code]=await once(e,'exit');if(code!==0||count!==sequence.length||process.exitCode)throw Error('Encoder error '+code);require('./plate.cjs')(file('white_writing.mp4'),output,count,[1600,900])}
  done=true;
  console.log('Captured',count,'in',(Date.now()-start)/1000,'s');
 }finally{if(!done&&e)e.kill();await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,620));process.exitCode=1})
