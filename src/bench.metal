#include <metal_stdlib>
#include <metal_raytracing>
using namespace metal;
using namespace raytracing;
struct Vertex { packed_float3 pos,albedo; float kind; packed_float2 uv; };
struct Params { float x,y,z,t; uint w;uint h;uint samples;uint pad;};
constant float pi = 3.141592653589793f;
float hash(float2 q){float3 p=fract(q.xyx*float3(.1031,.1030,.0973)); p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(float2 q) {
    float2 i=floor(q),u=fract(q);u=u*u*(3.-2.*u);
    return mix(mix(hash(i),hash(i+float2(1,0)),u.x),mix(hash(i+float2(0,1)),hash(i+1),u.x),u.y);
}
float fractal(float2 q){
    float f=0.,a=.54;
    for(int i=0;i<5;i++){ f+=a*noise(q); q=2.07*float2(.8*q.x-.6*q.y,.6*q.x+.8*q.y)+12.1;a*=.485; }
    return f;
}
float3 sky(float3 rd,float3 sun,float3 eye){
    float h=saturate(rd.y);
    float3 col=mix(float3(.92,1.07,1.21),float3(.105,.35,.68),pow(h,.42));
    float b=saturate(dot(rd,sun));
    if(h>.002){
        float2 uv=rd.xz/(.035+h)*1.5+eye.xz*.002;
        float cloud=smoothstep(.465,.81,fractal(uv))*smoothstep(.0,.26,h);
        col=mix(col,float3(1.29,1.37,1.44)+.33*b,cloud*.77);
        col+=float3(1.,.79,.52)*(.44*pow(b,10.)+1.8*pow(b,130.)+5.*pow(b,3700.)+12.*smoothstep(.99985,.99994,b));
    }
    return col;
}
bool blocked(primitive_acceleration_structure scene,float3 ro,float3 rd,float dist){
    intersector<triangle_data> it;
    it.assume_geometry_type(geometry_type::triangle);it.accept_any_intersection(true);
    return it.intersect(ray(ro,rd,.0004f,dist),scene).type==intersection_type::triangle;
}
float3 traceRay(float3 ro,float3 rd,device const Vertex* v,primitive_acceleration_structure scene,texture2d<float> labels,constant Params& p,float2 seed){
    float3 sun=normalize(float3(.57,.77,.41));
    float3 atmosphere=float3(.88,1.01,1.18)+.32*pow(saturate(dot(rd,sun)),7.);
    intersector<triangle_data> it;it.assume_geometry_type(geometry_type::triangle);
    float groundDist=rd.y<-.0001?(-2.12-ro.y)/rd.y:1e6;
    auto hit=it.intersect(ray(ro,rd,.001f,min(2200.f,groundDist)),scene);
    if(hit.type!=intersection_type::triangle && groundDist>1800)return sky(rd,sun,ro);
    if(hit.type!=intersection_type::triangle){
        float3 point=ro+groundDist*rd;
        float a=fractal(point.xz*float2(.54,1.4)+p.t*.17);
        float3 normal=normalize(float3(.044*(a-.49),1.,.092*(noise(point.zx*2.7+p.t*.31)-.5)));
        float3 reflected=reflect(rd,normal);
        float3 mirror=sky(reflected,sun,ro);
        auto r=it.intersect(ray(point+.003*normal,reflected,.005f,580.f),scene);
        if(r.type==intersection_type::triangle){
            float3 cc=v[3*r.primitive_id].albedo;
            mirror=mix(cc*cc*.55,atmosphere,smoothstep(0.,220.,r.distance));
        }
        float fr=.08+.92*pow(1.-saturate(-dot(rd,normal)),4.);
        float3 water=mix(float3(.025,.235,.295)*(.72+a*.68),mirror,fr);
        if(blocked(scene,point,sun,100.)) water*=float3(.53,.64,.72);
        return mix(water,atmosphere,1.-exp(-groundDist*.004));
    }
    uint idx=hit.primitive_id*3;
    float3 A=v[idx].pos,B=v[idx+1].pos,C=v[idx+2].pos;
    float3 N=normalize(cross(B-A,C-A));
    if(dot(N,rd)>0)N=-N;
    float3 pos=ro+rd*hit.distance;
    float3 org=pos+N*max(.00042f,hit.distance*.000004f);
    int kind=int(v[idx].kind);
    float3 base=v[idx].albedo;
    float3 color=base;
    if(kind!=2){
        float3 albedo=base*base;
        float down=saturate(-N.y);
        float3 env=mix(float3(.215,.284,.34),float3(.59,.75,.87),N.y*.5+.5);
        float nDotL=saturate(dot(N,sun));
        float exposure=1.;
        if(hit.distance<55.){
            float3 U=normalize(cross(N,abs(N.y)>.85?float3(1,0,0):float3(0,1,0)));
            float3 V=cross(N,U);
            float nearOc=0.;
            for(uint k=0;k<5;k++){
                float a=float(k)*2.399963+.548;
                float b=(.55+float(k))*.19;
                float3 q=U*cos(a)+V*sin(a);
                float3 ambient=N*sqrt(1.-b)+q*sqrt(b);
                auto ao=it.intersect(ray(org,ambient,.0002f,3.7f),scene);
                if(ao.type==intersection_type::triangle)nearOc+=exp(-ao.distance*1.55);
            }
            exposure-=nearOc*.153*(1.-smoothstep(33.,55.,hit.distance));
        }
        exposure*=1.-.27*(1.-smoothstep(6.,16.,pos.z))*(1.-smoothstep(3.8,6.,abs(pos.x)));
        float sunlight=nDotL>0.&&!blocked(scene,org,sun,350.f)?1.:0.;
        float3 direct=float3(1.5,1.32,1.095)*sunlight*nDotL;
        float3 reflected=reflect(rd,N);
        float fr=.024+.29*pow(1.-saturate(-dot(N,rd)),5.);
        float spec=pow(saturate(dot(reflected,sun)),36.);
        color=albedo*(env*exposure+direct);
        color+=fr*sunlight*float3(1.6,1.41,1.2)*spec;
        color+=float3(.09,.144,.16)*fr*exposure;
        if(kind==1){
            auto r=it.intersect(ray(org,reflected,.001f,52.f),scene);
            float3 mir=sky(reflected,sun,ro);
            if(r.type==intersection_type::triangle){ float3 c=v[3*r.primitive_id].albedo; mir=c*c*.71; }
            color=mix(color,mir,min(fr+.044,.29));
        }
        if(kind==3){
            auto bc=hit.triangle_barycentric_coord;
            float2 uv=(1.-bc.x-bc.y)*float2(v[idx].uv)+bc.x*float2(v[idx+1].uv)+bc.y*float2(v[idx+2].uv);
            constexpr sampler ss(coord::normalized, address::clamp_to_edge, filter::linear);
            float m=labels.sample(ss,uv).r;
            color=mix(float3(.0065,.022,.037),float3(.86,1.24,1.35),m);
        }
    } else color=base*base*1.15;
    float haze=1.-exp(-.0036*max(hit.distance-7.,0.));
    return mix(color,atmosphere,haze);
}
kernel void render(primitive_acceleration_structure scene [[buffer(0)]],device const Vertex* v [[buffer(1)]],constant Params& p [[buffer(2)]],device uchar4* dst [[buffer(3)]],texture2d<float> labels [[texture(0)]],uint2 ij [[thread_position_in_grid]]){
    if(ij.x>=p.w||ij.y>=p.h)return;
    float3 ro=float3(p.x,p.y,p.z);
    float3 total=0.;
    for(uint i=0;i<p.samples;i++){
        float2 offset=p.samples==1?float2(.5):float2(fract((float(i)+.5)*.75487766),fract((float(i)+.5)*.56984029));
        if(p.samples==2)offset=i==0?float2(.25,.28):float2(.75,.72);
        if(p.samples==4)offset=float2(.125+.25*float(i),.125+.25*float((3*i+1)%4));
        float2 angles=((float2(ij)+offset)/float2(p.w,p.h)-.5)*float2(2.*pi,-pi);
        float3 rd=float3(sin(angles.x)*cos(angles.y),sin(angles.y),cos(angles.x)*cos(angles.y));
        total+=traceRay(ro,rd,v,scene,labels,p,float2(ij));
    }
    float3 c=total/float(p.samples);
    c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
    c=pow(c,float3(.48));
    c+=.0022*(hash(float2(ij))-.5);
    dst[ij.x+p.w*ij.y]=uchar4(uchar3(saturate(c.bgr)*255.+.5),255);
}
