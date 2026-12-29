// Display the same umbrella thorn trees as prairie.py. The board keeps its
// small silhouettes. The flying camera sees individual, double-sided sprays
// at the actual ends of the branch tubes, and grass rooted in the mesh.
import * as T from 'three'

const {sin,cos,sqrt,abs,hypot}=Math
const TAU=2*Math.PI
const route=z=>19*sin(.0057*z)+.032*z

// Set.grid splits each quad from (i+1, j) to (i, j+1). The ground may have
// a negative elevation, so never clamp it to a notional sea level.
function ground({x,z,h}){
  function locate(a,t){
    let l=0,r=a.length-1
    while(l+1<r){
      const k=(l+r)>>1
      if(a[k]<=t)l=k
      else r=k
    }
    return l
  }
  return (Z,X)=>{
    const i=locate(x,X),j=locate(z,Z),w=x.length,n=j*w+i
    const u=(X-x[i])/(x[i+1]-x[i]),v=(Z-z[j])/(z[j+1]-z[j])
    return u+v<1?h[n]*(1-u-v)+h[n+1]*u+h[n+w]*v:
      h[n+w+1]*(u+v-1)+h[n+w]*(1-u)+h[n+1]*(1-v)
  }
}

function branches(tops,wood){
  // The poles of each 4 x 6 crown ring align with the end of one fork.
  // Ignore the duplicated last vertex of each ring.
  const forks=[],p=tops.geometry.attributes.position
  for(let i=0;i+23<p.count;i+=24){
    let Z=0,X=0,Y=0,R=0
    for(let k=i;k<i+5;k++){
      Z+=p.getX(k)+p.getX(k+18)
      X+=p.getZ(k)+p.getZ(k+18)
      Y+=p.getY(k)+p.getY(k+18)
      R+=p.getY(k)-p.getY(k+18)
    }
    forks.push({z:.1*Z,y:.1*Y,x:.1*X,size:R/6.97,tips:[]})
  }
  const pos=wood?.attributes.position,ix=wood?.index?.array
  if(!pos||!ix)return forks
  const byZ=[...forks].sort((a,b)=>a.z-b.z)
  const centre=i=>new T.Vector3((pos.getX(i)+pos.getX(i+1)+pos.getX(i+2))/3,
    (pos.getY(i)+pos.getY(i+1)+pos.getY(i+2))/3,(pos.getZ(i)+pos.getZ(i+1)+pos.getZ(i+2))/3)
  // Low-resolution branch_batch tubes have three rings of three vertices.
  // Their 0.033 m root radius, scaled with the tree, gives the leaf scale.
  for(let j=0;j+17<ix.length;j+=3){
    const i=ix[j]
    if(ix[j+1]!==i+1||ix[j+2]!==i+3||ix[j+6]!==i+2||ix[j+7]!==i||
      ix[j+15]!==i+5||ix[j+16]!==i+3||ix[j+17]!==i+8)continue
    const a=centre(i)
    let l=0,r=byZ.length
    while(l<r){
      const k=(l+r)>>1
      if(byZ[k].z<a.x-.003)l=k+1
      else r=k
    }
    for(let k=l;k<byZ.length&&byZ[k].z<=a.x+.003;k++){
      const b=byZ[k]
      if(abs(b.x-a.z)>.003||abs(b.y-a.y)>.54*b.size)continue
      const scale=hypot(pos.getX(i)-a.x,pos.getY(i)-a.y,pos.getZ(i)-a.z)/.033
      if(scale<.8*b.size||scale>1.2*b.size)continue
      b.size=scale
      b.tips.push(centre(i+6))
      break
    }
  }
  return forks
}

function paint(vertices,colours,channels=3){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
  g.setAttribute('color',new T.Float32BufferAttribute(colours,channels))
  return g
}

