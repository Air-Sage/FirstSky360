import {strata} from './strata.js'
import * as T from 'three'

// Contact-study origin is the lip at X=0, Y=280 m. Keep positions relative
// to it on the GPU; the crest and the hand stay precise at finger scale.
const Z=2527.836,H=280
const V=T.Vector3
const vertexShader=`
 varying vec3 p,normalEye;
 varying float depth;
 attribute float level;
 void main(){
   p=position;
   normalEye=normal;
   depth=level;
   gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
 }
`
const ice=`
 varying vec3 p,normalEye;
 varying float depth;
 ${strata}
`
const lid=`
 uniform vec3 pilot;
 uniform vec2 sliceEdge;
 uniform float proximity;
 uniform vec3 contact[8];
 uniform vec3 distal[10];
 uniform float padForce;
 float ambient(vec3 anchor,vec3 stretch){
   vec3 v=(p-anchor)*stretch;
   return exp(-dot(v,v));
 }
 void main(){
   if(p.z*sliceEdge.x>sliceEdge.y)discard;
   vec3 n=normalize(normalEye);
   if(n.y<0.)n=-n;
   vec2 u=p.xz+vec2(1.17,-.62)*p.y;
   float freq=length(fwidth(u));
   float a=noise(u*1.76),b=noise(u*6.2),c=noise(u*19.1);
   float mass=clamp((1.-n.y)*.8+max(-p.y,0.)*.052,0.,1.);
   float light=dot(n,normalize(vec3(.46,.73,-.42)));
   vec3 color=mix(vec3(.89,.933,.966),vec3(.28,.47,.585),mass);
   color*=.77+.28*light+.12*(a-.5)+.078*(b-.5);
   color*=1.+.085*(c-.5)*(1.-smoothstep(.025,.1,freq));
   float bank=abs(p.z);
   float dirt=smoothstep(.6,.93,a*.33+b*.4+c*.27)*(.1+.9*smoothstep(.23,.99,bank));
   color=mix(color,vec3(.167,.26,.32),dirt*.67);
   vec3 v=(p-pilot)*vec3(.78,1.,1.8);
   float support=0.;
   for(int i=0;i<8;i++){
      vec3 extent=i<4?vec3(10.,12.,12.):i<6?vec3(5.2,5.2,7.):vec3(6.3);
      support=max(support,ambient(contact[i],extent));
   }
   color*=1.-proximity*(.23*exp(-dot(v,v)*4.)+.52*support)*(1.-.73*proximityLight);
   float grainVis=1.-smoothstep(.004,.023,freq);
   if(grainVis>0.){
     float frost1=noise(u*117.+.67*noise(u*51.));
     float frost2=noise(u*375.+frost1*.73);
     float frost3=noise(u*725.);
     float tipGrain=1.-smoothstep(.0007,.0023,freq);
     float gleam=mix(.92,1.036,frost1)+.197*(frost2-.53)+.168*tipGrain*(frost3-.48);
     gleam-=.48*smoothstep(.693,.93,frost2)*smoothstep(.21,.56,frost1);
     color*=mix(1.,gleam,grainVis);
   }
   vec3 tint=contactTransmittance(p+vec3(2527.836,280.,0.));
   float pin=0.;
   if(padForce>0.&&abs(p.x)<.54&&abs(p.z)<.75&&abs(p.y)<.085){
     for(int i=0;i<10;i++){
       vec3 d=(p-distal[i])*vec3(68.,73.,81.);
       float r2=dot(d,d);
       pin=max(pin,.66*exp(-r2)+.32*exp(-.235*r2));
     }
     // The finger pads are much smaller than the general contact grid.
     // Use actual skin minima for their hard cores, fade at camera distance.
     float padArea=(1.-smoothstep(.41,.54,abs(p.x)))*(1.-smoothstep(.533,.75,abs(p.z)))*(1.-smoothstep(.039,.085,abs(p.y)));
     tint=mix(tint,sqrt(tint),grainVis*.813*padArea);
   }
   color*=tint*(1.-pin*padForce*grainVis*.937);
   gl_FragColor=vec4(color,1.);
   #include <colorspace_fragment>
 }
`
const slice=`
 void main(){
   vec2 q=p.xy;
   vec3 color=iceStrata(q,depth);
   gl_FragColor=vec4(color,1.);
   #include <colorspace_fragment>
 }
`

