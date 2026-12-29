// Near-contact occlusion. Voxelize only the current pose, in local
// metres. The 3D mip levels allow the wall and the flat shelf to receive
// one shared shadow, including very steep and overhung wrist positions.
export function contactLight({T,material}){
 const X=128,Y=128,Z=64
 const volume=new Uint8Array(X*Y*Z)
 const tex=new T.Data3DTexture(volume,X,Y,Z)
 tex.type=T.UnsignedByteType;tex.format=T.RedFormat
 tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter
 tex.unpackAlignment=1;tex.generateMipmaps=true;tex.needsUpdate=true
 const origin=new T.Vector3()
 const start=new T.Vector3(-2.048,-2.048,-.768)
 const inv=new T.Vector3(1/3.072,1/3.072,1/1.536)
 const corner=new T.Vector3()
 material.onBeforeCompile=shader=>{
   Object.assign(shader.uniforms,{wideWeight:{value:1},bodyContact:{value:tex},contactCorner:{value:corner},contactScale:{value:inv}})
   shader.vertexShader='varying vec3 bodyWorld;\n'+shader.vertexShader.replace('#include <begin_vertex>',
     '#include <begin_vertex>\n bodyWorld=(modelMatrix*vec4(position,1.)).xyz;')
   shader.fragmentShader='uniform float wideWeight;uniform highp sampler3D bodyContact;\nuniform vec3 contactCorner,contactScale;\nvarying vec3 bodyWorld;\n'+
     shader.fragmentShader.replace('#include <opaque_fragment>',[
       'vec3 coord=(bodyWorld-contactCorner)*contactScale;',
       'if(all(greaterThan(coord,vec3(0.))) && all(lessThan(coord,vec3(1.)))){',
       '  float pin=textureLod(bodyContact,coord,.72).r;',
       '  float nearBody=textureLod(bodyContact,coord,1.83).r;',
       '  float cloud=textureLod(bodyContact,coord,2.89).r;',
       '  float farBody=textureLod(bodyContact,coord,3.9).r;',
       '  vec3 distBorder=min(coord,1.-coord)/contactScale;',
       '  float w=smoothstep(0.,.12,min(min(distBorder.x,distBorder.y),distBorder.z));',
       '  float exposure=(1.68*pin+1.98*nearBody+1.46*cloud+.76*farBody)*w;',
       '  outgoingLight*=exp(-vec3(.957,.892,.809)*wideWeight*min(1.99,exposure));',
       '}',
       '#include <opaque_fragment>'
     ].join('\n'))
 }
 let last=NaN
 return function shade(skin,n){
   origin.copy(skin.model.position);corner.copy(origin).add(start)
   if(n===last)return
   last=n;volume.fill(0)
   const points=skin.body.geometry.attributes.position.array
   const unit=1/.024
   for(let i=0;i<points.length;i+=3){
     const x=(points[i+2]-start.x)*unit-.5
     const y=(points[i+1]-start.y)*unit-.5
     const z=(points[i  ]-start.z)*unit-.5
     if(x<0||x>=X-1||y<0||y>=Y-1||z<0||z>=Z-1)continue
     const a=Math.floor(x),b=Math.floor(y),c=Math.floor(z),id=(c*Y+b)*X+a
     const u=x-a,v=y-b,w=z-c
     for(let j=0;j<8;j++){
       const k=id+(j&1)+((j>>1)&1)*X+(j>>2)*X*Y
       const weight=(j&1?u:1-u)*(j&2?v:1-v)*(j&4?w:1-w)
       volume[k]=Math.min(255,volume[k]+Math.round(206*weight))
     }
   }
   tex.needsUpdate=true
 }
}
