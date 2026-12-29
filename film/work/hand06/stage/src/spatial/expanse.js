// Contact sheets use a white material palette. Use metre-scale ripples,
// snow granules and stubble to make progress along the track readable,
// and share the same local coordinates at the edges of the terrain.
import * as T from 'three'
const stamp=`
varying vec3 landingPoint;
uniform vec4 flyby;
float groundHash(vec2 q){
  vec3 p=fract(q.xyx*vec3(.1031,.1027,.0973));
  p+=dot(p,p.yzx+33.33);
  return fract((p.x+p.y)*p.z);
}
float groundNoise(vec2 p){
  vec2 i=floor(p),f=fract(p);
  f=f*f*(3.-2.*f);
  return mix(mix(groundHash(i),groundHash(i+vec2(1.,0.)),f.x),
              mix(groundHash(i+vec2(0.,1.)),groundHash(i+1.),f.x),f.y);
}
`
const ice=`
  vec2 axis=landingPoint.xz+landingPoint.y*vec2(.107,-.628);
  float unit=length(fwidth(axis));
  float soft=groundNoise(axis*vec2(1.4,3.8));
  float dust=groundNoise(axis*vec2(19.,59.)+soft*.93);
  float frost=groundNoise(axis*vec2(151.,276.)+dust*.82);
  float chip=smoothstep(.71,.91,dust)*smoothstep(.48,.79,soft);
  float micro=1.-smoothstep(.008,.04,unit);
  diffuseColor.rgb*=vec3(.973,.992,1.)*(.948+.066*soft+.121*(dust-.51)*(1.-smoothstep(.037,.118,unit)));
  // Preserve the long-range relief. At arm's length small, wind-split
  // snow grains interrupt the bands of coarse noise near the knuckles.
  vec2 lip=landingPoint.xz-vec2(3429.075,.201);
  float closeIce=(1.-smoothstep(.65,2.18,length(lip)))*(1.-smoothstep(.003,.014,unit));
  diffuseColor.rgb*=1.+micro*(.186*(frost-.5)-.56*chip)*(1.-closeIce*.64);
  if(closeIce>.0){
    vec2 strand=mat2(.843,.538,-.538,.843)*lip;
    float rub=groundNoise(strand*vec2(58.,21.)+frost*.34);
    float facets=groundNoise(strand*vec2(462.,633.)+rub);
    float chipPatch=smoothstep(.55,.79,rub)*smoothstep(.59,.92,facets);
    vec2 sc=strand*1232.;
    float crystal=groundHash(floor(sc));
    float flake=1.-smoothstep(.72,2.6,unit*1232.);
    float relief=.923+.097*rub+.14*(facets-.47)-.67*chipPatch;
    relief+=flake*(.144*(crystal-.5)+.128*smoothstep(.83,.96,crystal));
    diffuseColor.rgb*=mix(vec3(1.),vec3(.859,.929,1.)*relief,closeIce);
  }
`
const grass=`
  vec2 axis=landingPoint.xz;
  float unit=length(fwidth(axis));
  float dry=groundNoise(axis*.091);
  float tall=groundNoise(axis*vec2(.55,.93)+.45*dry);
  float slot=groundNoise(axis*vec2(6.91,17.1)+.72*tall);
  float swath=groundNoise(axis*vec2(21.3,44.1)+.61*slot);
  float ripple=groundNoise(axis*vec2(.129,.28)+.062*flyby.w);
  float plainMix=.44*dry+.42*tall+.14*ripple;
  float colour=mix(.66,.948,plainMix);
  vec3 sod=mix(vec3(.924,.923,.782),vec3(.688,.798,.725),smoothstep(.337,.887,plainMix));
  sod*=colour+(slot-.5)*.212*(1.-smoothstep(.076,.29,unit))+(swath-.46)*.171*(1.-smoothstep(.019,.065,unit));
  vec2 wake=axis-flyby.xz;
  float penumbra=clamp(.17+.224*flyby.y,.069,2.1);
  vec2 glint=(wake-vec2(min(19.,flyby.y*.68),-.26*flyby.y))/vec2(1.31+penumbra,.55+penumbra);
  float shadow=.452*exp(-dot(glint,glint))*(1.-smoothstep(4.,13.,flyby.y));
  diffuseColor.rgb=sod*(1.-shadow);
`
const ocean=`
  vec2 axis=landingPoint.xz;
  float unit=length(fwidth(axis));
  float deep=groundNoise(axis*vec2(.075,.143));
  float soft=groundNoise(axis*vec2(.65,.267)+deep*.95+flyby.w*.61);
  float wave=sin(axis.x*3.1+axis.y*1.019+4.149*soft+flyby.w*.796);
  float broken=groundNoise(axis*vec2(4.53,1.837)+vec2(soft,deep)+wave*.137+flyby.w*.28);
  float foam=groundNoise(axis*vec2(12.,17.)+broken*.451);
  float amount=1.-smoothstep(.038,.6,unit);
  float flecks=smoothstep(.69,.94,mix(soft,broken,.521)+.114*wave)*(.43+.74*foam)*amount;
  vec3 sea=mix(vec3(.122,.358,.462),vec3(.527,.718,.774),.36*deep+.42*soft+.16*broken+.07*wave);
  float t=max(-2.,flyby.x-axis.x);
  float gap=abs(axis.y-26.*sin(axis.x*.005));
  float fan=abs(gap-(.88+.299*t));
  float broad=smoothstep(.29,8.,t);
  float spoor=1.-smoothstep(.16+.075*t,.761+.113*t,max(.0,fan+.88*soft-.58*broken));
  float churn=1.-smoothstep(.2,.8+.28*max(t,0.),gap);
  float trail=(.48*churn+.87*spoor)*smoothstep(-2.,1.,t)*(1.-smoothstep(37.,84.,t));
  trail*=smoothstep(575.,655.,axis.x)*(1.-smoothstep(1460.,1725.,axis.x));
  sea=mix(sea,vec3(.941,.968,1.),clamp(flecks*.59+trail*(.51+.7*foam),0.,1.));
  vec2 shadow=(axis-flyby.xz-vec2(1.1,.1))/vec2(1.044,.465);
  sea*=1.-.33*exp(-dot(shadow,shadow))*(1.-smoothstep(2.,6.,flyby.y));
  diffuseColor.rgb=mix(sea,diffuseColor.rgb,smoothstep(.069,.484,landingPoint.y));
`
export function snowTrack(material,a){
  const before=material.onBeforeCompile,prior=material.customProgramCacheKey(),tag=a.i
  const head=a.flyby??={value:new T.Vector4()}
  material.customProgramCacheKey=()=>prior+'-shelf-'+tag
  material.onBeforeCompile=function(shader,gl){
    before.call(this,shader,gl)
    shader.uniforms.flyby=head
    shader.vertexShader='varying vec3 landingPoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',
       '#include <begin_vertex>\n landingPoint=position;')
    shader.fragmentShader=stamp+shader.fragmentShader.replace('#include <color_fragment>',
       '#include <color_fragment>\n'+[ice,grass,ocean][tag])
  }
}

