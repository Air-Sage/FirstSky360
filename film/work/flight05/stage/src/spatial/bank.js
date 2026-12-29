// The cloud phase in the trajectory preview uses the same fixed scene
// coordinates as the head-mounted film. March camera rays through the
// two density volumes, never put a transparent quad into the landscape.
import * as T from 'three'
const gate=(a,b,x)=>{const u=Math.max(0,Math.min(1,(x-a)/(b-a)));return u*u*(3-2*u)}
const smooth=(a,b,c,d,x)=>gate(a,b,x)*gate(d,c,x)

// A small, tileable density field, generated once without fetching the 160³
// production asset. Four channels carry cells, curls, ridges and fine noise.
function windField(){
 const n=48,N=n*n*n
 let state=512
 function octave(k){
   const source=new Float32Array(k*k*k)
   for(let i=0;i<source.length;i++)source[i]=(state=(Math.imul(state,1664525)+1013904223)>>>0)/2147483648-1
   const dest=new Float32Array(N)
   const spans=Array.from({length:n},(_,i)=>{
     const x=(i+.5)*k/n-.5,a=Math.floor(x),u=x-a
     return [(a+k)%k,(a+1)%k,u*u*(3-2*u)]
   })
   for(let z=0,j=0;z<n;z++){
     const [lo,hi,w]=spans[z]
     for(let y=0;y<n;y++){
       const [p,q,v]=spans[y]
       const a=(lo*k+p)*k,b=(lo*k+q)*k,c=(hi*k+p)*k,d=(hi*k+q)*k
       for(let x=0;x<n;x++){
         const [l,h,u]=spans[x]
         const f=source[a+l]*(1-u)+source[a+h]*u,g=source[b+l]*(1-u)+source[b+h]*u
         const t=source[c+l]*(1-u)+source[c+h]*u,s=source[d+l]*(1-u)+source[d+h]*u
         dest[j++]=(f*(1-v)+g*v)*(1-w)+(t*(1-v)+s*v)*w
       }
     }
   }
   return dest
 }
 const a=octave(6),b=octave(12),c=octave(21),d=octave(35),e=octave(48),f=octave(23)
 const pixels=new Uint8ClampedArray(4*N)
 for(let i=0;i<N;i++){
   pixels[4*i]=127.5+192*(.485*a[i]+.308*b[i]+.163*c[i]+.097*d[i]+.06*e[i])
   pixels[4*i+1]=127.5+174*(.496*c[i]+.278*d[i]+.218*e[i])
   pixels[4*i+2]=255*(.81-Math.abs(a[i]*.72+b[i]*.33+c[i]*.15)-Math.abs(.19*d[i]+.16*e[i]))
   pixels[4*i+3]=127.5+184*(.484*f[i]+.452*e[i])
 }
 const tex=new T.Data3DTexture(new Uint8Array(pixels.buffer),n,n,n)
 Object.assign(tex,{format:T.RGBAFormat,magFilter:T.LinearFilter,minFilter:T.LinearFilter,unpackAlignment:1,
  wrapS:T.RepeatWrapping,wrapT:T.RepeatWrapping,wrapR:T.RepeatWrapping,needsUpdate:true})
 return tex
}

