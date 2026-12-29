const {chromium}=require('playwright-core'), assert=require('node:assert/strict');
const url=require('node:url'), path=require('node:path'),fs=require('node:fs');
(async()=>{
 const file=url.pathToFileURL(path.resolve(process.argv[2]||'delivery/00_初次飞行.html')).href;
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
 const errors=[];
 try{
  const p=await b.newPage({offline:true,viewport:{width:1420,height:890}});
  p.on('pageerror',e=>errors.push(e.message.slice(0,200)));
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,250))});
  p.on('request',r=>{if(/^http/.test(r.url()))errors.push(r.url())});
  const snap=async n=>process.env.SNAPSHOTS!=='0'&&p.screenshot({path:'work/views/guide_'+n+'.jpg',quality:87,type:'jpeg'});
  await p.goto(file);
  await p.evaluate(()=>Promise.all([...document.images].map(i=>{i.loading='eager';return i.decode()})));
  const primary=p.locator('.hero .choices a').first();
  assert.equal(await primary.getAttribute('href'),'FirstFlight_Global_1080p.mp4');
  assert(await primary.isVisible());
  assert(await p.locator('.hero a[href="FirstFlight_Trajectory.html#view=all"]').isVisible());
  for(const film of ['Global','Studio']){
    assert(await p.locator('#paths a[href="FirstFlight_'+film+'_1080p.mp4"]').isVisible());
  }
  await snap('cover');
  assert.equal(await p.locator('article').count(),46);
  assert.equal(await p.locator('article .pair img').count(),92);
  assert.equal(await p.locator('.angles a').count(),6);
  const moments=await p.locator('.moments a').evaluateAll(list=>list.map(a=>{
    const q=new URLSearchParams(a.hash.slice(1))
    return [q.get('view'),+q.get('frame'),q.get('slow')==='1']
  }))
  assert.deepEqual(moments,[1253,1975,3481,4317,4524].map(f=>['triple',f,f===3481]))
  const single=p.locator('a[href="FirstFlight_RimMotion.mp4"]');
  assert.equal(await single.count(),1);
  assert(await single.isVisible());
  const rim=p.locator('#rim');
  await rim.locator('summary').click();
  assert(await rim.locator('img').isVisible());
  assert.deepEqual(await rim.locator('img').evaluate(i=>[i.naturalWidth,i.naturalHeight]),[1968,1260]);
  assert.equal(await rim.locator('a[href="FirstFlight_Rim_1080p.mp4"]').count(),1);
  assert.equal(await rim.locator('a[href$="#view=local&frame=2016"]').count(),1);
  assert.equal(await p.locator('a[href$="FirstFlight_Performer.html#climb&frame=1977"]').count(),1);
  assert.equal(await p.locator('a[href$="FirstFlight_Performer.html#climb&frame=2252"]').count(),1);
  await snap('rim');
  await rim.locator('summary').click();
  const score=JSON.parse(fs.readFileSync('work/score.json','utf8'));
  const anchors=JSON.parse(fs.readFileSync('src/theater/anchors.json','utf8'));
  const rows=await p.locator('article').evaluateAll(articles=>articles.map(node=>{
    const start=node.querySelector('.jump a');
    const read=a=>{const u=new URL(a.href);return new URLSearchParams(u.hash.slice(1)||u.search).get('frame')};
    return [+node.dataset.f,+node.dataset.e,+read(node.querySelector('.shot')),+read(start),start.textContent];
  }));
  const stamp=f=>{
    const raw=f*1001,ms=raw%48===12?Math.floor(raw/24):Math.round(raw/24);
    return String(Math.floor(ms/60000)).padStart(2,'0')+':'+(ms%60000/1000).toFixed(3).padStart(6,'0');
  };
  for(const [i,row] of rows.entries()){
    const {f,e}=score.groups[i];
    assert.deepEqual(row.slice(0,4),[f,e,anchors[i],f]);
    assert(row[4].includes(stamp(f)),'Wrong source time at F'+f+' '+row[4]);
  }
  for(const [w,h] of [[1520,890],[1050,710],[808,660],[712,610],[390,844],[320,580]]){
   await p.setViewportSize({width:w,height:h});
   const r=await p.evaluate(()=>[document.documentElement.scrollWidth, document.body.scrollWidth]);
   assert(Math.max(...r)<=w,'overflow '+w+' '+r);
   if(w===390){await p.evaluate(()=>window.scrollTo(0,0));await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));await snap('phone')}
  }
  await p.setViewportSize({width:1450,height:880});
  for(const [i,n] of [46,8,4,8,8,6,4,6,2].entries()){
   await p.locator('.phase button').nth(i).click();
   assert.equal(await p.locator('article:visible').count(),n);
  }
  for(const f of [0,1321,1952,1958,1977,2016,2107,2232,2305,2355,3430,3542,4719,4880]){
   await p.fill('#find input',String(f));await p.keyboard.press('Enter');
   const x=await p.evaluate(()=>{let t=document.querySelector('article:target');return [+t.dataset.f,+t.dataset.e]});
   assert(f>=x[0]&&f<x[1]);if(f===1952)await snap('cards')
  }
  assert.deepEqual(errors,[]);console.log('PASS 46 shot pairs and native times,',await p.locator('img').count(),'decoded images, chapter/shot filters, 320–1520 px, offline.');
 }finally{await b.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,580));process.exitCode=1})