function panel(parent,material,coords,faces,levels){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(coords,3))
  g.setIndex(faces)
  if(levels)g.setAttribute('level',new T.Float32BufferAttribute(levels,1))
  g.computeVertexNormals()
  const mesh=new T.Mesh(g,material)
  mesh.frustumCulled=false
  parent.add(mesh)
  return mesh
}

export function impactBasin(set,data,decode,bones,imprint,stopEye){
  if(!data)return null
  const x=decode(data.x),z=decode(data.z),y=decode(data.y,Int16Array)
  const mid=x.findIndex(v=>v>=-.0001)
  const joints=new Map(bones?.frames?.map((f,i)=>[f,i]))
  const support=['Palm.L','Palm.R','Middle2.L','Middle2.R','Toe.L','Toe.R','Knee.L','Knee.R']
    .map(n=>decode(bones?.tracks[n]||'',Int16Array))
  const contact=support.map(()=>new V())
  const distal=Array.from({length:10},()=>new V())
  const padForce={value:0}
  let fingertips
  function plantPads(pose,frame,at,active){
    padForce.value=0
    if(!active||!pose||frame<2079||frame>2280||!group.visible)return
    const geo=pose.body.geometry.attributes
    if(!fingertips){
      fingertips=Array.from({length:10},()=>[])
      const data=geo.suitData.array
      for(const [side,r] of pose.handRanges.entries())if(r)
        for(let i=3*r.st;i<3*(r.st+r.n);i+=3){
          const x=data[i],z=data[i+1],finger=x< -48.2?4:x< -22.45?0:x<.54?1:x<23.36?2:3
          if(z>[144,153,146,125,83][finger])fingertips[5*side+finger].push(i)
        }
    }
    const coords=geo.position.array
    for(const [i,tips] of fingertips.entries()){
      const point=distal[i]
      let y=99
      for(const j of tips)y=Math.min(y,coords[j+1])
      let x=0,z=0,n=0
      for(const j of tips){
         const weight=Math.max(0,.0036+y-coords[j+1])
         x+=weight*coords[j+2];z+=weight*coords[j];n+=weight
      }
      if(!n){point.set(0,90,0);continue}
      point.set(x/n,y,z/n).add(at).sub(group.position)
    }
    padForce.value=active
  }
  // Keep a ledge in front of the hands and feet. A cut at the body's
  // midline would remove the visible ground under the nearer boot.
  const sliceEdge={value:new T.Vector2(1,.58)}
  const group=new T.Group()
  group.position.set(Z,H,0);set.group.add(group)
  const wall=new T.ShaderMaterial({vertexShader,fragmentShader:ice+slice,side:T.DoubleSide})
  const snow=new T.ShaderMaterial({vertexShader,fragmentShader:ice+imprint.fragment+lid,side:T.DoubleSide,uniforms:{
    ...imprint.params,padForce,distal:{value:distal},pilot:{value:new V()}, proximity:{value:0}, contact:{value:contact},sliceEdge
  }})
  // Tuck only the perimeter under the apron. Do not displace any of
  // the contact samples at the chute, lip or take-off point.
  const cols=new Float32Array(x.length)
  const smooth=T.MathUtils.smoothstep
  for(let j=0;j<x.length;j++)cols[j]=1-smooth(Math.abs(x[j]),48,78)
  const ground=(i,j)=>{
    const height=y[i*x.length+j]*.001
    const departure=smooth(z[i],2446,2466)
    const tuck=1-(1-smooth(z[i],2580,2609))*cols[j]
    return height*departure-.19*(1-departure)-18*tuck
  }
  const pebbles=decode(data.grit||'',Int16Array)
  const kind=decode(data.material||'',Uint8Array)
  const stone=new T.MeshStandardMaterial({side:T.DoubleSide,flatShading:true,roughness:1,vertexColors:true})
  stone.onBeforeCompile=program=>{
    program.uniforms.sliceEdge=sliceEdge
    program.vertexShader='varying float lateral;\n'+program.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n lateral=position.z;')
    program.fragmentShader='uniform vec2 sliceEdge; varying float lateral;\n'+program.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n if(lateral*sliceEdge.x>sliceEdge.y)discard;')
  }
  {
    const piece=group,lo=0,hi=x.length-1
    let vertices=[],tri=[]
    const cols=hi-lo+1
    for(let i=0;i<z.length;i++)for(let j=0;j<cols;j++){
      const col=lo+j
      vertices.push(z[i]-Z,ground(i,col),x[col])
      if(i*j){
        const a=i*cols+j
        tri.push(a-cols-1,a-cols,a-1,a-1,a-cols,a)
      }
    }
    panel(piece,snow,vertices,tri)
    vertices=[];tri=[]
    let colors=[]
    for(let t=0;t<kind.length;t++){
      let k=t*39
      if(pebbles[k]*.001<x[lo]||pebbles[k]*.001>=x[hi])continue
      let shift=vertices.length/3
      const shade=kind[t]===3?.25:.685
      for(let j=0;j<13;j++){
        vertices.push(pebbles[k+2]*.001+(2515-Z),pebbles[k+1]*.001,pebbles[k]*.001);k+=3
        colors.push(shade*.73,shade*.87,shade)
      }
      for(let j=0;j<6;j++){
        const a=shift+j,b=shift+(j+1)%6
        tri.push(a,a+6,b,a+6,b+6,b,a+6,shift+12,b+6)
      }
    }
    const gravel=panel(piece,stone,vertices,tri)
    gravel.geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  }
  // The section follows the near side continuously until it leaves the
  // frustum at front, rear and overhead angles. Each row has a sample on
  // its anti-diagonal as well as its edge so the two surfaces always meet.
  // Millimetre horizontal spacing paired with 75 m vertical edges made
  // sub-pixel cracks in portrait views. Resolve the lip first, then the
  // deeper strata, using the same samples on both sides of every seam.
  const layers=[0,.15,.43,1,2,3.7,6,9,13,18,23,28,34,41,50,65,90,135,205]
  const stride=layers.length
  const curtain=(()=>{
    const pos=[],tris=[],levels=[]
    for(let i=0;i<z.length*2-1;i++){
      for(let j=0;j<stride;j++){
        pos.push(0,-layers[j],0);levels.push(layers[j])
        if(i*j){
          const a=i*stride+j
          tris.push(a-stride-1,a-stride,a-1,a-stride,a,a-1)
        }
      }
    }
    return panel(group,wall,pos,tris,levels)
  })()
  const interval=(a,t)=>{
    let l=0,h=a.length-1
    while(l+1<h){const k=(h+l)>>1;if(a[k]<=t)l=k;else h=k}
    return [l,Math.min(1,Math.max(0,(t-a[l])/(a[h]-a[l])))]
  }
  const surfaceY=pos=>{
    const [i,a]=interval(z,(pos.x-set.off.x)/set.scale)
    const [j,b]=interval(x,(pos.z-set.off.z)/set.scale)
    const h=(a+b<1?(1-a-b)*ground(i,j): (a+b-1)*ground(i+1,j+1))
         +Math.min(a,1-b)*ground(i+1,j)+Math.min(b,1-a)*ground(i,j+1)
    return set.off.y+(H+h)*set.scale
  }
  const pixels=curtain.geometry.attributes.position
  let lastPlane=NaN
  function trim(sign,reach){
    const plane=sign*reach
    sliceEdge.value.set(sign,reach)
    curtain.visible=plane>x[0]&&plane<x[x.length-1]
    if(!curtain.visible||Math.abs(lastPlane-plane)<1e-6)return
    lastPlane=plane
    const [col,u]=interval(x,plane),v=1-u
    const pair=(i,at,h)=>{
      for(let j=0;j<stride;j++)pixels.setXYZ(i*stride+j,at-Z,h-layers[j],plane)
    }
    for(let i=0;i<z.length;i++){
      const r=u*ground(i,col+1)
      pair(2*i,z[i],v*ground(i,col)+r)
      if(i+1<z.length)pair(2*i+1,z[i]*u+z[i+1]*v,v*ground(i+1,col)+r)
    }
    pixels.needsUpdate=true
  }
  // The chute is deepest several metres behind the actual stop. Measure
  // both against the same lip, using the rendered triangles at the stop.
  const guides=new T.Group();group.add(guides)
  let floor=0,floorZ=0
  for(let i=0;i<z.length;i++)if(z[i]>Z-9&&z[i]<Z&&ground(i,mid)<floor){
    floor=ground(i,mid);floorZ=z[i]-Z
  }
  const lip=set.wpos(0,H,Z),stop=stopEye.clone()
  lip.y=surfaceY(lip);stop.y=surfaceY(stop)
  const top=(lip.y-set.off.y)/set.scale-H
  const depth=top-floor,stopDrop=(lip.y-stop.y)/set.scale,eyeDrop=(lip.y-stopEye.y)/set.scale
  const stopZ=(stop.x-set.off.x)/set.scale,stopGap=Z-stopZ
  const deepX=floorZ-.66,stopX=.99,base=top-stopDrop
  const centerY=H+(top+floor)*.5
  function witness(x1,y1,x2,y2,color){
    const g=new T.BufferGeometry().setFromPoints([new V(x1,y1,0),new V(x2,y2,0)])
    const m=new T.LineDashedMaterial({color,dashSize:.088,gapSize:.041,depthTest:false,transparent:true,opacity:.76})
    const a=new T.Line(g,m);a.computeLineDistances();a.renderOrder=6;guides.add(a)
  }
  witness(deepX-.18,top,0,top,0x145468)
  witness(deepX,top,deepX,floor,0x145468)
  witness(deepX-.18,floor,floorZ,floor,0x145468)
  witness(0,top,stopX+.15,top,0x884c26)
  witness(stopX,top,stopX,base,0x884c26)
  witness(-stopGap,base,stopX+.15,base,0x884c26)
  group.visible=false
  const paint=({active,strength,cam,frame,eye})=>{
    group.visible=active
    if(!active)return
    const d=cam.position.distanceTo(eye)/set.scale
    trim(cam.position.z>=set.off.z?1:-1,strength>.001?.58+Math.max(2,d)*.57*(1-strength)/strength:100)
    guides.visible=strength>.01&&frame>=1991&&frame<2047
    for(const a of guides.children)a.material.opacity=.76*strength
    let shadow=snow.uniforms.pilot.value
    shadow.copy(eye).sub(set.off).divideScalar(set.scale).sub(group.position)
    const j=joints.get(Math.round(frame))
    for(let i=0;i<contact.length;i++){
      if(j===undefined)contact[i].set(0,-80,0)
      else contact[i].fromArray(support[i],3*j).multiplyScalar(.0001).add(shadow)
    }
    const brace=T.MathUtils.smoothstep(frame,1995,2016),rise=T.MathUtils.smoothstep(frame,2245,2316)
    shadow.x-=.75-.52*brace
    shadow.y-=.23+.43*brace+.68*rise
    snow.uniforms.proximity.value=frame>=1977?1:0
  }
  return Object.assign(paint,{
    surfaceY,plantPads,lip,centerY,stopZ,stopGap,stopDrop,eyeDrop,depth,
    label:'最深 '+depth.toFixed(1)+' m',midpoint:set.wpos(0,centerY,Z+deepX),
    stopLabel:'停点雪面低 '+stopDrop.toFixed(1)+' m',
    stopMid:set.wpos(0,H+top-stopDrop*.5,Z+stopX)
  })
}
