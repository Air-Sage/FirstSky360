// Read-only CPU replay of the compressed rig and garment corrections.
// All positions are measured before the studio's X/Z axis swap.
// Run from film/ with the local three and esbuild modules on NODE_PATH.
// --clearance also tests signed depth along the negative Z axis.
const opts=process.argv.slice(2)
function option(key,fallback){const j=opts.indexOf(key);return j<0?fallback:opts[j+1]}
function check(){
 const {bavail,bsize}=require('fs').statfsSync('.')
 if(bavail*bsize<2.0*2**30)throw Error('STOP at free '+Math.floor(bavail*bsize/2**20)+' MiB')
}
check()
const fs=require('fs'),path=require('path'),T=require('three'),es=require('esbuild')
const root=path.resolve(__dirname,'../..')
process.chdir(root)
const html=fs.readFileSync(option('--page','delivery/FirstFlight_Performer.html'),'utf8')
const start=html.indexOf('<script>const capture=')+'<script>const capture='.length
const data=JSON.parse(html.substring(start,html.indexOf('</script><script>',start)))
data.original=null
if(option('--suit',null))Object.assign(data.suit,JSON.parse(fs.readFileSync(option('--suit'),'utf8')))
const mod={exports:{}}
const output=es.buildSync({stdin:{contents:"export {detailedSuit} from './src/spatial/performer.js';export {contactSection} from './src/v2/stage_ice.js'",resolveDir:process.cwd()},platform:'node',format:'cjs',bundle:true,external:['three'],write:false,logLevel:'silent'})
new Function('module','exports','require',output.outputFiles[0].text)(mod,mod.exports,require)
const {detailedSuit,contactSection}=mod.exports
const decode=(s,type=Float32Array)=>new type(Uint8Array.from(Buffer.from(s,'base64')).buffer)
T.TextureLoader.prototype.load=()=>new T.Texture()
const scene=new T.Scene()
const skin=detailedSuit({T,actors:scene,scene,data,decode})
const section=contactSection({T,scene,data:data.ice,decode})
const {suit}=data
const run=decode(data.ice.z),side=decode(data.ice.x),track=decode(data.ice.track),H=decode(data.ice.y,Int16Array)
const M=side.length,launch=run.findIndex(x=>x>=-.085)
const yBed=section.bed.geometry.getAttribute('position').array,lip=section.bed.geometry.getAttribute('lip').array
const p=skin.body.geometry.getAttribute('position').array,attr=skin.body.geometry.getAttribute('suitData').array
const anchors=decode(suit.anchors)
const neck=skin.neck.geometry.getAttribute('position').array
const index=skin.body.geometry.getIndex().array
const mm=x=>Math.round(1e5*x)/100
const location=(i,v)=>[v[3*i],v[3*i+1],v[3*i+2]]
function norm(a,b){return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])}
function smooth(t){t=Math.max(0,Math.min(t,1));return t*t*(3-2*t)}
function cell(axis,v){let lo=0,hi=axis.length-1;while(hi>lo+1){let k=(lo+hi)>>1;if(axis[k]<=v)lo=k;else hi=k}return lo}
function bedAt(x,z,f,lift){
 if(x<run[0]||x>run.at(-1)||z<side[0]||z>side.at(-1))return NaN
 const i=cell(side,z),j=cell(run,x),u=(z-side[i])/(side[i+1]-side[i]),v=(x-run[j])/(run[j+1]-run[j]),k=M*j+i
 const val=f>=2975?(idx)=>yBed[(idx-launch*M)*3+1]+lift*lip[idx-launch*M]:(idx)=>.00025*H[idx]
 return (u+v<=1?(1-u-v)*val(k)+u*val(k+1)+v*val(k+M):(u+v-1)*val(k+1+M)+(1-u)*val(k+M)+(1-v)*val(k+1))
}

