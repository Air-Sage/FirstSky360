// Check the frame at both ends of the offline guide, 3-D map and comparison.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require('playwright-core');
const {browserArgs}=require('../theater/fixture.cjs');
const draft=process.argv.includes('--staged');
const dir=path.resolve(draft?'work/site-test':'../../../delivery','06_手部重制');
const output=draft?'work/site-test/links.json':'work/qa/links.json';
const frames=[1321,1582,1955,3026,4719,4789,4847,4880];
const url=name=>pathToFileURL(path.join(dir,name)).href;
const expectLink=(href,name,frame)=>{
  const link=new URL(href);
  assert.equal(fileURLToPath(link),path.join(dir,name));
  const opt=new URLSearchParams(link.hash.slice(1));
  assert.equal(opt.get('frame'),String(frame));
  if(!draft)assert(fs.existsSync(fileURLToPath(link)));
  return opt;
};
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true,args:browserArgs});
  const errors=[],matrix=[];
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1280,height:810}});
    const create=async()=>{
      const p=await ctx.newPage();
      p.setDefaultTimeout(35000);
      p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url().slice(0,150))});
      p.on('pageerror',e=>errors.push(e.message.slice(0,180)));
      return p;
    };
    const guide=await create(),model=await create(),triple=draft?null:await create();
    for(const f of frames){
      await guide.goto(url('00_初次飞行_06.html')+'#frame='+f+'&view=smooth');
      await guide.waitForFunction(k=>!film.seeking&&film.readyState>=2&&film.paused&&frame===k&&mode==='smooth',f);
      const [view,space,readout]=await guide.evaluate(()=>[$('triple').href,$('model').href,$('event').textContent]);
      const opt=expectLink(view,'FirstFlight_06_Review.html',f);
      assert.equal(opt.get('view'),'triple');assert.equal(opt.get('native'),'1');
      const mapView=f>=4590?'follow':'local';
      assert.equal(expectLink(space,'FirstFlight_06_Trajectory.html',f).get('view'),mapView);
      await model.goto('about:blank');
      await model.goto(space,{waitUntil:'domcontentloaded',timeout:75000});
      await model.waitForFunction(([k,kind])=>{
        const v=document.getElementById('viewer')?.dataset;
        return v?.mode===kind&&+(v.frame??document.getElementById('seek').value)===k&&(kind!=='follow'||+v.roll>0);
      },[f,mapView]);
      assert((await model.title()).includes('06'));
      const globe=await model.evaluate(()=>+(document.getElementById('viewer').dataset.roll||0));
      await model.locator('#about').click();
      const back=await model.locator('#joinTheater').evaluate(a=>a.href);
      const returned=expectLink(back,'FirstFlight_06_Review.html',f);
      assert.equal(returned.get('view'),'triple');assert.equal(returned.get('native'),'1');
      let orbit=null;
      if(triple){
        // Start with the return URL and test the guide's head angles too.
        // The cache-busting parameter is only needed for the first cold open.
        const dest=new URL(matrix.length?view:back);
        dest.search='';
        await triple.goto(dest.href,{waitUntil:'domcontentloaded',timeout:130000});
        await triple.waitForFunction(k=>state.ready&&orbitLive&&state.mode==='triple'&&state.frame===k&&
          comparison.drawn===k&&+sphere.dataset.frame===k&&movie.paused&&!movie.seeking,f,{timeout:62000});
        const pane=await (await triple.locator('iframe').elementHandle()).contentFrame();
        await pane.waitForFunction(k=>+document.getElementById('viewer')?.dataset.frame===k,f);
        if(matrix.length){
          const pose=await triple.evaluate(()=>[camera.yaw,camera.pitch]);
          for(const [i,name] of ['yaw','pitch'].entries())assert(Math.abs(pose[i]-Number(opt.get(name)))<.01);
        }
        if(f>=4719){
          await pane.waitForFunction(()=>document.getElementById('viewer').dataset.mode==='follow');
          orbit=await pane.evaluate(()=>+document.getElementById('viewer').dataset.roll);
          assert(Math.abs(orbit-globe)<.001);
        }
      }
      if(f>=4719)assert(readout.includes(f===4880?'背朝地球':Math.round(globe)+'°'));
      matrix.push({frame:f,readout,globe,orbit});
      console.log(f,readout,globe,orbit);
    }
    assert.deepEqual(errors,[]);
    fs.writeFileSync(output,JSON.stringify({draft,matrix,errors},null,2));
  }finally{
    if(errors.length)console.error(errors);
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