export function shellMaterial(T,g,m,data,decode){
  if(!data[2])return
  const ids=decode(data[2],Uint8Array)
  const p=g.attributes.position
  const v=new Float32Array(ids.length*3)
  for(let i=0;i<ids.length;i++){
    let x=p.getX(i),z=p.getZ(i),y=p.getY(i)
    const v0=ids[i]===10?.93:ids[i]===11?.654:ids[i]===12?.916:ids[i]===13?.416:1.04
    const code=Math.min(1,Math.max(0,1.08+.019*x))
    const shine=.73+.22*code+.13*Math.cos(1.38*y+.41*z)
    const flare=.16*Math.exp(-Math.abs(x-.14)*1.13)
    const c=v0*shine+flare
    v.set([c*.944,c*.998,c*1.046],3*i)
  }
  g.setAttribute('color',new T.BufferAttribute(v,3))
  m.vertexColors=true;m.metalness=.19;m.roughness=.532
}


// Short lived spray trails use ballistic flight and a fixed launch time.
// Integrate the bow wave at a late frame without replaying the simulation.
export function spindrift(a){
 let seed=1539
 const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const ease=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u)}
 const material=new T.MeshStandardMaterial({roughness:.27,emissive:0x9baeb9,emissiveIntensity:.45,side:T.DoubleSide})
 const droplets=new T.InstancedMesh(new T.OctahedronGeometry(1,0),material,1802)
 const tmp=new T.Object3D(),up=new T.Vector3(1,0,0),ray=new T.Vector3()
 const sample=[]
 droplets.name='贴水 · 两侧飞沫'
 for(let i=0;i<10580;i++){
   const start=3880+(i*.128673+167*rand())%171
   const velocity=31.84+124*rand()
   sample.push([start,velocity,.16+.246*rand(),6.4+26.7*rand(),.004+.028*rand()**3.8,rand(),i%2===0?1:-1])
 }
 droplets.frustumCulled=false;droplets.visible=false;a.group.add(droplets)
 return (f,z0,velocity=0)=>{
   droplets.visible=f>3893&&f<4047
   if(!droplets.visible)return
   const strength=ease(3893,3918,f)*ease(4047,4031,f)
   const blow=ease(3976,3995,f)*ease(4029,4003,f)
   let n=0
   for(const [birth,speed,fan,climb,size,whisk,side] of sample){
     const dt=(f-birth)*1001/24000
     if(dt<0||dt>.714)continue
     const offset=dt*(speed+(velocity>1?velocity-155.84:0)),z=z0-offset
     if(offset>73)continue
     const reach=.946+offset*fan,y=.11+dt*(climb+19*blow-14*dt)
     const x=26*Math.sin(.005*z)+reach*side
     const w=size*(1.21-.56*dt)*strength*ease(.714,.482,dt)
     if(w<.0019||y<0)continue
     tmp.position.set(z,y,x)
     ray.set(-1.3-whisk*3.1,1.12+.0715*climb,side*(1.1+2.25*fan))
     tmp.scale.set(w*ray.length()*1.34,.86*w,w)
     tmp.quaternion.setFromUnitVectors(up,ray.normalize())
     tmp.updateMatrix()
     droplets.setMatrixAt(n++,tmp.matrix)
     if(n>=droplets.instanceMatrix.count)break
   }
   droplets.count=n;droplets.instanceMatrix.needsUpdate=true
 }
}
