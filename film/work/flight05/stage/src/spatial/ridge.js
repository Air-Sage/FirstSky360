import {strata} from './strata.js'
import * as T from 'three'

// In model metres the line between the two portals falls 22 m over 44 m.
// All strips below share the same boundary functions. Each half has a cut
// face, rough mantle, two pierced slopes, a half-bore and a snow apron.
const lerp=(a,b,t)=>a+(b-a)*t, sat=t=>Math.min(1,Math.max(0,t))
const {sin,cos,abs,pow,exp,PI,min,max}=Math
const smooth=t=>t*t*(3-2*t), ease=(a,b,t)=>smooth(sat((t-a)/(b-a)))
function hash(i,j){
  let n=Math.imul(i,3753247)^Math.imul(j,10050331)
  n=Math.imul(n^n>>>16,0x7feb352d);n=Math.imul(n^n>>>15,0x846ca68b)
  return ((n^n>>>16)>>>0)/2147483648-1
}
function noise(x,y){
  let i=Math.floor(x),j=Math.floor(y),u=smooth(x-i),v=smooth(y-j)
  return lerp(lerp(hash(i,j),hash(i+1,j),u),lerp(hash(i,j+1),hash(i+1,j+1),u),v)
}
function ridges(x,y){
  const face=abs(noise(x,y)),groove=abs(noise(2.14*x-1.8*y,1.7*x+2*y))
  return .72-face-.39*groove+.21*noise(6.4*x,5.3*y)+.1*noise(13*x,12*y)
}
function ridged(z,side,b){
  return ridges(z*.024-.76*b+5*side,b*3.6)+.24*noise(z*.13,b*17)
}
const centre=z=>-21+Math.min(183,z-2316)*.1147541
const chart=(z,y,r)=>[z,y,centre(z)+r]
const floor=280,span=134,detail=20,lateral=detail+69,stations=72,lower=58,upper=23
const V=T.Vector3
function radius(t,side){
  return 2.74+.57*cos(13*t)+.26*noise(26*t,3*side)+1.04*pow(2*t-1,10)
}
function lateralX(j,t,side){
  if(j<=detail)return radius(t,side)*sin(.5*PI*j/detail)*side
  return side*lerp(radius(t,side),span,pow((j-detail)/(lateral-detail),1.29))
}
// Angular kinks, cornices and oblique snow gullies. Relief fades into
// individual portal lips, leaving the measured centreline unobstructed.
function crown(t,r){
  const u=abs(r)/span,off=t-.44-.07*sin(.23*r)
  const summit=389-8*abs(off)-40*pow(abs(off),1.26)-13*off
  const pulse=ridges(t*4-.038*r,r*.087)*3.26+2.37*noise(r*.23,11*t)+.92*noise(29*t,r*.51)
  const fall=1-smooth(pow(u,.67))
  const h=max(summit,371-22*t+7.4)
  return floor+fall*(h-floor+pulse+24*noise(.043*r,t*5)*min(1,u*7))
}
function slope(t,r,h){
  const c=371-22*t,d=h-c
  const fac=lerp(d>0?.26:1.56,d>0?-.17:-1.08,t)
  const rib=(12*noise(.054*h+r*.021,r*.052+2)+7*noise(.105*h,r*.118))*ease(-3,-29,h-371)
  const swell=sin(12*t+.29*r)*min(1.,abs(d)*.12)*1.34
  const stria=ridges(.096*r+.031*d,.093*d+.008*r)+.33*noise(.92*r,.76*d)
  return chart(2316+44*t+d*fac+swell+(rib*ease(5,22,abs(d))+stria*(.3+ease(2,10,abs(d))*3.56))*pow(2*t-1,2),h,r)
}
function rim(t,side,j,upper){
  let x=lateralX(j,t,side),c=371-22*t,m=crown(t,x)
  if(j>detail)return [x,lerp(floor,m,(c-floor)/(crown(t,side*radius(t,side))-floor)),m]
  let k=cos(.5*PI*j/detail),s=upper?1:-1
  const h=(2.65+1.14*pow(2*t-1,12)+.48*sin(32*t+s)+.54*noise(43*t,x*1.27+s)+.32*noise(54*t,3*x))*s*k
  return [x,c+h,m]
}
function strip(parent,n,m,material,at){
  let p=[],c=[],ids=[]
  for(let j=0;j<=m;j++)for(let i=0;i<=n;i++){
    const [pos,color]=at(i,j)
    p.push(...pos);c.push(...color)
    if(i<n&&j<m){
      let a=i+j*(n+1),b=a+n+1
      if((i+j)%2)ids.push(a,a+1,b,a+1,b+1,b)
      else ids.push(a,a+1,b+1,a,b+1,b)
    }
  }
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(p,3))
  g.setAttribute('color',new T.Float32BufferAttribute(c,3))
  g.setIndex(ids)
  if(!material.isShaderMaterial)g.computeVertexNormals()
  const mesh=new T.Mesh(g,material);parent.add(mesh);return mesh
}
function frostMaterial(){
  // Frozen splinters produced by a pressure front moving down the wall.
  // Fracture normals and striations are evaluated in metres, not screen UV.
  return new T.ShaderMaterial({vertexColors:true,side:T.DoubleSide,
    uniforms:{fracture:{value:2316}},
    vertexShader:`
      varying vec3 vertex,ice;
      void main(){
        vertex=position;ice=color;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec3 vertex,ice;
      uniform float fracture;
      float hash(vec2 p){return fract(42758.5453*sin(dot(p,vec2(41.4873,283.867))));}
      float fractureNet(vec2 p){
        vec2 b=floor(p),f=fract(p);
        float m=9.,s=9.;
        for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
          vec2 d=vec2(float(i),float(j)),n=d+b;
          vec2 diff=d+.1+.8*vec2(hash(n),hash(n+vec2(18.4,1.1)))-f;
          float dist=dot(diff,diff);
          s=min(s,max(m,dist));m=min(m,dist);
        }
        return s-m;
      }
      void main(){
        float z=vertex.x-2316.;
        vec2 uv=vec2(dot(vertex,vec3(.33,-.21,.14)),dot(vertex,vec3(.51,.63,.58)));
        float u=fractureNet(uv);
        float aa=max(.008,fwidth(u));
        float cracks=(1.-smoothstep(.0,.021+aa,u))*.017/(.017+aa);
        float slush=.5+.5*sin(z*2.2+1.4*vertex.y+vertex.z);
        float pulse=exp(-.78*abs(vertex.x-fracture));
        vec3 n=normalize(cross(dFdx(vertex),dFdy(vertex)));
        float light=.93+.20*dot(n,vec3(.52,.31,.45));
        vec3 c=ice*light+.11*pulse+.073*slush*slush;
        c=mix(c,vec3(.78,.97,1.),cracks*(.52+.45*pulse));
        c+=.043*sin(uv.x*7.+uv.y*.4)*(1.-smoothstep(.15,.9,u));
        gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
      }`})
}