// The tint is baked per leaflet. Its two sides have the same soft value,
// so passing a view through the leaf plane causes no sign flip in light.
function spray(count,clusters,radius,rnd){
  const vertices=[],colours=[],uv=[]
  for(let k=0;k<clusters;k++){
    const az=k*2.39996+.61*rnd(),r=clusters===1?0:.24+.18*rnd()
    const z=r*cos(az),x=r*sin(az),y=.04+.13*rnd()
    if(clusters>1){
      // A slender tapered twig joins the simulated branch to each spray.
      const a=.016*sin(az),b=.016*cos(az)
      vertices.push(a,-.008,-b,-a,-.008,b,z,y,x, 0,-.02,0,0,.014,0,z,y,x)
      for(let j=0;j<6;j++){colours.push(.203,.237,.223);uv.push(.25,.25)}
    }
    for(let j=0;j<count;j++){
      const u=j*2.39996+.85*rnd(),d=sqrt((j+rnd())/count)
      const Z=z+cos(u)*radius*d,X=x+sin(u)*radius*d
      const H=y+radius*(.29-.38*d*d+.69*(rnd()-.5))
      const half=2.34*radius/sqrt(count)*(.57+.69*rnd())
      const a=u+1.79*(rnd()-.5),f=half*cos(a),g=half*sin(a)
      const tilt=(.29-.56*d+.96*(rnd()-.5))*half,roll=(rnd()-.5)*half
      vertices.push(Z-f-.56*g,H-tilt-roll,X-g+.56*f,
        Z-f+.56*g,H-tilt+roll,X-g-.56*f,Z+f,H+tilt,X+g)
      uv.push(-1,0,1,0,0,1)
      const c=.307+.289*rnd()+.235*H-.044*d
      for(const exposure of [.84,.98,1.14]){
        const v=c*exposure
        colours.push(.865*v,.984*v,.814*v)
      }
    }
  }
  const g=paint(vertices,colours)
  g.setAttribute('sprig',new T.Float32BufferAttribute(uv,2))
  return g
}

function leafMaterial(){
  const m=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})
  // Give the larger leaflets a tapered base and a pale central vein. Subpixel
  // detail averages into the canopy tone instead of flickering on fly-by.
  m.onBeforeCompile=shader=>{
    shader.vertexShader='attribute vec2 sprig; varying vec2 leaf;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\n leaf=sprig;')
    shader.fragmentShader='varying vec2 leaf;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      float p=leaf.y;
      float detail=1.-smoothstep(.055,.34,length(fwidth(leaf)));
      float v=abs(leaf.x-.079*sin(p*3.14159));
      float shape=(1.-p)*(.11+.83*smoothstep(.0,.37,p));
      if(v>mix(1.11,shape,detail))discard;
      diffuseColor.rgb*=1.+detail*(.12*(1.-smoothstep(.01,.058,v))-.071*step(.0,leaf.x));
    `)
  }
  m.customProgramCacheKey=()=>'thorn-leaf-1'
  return m
}

function shade(forks,floor){
  const vertices=[],colours=[]
  const vertex=(z,x,opacity)=>{
    vertices.push(z,floor(z,x)+.013,x)
    colours.push(.063,.094,.084,opacity)
  }
  // Project through the warm key light. Overlap between adjacent forks
  // darkens the interior naturally, leaving open space between trees.
  for(const p of forks){
    const h=Math.max(0,p.y-floor(p.z,p.x))
    const z=p.z+.92*h,x=p.x-.1*h,r=p.size*1.94
    for(let i=0;i<9;i++){
      vertex(z,x,.198)
      for(let k=i;k<=i+1;k++)vertex(z+1.19*r*cos(k*TAU/9),x+r*sin(k*TAU/9),0)
    }
  }
  return new T.Mesh(paint(vertices,colours,4),new T.MeshBasicMaterial({vertexColors:true,
    transparent:true,depthWrite:false,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2}))
}

// Upright blades, fanning from one root. The root is fixed in place even
// when the downwash bends the tips. No billboards or time-stepped state.
function tuft(rnd){
  const vertices=[],colours=[]
  for(let k=0;k<5;k++){
    const a=2.39996*k+.3*rnd(),c=cos(a),s=sin(a)
    const length=.20+.26*rnd(),bend=.036+.195*rnd(),r=.012+.01*rnd()
    const z=.042*c,x=.042*s
    vertices.push(z-r*s,-.022,x+r*c,z+r*s,-.022,x-r*c,z+c*bend,length-.32*bend,x+s*bend)
    const v=.77+.24*rnd()
    colours.push(.225*v,.232*v,.153*v,.311*v,.317*v,.22*v,.855*v,.801*v,.575*v)
  }
  return paint(vertices,colours)
}

function grassMaterial(set){
  const material=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})
  if(!set.flyby)return material
  material.onBeforeCompile=shader=>{
    shader.uniforms.flyby=set.flyby
    shader.vertexShader=shader.vertexShader.replace('#include <color_vertex>',`
      #include <color_vertex>
      float rangeMetres=length((modelViewMatrix*instanceMatrix[3]).xyz)/length(modelMatrix[0].xyz);
      float distant=smoothstep(16.,65.,rangeMetres/max(.25,projectionMatrix[1].y));
      vColor.rgb=mix(vColor.rgb,vec3(.558,.58,.497),.93*distant);
    `)
    shader.vertexShader='uniform vec4 flyby;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      if(position.y>0.){
        vec3 base=instanceMatrix[3].xyz;
        vec3 offset=flyby.xyz-base;
        float wind=sin(.45*base.x+.51*base.z+flyby.w*1.68);
        float track=offset.z-.032*offset.x;
        float gust=smoothstep(-1.,1.,offset.x)*(1.-smoothstep(8.,40.,offset.x));
        gust*=(1.-smoothstep(1.,5.,abs(track)))*(1.-smoothstep(.42,6.,offset.y));
        vec2 shift=vec2(.127+.132*wind+.499*gust,-.049-.638*gust*clamp(track,-1.,1.));
        transformed.xz+=position.y*vec2(dot(normalize(instanceMatrix[0].xz),shift),
                                       dot(normalize(instanceMatrix[2].xz),shift));
        transformed.y*=1.-.49*gust;
      }`)
  }
  material.customProgramCacheKey=()=>'acacia-grass-1'
  return material
}

