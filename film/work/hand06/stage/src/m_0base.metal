#include <metal_stdlib>
#include <metal_raytracing>
using namespace metal;
using namespace raytracing;
constant float PI=3.141592653589793f;
constant float TWO=6.283185307179586f;
constant float3 UP=float3(0,1,0);
constant float3 LUMA=float3(.2126,.7152,.0722);
struct Vertex{ packed_float3 p,n;float u,v,mat,aux; };
struct Frame{float x,y,z,f,yaw,pitch,roll,scene,tilt,arm,fist,squat,walk,phase,drag,ground,az,el,open,jolt,head,breath,t,pad;};
struct Params{Frame q;uint w,h,spp,cap;float white,shutter,cloud,pass;};
#define HAND_ATTRIBUTES 1
struct Surface{float3 p,N,Ng;float2 uv;float distance,aux;int mat;float4 hand;};
inline float4 unpackSkinTag(float a){
    uint u=uint(round((a-54.5f)*262144.f));
    return float4(u&127u,(u>>7u)&63u,(u>>13u)&3u,(u>>15u)&7u)*float4(1.f/127.f,1.f/63.f,1.f/3.f,1.f/6.f);
}
struct Geo{primitive_acceleration_structure accel;device const Vertex* v;device const uint* idx;};
struct Assets{
    texture2d_array<float> maps;
    texture2d_array<half> env;
    texture3d<float> vol;
    texture2d<float> labels;
    texture2d_array<float> film;
    texture2d_array<float> earth;
    texture2d_array<float> skyclip;
    texture2d_array<float> photos;
};
struct Hit{float distance;uint id;float2 bary;};
constexpr sampler tiled(coord::normalized,address::repeat,filter::linear,mip_filter::linear);
constexpr sampler tile3(coord::normalized,address::repeat,filter::linear);
constexpr sampler clampS(coord::normalized,address::clamp_to_edge,filter::linear,mip_filter::linear);
constexpr sampler flatS(coord::normalized,address::clamp_to_edge,filter::linear);
constexpr sampler planetS(coord::normalized,s_address::repeat,t_address::clamp_to_edge,filter::linear,mip_filter::linear);
float pow2(float a){return a*a;}
float sq(float a){return a*a;}
float3 sq(float3 a){return a*a;}
float ramp(float a,float b,float x){float y=saturate((x-a)/(b-a));return y*y*(3.-2.*y);}
float win(float f,float a,float b,float c,float d){return ramp(a,b,f)*(1.-ramp(c,d,f));}
float hash(float2 q){float3 p=fract(q.xyx*float3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float hash3(float3 q){float3 p=fract(q*float3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(float2 q){
    float2 f=fract(q),i=floor(q); f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+float2(1,0)),f.x),mix(hash(i+float2(0,1)),hash(i+1.),f.x),f.y);
}
float fb(float2 q){
    float sum=0.,a=.544;
    for(int i=0;i<5;i++){sum+=a*noise(q);q=2.06*float2(.8*q.x-.6*q.y,.6*q.x+.8*q.y)+12.1;a*=.476;}
    return sum;
}
float3 safeunit(float3 q){return q*rsqrt(max(dot(q,q),1e-13f));}
float3 ry(float3 p,float a){float c=cos(a),s=sin(a);return float3(p.x*c+p.z*s,p.y,p.z*c-p.x*s);}
float3 rx(float3 p,float a){float c=cos(a),s=sin(a);return float3(p.x,p.y*c-p.z*s,p.y*s+p.z*c);}
float3 rz(float3 p,float a){float c=cos(a),s=sin(a);return float3(p.x*c-p.y*s,p.y*c+p.x*s,p.z);}
float3 look(float3 p,Frame q){return ry(rx(rz(p,q.roll),-q.pitch),q.yaw);}
float3 unlook(float3 p,Frame q){return rz(rx(ry(p,-q.yaw),q.pitch),-q.roll);}
float3 sphereRay(float2 pos,float2 dim){
    float2 angle=(pos/dim-.5)*float2(TWO,-PI);
    return float3(sin(angle.x)*cos(angle.y),sin(angle.y),cos(angle.x)*cos(angle.y));
}
float2 pano(float3 d){return float2(.5+atan2(d.x,d.z)/TWO,.5-asin(clamp(d.y,-1.f,1.f))/PI);}
float3 sunDir(Frame q){return float3(sin(q.az)*cos(q.el),sin(q.el),cos(q.az)*cos(q.el));}
bool blocked(Geo g,float3 a,float3 d,float dist,float nearV=.00055){
    intersector<triangle_data> it;it.assume_geometry_type(geometry_type::triangle);it.accept_any_intersection(true);
    return it.intersect(ray(a,d,nearV,dist),g.accel).type==intersection_type::triangle;
}
Hit intersectScene(Geo g,float3 a,float3 d,float nearV,float farV){
    intersector<triangle_data> rt;rt.assume_geometry_type(geometry_type::triangle);
    auto hit=rt.intersect(ray(a,d,nearV,farV),g.accel);
    if(hit.type==intersection_type::triangle)return {hit.distance,hit.primitive_id,hit.triangle_barycentric_coord};
    return {1e10f,0,float2(0)};
}
Surface unpack(Geo g,Hit h,float3 ro,float3 rd){
    uint i=h.id*3;
    const device Vertex &a=g.v[g.idx[i]],&b=g.v[g.idx[i+1]],&c=g.v[g.idx[i+2]];
    float3 pa=a.p,pb=b.p,pc=c.p;
    float3 N=safeunit(cross(pb-pa,pc-pa));
    float3 sn=(1.-h.bary.x-h.bary.y)*float3(a.n)+h.bary.x*float3(b.n)+h.bary.y*float3(c.n);
    if(dot(sn,sn)<.15)sn=N;else sn=normalize(sn);
    if(dot(N,rd)>0)N=-N;
    if(dot(sn,N)<0)sn=-sn;
    if(dot(sn,rd)>.02)sn=N;
    float3 uv=(1.-h.bary.x-h.bary.y)*float3(a.u,a.v,a.aux)+h.bary.x*float3(b.u,b.v,b.aux)+h.bary.y*float3(c.u,c.v,c.aux);
    int mat=int(a.mat+.5);
    float4 attributes=0.f;
    if(mat==55)attributes=(1.f-h.bary.x-h.bary.y)*unpackSkinTag(a.mat)+h.bary.x*unpackSkinTag(b.mat)+h.bary.y*unpackSkinTag(c.mat);
    return {ro+rd*h.distance,sn,N,uv.xy,h.distance,uv.z,mat,attributes};
}
float3 filmic(float3 color){
    float3 c=max(float3(.0),color);
    c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
    c=pow(c,float3(.469));
    c=mix(float3(dot(c,LUMA)),c,.926);
    return saturate(c*.998+float3(.005,.011,.016)*(1.-c));
}
float3 caption(float3 c,float3 local,constant Params& p,texture2d<float> labels){
    if(!p.cap)return c;
    // Text is mapped to a rectilinear plane, then sampled along the same spherical rays as the image.
    float3 r=rx(local,-.324f);
    if(r.z<=.01)return c;
    float2 st=float2(r.x,-r.y)/r.z;
    float W=1.072f,H=W*(176./2048.);
    float2 uv=st/float2(W,H)+.5;
    if(any(uv<=0.)||any(uv>=1.))return c;
    float2 tc=float2(uv.x,(float(p.cap)+uv.y)/16.);
    float2 px=1./float2(2048,2816);
    float w=labels.sample(flatS,tc).r;
    float edge=0.;
    for(int i=0;i<12;i++){
        float angle=float(i)*TWO/12.;
        edge=max(edge,labels.sample(flatS,tc+float2(cos(angle),sin(angle))*px*3.92).r);
    }
    float bg=.245*ramp(.05,.24,uv.y)*ramp(.95,.76,uv.y)*ramp(0.,.094,uv.x)*ramp(1.,.906,uv.x);
    c=mix(c,float3(.025,.032,.049),max(bg,.94*edge));
    return mix(c,float3(.987,.99,1.),saturate(w*1.1));
}

