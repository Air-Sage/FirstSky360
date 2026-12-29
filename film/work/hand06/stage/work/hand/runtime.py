from pathlib import Path as P
p=P('src/body.hpp')
s=p.read_text()
assert s.count('Split the five distal')==1
s=s.replace('        struct Pose {P position,normal;};','''        struct Pose {P position,normal;};
        struct Skin {float nail,warm,digit,thumb;};''',1)
s=s.replace('            std::vector<Pose> poses;','''            std::vector<Pose> poses,opposition;
            std::vector<Skin> attributes;''',1)
s=s.replace('Run python3 src/wardrobe.py before rendering','Missing 06 articulated hand motion cache')
s=s[:s.index('                // Split the five distal')]+'''                // The 06 poses already include deformation, contact and surface
                // corrections. Four mesh-bound attributes also follow the skin.
                std::ifstream detail("assets/wardrobe/skin.bin",std::ios::binary);
                std::ifstream thumb("assets/wardrobe/opposition.bin",std::ios::binary);
                attributes.resize(count);opposition.resize(count*(steps+1));
                detail.read(reinterpret_cast<char*>(attributes.data()),sizeof(Skin)*count);
                thumb.read(reinterpret_cast<char*>(opposition.data()),opposition.size()*sizeof(Pose));
                if(!detail||!thumb||detail.peek()!=EOF||thumb.peek()!=EOF)
                    throw std::runtime_error("06 topology and motion cache sizes disagree");
                digit.resize(count);
                for(U i=0;i<count;i++){
                    int j=int(attributes[i].digit);
                    if(j<0){
                       float x=rest[i].x;
                       j=attributes[i].thumb>.58f?4:x< -22.45f?0:x<.54f?1:x<23.36f?2:3;
                    }
                    digit[i]=j;
                }
'''+s[s.index('            }\n        };\n        static const Cache data;',s.index('// Split the five distal')):]
begin=s.index('        auto blendPad=')
end=s.index('        for(U i=0;i<n;++i){',begin)
s=s[:begin]+'''        auto blendPad=[&](U id,const std::array<float,5>& values){
            auto rest=data.rest[id];float x=rest.x;
            // The thumb has independent, continuous saddle weights throughout
            // the thenar pad. Across the web use interpolated finger roots.
            float a=lerp(values[0],values[1],sm(-36.f,-10.f,x));
            a=lerp(a,values[2],sm(-10.f,12.f,x));
            a=lerp(a,values[3],sm(12.f,33.f,x));
            auto &attr=data.attributes[id];
            a=lerp(a,values[4],sm(.13f,.91f,attr.thumb));
            float split=attr.digit<0?0.f:sm(105.f,133.f,rest.z);
            return lerp(a,values[data.digit[id]],split);
        };
        const float planted=side>0.f?window(3025.f,3036.f,3225.f,3234.f):0.f;
        const float lag=side>0.f?.425f*window(2965.f,3014.f,3026.f,3043.f):0.f;
        auto opposed=[&](U id,float at){
            float t=sat(at)*data.steps;
            U j=min(data.steps-1,U(t));t-=j;
            const auto *o=data.opposition.data()+j*data.count+id;
            return Pose{lerp(o->position,o[n].position,t),lerp(o->normal,o[n].normal,t)};
        };
'''+s[end:]
begin=s.index('            if(side>0.f&&f>2970.f')
end=s.index('            P p=place(x);',begin)
s=s[:begin]+'''            const auto &attr=data.attributes[i];
            if(lag>0.f&&attr.thumb>.0001f){
                // Four fingers take the load first. Move the opposing digit
                // through its own sampled path, without stretching the nail.
                auto ref=opposed(i,closure),want=opposed(i,closure*(1.f-lag));
                x+=want.position-ref.position;
                nor=norm(nor+(want.normal-ref.normal));
            }
'''+s[end:]
s=s.replace('            float taper=1.f-.06f*join-.17f*under;', '''            float taper=1.f-.083f*join-.154f*under;''',1)
s=s.replace('float bias=blendPad(i,{-.0129f,-.0042f,.0071f,.0174f,-.014f});','float bias=blendPad(i,{-.0058f,-.0024f,.0021f,.0064f,-.0052f});',1)
s=s.replace('float rise=blendPad(i,{.0021f,.0038f,.0049f,.0094f,-.0028f});','float rise=blendPad(i,{.0017f,.0031f,.0021f,.0009f,-.0016f});',1)
s=s.replace('sm(-42.f,-55.f,u.x)','attr.thumb',1)
s=s.replace('if(u.z>(j==4?69:103))pad[j]=min(pad[j],at.y-iceHeight(at));','if(u.z>(j==4?79.f:j==3?118.f:132.f))pad[j]=min(pad[j],at.y-iceHeight(at));',1)
s=s.replace('            v.push_back({at,skinNormal,u.x,u.z,55,u.y});','''            float skinCode=55.f;
#ifdef RENDER_HAND_ATTRIBUTES
            // m is a float material tag, rounded to nearest by the shader. Its
            // low 18 bits are exact at 55. Decode before interpolation, preserving
            // existing scene buffer strides and the wrist UVs.
            float load=max(grip*sm(-1.f,-12.f,u.y),planted*sm(60.f,91.f,u.z));
            U bits=U(sat(attr.nail)*127.f+.5f)|(U(sat(closure)*63.f+.5f)<<7)
                    |(U(sat(load)*3.f+.5f)<<13)|(U(sat(attr.warm)*6.f+.5f)<<15);
            skinCode=54.5f+float(bits)*(1.f/262144.f);
#endif
            v.push_back({at,skinNormal,u.x,u.z,skinCode,u.y});''',1)
