const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{chromium}=require('playwright-core');
const threeDir=path.resolve(path.dirname(require.resolve('three')),'..');
const file=path.resolve(process.argv[2]||'work/studio/FirstFlight_06_Hand.glb');
const html='<!doctype html><meta charset="utf-8"><style>body{margin:0}</style><script type=importmap>'+JSON.stringify({imports:{'three':'/three/build/three.module.js','addons/':'/three/examples/jsm/'}})+'</script><script type=module>import * as THREE from "three"; import {GLTFLoader} from "addons/loaders/GLTFLoader.js"; window.V={THREE,GLTFLoader};</script>';
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions']});
 try{
   const page=await browser.newPage({viewport:{width:760,height:760}});const err=[];
   page.on('pageerror',e=>err.push(String(e)));
   page.on('console',msg=>{if(msg.type()==='error')err.push(msg.text().slice(0,215));});
   await page.route('**/*',async route=>{
     const {hostname,pathname}=new URL(route.request().url());
     if(hostname!=='qa.invalid')return route.abort();
     if(pathname==='/')return route.fulfill({contentType:'text/html',body:html});
     if(pathname==='/mesh.glb')return route.fulfill({path:file,contentType:'model/gltf-binary'});
     if(pathname==='/favicon.ico')return route.fulfill({status:204});
     const url=path.resolve(threeDir,pathname.slice('/three/'.length));
     if(pathname.startsWith('/three/')&&url.startsWith(threeDir+'/')&&fs.existsSync(url))return route.fulfill({path:url,contentType:'application/javascript'});
     return route.abort();
   });
   await page.goto('http://qa.invalid/');await page.waitForFunction(()=>window.V);
   const info=await page.evaluate(async()=>{
      const {THREE:T,GLTFLoader}=V;const asset=await new GLTFLoader().loadAsync('/mesh.glb');
      const gl=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
      gl.setSize(760,760);document.body.appendChild(gl.domElement);
      const scene=new T.Scene();scene.background=new T.Color(0x273244);
      scene.add(asset.scene);
      const camera=new T.PerspectiveCamera(27.,1.,.01,5.);
      camera.position.set(-.177,.212,.49);camera.lookAt(0,.07,0);
      const sun=new T.DirectionalLight(0xffefd0,2.25);sun.position.set(-1,1.2,1.45);scene.add(sun);
      scene.add(new T.HemisphereLight(0xe9f5ff,0x858da8,1.685));
      const back=new T.DirectionalLight(0xe1f3ff,2.77);back.position.set(.54,.25,-.87);scene.add(back);
      const mixer=new T.AnimationMixer(asset.scene);const anim=asset.animations[0];mixer.clipAction(anim).play();
      let mesh;asset.scene.traverse(x=>{if(x.isMesh)mesh=x});
      const sample=t=>{
         mixer.setTime(t);
         gl.render(scene,camera);
         const v=new T.Vector3(),box=new T.Box3();
         for(let j=0;j<mesh.geometry.attributes.position.count;j+=4){mesh.getVertexPosition(j,v);box.expandByPoint(v);}
         return {t,span:box.getSize(new T.Vector3()).toArray(),sum:mesh.morphTargetInfluences.reduce((a,b)=>a+b,0),glError:gl.getContext().getError()};
      };
      window.frame=sample;
      return {morphs:mesh.geometry.morphAttributes.position.length,faces:mesh.geometry.index.count/3,duration:anim.duration,textures:[mesh.material.map,mesh.material.normalMap,mesh.material.roughnessMap].map(x=>x.image.width)};
   });
   assert.equal(info.morphs,24);assert.equal(info.faces,26384);assert.equal(info.duration,6.);assert.deepEqual(info.textures,[4096,4096,4096]);
   info.samples=[];
   for(const t of [0,1.6,3.,4.1,5.97]){
      const st=await page.evaluate(t=>window.frame(t),t);assert.equal(st.glError,0);info.samples.push(st);
      if([0,1.6,3.].includes(t))await page.screenshot({path:'work/qa/glb'+t+'.jpg',quality:95});
   }
   assert(info.samples[2].span[1]<.16&&info.samples[0].span[1]>.20);
   assert(info.samples[4].span[1]>.20);
   assert.deepEqual(err,[]);fs.writeFileSync('work/qa/three.json',JSON.stringify(info,null,2));
   console.log('GLB animation ok',info.duration,'s',info.samples.map(x=>x.span[1].toFixed(3)).join(' '));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
