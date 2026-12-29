// An independent native-frame plate, rendered from the actual offline rig.
// Each frame is read in the very call that drew it. Browser playback and
// monitor refresh rates have no effect on the plate clock.
const {chromium}=require('playwright-core')
const path=require('node:path'),{pathToFileURL}=require('node:url')
const fs=require('node:fs'),assert=require('node:assert/strict')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const fist=process.argv.includes('--fist')
const both=process.argv.includes('--both')
const whole=both||process.argv.includes('--slide')
assert(!(whole&&fist),'choose one sequence')
const out=process.env.PLATE_DIR||(fist?'work/revision/right/study':'work/revision/study')
fs.mkdirSync(out,{recursive:true})
const sample=process.argv.includes('--proof')
const size=[1152,800],target=out+(whole?'/slide.mp4':'/figure.mp4'),temp=target+'.partial.mp4'
const frames=sample&&process.env.PLATE_TEST?process.env.PLATE_TEST.split(',').map(Number):fist?(sample?[2975,2991,3004,3015,3025,3030,3036,3040,3054,3114,3178,3224,3225,3228,3230,3233]:Array.from({length:259},(_,k)=>2975+k)):whole?(sample?[1977,1981,1985,1994,1999,2003,2005,2010,2015,2016,2022]:Array.from({length:388},(_,k)=>1977+k)):sample?[2016,2025,2037,2047,2056,2067,2076,2084,2107,2128,2152,2172,2195,2220,2232,2245,2252,2263,2274,2285,2297,2312,2325,2336,2349,2355,2364]:Array.from({length:349},(_,k)=>2016+k)
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--use-angle=swiftshader','--mute-audio']})
 let coder,errors=[]
 try{
    const p=await b.newPage({offline:true,viewport:{width:1548,height:932},deviceScaleFactor:1})
    p.setDefaultTimeout(120000)
    p.on('pageerror',e=>errors.push(String(e).slice(0,320)))
    p.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,220))})
    await p.goto(pathToFileURL(path.resolve(process.env.PERFORMER||'delivery/FirstFlight_Performer.html')).href+(fist?'#fist&frame=3040':'#climb&frame=2016'))
    await p.waitForFunction(n=>window.actorStage?.f===n&&actorStage.frames>0&&actorStage.film.readyState>=2,fist?3040:2016)
    await p.waitForFunction(()=>Object.values(actorStage.skin.materials).every(m=>!m.map||!!m.map.image))
    await p.waitForFunction(()=>['map','normalMap'].every(k=>{
       const tex=actorStage.section.bed.material[k]
       return !tex||!!tex.image?.width
    }))
    if(fist)await require('./fist_cameras.cjs')(p)
    else await p.evaluate(([w,h])=>{
     const {r,scene,cam,controls}=actorStage
     r.setPixelRatio(1)
     r.setSize(w*1.25,h*1.25,false)
     controls.enableDamping=false
     cam.fov=34;cam.aspect=w/h;cam.updateProjectionMatrix()
     const c=document.createElement('canvas');c.width=w;c.height=h
     const g=c.getContext('2d',{alpha:false})
     g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high'
     const sky=g.createLinearGradient(0,0,85,h)
     sky.addColorStop(0,'#e1e9ee')
     sky.addColorStop(.54,'#f3f5f4')
     sky.addColorStop(1,'#c7d6df')
     const glow=g.createRadialGradient(w*.62,h*.42,0,w*.62,h*.42,w*.54)
     glow.addColorStop(0,'#fff8df73');glow.addColorStop(1,'#fff8df00')
     const t=(n,a,b)=>{let v=Math.min(1,Math.max(0,(n-a)/(b-a)));return v*v*(3-2*v)}
     const finger=cam.clone()
     finger.near=.010;finger.far=1.90;finger.fov=23.6;finger.updateProjectionMatrix()
     const edge=actorStage.section.root.children[0]
     const aim=cam.position.clone()
     // Composite one opaque insert, then crossfade the result only once.
     // Blending the dark border into the sky in multiple passes causes a dip.
     const insert=document.createElement('canvas')
     insert.width=344;insert.height=240
     const plate=insert.getContext('2d')
     plate.imageSmoothingEnabled=true;plate.imageSmoothingQuality='high'
     const inspect=(n,opacity)=>{
       // Use a second physical camera on the far side of the snow lip.
       // Its position remains fixed to the shelf while the body moves.
       // Sight only 12 mm over the snow in the bank's local frame.
       // A higher camera sees the distant cuff before the fingertips.
       aim.set(-.050,.045,.222).add(edge.position)
       finger.position.set(.420,.012,.129).add(edge.position)
       finger.lookAt(aim);finger.rotateZ(-.155);finger.updateMatrixWorld(true)
       r.render(scene,finger)
       plate.clearRect(0,0,344,240)
       plate.save()
       plate.translate(2,2)
       const W=340,H=236
       plate.fillStyle='#243944';plate.beginPath();plate.roundRect(-2,-2,W+4,H+4,14);plate.fill()
       plate.beginPath();plate.roundRect(0,0,W,H,12);plate.clip()
       plate.fillStyle='#c9dbe4';plate.fillRect(0,0,W,H)
       plate.drawImage(r.domElement,0,0,W,H)
       plate.fillStyle='#0e1e2cdc';plate.beginPath();plate.roundRect(10,H-41,103,31,7);plate.fill()
       plate.fillStyle='#f4f9fb';plate.font='500 18px "PingFang SC",sans-serif';plate.textAlign='left';plate.textBaseline='middle'
       plate.fillText('右手特写',25,H-25)
       plate.restore()
       g.save();g.globalAlpha=opacity
       g.drawImage(insert,24,92);g.restore()
     }
     window.shoot=n=>{
       actorStage.chooseFrame(n)
       const lift=t(n,2058,2096),press=t(n,2117,2241),recover=t(n,2252,2305)
       const high=t(n,2062,2099),turn=t(n,2127,2222),knee=t(n,2205,2255)
       // Hold some space for the flyaway hem. Recenter gently on the
       // head after the knee bears weight, before the final stand.
       const brake=1-t(n,2004,2021),stand=t(n,2320,2340)
       const angle=(83+12*high-26*turn-12*knee+23*recover)*Math.PI/180
       const pitch=(15+7*lift-5*turn+6*knee-17*recover)*Math.PI/180
       const range=4.16-.24*lift-.21*press+.10*knee+.33*recover+.263*brake+.052*stand
       const x= -.074*(1-lift)-.09*press+.145*recover-.102*brake
       controls.target.set(x,-.073+.115*lift+.043*press-.072*recover+.081*stand,0)
       cam.position.set(Math.cos(angle)*Math.cos(pitch),Math.sin(pitch),Math.sin(angle)*Math.cos(pitch)).multiplyScalar(range).add(controls.target)
       cam.lookAt(controls.target);cam.updateMatrixWorld(true)
       r.render(scene,cam)
       g.fillStyle=sky;g.fillRect(0,0,w,h)
       g.fillStyle=glow;g.fillRect(0,0,w,h)
       g.drawImage(r.domElement,0,0,w,h)
       // Clear the cut-in by the original cut to the shoulders at F2137.
       const inspectMix=t(n,2071,2079)*(1-t(n,2125,2137))
       if(inspectMix>.001)inspect(n,inspectMix)
       return c.toDataURL('image/jpeg',.965).split(',')[1]
     }
    },size)
    if(!sample){
      assert(!fs.existsSync(temp),'unfinished prior plate')
      const args=['-nostdin','-v','error','-n','-threads','2','-f','image2pipe','-c:v','mjpeg','-framerate','24000/1001','-i','pipe:0',
       '-filter_threads','2','-vf','scale=iw:ih:in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p',
       '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
       '-c:v','libx264','-preset','veryfast','-crf','12','-g','24','-threads','3','-an','-movie_timescale','48000','-video_track_timescale','48000',temp]
      // Emit a closed GOP at the start of the short review. Its exact
      // compressed frames can then be reused without a second capture.
      if(both)args.splice(-1,0,'-force_key_frames','expr:eq(n,39)','-forced-idr','1')
      coder=spawn('ffmpeg',args,{stdio:['pipe','ignore','inherit']})
    }
    for(const f of frames){
       assert.equal(errors.length,0,String(errors))
       const bytes=Buffer.from(await p.evaluate(n=>window.shoot(n),f),'base64')
       if(sample||(fist&&[2975,2991,3004,3015,3025,3030,3036,3040,3054,3114,3178,3224,3225,3228,3230,3233].includes(f))||(!fist&&[1977,1980,1985,1994,1998,2003,2005,2008,2012,2015,2016,2025,2037,2047,2056,2067,2076,2083,2084,2085,2093,2101,2106,2107,2128,2137,2152,2172,2195,2220,2232,2245,2252,2263,2274,2285,2297,2312,2325,2336,2349,2355,2364].includes(f)))fs.writeFileSync(out+'/'+f+'.jpg',bytes)
       if(!sample&&!coder.stdin.write(bytes))await once(coder.stdin,'drain')
       if((f-frames[0])%24===0){
        const stat=fs.statfsSync(out),available=stat.bavail*stat.bsize/1048576
        console.log('F'+f,Math.floor(available)+' MiB');assert(available>1900)
       }
    }
    if(coder){const done=once(coder,'exit');coder.stdin.end();assert.equal((await done)[0],0)}
    if(fist&&frames.includes(3040)){
       // The side-by-side 3040 card always uses today's rendered body. The
       // full-body lens and target are locked to the archived original take.
       const proof=await p.evaluate(()=>{
         const {r,cam,scene,controls}=actorStage
         actorStage.chooseFrame(3040)
         const w=844,h=720,a=49*Math.PI/180,b=7*Math.PI/180
         controls.target.set(-.35,-.39,.08)
         cam.position.set(Math.cos(a)*Math.cos(b),Math.sin(b),Math.sin(a)*Math.cos(b)).multiplyScalar(2.49).add(controls.target)
         cam.aspect=w/h;cam.fov=35;cam.updateProjectionMatrix();cam.lookAt(controls.target);cam.updateMatrixWorld(true)
         r.setSize(w,h,false);r.setScissorTest(false);r.setViewport(0,0,w,h);r.render(scene,cam)
         const c=document.createElement('canvas');c.width=w;c.height=h
         const g=c.getContext('2d'),bg=g.createLinearGradient(0,0,50,h)
         bg.addColorStop(0,'#a5bbc9');bg.addColorStop(.52,'#f2f6f7');bg.addColorStop(1,'#bdd3df')
         g.fillStyle=bg;g.fillRect(0,0,w,h);g.drawImage(r.domElement,0,0,w,h)
         return c.toDataURL('image/jpeg',.979).split(',')[1]
       })
       assert(proof.length>2000)
       fs.writeFileSync(out+'/3040_all.jpg',Buffer.from(proof,'base64'))
    }
    assert.deepEqual(errors,[])
    if(coder)require('../spatial/plate.cjs')(temp,target,frames.length,fist?[1204,734]:size)
    if(coder&&both){
       const {execFileSync}=require('node:child_process')
       const slice=out+'/figure.mp4.partial.mp4'
       const packetList=file=>JSON.parse(execFileSync('ffprobe',['-v','error','-select_streams','v:0',
         '-show_packets','-show_entries','packet=pts,duration,data_hash,flags','-show_data_hash','sha256',
         '-of','json',file])).packets.sort((a,b)=>a.pts-b.pts)
       const skip=2016-frames[0]
       const expected=packetList(target).slice(skip)
       assert.equal(skip,39)
       assert(expected[0].flags.includes('K'))
       assert(!fs.existsSync(slice),'unfinished short plate')
       execFileSync('ffmpeg',['-nostdin','-v','error','-n','-ss',String(skip*1001/24000),'-i',target,
         '-map','0:v','-an','-c:v','copy','-movie_timescale','48000','-video_track_timescale','48000',slice])
       const actual=packetList(slice)
       assert.equal(actual.length,expected.length)
       actual.forEach((p,i)=>{
          assert.equal(p.pts,i*2002)
          assert.equal(p.duration,2002)
          assert.equal(p.data_hash,expected[i].data_hash)
       })
       require('../spatial/plate.cjs')(slice,out+'/figure.mp4',expected.length,size)
       console.log('PASS',actual.length,'identical packets from F2016')
    }
    console.log('PASS',frames.length,'captures')
 }finally{
    if(coder&&coder.exitCode===null&&coder.signalCode===null){
      // FFmpeg can still be blocked reading a partly filled image pipe.
      const closed=once(coder,'close')
      coder.stdin.destroy();coder.kill('SIGKILL');await closed
      if(fs.existsSync(temp))fs.unlinkSync(temp)
    }
    await b.close()
 }
})().catch(e=>{console.error(String(e.stack).slice(0,620));process.exitCode=1})