s=s.replace('sm(89.f,128.f,vertex.v),sm(49.f,81.f,vertex.v),sm(-42.f,-55.f,vertex.u)','sm(84.f,146.f,vertex.v),sm(41.f,90.f,vertex.v),data.attributes[i-base].thumb',1)
s=s.replace('float adjust=std::clamp(floorY-blendPad(i-base,pad),-.051f,.055f)*grip;', '''float adjust=std::clamp(floorY-blendPad(i-base,pad),-.018f,.025f)*grip;''',1)
s=s.replace('p+=padWay*(grip*max(0.f,floorY+iceHeight(p)-.0008f-p.y));','if(catchRight<.001f)p+=padWay*(grip*std::clamp(floorY+iceHeight(p)-.0008f-p.y,0.f,.0048f));',1)
p.write_text(s)
p=P('src/flight.mm')
s=p.read_text().replace('#include "body.hpp"','#define RENDER_HAND_ATTRIBUTES 1\n#include "body.hpp"',1);p.write_text(s)
p=P('src/m_0base.metal')
s=p.read_text().replace('struct Surface{float3 p,N,Ng;float2 uv;float distance,aux;int mat;};','''#define HAND_ATTRIBUTES 1
struct Surface{float3 p,N,Ng;float2 uv;float distance,aux;int mat;float4 hand;};
inline float4 unpackSkinTag(float a){
    uint u=uint(round((a-54.5f)*262144.f));
    return float4(u&127u,(u>>7u)&63u,(u>>13u)&3u,(u>>15u)&7u)*float4(1.f/127.f,1.f/63.f,1.f/3.f,1.f/6.f);
}''')
s=s.replace('return {ro+rd*h.distance,sn,N,uv.xy,h.distance,uv.z,int(a.mat+.5)};', '''int mat=int(a.mat+.5);
    float4 attributes=0.f;
    if(mat==55)attributes=(1.f-h.bary.x-h.bary.y)*unpackSkinTag(a.mat)+h.bary.x*unpackSkinTag(b.mat)+h.bary.y*unpackSkinTag(c.mat);
    return {ro+rd*h.distance,sn,N,uv.xy,h.distance,uv.z,mat,attributes};''')
p.write_text(s)