// March both banks along each ray with geometry measured in metres.
const descent=`
 uniform highp sampler3D wind;
 uniform vec4 layers;
 uniform vec3 lightAxis;

 // Front and rear fringes are attached to the banks in metres. The view
 // emerges through the ragged edge, not through an alpha keyframe.
 float approach(vec3 pos,bool upper,vec4 a,vec4 b,vec4 c){
    vec3 rel=pos-(upper?vec3(-85.,4748.,5686.):vec3(-64.,3569.,6637.));
    vec2 axis=upper?vec2(-.48,.877):vec2(-.86,.51);
    float along=dot(rel.yz,axis);
    float h=dot(rel.yz,vec2(axis.y,-axis.x));
    float sway=.281*rel.x-.16*h+96.*(a.b-.5)+67.*(b.g-.5)+24.*(c.g-.5);
    float depth=upper?511.:644.;
    float neck=1.-smoothstep(.21,1.18,length(vec2(rel.x/633.,h/538.)));
    float sleeve=smoothstep(-depth,upper?-49.:-20.,along+sway)*
      (1.-smoothstep(upper?129.:171.,depth*1.13,along-.33*sway));
    return neck*sleeve*(.575+.464*a.g+.292*b.r+.179*c.b);
 }
 float outflow(vec3 pos,vec4 a,vec4 b,vec4 c){
    vec3 rel=pos-vec3(-82.,4560.,5930.);
    float run=dot(rel.yz,vec2(-.764,.645));
    float high=dot(rel.yz,vec2(.645,.764));
    float side=rel.x-.14*high;
    float slant=run+side*.52-.41*high;
    float end=721.+179.*(a.b-.5)+117.*(b.r-.5)+29.*(c.g-.5);
    float spread=smoothstep(-196.,29.,slant)*(1.-smoothstep(-86.,end,slant));
    float across=side+107.*(a.g-.5)+28.*(b.b-.5);
    float v=high-.183*side+129.*(a.a-.5)+53.*(c.g-.5);
    float span=1.-smoothstep(.12,1.086,length(vec2(across/619.,v/450.)));
    return span*spread*(.54+.421*a.r+.246*b.g+.191*c.a);
 }
 vec4 bankLight(vec3 d,bool upper,float reach,float amount,float edge){
    if(amount<=.00001)return vec4(0.);
    vec3 origin=upper?vec3(-35.,4658.,5854.):vec3(-168.,3356.,6791.);
    vec3 radii=upper?vec3(237.,216.,196.):vec3(312.,231.,279.);
    float forward=smoothstep(-.302,.91,d.z-.59*d.y);
    float mu=clamp(dot(d,lightAxis),0.,1.);
    float halo=pow(mu,9.);
    float freeRay=1.;
    vec3 radiance=vec3(0.);
    const int steps=14;
    for(int i=0;i<steps;i++){
      float k=(float(i)+.5)/float(steps);
      float t=k*(.17+.83*k)*reach;
      vec3 pos=at+t*d;
      vec3 p=pos-origin;
      vec3 uv=p*.00249+vec3(.372,.217,.698);
      vec4 a=texture(wind,uv*.512);
      vec4 b=texture(wind,uv*1.387+a.rab*.146);
      vec4 c=texture(wind,uv*2.739+b.gbr*.061);
      vec3 l=(p+(a.gba-.5)*93.+(b.gba-.5)*38.+(c.gba-.5)*13.)/radii;
      float cell=max(1.-length(l),.593-length(l+vec3(.694,.081,-.235)));
      float border=max(.846-length(l-vec3(.522,.309,.251)),.637-length(l-vec3(.15,-.43,-.547)));
      float body=max(cell,border)+(a.r-.5)*.294+(b.r-.5)*.191+(c.r-.5)*.125;
      float mass=smoothstep(-.166,.257,body);
      float mist=approach(pos,upper,a,b,c);
      float curl=mist*(upper?.00994:.00883);
      float tail=upper?.00782*outflow(pos,a,b,c):0.;
      float core=.0386*mass*(.761+.263*a.r+.17*b.g+.077*c.a)*
        (1.-(upper?.569:.857)*min(1.,mist))*(1.-(upper?.868:.879)*edge*forward);
      float total=core+curl+tail;
      if(total<.000001)continue;
      float tau=total*(.17+1.66*k)*reach/float(steps);
      float weight=freeRay*(1.-exp(-tau));
      float top=smoothstep(-.84,.945,l.y);
      float brightness=.566+.392*a.r+.287*b.g+.221*c.a;
      if(!upper)brightness=mix(brightness,1.,.35);
      vec3 rim=vec3(.138,.124,.103)*(.48*halo+.52*pow(mu,54.));
      vec3 centre=mix(vec3(.277,.34,.405),vec3(.495,.573,.637),top);
      centre+=vec3(.103,.097,.083)*(1.-mass+.79*halo);
      centre+=vec3(.18,.16,.135)*edge*(.64+.36*forward);
      if(!upper)centre=.47*centre+.53*vec3(.329,.382,.43);
      vec3 outer=(upper?vec3(.263,.336,.399):vec3(.329,.382,.43));
      vec3 tailTone=vec3(.36,.413,.459);
      vec3 source=((core*centre+curl*outer+tail*tailTone)/total)*brightness+rim;
      radiance+=weight*source;
      freeRay-=weight;
      if(freeRay<.006)break;
    }
    return vec4(radiance,1.-freeRay)*amount;
 }
 // A lower deck of broad, distant cloud towers is visible from within the
 // gap. Its rolling upper surface is continuous with the approaching bank.
 vec4 cloudDeck(vec3 d){
    float exposure=smoothstep(2540.,3230.,at.y)*(1.-smoothstep(4530.,4720.,at.y));
    if(exposure<.0001)return vec4(0.);
    float sun=max(0.,dot(d,lightAxis));
    vec3 sky=mix(vec3(.3,.406,.509),vec3(.112,.172,.252),smoothstep(-.105,.62,d.y));
    sky+=vec3(.22,.211,.174)*pow(sun,21.)+vec3(.795,.726,.591)*pow(sun,765.);
    float freeRay=1.;
    float nearDeck=smoothstep(3680.,4230.,at.y);
    vec3 light=vec3(0.);
    vec3 deck=mix(vec3(.337,.396,.466),vec3(.681,.742,.784),smoothstep(3090.,4240.,at.y));
    for(int i=0;i<6;i++){
      float k=float(i);
      float t=213.+k*(169.+58.*k);
      vec3 p=at+t*d;
      vec4 a=texture(wind,p*vec3(.000365,.00027,.00046));
      vec4 b=texture(wind,p*.00131+.093*a.gbr);
      float height=3610.+547.*(a.r-.5)+154.*(a.g-.5)+109.*(b.r-.5)+69.*(b.a-.5);
      float air=1.-smoothstep(-172.,152.+t*.05,p.y-height);
      float scatter=freeRay*air*(.85-.24*(1.-nearDeck));
      float shade=.618+.286*a.r+.091*a.g+.151*b.r+.121*b.a;
      light+=scatter*deck*shade;
      freeRay-=scatter;
      if(freeRay<.008)break;
    }
    float tau=(1.-freeRay)+.783*freeRay;
    return exposure*vec4(light+.783*freeRay*sky,tau);
 }

 void main(){
    vec3 d=normalize(ray);
    // Each bank contributes premultiplied in-scattered light and opacity.
    vec4 farLayer=bankLight(d,true,layers.z,layers.x,smoothstep(3483.2,3499.1,layers.w));
    vec4 nearLayer=bankLight(d,false,362.,layers.y,smoothstep(3521.5,3531.,layers.w));
    vec4 vapour=nearLayer+farLayer*(1.-nearLayer.a);
    vapour+=(1.-vapour.a)*cloudDeck(d);
    float dust=m(d*.042+at*.00028)+.36*m(d*.16+at*.00094);
    vec3 bank=vec3(.78,.827,.844)*(.831+.174*dust);
    bank*=.694+.306*smoothstep(3526.,3542.,layers.w);
    float curl=smoothstep(3522.,3534.,layers.w)*(1.-smoothstep(3536.,3542.,layers.w));
    if(curl>.0001){
      vec4 eddy=texture(wind,(at+d*266.)*.00083);
      vec4 wisps=texture(wind,(at+d*346.)*.00174+.127*eddy.rba);
      float rim=pow(max(0.,dot(d,lightAxis)),29.);
      bank+=curl*(.207*(eddy.r-.5)+.112*(wisps.g-.5)+.071*rim);
    }
    vapour=mix(vapour,vec4(bank,1.),flight.w);
    gl_FragColor=vec4(vapour.rgb/max(.00001,vapour.a),vapour.a);
    #include <colorspace_fragment>
 }
`


