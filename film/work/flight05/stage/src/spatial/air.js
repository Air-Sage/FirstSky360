import * as T from 'three'
import {clouds} from './bank.js'

// The backdrop is evaluated along camera rays. It cannot intersect the pilot,
// occlude a ridge, or expose the edge of a sky cube during a steep climb.
export function atmosphere(scene,sets,q,refresh){
  // Register the two independent locations at the cut. The map's world axes
  // are (Z,Y,X), and headings are in radians about Y.
  const to=sets[4].f*24,from=to-24
  const local=i=>new T.Vector3(q[i+2],q[i+1],q[i])
  const exit=local(from),entrance=local(to),yaw=q[from+4]-q[to+4]
  const c=Math.cos(yaw),s=Math.sin(yaw)
  const align=new T.Matrix3().set(c,0,s,0,1,0,-s,0,c)
  const pixels=new Uint8Array(256*256)
  let seed=924725
  for(let i=0;i<pixels.length;i++){
    seed=(Math.imul(1664525,seed)+1013904223)>>>0
    pixels[i]=seed>>>24
  }
  const field=new T.DataTexture(pixels,256,256,T.RedFormat)
  field.wrapS=field.wrapT=T.RepeatWrapping
  field.magFilter=T.LinearFilter
  field.minFilter=T.LinearMipmapLinearFilter
  field.generateMipmaps=true;field.needsUpdate=true
  const earth=new T.TextureLoader().load(sets[5].marble,refresh)
  earth.flipY=false;earth.wrapS=T.RepeatWrapping;earth.anisotropy=4
  const uniforms={marble:{value:earth},viewAxes:{value:new T.Matrix3()},lens:{value:new T.Vector2()},field:{value:field},
                  origin:{value:new T.Vector3()},air:{value:1},height:{value:0},orbit:{value:0}}
  const sky=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    depthWrite:false,depthTest:true,depthFunc:T.LessEqualDepth,uniforms,
    vertexShader:`
      uniform mat3 viewAxes;
      uniform vec2 lens;
      varying vec3 ray;
      void main(){
        ray=viewAxes*vec3(position.xy*lens,-1.);
        gl_Position=vec4(position.xy,1.,1.);
      }
    `,
    fragmentShader:`
    varying vec3 ray;
    uniform sampler2D field,marble;
    vec3 ry(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(p.x*c+p.z*s,p.y,p.z*c-p.x*s);}
    vec3 rx(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(p.x,p.y*c-p.z*s,p.y*s+p.z*c);}
    uniform vec3 origin;
    uniform float air,height,orbit;
    float f(vec2 p){
      mat2 r=mat2(1.721,1.209,-1.209,1.721);
      float v=0.,w=.53;
      for(int i=0;i<5;i++){
        v+=w*texture2D(field,p/256.).x;
        p=r*p+13.;w*=.495;
      }
      return v;
    }
    vec3 cloud(vec3 col,vec3 d,float h,float strength){
      float delta=h-origin.y;
      float t=delta/(sign(d.y)*max(.009,abs(d.y))+.0001);
      vec2 uv=(origin.xz+clamp(t,0.,18000.)*d.xz)/385.;
      float v=f(uv+vec2(1.1,5.85)*h*.017);
      float rim=f(uv+vec2(1.1,5.85)*h*.017+vec2(.14,.23));
      float cap=smoothstep(.2,.79,v);
      float glow=.4+.6*cap+.9*(v-rim);
      vec3 edge=mix(vec3(.26,.41,.53),vec3(.983,.99,1.),clamp(glow,0.,1.));
      float mass=smoothstep(.19,.57,v)*strength;
      float visible=smoothstep(-55.,80.,t)*(1.-smoothstep(5000.,16700.,t));
      return mix(col,edge,visible*mass);
    }
    void main(){
      vec3 d=normalize(ray);
      float zenith=max(0.,d.y);
      float dusk=smoothstep(2350.,5600.,height);
      vec3 day=mix(vec3(.845,.92,.955),vec3(.18,.43,.625),pow(zenith,.44));
      vec3 night=mix(vec3(.036,.12,.24),vec3(.0017,.006,.016),pow(max(.01,zenith),.39));
      vec3 color=mix(day,night,dusk);
      vec3 lowSky=color;
      if(orbit>.00001){
        // The map and the shader use the same geocentric origin. In an
        // exterior view the camera may be thousands of km off the path.
        vec3 o=vec3(0.,6371.+origin.y*.001,origin.z*.001);
        color=vec3(.0013,.0033,.0075)+vec3(.022,.112,.274)*exp(-max(0.,height*.001-9.)*.085-2.4*zenith);
        float b=dot(o,d),disk=6371.*6371.-dot(o,o)+b*b;
        float limb=sqrt(max(0.,dot(o,o)-b*b))-6371.;
        float light=exp(-abs(limb)*.025)*smoothstep(0.,360.,-b);
        color+=light*vec3(.12,.33,.54);
        if(disk>0.&&b<0.){
          vec3 p=o+d*(-b-sqrt(disk));
          vec3 n=normalize(p);
          float brightness=.57+.43*dot(n,normalize(vec3(.24,.91,-.33)));
          vec3 planet=rx(n.zyx,origin.x*.001/6371.);
          vec3 globe=ry(planet,1.1898);globe.z=-globe.z;
          globe=ry(rx(globe,.9442),-.0970);
          vec2 st=vec2(.5+atan(globe.x,globe.z)/6.2831853,.5-asin(clamp(globe.y,-1.,1.))/3.14159265);
          vec3 tile=texture2D(marble,st).rgb;
          float water=1.-smoothstep(-.123,.013,max(tile.r,tile.g)-tile.b);
          vec3 base=mix(vec3(.231,.34,.368),vec3(.043,.142,.228),water);
          vec3 surface=mix(base,tile*tile,.568);
          vec2 uv=planet.xz*6371.;
          float haze=f(uv/491.+.21*f(uv/78.));
          float layer=smoothstep(.397,.741,f(uv/114.+1.97*haze)+.553*(haze-.45));
          surface=mix(surface,vec3(.858,.916,.961)*(.733+.349*f(uv/34.)),layer);
          vec2 q=vec2(atan(planet.z,planet.y),asin(planet.x))*22.;
          vec2 grid=abs(fract(q+.5)-.5)/max(fwidth(q),vec2(.0001));
          float stroke=(1.-smoothstep(.12,1.13,min(grid.x,grid.y)))*(1.-smoothstep(.1,.6,length(fwidth(q))));
          surface=mix(surface,vec3(1.),stroke*.152);
          color=mix(surface*brightness,vec3(.46,.738,.9),pow(1.-max(0.,dot(-d,n)),3.1));
        }
        color=mix(lowSky,color,orbit);
      }
      if(orbit<.9999){
        color=cloud(color,d,5750.,.51*(1.-dusk));
        if(air>.001){
          color=cloud(color,d,1730.,.98*air);
          color=cloud(color,d,1870.,.92*air);
          color=cloud(color,d,1960.,.79*air);
          color=cloud(color,d,2037.,.51*air);
          float haze=exp(-pow(abs(origin.y-1915.)/128.,2.));
          float t=f((origin.xz+67.*d.xz)/62.+d.y*1.45);
          color=mix(color,vec3(.77,.854,.907),air*haze*(.38+.53*t));
        }
      }
      gl_FragColor=vec4(color,1.);
      #include <colorspace_fragment>
    }`
  }))
  sky.frustumCulled=false
  sky.renderOrder=12
  sky.visible=false
  scene.add(sky)
  const fog=new T.Fog(0xe1edf3,1,10)
  const veils=clouds(scene)
  return (a,mode,cam,f)=>{
    const ground=mode==='eye'||mode==='follow'
    const stage=mode!=='all'&&mode!=='sector'
    sky.visible=ground||(stage&&a.i>=4)
    veils(a,cam,f,ground,align,exit,entrance)
    scene.fog=ground?fog:null
    if(!sky.visible)return
    const h=Math.tan(cam.fov*Math.PI/360)
    uniforms.viewAxes.value.setFromMatrix4(cam.matrixWorld)
    uniforms.lens.value.set(h*cam.aspect,h)
    const pos=uniforms.origin.value
    pos.copy(cam.position).sub(a.off).divideScalar(a.scale)
    if(a.i>=4){
      // Camera translated into a local tangent chart. A freely orbiting
      // viewer gets their own altitude and orientation at every zoom.
      const R=6371000,phi=Math.atan2(pos.x,R+pos.y)
      const C=Math.cos(phi),S=Math.sin(phi)
      const h0=Math.hypot(pos.x,R+pos.y)-R
      const minH=Math.sqrt(Math.max(0,R*R-pos.z*pos.z))-R+5
      pos.set(phi*R,Math.max(minH,h0),pos.z)
      uniforms.viewAxes.value.premultiply(new T.Matrix3().set(C,-S,0,S,C,0,0,0,1))
    }
    if(a.i===3){
      // Both sides of the geographic cut use one bank of vapour. The world
      // positions and the trajectory metrics remain in their respective sets.
      pos.sub(exit).applyMatrix3(align).add(entrance)
      uniforms.viewAxes.value.premultiply(align)
    }
    const ramp=(lo,hi,t)=>{const k=Math.max(0,Math.min(1,(t-lo)/(hi-lo)));return k*k*(3-2*k)}
    uniforms.air.value=a.i===0?ramp(80,620,pos.y):a.i===3?ramp(4400,4570,f):a.i===4?1:0
    uniforms.orbit.value=a.i===5?1:a.i===4?ramp(4300,32000,pos.y):0
    uniforms.height.value=a.i===0?Math.min(2200,pos.y):a.i>=4?Math.hypot(6371000+pos.y,pos.z)-6371000:pos.y
    fog.near=a.scale*(a.i===3?146:370)
    fog.far=a.scale*(a.i===3?3700:a.i===1||a.i===2?5450:a.i===5?495000:9600)
  }
}
