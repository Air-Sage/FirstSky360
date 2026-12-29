// Local-only regression checks for the standalone flight-04 archive page.
// Run after python3 tools/archive04.py, with playwright-core on NODE_PATH.
// No media is launched and no real shell, clipboard or release is touched.
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'),{createHash}=require('node:crypto');
const ROOT=path.resolve(__dirname,'..');
const OUT=path.join(ROOT,'.git','transfer','preview04');
const FOLDER='film/delivery/04_远跃与太空';
const HOME='00_初次飞行_04.html', NOTES='04_全程轨迹复核.md';
const TRACK='FirstFlight_04_Trajectory.html',FRAMES='FirstFlight_04_Frames.csv';
const LAUNCH='../../../从GitHub恢复历史版.command', NEXT='../05_翻身掠地/00_初次飞行_05.html';
const HANDS='../06_手部重制/01_手部动作.html';
const LINK='https://github.com/Air-Sage/FirstSky360/releases/tag/flight-04';
const COMMAND='python3 tools/releases.py restore flight-04';
const local=name=>path.join(OUT,name);
const real=name=>path.join(ROOT,FOLDER,name);
const sha=b=>createHash('sha256').update(b).digest('hex');
const url=pathToFileURL(local(HOME)).href;
if(!fs.existsSync(OUT)||fs.realpathSync(OUT)!==OUT)throw new Error('Generate the local preview first');
process.env.TMPDIR=OUT;
const {chromium}=require('playwright-core');
const log={checks:[],layouts:[],errors:[],externalRequests:0,commandRequests:0};
const check=(test,msg)=>{assert.ok(test,msg);log.checks.push(msg)};
function save(name,buf){
 const target=local(name);
 if(fs.existsSync(target))assert.ok(!fs.lstatSync(target).isSymbolicLink());
 fs.writeFileSync(target,buf);
}
function inspectFiles(){
 const html=fs.readFileSync(local(HOME),'utf8'),md=fs.readFileSync(local(NOTES),'utf8');
 const map=JSON.parse(fs.readFileSync(local('placeholder-hashes.json'),'utf8'));
 assert.deepEqual(map,{[FOLDER+'/'+HOME]:sha(html),[FOLDER+'/'+NOTES]:sha(md)});
 log.placeholders=map;
 check(!html.includes('@@')&&!html.includes('/Users/')&&!html.includes('file:///'),'Standalone document with project-relative paths');
 check(!/<(?:iframe|video|audio|object|embed|base)\b/i.test(html),'No external media player or nested browser');
 const all=Array.from(md.matchAll(/!?\[[^\]]+\]\(([^)]+)\)/g),m=>m[1]);
 const safe=all.every(a=>[TRACK,FRAMES,HOME,HOME+'#restore',LINK].includes(a)||
    a.startsWith('https://developer.picoxr.com/')||new RegExp('^'+HOME+'#image=([1-9]|1[01])$').test(a));
 check(safe&&all.includes(TRACK)&&all.includes(FRAMES)&&all.includes(LINK),'Markdown has no dangling video, image or command paths');
 const images=new Set(all.filter(a=>a.includes('#image=')).map(a=>a.split('#image=')[1]));
 check(images.size===11,'All 11 image references point to embedded plates');
 if(fs.existsSync(real(NOTES))){
    const raw=fs.readFileSync(real(NOTES),'utf8');
    if(!raw.includes('04 版已归档')){
      const normalize=t=>t.replace(/!?\[([^\]]+)\]\([^)]+\)/g,'$1').replace(/\s+/g,'');
      const stripped=md.split('\n').filter(l=>!l.startsWith('>')).join('\n');
      check(normalize(stripped)===normalize(raw),'Review prose, tables, captions and labels preserved');
    }
 }
 const packed=[...html.matchAll(/src="data:image\/jpeg;base64,([A-Za-z0-9+/=]+)"/g)].map(m=>sha(Buffer.from(m[1],'base64')));
 check(packed.length===12&&new Set(packed).size===12,'One poster and 11 distinct JPEGs embedded');
 if(fs.existsSync(real('轨迹图'))){
    for(const f of fs.readdirSync(real('轨迹图')).filter(f=>f.endsWith('.jpg'))){
       assert.ok(packed.includes(sha(fs.readFileSync(real(path.join('轨迹图',f))))));
    }
 }
 if(fs.existsSync(real(HOME))){
    const match=/poster="data:image\/jpeg;base64,([^"]+)"/.exec(fs.readFileSync(real(HOME),'utf8'));
    if(match)check(packed[0]===sha(Buffer.from(match[1],'base64')),'Original 04 poster retained byte-for-byte');
 }
 log.destinationExists=Object.fromEntries([TRACK,FRAMES,NEXT,HANDS,LAUNCH].map(f=>[f,fs.existsSync(real(f))]));
}
async function settle(p){
 await p.evaluate(async()=>{
   await document.fonts.ready;
   await document.querySelector('.hero img').decode();
   await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
 });
}
async function shot(p,name,fullPage=false){
 await settle(p);
 save(name+'.jpg',await p.screenshot({type:'jpeg',quality:95,fullPage}));
}
async function layout(p,w,h){
 await p.setViewportSize({width:w,height:h});
 await settle(p);
 const info=await p.evaluate(()=>{
   const bad=[];
   for(const el of document.querySelectorAll('.page a,.page button')){
     const b=el.getBoundingClientRect();
     if(!b.width||!b.height||b.left<-.5||b.right>innerWidth+.5||b.top<0)bad.push(el.id);
   }
   const code=document.getElementById('command'),r=code.getBoundingClientRect();
   const commandLines=Math.round(r.height/parseFloat(getComputedStyle(code).lineHeight));
   const root=document.documentElement;
   return {width:innerWidth,height:innerHeight,commandLines,bad,horizontalOverflow:root.scrollWidth-innerWidth};
 });
 log.layouts.push(info);assert.equal(info.horizontalOverflow,0);assert.deepEqual(info.bad,[]);
}
async function setup(browser,mobile=false){
 const p=await browser.newPage({offline:true,viewport:mobile?{width:390,height:844}:{width:1440,height:900},
   isMobile:mobile,hasTouch:mobile,deviceScaleFactor:mobile?2:1});
 p.on('pageerror',err=>log.errors.push(String(err.message).slice(0,240)));
 p.on('console',e=>{if(e.type()==='error')log.errors.push(e.text().slice(0,240))});
 p.on('request',r=>{
  if(!r.url().startsWith('file:')&&!r.url().startsWith('data:'))log.externalRequests++;
  if(r.url().includes('.command'))log.commandRequests++;
 });
 p.setDefaultTimeout(10000);
 await p.addInitScript(()=>{
  window.copiedForTest=[];
  Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>window.copiedForTest.push(text)}});
 });
 return p;
}
async function expectPhoto(p,n){
 await p.waitForFunction(number=>{
    const img=document.getElementById('photo');
    return document.getElementById('viewer').open&&img.complete&&img.naturalWidth>800&&
      document.querySelector('.thumbs [aria-current=true]')?.dataset.num===String(number)&&
      location.hash==='#image='+number;
 },n);
 await p.locator('#photo').evaluate(img=>img.decode());
}
async function exercise(browser){
 const p=await setup(browser);
 await p.goto(url);await settle(p);
 const paths={edition05:NEXT,edition06:HANDS,release:LINK,launcher:LAUNCH,markdown:NOTES,track:TRACK,frames:FRAMES};
 for(const [id,expected] of Object.entries(paths))assert.equal(await p.getAttribute('#'+id,'href'),expected);
 check(await p.textContent('#command')===COMMAND,'Exact archive, neighbouring edition, document, command, trajectory and data destinations');
 check((await p.evaluate(()=>window.copiedForTest.length))===0,'Page load leaves clipboard alone');
 await shot(p,'desktop');
 await p.click('#copy');
 await p.waitForFunction(()=>window.copiedForTest.length===1);
 check((await p.evaluate(()=>window.copiedForTest[0]))===COMMAND,'Copy button writes exactly the documented text to a fake clipboard');
 await p.click('#openGallery');await expectPhoto(p,1);await shot(p,'gallery');
 await p.keyboard.press('ArrowLeft');await expectPhoto(p,11);
 await p.click('#forward');await expectPhoto(p,1);
 for(let i=2;i<=11;i++){await p.click('.thumbs [data-num="'+i+'"]');await expectPhoto(p,i)}
 await p.keyboard.press('Escape');await p.waitForSelector('#viewer',{state:'hidden'});
 check(!(await p.evaluate(()=>location.hash)),'All gallery images decode, navigation wraps and Escape exits');
 await p.click('#openReport');
 await p.waitForSelector('#report[open]');
 check((await p.locator('article table').count())===4,'All four original data tables rendered in the reader');
 await shot(p,'report');
 await p.locator('article a[href="#image=3"]').first().click();await expectPhoto(p,3);
 await p.click('#exit');
 check(await p.locator('#report').isVisible(),'Gallery returns to the reading position');
 await p.locator('article a[href="#restore"]').first().click();
 await p.waitForFunction(()=>location.hash==='#restore'&&!document.querySelector('dialog[open]'));
 check(await p.locator('#restore').isVisible(),'Archived media references reveal recovery instructions');
 await p.goto(url+'#image=10');await expectPhoto(p,10);await p.click('#exit');
 check(await p.locator('#viewer').isHidden(),'Direct figure link opens offline');
 await p.goto(url);
 for(const [w,h] of [[1440,900],[1280,720],[1024,768],[850,710],[801,720],[768,1024],[596,795],[390,844],[320,568],[844,390]]){
    await layout(p,w,h);
    if(w===1280)await shot(p,'laptop');
 }
 check(log.layouts.length===10,'Desktop, tablet, phone and landscape layouts fit horizontally');
 await p.close();
 const touch=await setup(browser,true);
 await touch.goto(url);await shot(touch,'mobile',true);
 await touch.tap('#openGallery');await expectPhoto(touch,1);
 await touch.tap('#forward');await expectPhoto(touch,2);
 await shot(touch,'mobile-gallery');
 await touch.tap('#exit');
 await touch.tap('#openReport');
 check(await touch.locator('#report').isVisible(),'Touch controls for the gallery and report');
 await touch.close();
}
async function frameLinks(browser){
 // The rehearsal 05 target is intentionally inert. Never start a real video or a command.
 const sandbox=fs.mkdtempSync(local('.links-')),p=await setup(browser);
 try{
    const location04=path.join(sandbox,FOLDER,HOME);
    const location05=path.join(path.dirname(location04),NEXT);
    fs.mkdirSync(path.dirname(location04),{recursive:true});fs.mkdirSync(path.dirname(location05),{recursive:true});
    fs.copyFileSync(local(HOME),location04);
    fs.writeFileSync(location05,'<!doctype html><meta charset="utf-8"><title>05</title>');
    const a=pathToFileURL(location04).href,b=pathToFileURL(location05).href;
    for(const [input,output] of [['frame=0','frame=0'],['frame=1424&view=pov','frame=1424&view=pov'],['frame=4880&view=quad','frame=4880&view=quad'],['frame=0056&view=start&next=other','frame=56']]){
       await p.goto('about:blank');
       await p.goto(a+'#'+input,{waitUntil:'commit'});
       await p.waitForURL(b+'#'+output);assert.equal(await p.title(),'05');
    }
    check(true,'04 frame bookmarks take the same frame and compatible view to the inert 05 test target');
    for(const invalid of ['frame=-1','frame=4881','frame=5.4','frame=abc','image=91']){
       await p.goto(a+'#'+invalid);await settle(p);
       assert.equal(p.url(),a+'#'+invalid);assert.ok(await p.locator('#viewer').isHidden());
    }
    await p.evaluate(()=>location.hash='frame=1300&view=smooth');
    await p.waitForURL(b+'#frame=1300&view=smooth');
    check(true,'Invalid frames ignored and in-page bookmark changes handled');
 }finally{await p.close();fs.rmSync(sandbox,{recursive:true,force:true})}
}
(async()=>{
 let browser;
 try{
  inspectFiles();
  browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
  log.browser=browser.version();
  await exercise(browser);await frameLinks(browser);
  assert.deepEqual(log.errors,[]);assert.equal(log.externalRequests,0);assert.equal(log.commandRequests,0);
  check(true,'No JavaScript errors, external requests or launcher requests');
  log.passed=true;
 }catch(e){
   log.failure=String(e.message||e).slice(0,480);log.passed=false;process.exitCode=1;
   console.error(log.failure);
 }finally{
   if(browser)await browser.close();
   save('qa.json',JSON.stringify(log,null,2)+'\n');
   console.log('checks',log.checks.length,'layouts',log.layouts.length,'passed',log.passed,'last',log.checks.at(-1));
 }
})();