export function acacias(set,mesh){
  const at=set.group.children.indexOf(mesh)
  const wood=set.group.children[at-1]?.geometry
  const forks=branches(mesh,wood)
  if(!forks.length)return
  const floor=ground(set)
  let seed=49121
  const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  const detail=new T.Group()
  detail.name='草原 · 金合欢与草簇'
  const leaves=leafMaterial()
  // Density is determined by the distance to the entire flight path,
  // never by camera distance. Turning or scrubbing cannot switch levels.
  const layers=[[],[],[]]
  for(const b of forks){
    const d=abs(b.x-route(b.z)),layer=layers[d<27?0:d<71?1:2]
    if(!b.tips.length)b.tips.push(new T.Vector3(b.z,b.y,b.x))
    for(const tip of b.tips)layer.push([tip,b.size])
  }
  const tmp=new T.Object3D(),tone=new T.Color()
  const shapes=[spray(44,3,.518,rnd),spray(16,2,.691,rnd),spray(12,1,1.045,rnd)]
  layers.forEach((items,k)=>{
    if(!items.length)return
    const instances=new T.InstancedMesh(shapes[k],leaves,items.length)
    instances.name='枝叶 '+k
    items.forEach(([tip,s],i)=>{
      tmp.position.copy(tip)
      tmp.rotation.set(.26*(rnd()-.5),TAU*rnd(),.24*(rnd()-.5))
      tmp.scale.set(s*(.75+.48*rnd()),s*(.78+.25*rnd()),s*(.78+.46*rnd()))
      tmp.updateMatrix();instances.setMatrixAt(i,tmp.matrix)
      const c=.813+.245*rnd()
      instances.setColorAt(i,tone.setRGB(c*(.94+.14*rnd()),c,c*(.88+.14*rnd())))
    })
    detail.add(instances)
  })
  const contact=shade(forks,floor)
  contact.name='枝叶投影';detail.add(contact)
  const blades=tuft(rnd),material=grassMaterial(set)
  // Modest spatial chunks keep grass behind the viewer out of the draw.
  for(let i=0;i<20;i++){
    const grass=new T.InstancedMesh(blades,material,1220)
    grass.name='草簇 '+i
    for(let n=0;n<grass.count;n++){
      const z=342+(i+rnd())*56.4
      const side=2*rnd()-1
      const x=route(z)+side*(6+42*side*side)
      const patch=.887+.156*sin(.37*x+.27*z)+.086*cos(.64*z-.23*x)
      const s=patch*(.586+.542*rnd())
      tmp.position.set(z,floor(z,x),x)
      tmp.rotation.set(0,TAU*rnd(),0)
      tmp.scale.set(s*1.15,s,s*1.15)
      tmp.updateMatrix();grass.setMatrixAt(n,tmp.matrix)
      const c=.823+.196*rnd()
      grass.setColorAt(n,tone.setRGB(c,c,c*(.934+.16*rnd())))
    }
    detail.add(grass)
  }
  set.trays.push(mesh)
  set.group.add(detail)
  set.open.push(detail)
}