const cape=suit.ranges.find(({name})=>name==='cape')
if(!cape||suit.time.filter(f=>f>=1977&&f<=2364).length!==388)throw Error('missing required frame range or cape')
console.log('rig',suit.id,'frames F1977–2364','cape offset',cape.st,'size',cape.n)
if(opts.includes('--support')){
const groups={};let k=0
for(let [name,n] of suit.parts){
 const idx=index.slice(k,k+n);k+=n;if(!['leg','boot','sleeve','hand','cape'].includes(name))continue;
 const key=name==='cape'?name:name+(groups[name+'L']?'R':'L');groups[key]=Array.from(new Set(idx));
}
const rows=[];
for(let f=1977;f<=2364;f++){
 check()
 const v=section.solve(f,2252,true,true);skin({f,eye:v});
 const eye=[track[f*3+2]-2528,track[f*3+1]-280,track[f*3]]
 const offset=skin.model.position.clone().sub(section.root.children[0].position).toArray()
 if(norm(offset,eye)>.000001)throw Error('bad offset')
 const row={f}
 for(let [name,points] of Object.entries(groups)){
   let lo=Infinity,hi=-Infinity,touch=0,buried=0,heel=0,within=0,loc=null
   for(let i of points){
    let x=p[3*i+2]+eye[0],y=p[3*i+1]+eye[1],z=p[3*i]+eye[2],g=bedAt(x,z,f,0);
    if(!Number.isFinite(g))continue
    within++;let d=(y-g)*1e3
    if(d<lo){lo=d;loc=[x,y,z].map(mm)};if(d>hi)hi=d;if(Math.abs(d)<5)touch++;if(d< -10)buried++;
   }
   row[name]={lo:Math.round(lo*10)/10,hi:Math.round(hi*10)/10,touch,buried,within,loc}
 }
 rows.push(row);
}
console.log('counts',Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.length])))
for(let name of Object.keys(groups)){
 let worst=rows.slice().sort((a,b)=>a[name].lo-b[name].lo)[0]
 let percent=Math.round(worst[name].within*100/groups[name].length)
 let phases=[r=>r[name].lo< -10,r=>r[name].lo>=-10&&r[name].lo<=5]
 let times=phases.map(fn=>{let spans=[];for(let r of rows){if(!fn(r))continue;if(spans.at(-1)?.[1]===r.f-1)spans.at(-1)[1]=r.f;else spans.push([r.f,r.f])}return spans.map(s=>s[0]===s[1]?s[0]:s.join('-')).join(',')});
 console.log(name,'worst',worst.f,worst[name].lo,'mm',worst[name].loc,'inside',percent,'%',...times)
}
console.log('f legL bootL legR bootR handL handR cape');
for(let r of rows.filter(({f})=>[1977,1981,1985,1994,1995,2004,2015,2016,2058,2084,2107,2123,2137,2148,2159,2170,2185,2195,2207,2215,2225,2235,2245,2252,2263,2268,2272,2282,2297,2306,2315,2323,2327,2330,2333,2336,2343,2355].includes(f)))console.log(r.f,...['legL','bootL','legR','bootR','handL','handR','cape'].map(k=>r[k].lo))

} else {
let k=0
const sets={cape:[],legs:[],boots:[]}
for(let [name,n] of suit.parts){
 if(['leg','boot','cape'].includes(name))for(let i=k;i<k+n;i+=3)sets[name==='cape'?name:name+'s'].push({a:3*index[i],b:3*index[i+1],c:3*index[i+2]})
 k+=n
}
function bounds(t){
 const {a,b,c}=t
 t.x=Math.min(p[a],p[b],p[c]);t.X=Math.max(p[a],p[b],p[c]);
 t.y=Math.min(p[a+1],p[b+1],p[c+1]);t.Y=Math.max(p[a+1],p[b+1],p[c+1]);
 t.z=Math.min(p[a+2],p[b+2],p[c+2]);t.Z=Math.max(p[a+2],p[b+2],p[c+2]);
 t.l=Math.floor(t.y*30);t.h=Math.floor(t.Y*30)
}
function intersect(a,b,t){
 const {a:q,b:r,c:s}=t
 const dx=p[b]-p[a],dy=p[b+1]-p[a+1],dz=p[b+2]-p[a+2]
 const ex=p[r]-p[q],ey=p[r+1]-p[q+1],ez=p[r+2]-p[q+2]
 const fx=p[s]-p[q],fy=p[s+1]-p[q+1],fz=p[s+2]-p[q+2]
 const px=dy*fz-dz*fy,py=dz*fx-dx*fz,pz=dx*fy-dy*fx
 const det=px*ex+py*ey+pz*ez
 if(Math.abs(det)<1e-12)return false
 const tx=p[a]-p[q],ty=p[a+1]-p[q+1],tz=p[a+2]-p[q+2]
 const u=(px*tx+py*ty+pz*tz)/det
 if(u<0||u>1)return false
 const qx=ty*ez-tz*ey,qy=tz*ex-tx*ez,qz=tx*ey-ty*ex
 const v=(qx*dx+qy*dy+qz*dz)/det
 if(v<0||v+u>1)return false
 const at=(qx*fx+qy*fy+qz*fz)/det
 return at>=0&&at<=1
}
function hit(t,r){return intersect(t.a,t.b,r)||intersect(t.b,t.c,r)||intersect(t.c,t.a,r)}
function atZ(x,y,t) {
 let a=t.a,b=t.b,c=t.c,dx=x-p[a],dy=y-p[a+1]
 let ex=p[b]-p[a],ey=p[b+1]-p[a+1],fx=p[c]-p[a],fy=p[c+1]-p[a+1],den=ex*fy-ey*fx
 if(Math.abs(den)<1e-13)return
 let u=(dx*fy-dy*fx)/den,v=(ex*dy-ey*dx)/den
 if(u<-.000001||v<-.000001||u+v>1.000001)return
 return p[a+2]+u*(p[b+2]-p[a+2])+v*(p[c+2]-p[a+2])
}
let best,iBest,xyz
function report(d,t,r,x,y,z){
 if(d>best){best=d;iBest=r.a/3-cape.st;xyz=[x,y,z]}
}
function pair(t,r){
 for(let i of [t.a,t.b,t.c]){
  let x=p[i],y=p[i+1],z=p[i+2],c=atZ(x,y,r)
  if(c!==undefined)report(c-z,t,r,x,y,z)
 }
 for(let i of [r.a,r.b,r.c]){
  let x=p[i],y=p[i+1],z=p[i+2],c=atZ(x,y,t)
  if(c!==undefined)report(z-c,t,r,x,y,c)
 }
 for(let [a,b] of [[t.a,t.b],[t.b,t.c],[t.c,t.a]])for(let [c,d] of [[r.a,r.b],[r.b,r.c],[r.c,r.a]]){
  let ex=p[b]-p[a],ey=p[b+1]-p[a+1],fx=p[d]-p[c],fy=p[d+1]-p[c+1],den=ex*fy-ey*fx
  if(Math.abs(den)<1e-13)continue
  let x=p[c]-p[a],y=p[c+1]-p[a+1],u=(x*fy-y*fx)/den,v=(x*ey-y*ex)/den
  if(u<0||u>1||v<0||v>1)continue
  let z=p[a+2]+u*(p[b+2]-p[a+2])
  report(p[c+2]+v*(p[d+2]-p[c+2])-z,t,r,p[a]+u*ex,p[a+1]+u*ey,z)
 }
}
const records=[]
for(let f=1977;f<=2364;f++){
 check()
 const v=section.solve(f,2252,true,true);skin({f,eye:v});
 const groups=new Map()
 for(let t of sets.cape){
   bounds(t)
   for(let i=t.l;i<=t.h;i++){if(!groups.has(i))groups.set(i,[]);groups.get(i).push(t)}
 }
 let record={f}
 for(let name of ['legs','boots']){
  let hits=0,pairCount=0,xMin=10,xMax=-10,yMin=10,yMax=-10,zMin=10,zMax=-10
  for(let t of sets[name]){
   bounds(t)
   for(let i=t.l;i<=t.h;i++)for(let r of groups.get(i)||[]){
    if(i>t.l&&i>r.l||t.X<r.x||t.x>r.X||t.Y<r.y||t.y>r.Y||t.Z<r.z||t.z>r.Z)continue
    if(hit(t,r)||hit(r,t)){
     hits++
     xMin=Math.min(xMin,Math.max(r.x,t.x));xMax=Math.max(xMax,Math.min(r.X,t.X))
     yMin=Math.min(yMin,Math.max(r.y,t.y));yMax=Math.max(yMax,Math.min(r.Y,t.Y))
     zMin=Math.min(zMin,Math.max(r.z,t.z));zMax=Math.max(zMax,Math.min(r.Z,t.Z))
    }
   }
  }
  record[name]=hits;record[name+'bounds']=hits?[xMin,xMax,yMin,yMax,zMin,zMax].map(mm):null
 }
 if(record.boots||opts.includes('--clearance')&&((f>=2066&&f<=2092)||(f>=2114&&f<=2146)||(f>=2309&&f<=2328))){
   best=-1;xyz=[0,0,0];iBest=-1
   for(let t of sets.boots){
    for(let i=t.l;i<=t.h;i++)for(let r of groups.get(i)||[]){
     if(i>t.l&&i>r.l||t.X<r.x||t.x>r.X||t.Y<r.y||t.y>r.Y||r.Z-t.z<best)continue
     pair(t,r)
    }
   }
   record.d=mm(best);record.point=xyz.map(mm)
  }
  records.push(record)
}
for(let name of ['legs','boots']){
 let spans=[];for(let r of records){if(!r[name])continue;if(spans.at(-1)?.[1]===r.f-1)spans.at(-1)[1]=r.f;else spans.push([r.f,r.f])}
 const rs=records.filter(r=>r[name]).sort((a,b)=>b[name]-a[name])
 console.log(name,'conflicts',rs.length,'spans',spans.map(s=>s.join('-')).join(','))
 console.log(rs.slice(0,6).map(r=>[r.f,r[name],r[name+'bounds']]))
}

for(const [lo,hi] of [[2066,2092],[2114,2146],[2309,2328]]){
 const rs=records.filter(r=>r.f>=lo&&r.f<=hi&&r.d!==undefined)
 if(rs.length){
    let r=rs.sort((a,b)=>b.d-a.d)[0]
    console.log('axial overlap (mm)',lo,hi,'F'+r.f,r.d,r.point)
 }
}
const bad=records.filter(r=>r.boots||r.legs).length
console.log(bad?'FAIL':'PASS',bad+'/'+records.length,'frames have intersecting triangles','in measured model')
if(bad||records.length!==388)process.exitCode=1
}