export function clouds(scene){
 const n=52,bytes=new Uint8Array(n*n*n)
 let k=932555
 for(let i=0;i<bytes.length;i++){k=(Math.imul(k,1664525)+1013904223)>>>0;bytes[i]=k>>>24}
 const field=new T.Data3DTexture(bytes,n,n,n)
 Object.assign(field,{format:T.RedFormat,type:T.UnsignedByteType,magFilter:T.LinearFilter,minFilter:T.LinearFilter,unpackAlignment:1,
  wrapS:T.RepeatWrapping,wrapT:T.RepeatWrapping,wrapR:T.RepeatWrapping,needsUpdate:true})
 const u={cube:{value:field},rays:{value:new T.Matrix3()},gains:{value:new T.Vector2()},at:{value:new T.Vector3()},
  cloudCenter:{value:new T.Vector3()},axes:{value:new T.Vector3()},flight:{value:new T.Vector4()}}
 const common={
   depthTest:false,depthWrite:false,transparent:true,stencilWrite:true,stencilRef:1,stencilFunc:T.NotEqualStencilFunc,
   vertexShader:`
    varying vec3 ray;
    uniform mat3 rays;
    uniform vec2 gains;
    void main(){ray=(rays*vec3(position.xy*gains,-1.)).zyx;gl_Position=vec4(position.xy,.5,1.);}
  `
 }
 const preamble=`
   varying vec3 ray;
   uniform highp sampler3D cube;
   uniform vec3 at,cloudCenter,axes;
   uniform vec4 flight;
   float m(vec3 p){return texture(cube,p).r;}
`
 // Keep the summit separate so the canyon alignment and shader do not
 // depend on the Arctic parameters or on the previously visited frame.
 const summitMaterial=new T.ShaderMaterial({...common,uniforms:u,fragmentShader:preamble+`
   void main(){
     vec3 rd=normalize(ray);
     float freeRay=1.,weighted=0.;
     float glow=.52+.48*max(0.,dot(rd,normalize(vec3(-.44,.245,.88))));
     vec3 s=at-cloudCenter;
     for(int i=0;i<14;i++){
       float step0=(float(i)+.5)/14.;
       float t=step0*step0*flight.y;
       vec3 b=s+t*rd;
       vec3 p=b/axes;
       float a=m(b*.000369+.311);
       float c=m(b*.000897+.043*a+.214);
       float detail=m(b*.00211+.033*c-.72);
       float jig=(a-.5)*.49+(c-.5)*.29+(detail-.5)*.13;
       float root=1.-length(p);
       float l=.675-length(p+vec3(.633,.13,-.282));
       float r=.786-length(p-vec3(.536,.207,.28));
       float inside=max(root,max(l,r))+jig;
       float density=smoothstep(-.268,.372,inside);
       float tau=density*flight.z*2.*step0*flight.y/14.;
       float scatter=freeRay*(1.-exp(-tau));
       weighted+=scatter*(.51+.105*rd.y+.145*glow+.163*a+.113*c+.061*detail);
       freeRay-=scatter;
       if(freeRay<.008)break;
     }
     float alpha=1.-freeRay;
     float energy=weighted/max(.0001,alpha);
     energy*=.808+.242*m(at*.00051+.089*rd)+.05*m(at*.0037+.237*rd);
     vec3 light=vec3(.866,.933,.999)*energy;
     float dust=m(rd*.042+at*.00028)+.36*m(rd*.16+at*.00094);
     vec3 bank=vec3(.78,.827,.844)*(.831+.174*dust);
     float blend=flight.w;
     float total=mix(alpha,1.,blend);
     light=mix(light*alpha,bank,blend)/max(.00001,total);
     gl_FragColor=vec4(light,total);
     #include <colorspace_fragment>
   }
  `})
 const layers={value:new T.Vector4()},lightAxis={value:new T.Vector3()}
 const diveMaterial=new T.ShaderMaterial({...common,fragmentShader:preamble+descent,
   uniforms:{...u,layers,lightAxis,wind:{value:windField()}}
 })
 const veil=new T.Mesh(new T.PlaneGeometry(2,2),diveMaterial)
 veil.frustumCulled=false;veil.renderOrder=1;veil.visible=false;scene.add(veil)
 return (a,cam,f,active,align,exit,entrance)=>{
   const summit=a.i===3&&f>=4570||a.i===4&&f<4604
   veil.visible=!!(active&&(summit||f>=3461&&f<3569))
   if(!veil.visible)return
   veil.material=summit?summitMaterial:diveMaterial
   const side=Math.tan(cam.fov*Math.PI/360)
   u.rays.value.setFromMatrix4(cam.matrixWorld)
   u.gains.value.set(side*cam.aspect,side)
   const pos=u.at.value
   pos.copy(cam.position).sub(a.off).divideScalar(a.scale)
   if(a.i===0)pos.x-=a.delta||0
   if(summit){
      // Use the same coordinates for foreground density and cloud shadows
      // on both sides of the canyon-to-summit cut. In particular, the
      // cloudy air hides the receding rock when looking down or behind.
      if(a.i===3){
        pos.sub(exit).applyMatrix3(align).add(entrance)
        u.rays.value.premultiply(align)
      }
      pos.set(pos.z,pos.y,pos.x)
      u.cloudCenter.value.set(0,1750,-9)
      u.axes.value.set(592,226,617)
      u.flight.value.set(0,297,.0149*smooth(4570,4582,4590,4604,f),smooth(4576,4587,4590,4598,f))
      return
   }
   pos.set(pos.z,pos.y,pos.x)
   // Continue the Arctic coordinate frame across the grassland cut.
   if(a.i===1){
      const dt=f-3525
      pos.set(-57+1.017*dt,3371.8-50.83*dt-.256*dt*dt,6750+28.68*dt+.044*dt*dt)
   }
   const t=gate(3510,3542,f)
   const az=-.51-.0008*(f-3460)-.44*t,el=.135+.435*t
   lightAxis.value.set(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el))
   // X,Y are simultaneous upper and lower amounts, Z is the maximum
   // integration distance for the receding upper bank, W is the film frame.
   layers.value.set(smooth(3461,3477,3508,3523,f),smooth(3501,3518,3536,3541.8,f),
      216+477*gate(3499,3519,f),f)
   u.flight.value.set(0,0,0,smooth(3519,3537,3543,3569,f))
 }
}