function sectionMaterial(){
  // Opaque strata keep the trajectory legible even at steep viewing angles.
  return new T.ShaderMaterial({side:T.DoubleSide,vertexColors:true,
    uniforms:{impact:{value:0}},
    vertexShader:`
    varying vec3 p,dist;
    void main(){
      p=position;dist=color;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
    fragmentShader:`
    uniform float impact;
    varying vec3 p,dist;
    ${strata}
    float band(float x){return smoothstep(.953,1.,sin(x));}
    void main(){
      float x=p.x-2336.,y=p.y-280.;
      float u=y-2.7*sin(x*.066)-.9*sin(x*.12+y*.08)
         -.35*sin(x*.21+y*.24)-.19*sin(-.37*x+y*.11);
      float bend=.5+.5*sin(x*.047+.01*y);
      float deep=1.-smoothstep(-18.,93.,u);
      vec3 base=mix(vec3(.51,.736,.845),vec3(.217,.433,.57),deep);
      float folds=.044*sin(u*.48)+.021*sin(u*1.211)+.025*cos(u*.89-x*.04)
         +.038*band(u*1.05)+.021*band(u*2.35)+.009*cos(u*6.);
      vec3 ice=base+folds*(.46+.63*bend)+.02*sin(.1*x);
      float rim=exp(-.73*max(0.,dist.y));
      ice=mix(ice,vec3(.95,.985,1.),1.-smoothstep(.55,2.5+.91*sin(x*.6),dist.x));
      ice=mix(ice,vec3(.82,1.,1.),.65*rim);
      ice*=1.-.22*exp(-.2*dist.y);
      ice=mix(ice,vec3(.96,1.,1.),.56*exp(-4.3*dist.y));
      // Branching splits in the exposed plane travel from the bore
      // towards the crest after impact, leaving the lip itself intact.
      float t=(y-80.)+.5*x;
      float shot=x+.38*t+.37*sin(1.1*t)+.13*cos(3.9*t);
      float branch=min(abs(shot-2.1-abs(t)*.53),abs(shot+6.2+abs(t)*.42));
      float width=max(.063,fwidth(branch));
      float crack=(1.-smoothstep(.04,.072+width,branch))*.077/width;
      crack*=smoothstep(2.,6.,t)*(1.-smoothstep(impact*23.,impact*23.+2.,t));
      ice=mix(ice,vec3(.124,.347,.446),.78*crack);
      ice*=.99-.074*smoothstep(-5.,40.,-y);
      vec3 lowerFace=iceStrata(p.xy-vec2(2527.836,280.),max(0.,-y));
      ice=mix(ice,lowerFace,smoothstep(2394.,2440.,p.x)*(1.-smoothstep(.0,2.,y)));
      gl_FragColor=vec4(ice,1.);
      #include <colorspace_fragment>
    }`})
}

export function iceRidge(a,line,pts,rnd,dZ=0){
  const g=new T.Group();g.position.x=dZ;a.group.add(g)
  const rock=new T.MeshStandardMaterial({roughness:1,vertexColors:true,side:T.DoubleSide,flatShading:true})
  const pale=rock.clone();pale.flatShading=false
  const material=sectionMaterial(),blue=frostMaterial()
  const halves=[],gates=[]
  function snow(pos,channel=1){
    let [z,h,x]=pos,flute=noise(z*.18+x*.13,h*.13)
    let dark=sat((.6+flute+.41*noise(x*.52+h*.09,z*.68))*.66)
    const f=(1-.61*dark*channel)*(.965+.05*noise(x*.42,z*.38))
    return [pos,[f*(1-.2*channel),f*(1-.073*channel),f]]
  }
  for(let side of [-1,1]){
    const half=new T.Group();g.add(half);halves.push(half)
    const section=new T.Group();half.add(section);half.userData.cut=section
    strip(half,stations,lateral,rock,(i,j)=>{
      const t=i/stations,x=lateralX(j,t,side),h=crown(t,x)
      return snow(slope(t,x,h),.12+.81*ease(388,363,h))
    })
    for(let up of [false,true]){
      let m=up?upper:lower
      // The bore and the adjoining sawn plane use identical edge samples.
      strip(half,stations,detail,blue,(i,j)=>{
        const t=i/stations,[r,h]=rim(t,side,j,up)
        const seam=pow(j/detail,.53),light=pow(2*t-1,6)
        const flake=.22*noise(32*t,r*.67)+.09*noise(65*t,h*1.5)
        const c=sat(.71-.33*seam+.21*light+flake+(up?-.19:.08)*cos(PI*.5*j/detail))
        return [slope(t,r,h),[.035+c*c*.53,.147+.5*c,.192+.558*c]]
      })
      strip(section,stations,m,material,(i,j)=>{
        const t=i/stations,[x,y,high]=rim(t,side,0,up)
        const h=lerp(y,up?high:floor,j/m)
        return [slope(t,x,h),[high-h,abs(h-y),0]]
      })
      // Two end walls with a real hole. Their semicircular mouth curves
      // meet the roof and floor of the tunnel to sub-millimetre precision.
      for(let t of [0,1])strip(half,lateral,m,rock,(j,i)=>{
        const [r,h,high]=rim(t,side,j,up),v=i/m
        const y=lerp(h,up?high:floor,v)
        const fall=ease(280,320,y)*ease(high,high-6,y)
        return snow(slope(t,r,y),.14+.86*fall)
      })
    }
    // The contact point and the full slide remain on the original y=280
    // snow surface. Farther away that surface folds back up into moraine.
    let plate=[]
    for(let t of [0,1]){
      const base=(i,j)=>{
        const r=lateralX(j,t,side)
        const [z]=slope(t,r,floor)
        const d=i/100,h=d*224
        const p=z+(t?1:-1)*h
        const rugged=abs(r)/span,level=ease(0,32,h)*ease(2,34,abs(r))
        const elev=level*(5.8*rugged+2.3*ridges(.028*p,.044*r)+.47*noise(p*.07,r*.13))
        const stand=ease(2488,2497,p)*ease(2536,2528,p)
        const berm=stand*(.34+.13*sin(2.4*p)+noise(.41*p,.19*r)*.33)*exp(-pow((abs(r)-1.1)/.48,2))
        const xyz=chart(p,floor+elev+berm,r)
        if(t){
          // Keep the full range in view, but sink the old flat ice apron
          // underneath the measured landing patch. Along the flight axis
          // the opaque bed replaces it well before first contact.
          // Continue the cut into the travel-axis plane before the
          // more detailed edge starts. Both surfaces then overlap.
          const land=ease(2438,2450,p)
          xyz[2]-=land*centre(p)
          const join=ease(2450,2478,p)*ease(2606,2576,p)*ease(77,46,abs(xyz[2]))
          xyz[1]-=32*join
        }
        return xyz
      }
      strip(half,100,lateral,rock,(i,j)=>snow(base(i,j),.025+.23*ease(5,32,abs(lateralX(j,t,side)))))
      plate[t]=Array.from({length:101},(_,i)=>base(i,0))
    }
    // Receding ridges anchor the cutaway to the surrounding glacier.
    // Shared boundaries are submerged under the snow skirt.
    strip(half,220,70,pale,(i,j)=>{
      const p=1960+3.2*i,b=j/70
      const lateral=41+174*b,r=lateral*side
      const offset=9+19*noise(p*.011+.21,b*2.25)
      const valley=pow(sat((abs(p-2333)-11)/114),.72)
      const range=ridged(p,side,b)
      const y=floor-3.9+ease(0,.5,b)*(21+offset+range*11+valley*12)*(1-.45*b)
      const striae=ridges(p*.175+b*5.6,b*36.+p*.03)
      const tint=.927+.058*range+.048*striae
      return [chart(p,y+striae*ease(.03,.41,b)*1.72,r),[.793*tint,.941*tint,tint]]
    })
    const rimPts=plate[0].reverse()
    for(let i=1;i<stations;i++)rimPts.push(slope(i/stations,0,floor))
    rimPts.push(...plate[1])
    strip(section,rimPts.length-1,2,material,(i,j)=>{
      const [z,h,x]=rimPts[i]
      return [[z,h-57*j,x],[150,99,0]]
    })
    // A solid cap at each mouth fractures when the body reaches the lip.
    for(let t of [0,1]){
      const gate=strip(half,detail,18,rock,(j,i)=>{
        const [r,y,high]=rim(t,side,j,false),[,top]=rim(t,side,j,true)
        const coeff=i/18
        const h=lerp(y,top,coeff),pt=slope(t,r,h)
        // The intact snow mantle is continuous across the eventual
        // break. Never show a blue target on the unbroken surface.
        const fall=ease(280,320,h)*ease(high,high-6,h)
        return snow(pt,.14+.86*fall)
      })
      gates.push([gate,t?1957.73:1952.1])
    }
  }
  // The crest yields progressively. Apply the same displacement to both
  // halves, cap and cut edges; no holes open along coincident boundaries.
  const yielding=[]
  g.traverse(mesh=>{
    const attr=mesh.geometry?.attributes.position
    if(!attr)return
    const affected=[]
    for(let k=0;k<attr.count;k++){
      const z=attr.getX(k),h=attr.getY(k),r=attr.getZ(k)-centre(z)
      if(h<367||abs(z-2332)>26||abs(r)>24)continue
      const u=(z-2332)/16,w=r/16,rough=noise(z*.78,r*.68)
      const depth=min(max(h-(376-.5*(z-2316)),0),
        max(0,12.1*exp(-1.68*(u*u+w*w))+1.53*rough+noise(z*1.7,r)))
      if(depth>.01)affected.push([k,h,depth])
    }
    if(affected.length)yielding.push({attr,affected})
  })
  let lastImpact=-1
  const chips=shatter(g,rnd)
  const lines=[line(pts.slice(1952,1959),0xffffff,5,false,4,.85),line(pts.slice(1952,1959),0x017d88,2.7,false,5)]
  let keep=-1
  return (frame,mode,cam,active,cutaway)=>{
    g.visible=active
    for(const m of lines)m.visible=active&&mode!=='eye'
    if(!active)return
    const cut=mode!=='eye'&&cutaway
    const camera=cam.position.clone().sub(a.off).divideScalar(a.scale)
    const side=camera.z-centre(camera.x-dZ)
    if(abs(side)>1.5)keep=side>0?-1:1
    halves.forEach((h,i)=>{
      h.visible=!cut||2*i-1===keep
      h.userData.cut.visible=cut
    })
    for(let [gate,hit] of gates)gate.visible=frame<hit
    const impact=ease(1953,1974,frame)
    if(impact!==lastImpact){
      for(const {attr,affected} of yielding){
        for(const [i,h,d] of affected)attr.setY(i,h-impact*d)
        attr.needsUpdate=true
      }
      lastImpact=impact
    }
    material.uniforms.impact.value=ease(1953,1961,frame)
    blue.uniforms.fracture.value=2316+(frame-1952.15)*7.84
    chips(frame,cut,keep)
  }
}

// Deterministic fragments and soft ice dust. Seek, slow play, and capture
// all evaluate the same trajectories, including the wake of the landing.
function shatter(parent,rnd){
  let stones=[],powder=[]
  function burst(count,time,span,z,y,direction,speed,width,substance){
    for(let i=0;i<count;i++){
      const cloud=i%5===0
      const origin=time+span*pow(rnd(),substance===2?1.55:1.1)
      const size=(.17+1.03*pow(rnd(),3))*(cloud?7.4:1)*width
      const d=speed*(.21+.79*rnd()),k=(origin-time)/span
      let x=z+(rnd()-.5)*3.2*width,up=y+(rnd()-.5)*4.6*width
      if(substance===2){
        x=2496.7+30*(1-pow(1-k,3));up=280.09
      }
      const color=rnd(),pale=cloud||substance===2||color>.47
      ;(cloud?powder:stones).push({
        start:origin,angle:rnd()*6.28,life:cloud?1.43+rnd()*1.74:1.52+1.55*rnd(),size,
        pos:new V(x,up,centre(x)+(rnd()-.5)*4*width),
        vel:new V(d*((rnd()-.5)*.75+direction),d*(substance===2?rnd()*.69:.22+1.12*rnd()),(rnd()-.5)*speed*.83),
        color:new T.Color(pale?color>.63?0xf5ffff:0xacd1e4:color>.26?0x63819a:0x2c4353),
        substance
      })
    }
  }
  burst(172,1952.14,4,2315.7,371,-.93,34,1.02,0)
  burst(204,1957.62,6,2360,349,.98,37,1.1,0)
  for(let j=0;j<8;j++){
    burst(28,1952.35+j*.65,.78,2317+j*5.4,370.5-j*2.7,.91,26,.37,3)
  }
  burst(432,1955,29,2330,386,-.03,39,1.72,1)
  burst(243,1976.4,28,2496,280,-1.42,22,.83,2)
  const shard=new T.IcosahedronGeometry(1,0)
  const a=shard.attributes.position
  for(let i=0;i<a.count;i++){
    const x=a.getX(i),y=a.getY(i),z=a.getZ(i)
    a.setXYZ(i,x+.47*y+.23*z,y*.84+.36*x*z,z*.61+.23*y*x)
  }
  shard.computeVertexNormals()
  const mesh=new T.InstancedMesh(shard,new T.MeshStandardMaterial({roughness:.87,flatShading:true}),stones.length)
  const particle=new T.InstancedMesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    vertexShader:`varying vec2 st;
      varying float strength;
      void main(){
        st=position.xy;
        strength=instanceMatrix[1].y;
        vec4 c=modelViewMatrix*instanceMatrix[3];
        c.xy+=st*vec2(1.25,1.)*length(modelViewMatrix[0].xyz)*instanceMatrix[0].x;
        gl_Position=projectionMatrix*c;
      }`,
    fragmentShader:`varying vec2 st;
      varying float strength;
      void main(){
        float r=max(0.,1.-dot(st,st));
        gl_FragColor=vec4(mix(vec3(.43,.61,.73),vec3(.9,.95,1.),r),strength*r*r);
        #include <colorspace_fragment>
      }`
  }),powder.length)
  mesh.frustumCulled=particle.frustumCulled=false
  particle.renderOrder=0;parent.add(mesh,particle)
  let ob=new T.Object3D()
  return (frame,cut,keep)=>{
    for(let pool of [stones,powder]){
      let cloud=pool===powder,draw=cloud?particle:mesh,id=0
      for(let item of pool){
        const {pos,vel,start,angle,life,size,substance}=item
        const t=(frame-start)*1001/24000
        // The close landing rig already throws metre-scaled crust and
        // crystals here. Keep the portal particles and their timing only.
        if(substance===2||t<=0||t>life)continue
        const age=t/life,dt=cloud?(1-exp(-1.88*t))/1.88:t/(1+.22*t)
        ob.position.copy(pos).addScaledVector(vel,dt)
        ob.position.y-=cloud?t*t*.43:t*t*4.9
        if(ob.position.y<279.91)continue
        if(substance===2)ob.position.y+=.31
        if(cut&&(ob.position.z-centre(ob.position.x))*keep<-(cloud?.45:3.8))continue
        const fade=ease(1,.65,age)
        if(cloud){
          ob.scale.set(size*(.57+min(t,1.6)*2.51),.52*pow(1-age,1.45),1)
          ob.rotation.set(0,0,0)
        }else{
          const r=size*fade
          ob.scale.set(r,r*(.8+.38*sin(angle)),r*.88)
          ob.rotation.set(angle+t*4,t*7,angle-t*2)
          mesh.setColorAt(id,item.color)
        }
        ob.updateMatrix()
        draw.setMatrixAt(id++,ob.matrix)
      }
      draw.count=id
      draw.visible=Boolean(id)
      if(id){
        draw.instanceMatrix.needsUpdate=true
        if(!cloud)mesh.instanceColor.needsUpdate=true
      }
    }
  }
}
