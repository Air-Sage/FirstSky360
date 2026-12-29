// Test transfer of the exact pose into the standalone trajectory page and back.
const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),
 {pathToFileURL}=require('node:url'),{resolve}=require('node:path');
const {local,link,browserArgs,blocked}=require('./fixture.cjs');
const errors=[];
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:browserArgs});
 try{
  const ctx=await b.newContext({offline:local,viewport:{width:1280,height:740}});
  const p=await ctx.newPage();
  for(const page of [p]){
   page.setDefaultTimeout(16000);
   page.on('pageerror',e=>{console.log(e.message.substring(0,250));errors.push(e.message)});
   page.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,280));errors.push(m.text().slice(0,260))}});
  }
  p.on('request',r=>{if(blocked(r.url()))errors.push(r.url())});
  await p.goto(link+(local?'#':'?')+'view=triple&routes=1&frame=1952&sub=54&slow=1',{timeout:120000});
  await p.waitForFunction(()=>state.ready&&orbitLive&&state.mode==='triple'&&state.at===1955&&state.frame===1955&&movie.playbackRate===.25);
  for (const [key,x,y] of [['b',-180,0],['d',0,-79],['r',0,0]]){
   await p.keyboard.press(key);
   assert.deepEqual(await p.evaluate(()=>[camera.yaw,camera.pitch]),[x,y]);
  }
  for (const [n,frame,sub] of [[1955,1955,0],[4266,4049,44],[356,356,0]]){
   await p.evaluate(pos=>seekView(pos),n);
   await p.waitForFunction(f=>!movie.seeking&&comparison.drawn===f&&+sphere.dataset.frame===state.at,frame);
   await p.click('#keys');
   const href=await p.locator('#seeMap').evaluate(a=>a.href);
   const u=new URL(href),parse=str=>new URLSearchParams(str.slice(1));
   const arg=parse(u.hash);
   assert.equal(arg.get('view'),'all');
   assert(+arg.get('frame')===frame&&+arg.get('sub')===sub&&arg.get('routes')==='1'&&arg.get('slow')==='1');
   await p.click('#closeHelp');
   // For a test fixture outside delivery, resolve only the spatial document from delivery.
   const target=local?pathToFileURL(resolve('delivery/FirstFlight_Trajectory.html')).href+u.hash:href;
   const map=await ctx.newPage();
   map.on('pageerror',e=>errors.push(e.message));
   await map.goto(target,{timeout:75000});
   await map.waitForFunction(()=>document.getElementById('stageName').textContent&&movie.readyState>=2);
   assert.equal(await map.evaluate(()=>movie.playbackRate),.25);
   if(!sub)assert.equal(await map.locator('[data-mode="all"]').getAttribute('aria-pressed'),'true');
   await map.click('#about',{timeout:5000});
   const out=new URL(await map.locator('#joinTheater').evaluate(a=>a.href));
   const x=parse(out.hash||out.search);
   console.log(n,'→',frame,'+',sub,'→',x.toString());
   assert.equal(+x.get('frame'),frame);assert.equal(+x.get('sub'),sub);
   assert.equal(x.get('slow'),'1');assert.equal(x.get('routes'),'1');assert.equal(x.get('view'),'triple');
   await map.close();
  }
  assert.deepEqual(errors,[]);
  console.log('PASS. Film and model links carry the same source frames, route offsets and speed. Legacy ridge links now resolve to the moving shot. Rear, down and reset work.');
 }catch(e){console.log(e.stack,errors);process.exitCode=1}finally{await b.close()}
})()
