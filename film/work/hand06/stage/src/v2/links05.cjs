// The released 05 guide, study notes, standalone orbit and triple screen must
// open on the same still, including on a cold start with no previous navigation.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),url=require('node:url');
const {browserArgs}=require('../theater/fixture.cjs');
(async()=>{
 const dir=path.resolve((fs.existsSync('../../../delivery/.cloud05/.cloud-build')?'../../../delivery/.cloud05':'../../../delivery/05_翻身掠地'));
 const report=fs.readFileSync(path.join(dir,'05_全程轨迹复核.md'),'utf8');
 const references=Array.from(report.matchAll(/\]\(([^)]+\.html#frame=\d+[^)]*)\)/g),m=>m[1]);
 assert.equal(references.length,8);
 const b=await chromium.launch({channel:'chrome',headless:true,args:browserArgs});
 const errors=[],matrix=[];
 try{
  const context=await b.newContext({offline:true,viewport:{width:1280,height:800}});
  const guide=await context.newPage(),theater=await context.newPage(),model=await context.newPage();
  for(const p of [guide,theater,model]){
    p.setDefaultTimeout(35000);
    p.on('request',r=>{if(/^http/.test(r.url()))errors.push(r.url().slice(0,130))});
    p.on('pageerror',e=>errors.push(e.message.slice(0,180)));
  }
  const verify=async(p,f)=>{
    await p.waitForFunction(k=>{
     const d=document.getElementById('viewer')?.dataset;
     const n=d?.frame ?? document.getElementById('seek')?.value;
     return d && +n===k && d.mode==='follow' && +d.roll>0;
    },f);
    return p.evaluate(()=>+document.getElementById('viewer').dataset.roll);
  };
  for (const [i,f] of [4719,4789,4847,4880].entries()){
    const asURL=x=>new URL(x,url.pathToFileURL(dir+'/')).href;
    await guide.goto(asURL(references[i*2]),{waitUntil:'domcontentloaded'});
    await guide.waitForFunction(k=>!movie.seeking&&movie.paused&&movie.readyState>=2&&f===k&&view==='smooth',f);
    const [triple,space,roll]=await guide.evaluate(()=>[$('triple').href,$('model').href,parseInt($('turnValue').innerText)]);
    assert.equal(triple,asURL(references[i*2+1]));
    await theater.goto(triple,{waitUntil:'domcontentloaded',timeout:110000});
    await theater.waitForFunction(k=>state.ready&&orbitLive&&state.mode==='triple'&&state.frame===k&&comparison.drawn===k&&+sphere.dataset.frame===k&&movie.paused&&!movie.seeking,f,{timeout:60000});
    const pane=await theater.locator('iframe').elementHandle().then(h=>h.contentFrame());
    const orbit=await verify(pane,f);
    if(i)await model.goto('about:blank');
    await model.goto(space,{waitUntil:'domcontentloaded',timeout:65000});
    const globe=await verify(model,f);
    console.log(f,roll,orbit,globe);
    assert(Math.abs(orbit-roll)<.6&&Math.abs(orbit-globe)<.001);
    matrix.push({frame:f,roll,orbit,globe});
  }
  assert.deepEqual(errors,[]);
  fs.writeFileSync('work/v05/links.json',JSON.stringify({matrix,errors},null,2));
 }finally{if(errors.length)console.log(errors);await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
