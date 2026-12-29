#pragma once
#include <vector>
#include <fstream>
#include <stdexcept>
#include <cmath>
#include <algorithm>
#include <array>
#include <random>
// Shared record layouts: scene and performer mesh, optics and physical pose.
struct P {
    float x=0,y=0,z=0;
    P operator+(const P& v) const{return {x+v.x,y+v.y,z+v.z};}
    P operator-(const P& v) const{return {x-v.x,y-v.y,z-v.z};}
    P operator-() const{return {-x,-y,-z};}
    P operator*(float t)const{return {x*t,y*t,z*t};}
    P operator/(float t)const{return (*this)*(1.f/t);}
    P& operator+=(const P& v){x+=v.x;y+=v.y;z+=v.z;return *this;}
};
P operator*(float k,P p){return p*k;}
using U=unsigned;
using std::min;using std::max;
struct V { P p,n;float u=0,v=0,m=0,aux=0; };
struct Face {U i,j,k;};
struct Frame {
    float x,y,z,f,yaw,pitch,roll,scene,tilt,arm,fist,squat,walk,phase,drag,ground,az,el,open,jolt,head,breath,t,pad;
};
struct Params {Frame q;U w,h,spp,cap;float white,shutter,cloud,pass;};
static_assert(sizeof(Frame)==96 && sizeof(V)==40 && sizeof(P)==12 && sizeof(Params)==128);
const P axisX={1,0,0},axisY={0,1,0},axisZ={0,0,1};
constexpr float PI=3.14159265358979323846f;
float dot(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;}
P cross(P a,P b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float len(P p){return sqrtf(dot(p,p));}
P norm(P p){return p/max(.00000001f,len(p));}
float sat(float x){return std::clamp(x,0.f,1.f);}
float sm(float a,float b,float x){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
template<class T>T lerp(T a,T b,float f){return a+(b-a)*f;}
P rotY(P p,float a){return {p.x*cosf(a)+p.z*sinf(a),p.y,p.z*cosf(a)-p.x*sinf(a)};}
P rotX(P p,float a){return {p.x,p.y*cosf(a)-p.z*sinf(a),p.z*cosf(a)+p.y*sinf(a)};}
P rotZ(P p,float a){return {p.x*cosf(a)-p.y*sinf(a),p.x*sinf(a)+p.y*cosf(a),p.z};}
float sgnPow(float x,float power){return copysignf(powf(fabsf(x),power),x);}
struct Ring {P center;float x,y;};
struct Form {
    std::vector<V> v;std::vector<Face> tri;
    Form(){v.reserve(146000);tri.reserve(271000);}
    void grid(int n,int m,U base,bool normals=true,bool loop=false){
        for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
            U k=base+i*(m+1)+j;
            if(i<n&&j<m){
                tri.push_back({k,k+1,k+m+1});tri.push_back({k+m+1,k+1,k+m+2});
            }
            if(normals){
                int left=j?j-1:(loop?m-1:0),right=j<m?j+1:(loop?1:m);
                P du=v[k+right-j].p-v[k+left-j].p,dv=v[k+(i<n?m+1:0)].p-v[k-(i>0?m+1:0)].p;
                v[k].n=norm(cross(du,dv));
            }
        }
    }
    // Swept elliptical sections with a transported radial frame.
    void shell(const std::vector<Ring>& rings,P up,float mat,float aux=0,int m=14,float squareness=1,float rough=0){
        U base=v.size();int n=int(rings.size())-1;
        float dist=0;
        for(int i=0;i<=n;i++){
            const auto& r=rings[i];
            P T=norm(rings[min(n,i+1)].center-rings[max(0,i-1)].center);
            if(i)dist+=len(r.center-rings[i-1].center);
            if(len(cross(T,up))<.001f)up=fabsf(T.x)>.8?axisY:axisX;
            P B=norm(cross(T,up)),A=norm(cross(B,T));up=A;
            for(int j=0;j<=m;j++){
                float f=float(j)/m,a=f*2*PI;
                float w=1+rough*(cosf(a*3+dist*31)+.34f*sinf(4*a+dist*95));
                P p=r.center+(A*(r.x*sgnPow(cosf(a),squareness))+B*(r.y*sgnPow(sinf(a),squareness)))*w;
                v.push_back({p,{},f,dist,mat,aux});
            }
        }
        grid(n,m,base,true,true);
    }
    void ball(P at,P A,P B,P C,float mat,float aux,int n=7,int m=11,float rough=0){
        U base=v.size();
        for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
            float a=(PI-.005f)*i/n+.0025f,b=2*PI*j/m;
            float r=1+rough*(sinf(b*3+a*2.4f+aux*12)*.59f+.46f*cosf(b*5-a*3.9f));
            P p=at+(A*(cosf(b)*sinf(a))+B*(sinf(b)*sinf(a))+C*cosf(a))*r;
            v.push_back({p,{},float(j)/m,float(i)/n,mat,aux});
        }
        grid(n,m,base,rough<.25f,true);
    }
    void orb(P at,float r,float mat,float aux,int n=6,int m=8){
        ball(at,axisX*r,axisY*r,axisZ*r,mat,aux,n,m);
    }
    void line(P from,P to,float r1,float r2,float mat,float aux,int m=7){
        shell({{from,r1,r1},{to,r2,r2}},axisY,mat,aux,m);
    }
    void swipe(P at,P dir,P wide,float mat,float aux){
        U b=v.size();
        v.push_back({at-dir,{},0,.5,mat,aux});v.push_back({at+wide,{},.5,1,mat,aux});
        v.push_back({at+dir,{},1,.5,mat,aux});v.push_back({at-wide,{},.5,0,mat,aux});
        tri.push_back({b,b+1,b+2});tri.push_back({b,b+2,b+3});
    }
};
struct Actor:Form {
    Frame q;P eye;
    float f,t,fly,arm,tilt,crash,kneel,watch,twist,ground;
    P right,up,front,chest,hip;
    float step(float a,float b)const{return sm(a,b,f);}
    float window(float a,float b,float c,float d)const{return step(a,b)*(1-step(c,d));}
    // Height relative to the nominal 280 m summit.
    // The landing and braking run span thirty metres of uneven ice. Build
    // a small contact field once from the exact set active in the renderer.
    float iceHeight(P local)const{
        if(f<1968.f||f>3239.f||q.z<2489.f||q.z>2532.f)return 0.f;
        struct Cache {
            float map[1665][121]={};
            Cache(){
                std::ifstream in("work/set0.vtx",std::ios::binary);
                std::vector<V> block(16384);
                std::vector<P> pts;
                std::vector<float> xx,zz;
                while(in){
                    in.read(reinterpret_cast<char*>(block.data()),block.size()*sizeof(V));
                    size_t n=in.gcount()/sizeof(V);
                    for(size_t i=0;i<n;i++){
                        auto p=block[i].p;
                        if(block[i].m!=1||std::abs(p.x)>2.8f||p.z<2486.f||p.z>2535.f)continue;
                        pts.push_back(p);xx.push_back(p.x);zz.push_back(p.z);
                    }
                }
                auto unique=[](std::vector<float>& v){
                    std::sort(v.begin(),v.end());
                    v.erase(std::unique(v.begin(),v.end()),v.end());
                };
                unique(xx);unique(zz);
                if(xx.size()<2||zz.size()<2)return;
                std::vector<float> ht(xx.size()*zz.size(),0.f);
                for(auto p:pts){
                    int ix=std::lower_bound(xx.begin(),xx.end(),p.x)-xx.begin();
                    int iz=std::lower_bound(zz.begin(),zz.end(),p.z)-zz.begin();
                    ht[iz*xx.size()+ix]=p.y-280.f;
                }
                auto index=[](const std::vector<float>& v,float k){
                    auto it=std::upper_bound(v.begin(),v.end(),k);
                    return std::clamp(int(it-v.begin())-1,0,int(v.size())-2);
                };
                for(int j=0;j<=1664;j++){
                    float z=2490.f+j*.025f;
                    int b=index(zz,z);
                    float t=sat((z-zz[b])/(zz[b+1]-zz[b]));
                    for(int i=0;i<=120;i++){
                        float x=-1.5f+i*.025f;
                        int a=index(xx,x);
                        float u=sat((x-xx[a])/(xx[a+1]-xx[a]));
                        auto lo=ht.data()+b*xx.size()+a,hi=lo+xx.size();
                        map[j][i]=lerp(lerp(lo[0],lo[1],u),lerp(hi[0],hi[1],u),t);
                    }
                }
            }
        };
        static const Cache cache;
        P p=rotY(local,q.yaw-q.head);
        float x=std::clamp((q.x+p.x+1.5f)*40.f,0.f,120.f);
        float z=std::clamp(((q.z-2490.f)+p.z)*40.f,0.f,1664.f);
        int i=min(int(x),119),j=min(int(z),1663);
        auto& a=cache.map;
        float y=lerp(lerp(a[j][i],a[j][i+1],x-i),lerp(a[j+1][i],a[j+1][i+1],x-i),z-j);
        return y+(280.f-q.ground);
    }

    // Morph a single closed manifold from extension to full flexion. Each pose shares
    // the same vertices, nail beds and neutral coordinates, including the thumb web.
    void hand(P wrist,P D,P N,float side,float closure,float spread,P shaft={},float grip=0){
        struct Pose {P position,normal;};
        static_assert(sizeof(Pose)==24);
        struct Cache {
            U count,faces,steps,version;
            std::vector<P> rest;
            std::vector<int> digit;
            std::vector<Pose> poses;
            std::vector<Face> indices;
            Cache(){
                std::ifstream inp("assets/wardrobe/hands.bin",std::ios::binary);
                U header[4]={};
                inp.read(reinterpret_cast<char*>(header),sizeof(header));
                count=header[0];faces=header[1];steps=header[2];version=header[3];
                if(!inp||count==0||count>24000||!faces||faces>48000||!steps||steps>32||version!=1)
                    throw std::runtime_error("Run python3 src/wardrobe.py before rendering");
                rest.resize(count);indices.resize(faces);poses.resize(count*(steps+1)*2);
                inp.read(reinterpret_cast<char*>(indices.data()),indices.size()*sizeof(Face));
                inp.read(reinterpret_cast<char*>(rest.data()),rest.size()*sizeof(P));
                inp.read(reinterpret_cast<char*>(poses.data()),poses.size()*sizeof(Pose));
                if(!inp)throw std::runtime_error("Truncated wardrobe mesh cache");
                // Split the five distal branches on the actual hand topology.
                // The pads can overlap in a projection of the rest pose, so
                // assigning by horizontal position alone pulls at their sides.
                std::vector<U> parent(count);
                digit.resize(count);
                auto root=[&](U i){
                    while(parent[i]!=i){parent[i]=parent[parent[i]];i=parent[i];}
                    return i;
                };
                auto tip=[&](U i){return rest[i].z>95.f||rest[i].x< -51.f;};
                auto connect=[&](U a,U b){
                    if(tip(a)&&tip(b))parent[root(a)]=root(b);
                };
                for(U i=0;i<count;i++)parent[i]=i;
                for(auto e:indices){connect(e.i,e.j);connect(e.j,e.k);connect(e.k,e.i);}
                std::vector<float> offsetX(count),sum(count);
                for(U i=0;i<count;i++){offsetX[root(i)]+=rest[i].x;sum[root(i)]++;}
                for(U i=0;i<count;i++){
                    float x=offsetX[root(i)]/sum[root(i)];
                    digit[i]=x< -47.f?4:x< -22.45f?0:x<.54f?1:x<23.36f?2:3;
                }
                // The silhouette of a closed hand is carried by the metacarpal
                // heads and the thumb saddle. Sculpt these in material space,
                // then compute the true surface normals of every flexion pose.
                auto gauss=[](float d,float r){return expf(-(d*d)/(r*r));};
                std::vector<float> offset(count),flexion(count);
                for(U i=0;i<count;i++){
                    auto p=rest[i];
                    float x=p.x,y=p.y,z=p.z;
                    float top=sm(2.f,14.f,y),palm=sm(-5.f,-15.f,y);
                    float skin=0,flex=0;
                    for(int j=0;j<4;j++){
                        float m=std::array<float,4>{-34.1f,-10.8f,12.65f,33.4f}[j];
                        float l=std::array<float,4>{81,85,81,72}[j];
                        float a=std::array<float,4>{42,45,43,35.4f}[j];
                        float b=std::array<float,4>{25,28,26,21}[j];
                        float c=std::array<float,4>{21,22,21,18.4f}[j];
                        float u=x-m,v=z-l;
                        float groove=u+.043f*v-.65f*sinf(z*.117f+j);
                        float ext=x-m*(.39f+.61f*sat((z-4)/l))-.83f*sinf(z*.078f+j*.31f);
                        float strand=gauss(ext,2.78f)-.29f*gauss(ext+4.51f,3.1f);
                        float tendon=sm(-8.f,14.f,z)*sm(2.f,-9.f,v)*strand;
                        float joint=gauss(groove,7.38f)*gauss(v+.7f,6.77f);
                        float saddle=gauss(std::abs(groove)-9.66f,4.47f)*gauss(v+4.01f,12.3f);
                        float dip=gauss(u,6.4f)*(gauss(v-a-.044f*u*u,3.9f)+.7f*gauss(v-a-b,3.12f));
                        skin+=top*(.67f*joint-.33f*saddle+.42f*tendon+.47f*dip);
                        flex+=top*((2.17f-.27f*j)*joint-.61f*saddle+.47f*tendon+.47f*dip);
                        // The head of the proximal phalanx forms a ridge between
                        // a stretched web and a shallower crease on the back.
                        float face=sm(2.f,10.f,y-std::array<float,4>{4.1f,6.3f,4.2f,-.7f}[j]);
                        float first=gauss(v-a-.027f*u*u,1.15f);
                        float second=gauss(v-a-b-.025f*u*u,1.06f);
                        skin-=face*gauss(u,6.68f)*(.33f*first+.24f*second);
                        float plate=std::sqrt((u*u)/34.f+((v-a-b-c+9.5f)*(v-a-b-c+9.5f))/47.f);
                        skin+=face*(.37f*sm(1.2f,.53f,plate)-.128f*gauss(plate-1.11f,.18f));
                        skin+=palm*gauss(u,7.18f)*(.78f*gauss(v+8.f,9.4f)-.61f*gauss(v-7.8f,2.1f));
                    }
                    // First dorsal interosseous, anatomical snuffbox and the
                    // ulnar styloid give the wrist an asymmetric outline.
                    float snuff=gauss(x+28.1f-.059f*z,6.2f)*gauss(z-14.9f,10.1f);
                    float thumb=gauss(x+33.1f+.103f*z,8.22f)*gauss(z-41.f,13.f);
                    float ulna=gauss(x-25.2f,5.74f)*gauss(z-5.7f,6.21f);
                    skin+=top*(-1.43f*snuff+1.31f*thumb+1.71f*ulna);
                    skin-=.79f*gauss(z-28.f,15.2f)*gauss(x+29.f,8.78f)*palm;
                    flex+=top*(-.53f*snuff+1.13f*thumb+.48f*ulna);
                    flex-=gauss(x+54.f,7.66f)*gauss(z-63.f,13.3f)*1.24f;
                    // Keep skin attached to the inner cuff at all wrist angles.
                    offset[i]=skin;
                    flexion[i]=flex;
                }
                std::vector<P> normals(count);
                for(U pose=0;pose<(steps+1)*2;pose++){
                    Pose* v=poses.data()+pose*count;
                    float flex=sm(.13f,.99f,float(pose%(steps+1))/steps);
                    std::fill(normals.begin(),normals.end(),P{});
                    for(U i=0;i<count;i++){
                        P neutral=rest[i];
                        P& p=v[i].position;
                        float bulge=offset[i]+flex*flexion[i];
                        p+=v[i].normal*(bulge*.001f);
                        float wrist=sm(28.f,-6.f,neutral.z);
                        p.x*=1.f-.037f*wrist;
                        p.y*=1.f-.074f*wrist;
                        float curl=sm(31.f,87.f,neutral.z)*sm(-48.f,-33.f,neutral.x);
                        p.z-=.0039f*flex*curl*sm(8.f,40.f,neutral.x);
                        p.y-=.0018f*flex*curl*sm(16.f,39.f,neutral.x);
                        // Fold the thumb firmly over the first two fingers,
                        // retaining the pad and the fold at the thumb web.
                        float lock=sm(.59f,.997f,flex)*sm(-36.f,-56.f,neutral.x);
                        float pad=sm(24.f,58.f,neutral.z)*sm(102.f,69.f,neutral.z);
                        p.x+=lock*(.0029f+.0061f*pad);
                        p.y+=lock*(.0045f*pad+.0021f);
                        p.z+=lock*(.0012f+.0038f*pad);
                    }
                    for(auto face:indices){
                        auto p=v[face.i].position;
                        auto g=cross(v[face.j].position-p,v[face.k].position-p);
                        normals[face.i]+=g;normals[face.j]+=g;normals[face.k]+=g;
                    }
                    for(U i=0;i<count;i++){
                        auto n=norm(normals[i]);
                        if(dot(n,v[i].normal)<0)n=-n;
                        if(dot(n,n)>.4f)v[i].normal=n;
                    }
                }
            }
        };
        static const Cache data;
        U base=v.size();
        P palm=N;
        D=norm(D);N=norm(N-D*dot(D,N));P L=norm(cross(D,N))*(-side);
        auto place=[&](P p){return L*p.x+N*p.y+D*p.z;};
        if(dot(shaft,shaft)<.1f)shaft=D;
        // At full wrist extension, the carpal cross-section must follow the
        // glove opening. Transport the frame under the rolled edge, then
        // transition gradually to the dorsal plane of the hand.
        P cuffLine=norm(lerp(shaft,D,.48f));
        P cuffN=norm(palm-shaft*dot(palm,shaft));
        if(len(cuffN)<.4f)cuffN=norm(cross(shaft,right));
        cuffN=norm(cuffN-cuffLine*dot(cuffN,cuffLine));
        P cuffL=norm(cross(cuffLine,cuffN))*(-side);
        P shaftL=norm(cross(shaft,cuffN))*(-side);
        P shaftN=norm(cross(shaftL,shaft))*(-side);
        float k=sat(closure)*data.steps;
        U below=min(data.steps-1,U(k));
        k-=below;
        auto a=data.poses.data()+below*data.count;
        auto b=a+(data.steps+1)*data.count;
        const auto n=data.count;spread=sat(spread);
        float floorY=-ground-.0008f;
        std::array<float,5> pad={1e3,1e3,1e3,1e3,1e3};
        float catchRight=side>0?window(2080.5f,2093,2176,2222):0.f;
        auto blendPad=[&](U id,const std::array<float,5>& values){
            auto rest=data.rest[id];
            float x=rest.x;
            float split=max(sm(95.f,103.f,rest.z),sm(-51.f,-58.f,x));
            if(split>.9999f)return values[data.digit[id]];
            float a=lerp(values[0],values[1],sm(-26.f,-19.f,x));
            a=lerp(a,values[2],sm(-3.3f,4.4f,x));
            a=lerp(a,values[3],sm(20.1f,26.4f,x));
            return lerp(lerp(a,values[4],sm(-42.f,-55.f,x)),values[data.digit[id]],split);
        };
        for(U i=0;i<n;++i){
            P x=lerp(lerp(a[i].position,a[i+n].position,k),lerp(b[i].position,b[i+n].position,k),spread);
            P nor=lerp(lerp(a[i].normal,a[i+n].normal,k),lerp(b[i].normal,b[i+n].normal,k),spread);
            P p=place(x);
            float join=sm(.029f,-.003f,x.z);
            float under=sm(-.006f,-.031f,x.z);
            auto joint=[&](P p){
                return lerp(cuffL*p.x+cuffN*p.y,shaftL*p.x+shaftN*p.y,under);
            };
            float taper=1.f-.06f*join-.17f*under;
            p=lerp(p,shaft*x.z+joint(x)*taper,join);
            P u=data.rest[i];
            P skinNormal=norm(lerp(place(nor),joint(nor)+cuffLine*nor.z,join)),at=wrist+p;
            if(catchRight>0.f){
                // The index, middle and ring fingers fan across the lip,
                // loading the distal joints in sequence as snow yields.
                float spread=sm(74.f,151.f,u.z);
                float bias=blendPad(i,{-.0129f,-.0042f,.0071f,.0174f,-.014f});
                float rise=blendPad(i,{.0021f,.0038f,.0049f,.0094f,-.0028f});
                spread=lerp(spread,sm(41.f,98.f,u.z),sm(-42.f,-55.f,u.x));
                float crown=sm(84.f,119.f,u.z)*sm(161.f,122.f,u.z);
                at+=catchRight*(L*(bias*spread)+axisY*(rise*(.48f*spread+.52f*crown)));
            }
            if(grip>0){
                int j=data.digit[i];
                float k=sm(8.f,72.f,u.z)*(1-sm(84.f,165.f,u.z));
                // Knuckles rise as the loaded wrist rests against the ice.
                at.y+=grip*(.0127f-.0041f*catchRight)*k*(1.f-.7f*sm(-41.f,-56.f,u.x));
                if(u.z>(j==4?69:103))pad[j]=min(pad[j],at.y-iceHeight(at));
            }
            v.push_back({at,skinNormal,u.x,u.z,55,u.y});
        }
        if(grip>0){
            for(U i=base;i<v.size();i++){
                auto& vertex=v[i];auto& p=vertex.p;
                float w=lerp(sm(89.f,128.f,vertex.v),sm(49.f,81.f,vertex.v),sm(-42.f,-55.f,vertex.u));
                float adjust=std::clamp(floorY-blendPad(i-base,pad),-.051f,.055f)*grip;
                p.y+=w*adjust;
                p.y+=grip*max(0.f,floorY+iceHeight(p)-.0008f-p.y);
            }
        }
        // Refit the normals of a weight-bearing hand after its individual
        // finger pads have settled on the actual ice surface.
        float plant=side>0?window(3024.f,3039.5f,3227.f,3235.f):0.f;
        if(plant>0.f){
            for(U i=base;i<v.size();i++){
                auto& pt=v[i].p;
                float lift=iceHeight(pt)-ground-.0021f-pt.y;
                float pad=max(0.f,.004f-std::abs(lift));
                pt.y+=plant*(max(0.f,lift)+62.5f*pad*pad);
            }
        }
        if(grip>0.f||catchRight>0.f||plant>0.f){
            std::vector<P> normals(n);
            for(auto z:data.indices){
                auto start=v[base+z.i].p;
                auto g=cross(v[base+z.j].p-start,v[base+z.k].p-start);
                normals[z.i]+=g;normals[z.j]+=g;normals[z.k]+=g;
            }
            for(U i=0;i<n;i++){
                auto& N=v[base+i].n;
                auto g=norm(normals[i]);
                if(dot(g,N)<0)g=-g;
                if(dot(g,g)>.6f)N=norm(lerp(N,g,sat(.872f*grip+.67f*catchRight+.861f*plant)));
            }
        }
        for(auto z:data.indices)tri.push_back({base+z.i,base+z.j,base+z.k});
    }

    P joint(P root,P tip,P pole,float a,float b){
        P T=norm(tip-root);float d=max(.03f,len(tip-root));
        P dir=norm(pole-T*dot(pole,T));
        float x=(a*a-b*b+d*d)*.5f/d;
        return root+T*x+dir*sqrtf(max(.000065f,a*a-x*x));
    }
    static float bump(float x,float width){float q=x/width;return expf(-q*q);}
    template<size_t n>
    static P profile(const std::array<std::pair<float,P>,n>& samples,float at){
        if(at<=samples[0].first)return samples[0].second;
        if(at>=samples[n-1].first)return samples[n-1].second;
        size_t i=0;while(i+2<n&&samples[i+1].first<at)i++;
        auto a=samples[i?i-1:0],b=samples[i],c=samples[i+1],d=samples[min(n-1,i+2)];
        float w=c.first-b.first,t=(at-b.first)/w;
        P m=(c.second-a.second)*(w/(c.first-a.first));
        P l=(d.second-b.second)*(w/(d.first-b.first));
        return b.second+(m+((c.second-b.second)*3.f-m*2.f-l+((b.second-c.second)*2.f+m+l)*t)*t)*t;
    }
    // Shoulder centres in the local ribcage frame, with the radius of the
    // corresponding deltoid section. Cloth contact follows the sleeve pose.
    struct Support {P c;float radius;};
    std::array<Support,6> deltoid[2];
    void sleeve(P shoulder,P elbow,P wrist,float side,P handD,P back){
        P u=norm(elbow-shoulder),w=norm(wrist-elbow);
        float span0=len(shoulder-elbow),span1=len(wrist-elbow);
        for(int i=0;i<6;i++){
            float shift=.029f*i;
            P at=shoulder+u*shift-chest;
            auto& s=deltoid[side>0][i];
            s.c={dot(at,right),dot(at,up),dot(at,front)};
            s.radius=.0967f+.0051f*bump(shift-.039f,.03f)-.016f*sm(.054f,.155f,shift);
        }
        float bend=sm(.935f,-.51f,dot(u,w));
        float arc=.033f+.084f*bend;
        P inside=norm(w-u);
        // An oval wrist, two masses of the forearm, olecranon, biceps and deltoid.
        // The lower channels merge flush into the sleeve, without floating rings.
        static constexpr std::array<std::pair<float,P>,22> sizes={{
            {0,{34.4,23.8,0}},{9,{33.9,23.3,0}},{26,{33.7,24.1,0}},{55,{37.4,28.7,0}},
            {80,{41.8,33.9,0}},{112,{47.9,41.6,0}},{148,{52.3,49.8,0}},{181,{57.2,55.1,0}},
            {224,{56.7,59.4,0}},{252,{54.8,58.6,0}},{278,{51.2,53.8,0}},{306,{48.6,51.3,0}},
            {336,{51.,51.4,0}},{375,{56.8,61.9,0}},{421,{66.7,74.6,0}},{469,{70.5,79.,0}},
            {512,{72.7,78.8,0}},{555,{82.7,85.6,0}},{598,{91.5,94.7,0}},
            {642,{91.9,92.7,0}},{683,{77.,74.,0}},{713,{36.,35.,0}}}};
        // Orient the distal cross-section to the hand, then parallel transport it
        // toward the shoulder to avoid material flips on a straightened elbow.
        P normal=norm(back-w*dot(back,w));
        if(len(normal)<.4f)normal=norm(cross(w,right));
        P plane=norm(lerp(w,handD,.48f));
        constexpr int m=76;
        std::vector<float> rows={-5.3f,-3.6f,-2.1f,-.45f,1.2f,2.8f};
        for(int i=0;i<=76;i++)rows.push_back(5.f+1.9575f*i);
        for(int i=1;i<=51;i++)rows.push_back(153.77f+(392.f-153.77f)*i/51);
        for(int i=1;i<=25;i++)rows.push_back(392.f+(713.f-392.f)*i/25);
        rows.push_back(720.f);rows.push_back(721.f);
        U base=v.size();
        for(U i=0;i<rows.size();i++){
            float mm=rows[i],e=max(0.f,mm),s=e*.001f;
            float delta=s<.306f?span1*(1-s/.306f):-span0*((s-.306f)/.346f);
            P center,T;
            if(delta>=arc){center=elbow+w*delta;T=w;}
            else if(delta<=-arc){center=elbow+u*delta;T=u;}
            else{
                float g=.5f+.5f*delta/arc;
                center=elbow-u*(arc*(1-g)*(1-g))+w*(arc*g*g);
                T=norm(lerp(u,w,g));
            }
            if(mm<0)center+=w*mm*.001f;
            T=norm(lerp(T,plane,sm(41.f,0.f,e)));
            P A=norm(normal-T*dot(normal,T)),B=norm(cross(T,A))*(-side);
            normal=A;
            P dims=profile(sizes,e);
            float cap=mm>=721.f?.0001f:mm>=720.f?.43f:i==0?.37f:i==1?.867f:i==2?.987f:i==3?1.018f:1.f;
            float radius=dims.x,depth=dims.y;
            float joint=bump(e-306,42);
            float inner=bump(e-292,45);
            float arm=bump(e-469,71);
            for(int j=0;j<=m;j++){
                float uv=float(j)/m,theta=uv*2*PI;
                float sa=sinf(theta),ca=cosf(theta);
                P radial=norm(B*sa+A*ca);
                float muscle=dot(radial,inside);
                float ulna=bump(1.61f*(1.f-cosf(theta-1.41f)),.61f);
                float bias=1.f+.028f*sinf(theta*3+.0087f*e)*sm(16,142,e)+.015f*cosf(2*theta-.0167f*e);
                // Long flexor and extensor groups wind helically down the forearm.
                float relief=(2.21f*cosf(3*theta-.0079f*e)+1.02f*sinf(5.5f*sa-.011f*e)+1.03f*ulna)*bump(e-192,88);
                relief+=arm*(4.7f*muscle+2.1f*cosf(3*theta+2.4f));
                relief+=joint*(3.2f+15.f*bend)*max(-muscle,0.f)*max(-muscle,0.f);
                relief-=inner*(2.63f+5.f*bend)*max(muscle,0.f);
                relief+=bump(e-302,27)*(1.f+2.f*bend)*sm(.22f,.98f,muscle)*sinf(.448f*e+3.3f*sa);
                // Extensors, the ridge of the ulna and the brachioradialis
                // lie under the compliant textile and continue into the cuff.
                float onBack=sm(-.31f,.84f,ca);
                float tendons=bump(sa+.36f-.00084f*e,.17f)-.61f*bump(sa+.09f-.00041f*e,.143f);
                relief+=onBack*(1.46f*tendons+.79f*bump(sa-.37f,.143f))*bump(e-65.f,61.f);
                relief+=1.72f*bump(sa-.833f,.161f)*sm(-.09f,.66f,ca)*bump(e-12.f,22.f);
                relief+=(3.41f*bump(sa+.79f,.294f)-1.64f*bump(sa+.31f,.18f))*bump(e-154.f,85.f);
                relief+=1.84f*ca*bump(e-118.f,71.f);
                float pressure=sm(.811f,.051f,dot(w,handD));
                float pull=dot(radial,handD-w);
                float diagonal=e+24.f*sa-19.f*ca+8.91f*sinf(2*theta-.48f);
                float flexion=(.56f+pressure*.41f)+.36f*sm(-.337f,.256f,pull);
                relief+=flexion*(1.54f*bump(diagonal-31.f,4.72f)-.87f*bump(diagonal-37.f,3.77f)
                         +.84f*bump(diagonal-47.3f,4.72f))*sm(4.f,18.f,e)*(.42f+.58f*ca*ca);
                float fabric=e+30.f*sa-15.f*ca+13.6f*sinf(2.f*theta-.008f*e);
                float tension=sm(-.41f,.47f,muscle);
                float fold=bump(fabric-189.f,6.49f)-.66f*bump(fabric-199.f,6.6f)
                         +.69f*bump(fabric-213.f,8.96f)-.42f*bump(fabric-227.f,10.4f);
                relief+=fold*(.52f+1.19f*tension)*(.523f+.47f*cosf(theta-.68f));
                relief+=bump(e-271.f,61.f)*tension*(.44f+1.68f*bend)*sinf(.214f*e+4.26f*sa+1.61f*ca);
                // The four swept flutes and fine rolled lip are cut into one piece.
                float r0=48.4f+17.5f*ca-19.8f*sa+6.52f*sa*ca;
                float pitch=15.6f+4.71f*ca-3.25f*sa;
                float ridge=0;
                for(int h=0;h<4;h++){
                    float dr=e-r0-h*pitch;
                    float flow=.77f+.23f*cosf(theta-.37f-.24f*h);
                    ridge+=flow*((2.78f-.195f*h)*bump(dr,3.34f)-.86f*bump(dr+3.81f,2.41f));
                }
                relief+=ridge+1.17f*bump(e-4.9f,1.81f)-.64f*bump(e-8.21f,1.98f);
                // A slanted contour reveals the wrist on the radial side.
                float lip=-.0059f+.00384f*ca-.00317f*sa+.00172f*cosf(3*theta+.31f);
                P offset=w*(lip*sm(67.f,1.f,e));
                P p=center+offset+(B*(sa*radius)+A*(ca*depth))*(bias*.001f*cap)+radial*(relief*.001f*cap);
                v.push_back({p,{},uv,mm*.001f,50,.435f});
            }
        }
        if(f>=1975.f&&f<=2270.f){
            // Compress only the underside of the cuff where it brushes the
            // changing snow surface. Recompute the mesh normals afterwards.
            for(U i=base;i<v.size();i++){
                auto& p=v[i].p;
                float lift=iceHeight(p)-ground+.0006f-p.y;
                float pad=max(0.f,.008f-std::abs(lift));
                p.y+=max(0.f,lift)+31.25f*pad*pad;
            }
        }
        grid(int(rows.size())-1,m,base,true,true);
    }

    void upper(float side){
        bool rt=side>0;P R=right*side;
        float ph=q.phase+(rt?0:PI);
        float alt=sinf(t*2.36f+side)*.033f+sinf(t*4.47f)*.014f;
        P shoulder=chest+R*.226f+up*.009f-front*.018f;
        if(rt)shoulder+=kneel*(axisZ*.126f-axisY*.084f);
        float rise=arm;
        float stride=sinf(ph)*q.walk;
        P wrist=shoulder+R*(.055f+.026f*sinf(1.68f*t+side))+axisY*(-.595f+.044f*stride*stride)+front*(.087f+.168f*stride);
        P pole=R*.44f-front*.68f-axisY*.4f;
        P palmN=R+axisY*.09f;float close=q.fist;
        P handD=-axisY;float splay=.17f,grip=0;
        // Examine the hands in the sunlight. The open palm rotates to expose the knuckles before closing.
        float exam=watch*(rt?1.f:.84f);
        if(exam>0){
            wrist=lerp(wrist, R*(rt?.142f:.205f)+axisZ*.345f-axisY*(rt?.312f:.395f)+axisY*(.021f*sinf(t*3.4f)),exam);
            handD=lerp(handD,norm(axisZ*.705f+axisY*.77f-R*.224f),exam);
            pole=lerp(pole,norm(R*.44f-axisY),exam);
            palmN=lerp(palmN,norm(axisZ*.781f-axisY*.77f+R*lerp(.36f,2.6f,step(978,1014))),exam);
            splay=lerp(splay,.666f+.12f*sinf(3.69f*t+.43f*side),exam);
            close=sat(close+exam*(.028f+.028f*cosf(6.72f*t+side)));
        }
        if(f>1235&&f<1956){
            // Corrections in the initial three bounds.
            float lunge=window(1249,1270,1481,1511);
            float wave=sinf(t*5.5f+side)*.21f+.189f*side*cosf(t*3.2f);
            wrist=lerp(wrist,R*(.34f+.21f*(.5f+.5f*cosf(t*3.55f)))+axisY*(-.505f+wave)+axisZ*(.19f+side*.196f*cosf(t*4.1f)),lunge);
            pole=lerp(pole,R-axisY*.4f-axisZ*.34f,lunge);
            handD=lerp(handD,norm(wrist-shoulder),lunge);
        }
        // Flight. Keep right and left asymmetric, as each arm resists the airflow.
        float air=fly*sm(.12f,.87f,rise);
        if(f>1470&&f<1849)air=max(air,window(1470,1537,1790,1860));
        float drift=window(1771,1845,1912,1933);
        float throttle=window(3395,3440,3498,3529)+window(4390,4444,4521,4582);
        float spread=.26f+side*.012f+.017f*cosf(t*2.83f+side)+.048f*window(1622,1654,1679,1723);
        float bank=sin(q.roll)*.54f+window(4231,4279,4327,4364)*.114f;
        float wave=(.006f+.005f*q.jolt)*sinf(t*24+side*3.f)+(.003f+.009f*sm(1460,1809,f)*(1-step(1870,1930)))*cosf(t*17.39f);
        // Targets in the direction of the gaze during flight; wrists below eye level.
        P target=R*(spread+alt*.54f-throttle*.029f)+axisZ*(.391f+alt*.58f+throttle*.034f)+axisY*(-.149f+.012f*throttle+side*(.021f+bank)+alt+wave-.056f*(1-rise)+.009f*q.pitch);
        float reachChange=window(3260,3339,3353,3396)+window(4190,4243,4266,4304)+window(4700,4770,4811,4851);
        target+=R*(.044f*reachChange)+axisZ*(-.068f*reachChange)+axisY*(-.033f*reachChange);
        target+=side*axisY*(.031f*sinf(t*2.58f+.782f*side)+.035f*window(3400,3443,3454,3473));
        target+=R*.03f*(sinf(t*1.43f)+.37f*cosf(t*2.22f));
        if(air>0){
            wrist=lerp(wrist,target,air);
            pole=lerp(pole,R*.89f-axisY*.331f+front*.06f,air);
            float roll=.036f+.069f*throttle+.173f*sinf(t*2.17f+side*.84f)+side*.43f*sinf(q.roll);
            roll+=.139f*cosf(.92f*t+1.36f*side)-.123f*reachChange-.104f*sm(.1f,.8f,fly);
            palmN=lerp(palmN,axisY*.938f+R*roll+axisZ*.24f,air);
            handD=lerp(handD,axisZ+axisY*(-.143f+side*bank*.19f+.045f*sinf(2.71f*t+side))-R*(.12f+.041f*throttle),air);
        }
        if(drift>0){
            wrist=lerp(wrist,R*(.438f+.126f*sinf(t*4+side))*1.17f+axisY*(.265f*sinf(t*6.6f+side)-.179f)+axisZ*(.178f+.134f*cosf(t*5+side)),drift);
            handD=lerp(handD,norm(wrist-shoulder),drift);
            pole=lerp(pole,R-axisY*.234f,drift);
            palmN=lerp(palmN,norm(R+axisY*sinf(t*3.3f)),drift);
            splay=lerp(splay,.92f,drift);
        }
        float climb=rt?window(1936,1975.8f,2213,2280):window(1946,1976.6f,2248,2332);
        if(climb>0){
            float lifting=rt?window(2080.5f,2093,2103.55f,2106.18f):window(2149,2172,2182,2194);
            float reach=rt?step(2082,2103):step(2138,2187);
            float raise=rt?step(2160,2220):step(2207,2260);
            float Y=-min(.734f,q.y-q.ground)+.043f+.116f*lifting;
            grip=climb*(1.f-lifting)*(1.f-raise)*sm(.863f,.709f,ground);
            P aim=R*(.278f-.128f*reach+.08f*raise)+axisY*Y+axisZ*(.136f+.201f*reach-.193f*raise);
            // The left palm catches first. Both arms sweep aft as the body
            // slides to a stop, with independently loaded elbows and fingers.
            float run=window(1967,1975.8f,1977,2017);
            float judder=window(1976.2f,1978.4f,1989,2016);
            aim+=run*(axisZ*(rt?.115f:.158f)+R*(rt?.047f:.074f));
            aim+=judder*(axisZ*(.018f*sinf(17.29f*t+side))+.014f*R*cosf(13.91f*t+side*.632f));
            // The reaching hand breaks the skyline on the fourth beat. A
            // short wrist extension precedes the weight landing on the pads.
            float catchRight=rt?window(2080.5f,2093,2176,2222):0.f;
            float catchSet=rt?window(2104.8f,2107.36f,2109.5f,2116.5f):0.f;
            aim+=catchRight*(axisZ*(-.169f+.041f*(1-reach))+R*(-.034f-.021f*(1-reach))
                           +axisY*(.0052f-.047f*lifting-.008f*catchSet));
            wrist=lerp(wrist,aim,climb);
            // Keep both elbows off the sloping sides of the skid trench.
            float support=rt?1.f:window(1971.f,1976.f,2012.f,2038.f);
            P guide=lerp(R*.684f+axisY*.87f-axisZ*.97f,
                         R*.49f+axisY*1.217f-axisZ*.85f,support);
            pole=lerp(pole,guide,climb);
            palmN=lerp(palmN,axisY+axisZ*(.078f*grip),climb);
            handD=lerp(handD,axisZ-axisY*(.021f+.31f*lifting+.073f*grip)+R*(-.219f+.045f*lifting+.316f*reach-.108f*run),climb);
            close=lerp(close,.131f+.085f*raise-.057f*(1-reach)-.071f*lifting+.043f*judder*(.56f+.44f*cosf(12.1f*t+side)),climb);
            if(catchRight>0.f){
                float tremble=.019f*sinf(9.19f*t)+.027f*cosf(4.21f*t);
                // Elevate the elbow on the arc about the shoulder-to-wrist
                // axis. The outside of the sleeve clears the bank without
                // passing in front of the spread fingers.
                P d=norm(aim-shoulder);
                P jointX=norm(R-d*dot(R,d)),jointY=norm(cross(d,jointX));
                float angle=.437f+.076f*lifting+.084f*raise;
                pole=norm(lerp(pole,jointX*cosf(angle)+jointY*sinf(angle),catchRight));
                P bearing=axisZ*.922f+R*(.475f-.042f*reach+.021f*lifting);
                bearing+=axisY*(.058f*lifting+.029f-.007f*catchSet+tremble*lifting);
                handD=lerp(handD,norm(bearing),catchRight);
                palmN=lerp(palmN,axisY+R*(.066f-.128f*lifting)+axisZ*.044f,catchRight);
                close=lerp(close,.077f-.039f*grip+.006f*catchSet+.51f*tremble*lifting,catchRight);
            }
            splay=lerp(splay,.99f,climb);
        }
        // The right hand leads through the wall. The left guards the cheek,
        // then opens first as both elbows take the weight on the slope.
        float brace=rt?window(1934,1945,1969,1976.5f):window(1939,1949,1967,1975.8f);
        if(brace>0.f){
            float drive=step(1944,1951),shock=window(1951,1954,1955,1960);
            float release=rt?step(1958,1971.5f):step(1956,1968.5f);
            float recoil=window(1970,1974,1975,1977);
            P reach;
            if(rt){
                reach=R*(.242f-.136f*drive+.066f*shock+.093f*release);
                reach+=axisY*(-.257f+.088f*drive-.043f*shock-.241f*release-.101f*recoil);
                reach+=axisZ*(.214f+.174f*drive-.059f*shock-.139f*release);
            }else{
                reach=R*(.239f-.067f*drive-.032f*shock+.124f*release);
                reach+=axisY*(-.311f+.154f*drive+.029f*shock-.203f*release-.06f*recoil);
                reach+=axisZ*(.163f+.079f*drive-.037f*shock+.042f*release);
            }
            P dorsal=rt?axisY+R*.36f+axisZ*.34f:R*.354f+axisY*.124f-axisZ*.884f;
            P direction=rt?axisZ-axisY*.31f-R*.077f:axisZ*.296f+axisY*.838f-R*.342f;
            wrist=lerp(wrist,reach,brace);
            pole=lerp(pole,norm(R*.83f-axisY*(.47f-.97f*release)-axisZ*.345f),brace);
            handD=lerp(handD,norm(lerp(direction,axisZ-axisY*.394f+R*.116f,release)),brace);
            palmN=lerp(palmN,norm(lerp(dorsal,axisY+axisZ*.226f,release)),brace);
            close=lerp(close,lerp(rt?.994f:.116f+.125f*shock,.064f,release),brace);
            splay=lerp(splay,lerp(rt?.2f:.88f,.98f,release),brace);
        }
        if(kneel>0){
            float press=step(2988,3040);
            if(rt){
                float d=q.y-q.ground;
                float Y=-(min(.795f,d)-.0891f)+.248f*(1-press);
                // Rest the four metacarpal heads against the ledge. Keep the
                // forearm stacked above the wrist as the chest shifts forward.
                close=lerp(close,1.f,window(3001.f,3034.f,3227.f,3236.f));
                float settle=step(3005.f,3037.f)*(1-step(3227,3236));
                float push=window(3031.f,3040.f,3050.f,3073.f);
                P plant=R*.154f+axisZ*.311f;
                Y+=settle*(iceHeight(plant)-.0069f+.0014f*cosf(2.47f*t)-.0011f*push);
                wrist=lerp(wrist,R*(.225f-.071f*press)+axisY*Y+axisZ*(.139f+.172f*press),kneel);
                // Lead with the little finger edge, then roll the elbow over
                // the closed fist until the knuckles form a line on the ice.
                float turn=step(2976,3036)*(1-step(3227.f,3245.f));
                float angle=.286f+1.174f*turn;
                palmN=lerp(palmN,R*cosf(angle)-axisZ*sinf(angle),kneel);
                handD=lerp(handD,-axisY+axisZ*(.16f-.285f*turn)+R*(.093f*turn),kneel);
                pole=lerp(pole,R*1.361f+axisZ*.322f+axisY*.508f,kneel);
            }else{
                wrist=lerp(wrist,R*.361f-axisZ*.547f-axisY*.277f,kneel);
                palmN=lerp(palmN,R,kneel);handD=lerp(handD,-axisZ-.24f*axisY,kneel);
                pole=lerp(pole,axisY*.91f-axisZ+.44f*R,kneel);
            }
        }
        if(q.open>0){
            P aim=R*.8f+axisY*(.22f-.31f*step(4615,4654))+.045f*axisZ;
            wrist=lerp(wrist,aim,q.open);pole=lerp(pole,-axisY-axisZ*.72f,q.open);
            palmN=lerp(palmN,-axisZ,q.open);handD=lerp(handD,R+axisY*.5f,q.open);splay=lerp(splay,.81f,q.open);
        }
        if(f>1948&&f<2360){
            float touch=window(1973.5f,1976.55f,2290,2335);
            float relief=iceHeight(wrist);
            wrist.y+=touch*relief;
            wrist.y+=touch*max(0.f,relief-ground+.041f+max(0.f,-handD.y-.11f)*.113f-wrist.y);
        }
        float span=len(wrist-shoulder);
        if(span>.647f)wrist=shoulder+norm(wrist-shoulder)*.647f;
        P elbow=joint(shoulder,wrist,pole,.346f,.306f);
        P dir=norm(lerp(norm(wrist-elbow),norm(handD),.78f+.21f*max(climb,kneel)));
        sleeve(shoulder,elbow,wrist,side,dir,norm(palmN));
        hand(wrist,dir,norm(palmN),side,close,splay,norm(wrist-elbow),grip);
    }


    void lower(float side){
        bool rt=side>0;P R=right*side;
        P top=hip+R*.09f;
        float phase=q.phase+(rt?0:PI);
        float ph=remainderf(phase,2.f*PI);
        // A planted foot travels backwards in actor space at exactly the camera's
        // walking speed. Lift and heel roll only occur during the return stroke.
        constexpr float contact=1.36f,stride=.746f/PI;
        float advance=-stride*ph,liftFoot=0,toeAngle=0;
        if(fabsf(ph)>contact){
            float length=2*(PI-contact);
            float u=((ph<0?ph+2*PI:ph)-contact)/length;
            advance=lerp(-stride*contact,stride*contact,sm(0.f,1.f,u))-stride*length*u*(1-u)*(1-2*u);
            float a=sinf(PI*u);
            liftFoot=.119f*a*a*q.walk;
            toeAngle=-.273f*a*sinf(2*PI*u)*q.walk;
        }
        float spring=window(1242,1258,1514,1540);
        float anchor=min(ground,1.807f);
        anchor=lerp(anchor,min(ground,1.784f-.981f*q.squat),spring);
        P ankle=R*.15f+axisY*(-anchor+.104f+liftFoot)+axisZ*(-.113f+advance*q.walk+.074f*side*(1-q.walk)-spring*.117f*q.squat);
        P pole=norm(axisZ*.96f+.214f*R);
        float kneeDraw=window(1248,1272,1483,1502)*(.51f+.25f*sinf(t*4.62f+side));
        float bound=window(1269,1281,1306,1319)+window(1322,1336,1361,1377)+window(1379,1396,1449,1468);
        float flight=max(max(fly,bound),window(1873,1915,1967.5f,1978.5f));
        if(flight>0){
            P goal=top-up*(.949f-.14f*kneeDraw)+R*(.035f+.039f*kneeDraw)+axisY*(.038f*side+.022f*sinf(t*2.77f+side))+front*.076f;
            ankle=lerp(ankle,goal,flight);
            toeAngle=lerp(toeAngle,-(1.265f+tilt),flight);
            pole=lerp(pole,front+R*.211f,flight);
        }
        if(kneel>0){
            ankle=lerp(ankle,R*(rt?.159f:.242f)+axisY*(-min(ground,.915f)+(rt?.087f:.104f))+axisZ*(rt?-1.09f:-.095f),kneel);
            pole=lerp(pole,rt?norm(-axisY+axisZ*.13f+R*.11f):norm(axisZ+R*.42f+axisY*.635f),kneel);
            toeAngle=lerp(toeAngle,rt?-2.644f:0.f,kneel);
        }
        if(crash>0){
            ankle=lerp(ankle,R*.238f+axisY*(-min(ground,.945f)+.083f)+axisZ*(rt?-1.39f:-1.22f),crash);
            toeAngle=lerp(toeAngle,-2.81f,crash);
            pole=lerp(pole,axisZ-axisY*.3f+R*.47f,crash);
        }
        if(f>1948&&f<3239)ankle.y+=iceHeight(ankle)*window(1973,1977,3230,3238);
        P toe=norm(axisZ*cosf(toeAngle)+axisY*sinf(toeAngle)+R*(.132f-.077f*flight));
        P shoeUp=norm(cross(toe,right));
        if(q.scene==0&&ground<2.06f){
            // Plant the actual heel or toe, including on the sloped crash site.
            float clearance=0.f;
            for(auto dims:std::array<P,7>{{{-.06f,-.003f,-.099f},{-.032f,.012f,-.104f},{.0f,.031f,-.104f},
                {.09f,-.012f,-.098f},{.16f,-.026f,-.104f},{.204f,-.034f,-.096f},{.23f,-.049f,-.084f}}}){
                P pt=ankle+toe*dims.x+shoeUp*(shoeUp.y>0?dims.z:dims.y);
                clearance=max(clearance,iceHeight(pt)-ground-pt.y-.0009f);
            }
            ankle.y+=clearance;
        }
        float length=len(ankle-top);
        if(length>1.006f)ankle=top+norm(ankle-top)*1.006f;
        P knee=joint(top,ankle,pole,.501f,.51f);
        if(kneel+crash>.01f)knee.y=max(.082f+iceHeight(knee)-ground,knee.y);
        P femur=norm(knee-top),shin=norm(ankle-knee);
        float bend=sm(.947f,-.62f,dot(femur,shin));
        float arc=.046f+.123f*bend;
        float s1=len(knee-top),s2=len(ankle-knee);
        static constexpr std::array<std::pair<float,P>,23> sizes={{
            {-104,{.05,.05,0}},{-83,{61,54,0}},{-50,{88,94,0}},{0,{98,114,0}},
            {56,{106,126,0}},{127,{107,118,0}},{220,{98,111,0}},{308,{85,101,0}},
            {375,{75,87,0}},{438,{65,72,0}},{477,{62,66,0}},{505,{61,65,0}},
            {545,{59,61,0}},{583,{62,68,0}},{617,{65,74,0}},{677,{63,73,0}},
            {743,{57,67,0}},{807,{49,56,0}},{911,{41,41,0}},{978,{42,42,0}},
            {1012,{43,44,0}},{1047,{36,33,0}},{1064,{.05,.05,0}}}};
        // A continuous patella and calf, with a scalloped raised boot top.
        std::vector<float> rows;
        for(int k=0;k<=38;k++)rows.push_back(lerp(-104.f,594.f,k/38.f));
        for(float z:{600.f,604.f,608.f,610.f,613.f,616.f,620.f,626.f,634.f})rows.push_back(z);
        for(int k=1;k<=22;k++)rows.push_back(lerp(634.f,1064.f,k/22.f));
        constexpr int m=36;
        P rightAxis=right;
        U base=v.size();
        for(float e:rows){
            float delta=e<501.f?s1*(e/501.f-1.f):s2*((e-501.f)/510.f);
            P center,T;
            if(delta<=-arc){center=knee+femur*delta;T=femur;}
            else if(delta>=arc){center=knee+shin*delta;T=shin;}
            else{
                float k=.5f+.5f*delta/arc;
                center=knee-femur*(arc*(1-k)*(1-k))+shin*(arc*k*k);
                T=norm(lerp(femur,shin,k));
            }
            P A=norm(rightAxis-T*dot(T,rightAxis)),B=norm(cross(T,A));
            rightAxis=A;
            P r=profile(sizes,e);
            for(int j=0;j<=m;j++){
                float u=j/float(m),a=2*PI*u;
                float sa=sinf(a),ca=cosf(a);
                P rad=A*sa+B*ca;
                float outer=max(0.f,dot(rad,norm(femur-shin)));
                float q=1.f+.047f*cosf(3*a+.006f*e)*bump(e-281,194)+.026f*sinf(3*a-.013f*e)*bump(e-694,164);
                float kneeCap=bump(e-497,54)*(8.4f+19.f*bend)*outer*outer;
                float seam=2.9f*bump(e-613,4.3f)+1.6f*bump(e-624,3.6f);
                float scallop=-(24.f*ca+16.f*max(0.f,ca)*max(0.f,ca))*bump(e-613,111);
                float pad=3.3f*max(0.f,ca)*bump(e-415,64);
                P point=center+(A*(r.x*sa)+B*(r.y*ca))*(q*.001f)+rad*((kneeCap+seam+pad)*.001f)+T*(scallop*.001f);
                bool boot=e>=608.f;
                v.push_back({point,{},u,e*.001f,boot?52.f:50.f,boot?.62f:.213f});
            }
        }
        grid(int(rows.size())-1,m,base,true,true);
        // The shoe frame rotates continuously through plantar extension. A flat sole,
        // toe spring, ankle counter and soft instep share the same closed surface.
        P A=norm(right-toe*dot(right,toe)),B=shoeUp;
        static constexpr std::array<std::pair<float,P>,16> shoe={{
            {-76,{.05f,-.05f,-.05f}},{-72,{19,-22,-76}},{-65,{34,-8,-94}},{-56,{41,8,-101}},
            {-37,{44,20,-104}},{0,{46,31,-104}},{31,{47,21,-101}},{67,{47,3,-98}},
            {97,{51,-14,-100}},{127,{55,-23,-104}},{156,{54,-26,-104}},{181,{51,-29,-101}},
            {202,{46,-34,-96}},{218,{36,-40,-91}},{229,{21,-49,-84}},{234,{.05f,-67,-67}}}};
        base=v.size();
        for(U i=0;i<shoe.size();i++){
            auto [dist,r]=shoe[i];
            float toeOffset=-side*6.7f*sm(128.f,226.f,dist);
            float middle=.5f*(r.z+r.y),height=.5f*(r.y-r.z);
            if(i==0)middle=-54.f;
            for(int j=0;j<=m;j++){
                float u=j/float(m),a=2.f*PI*u;
                float x=sgnPow(sinf(a),.747f),y=sgnPow(cosf(a),.585f);
                float top=middle+y*height;
                P p=ankle+(toe*dist+A*(x*r.x+toeOffset)+B*top)*.001f;
                v.push_back({p,{},u,dist*.001f,52,.31f+.137f*y});
            }
        }
        grid(int(shoe.size())-1,m,base,true,true);
    }

    // Cross sections share a fixed transverse frame, so pectoral curvature does not
    // scramble the emblem's UVs as the shoulder line tilts forward into flight.
    static P thorax(float h){
        // Transverse, sternum and back radii in millimetres.
        static constexpr std::array<std::pair<float,P>,24> forms={{
            {-732,{1,1,1}},{-716,{61,62,61}},{-688,{128,109,95}},{-620,{181,125,124}},
            {-572,{179,129,125}},{-506,{164,122,122}},{-451,{151,117,113}},{-396,{151,122,114}},
            {-338,{164,133,120}},{-287,{181,155,125}},{-247,{194,173,134}},{-212,{199,207,138}},
            {-168,{209,251,143}},{-131,{219,277,145}},{-86,{229,215,148}},{-45,{239,162,148}},
            {-16,{244,134,145}},{5,{246,113,140}},{29,{238,93,134}},{50,{221,78,119}},
            {65,{203,48,104}},{74,{175,21,87}},{80,{126,6,55}},{83,{2,1,2}}}};
        return profile(forms,1000*h)*.001f;
    }
    float plateFlex=0.f;
    float pec(P dims,float h,float x)const{
        // The upper ribcage rounds into the shoulder line while bending forward.
        // As the spine becomes horizontal the sternum straightens and the crest
        // lies flush on its underside, entirely hidden from above.
        float turn=plateFlex*sm(.042f,-.027f,h)*sm(-.325f,-.247f,h);
        dims.y=lerp(dims.y,.148f+.015f*bump(h+.139f,.122f),turn);
        float a=std::abs(x);
        float t=sgnPow(x/dims.x,1.f/.883f);
        float depth=dims.y*powf(max(0.f,1-t*t),.4415f);
        float flat=dims.y*powf(max(0.f,1.f-powf(a/dims.x,3.86f)),1.f/3.86f);
        depth=lerp(depth,flat,.86f*sm(-.237f,-.148f,h)*sm(.078f,.019f,h));
        float detail=(.0024f*bump(a-.083f,.061f)-.0027f*bump(a,.017f))*bump(h+.112f,.108f);
        detail-=.0053f*bump(h+.206f-.41f*max(0.f,a-.044f),.012f)*bump(a-.089f,.059f);
        detail+=.0055f*bump(a-.042f,.031f)*bump(h+.324f,.103f)*(.38f+.61f*sinf(83*h-.44f));
        return depth+detail*sm(.015f,.082f,depth);
    }
    void jersey(){
        plateFlex=max(sm(.121f,.451f,tilt),max(fly,crash));
        auto at=[&](float h,float z){return chest+up*h+front*z;};
        constexpr int n=82,m=120;
        U start=v.size();
        for(int i=0;i<=n;i++){
            float h=lerp(.083f,-.732f,powf(i/float(n),1.29f));
            P dims=thorax(h);
            for(int j=0;j<=m;j++){
                float u=j/float(m),a=2.f*PI*u;
                float x=dims.x*sgnPow(sinf(a),.883f);
                float z=cosf(a)>0.f?pec(dims,h,x):-dims.z*sgnPow(-cosf(a),.883f);
                v.push_back({at(h,z)+right*x,{},x,.72f*(.083f-h)+.678f*z,50,.124f});
            }
        }
        grid(n,m,start,true,true);
        U cap=v.size();
        v.push_back({at(.0832f,0),up,0.f,0.f,50,.124f});
        for(U i=0;i<m;i++)tri.push_back({cap,start+i,start+i+1});
        // Inlaid crest. Undeformed positions, cast-metal relief and signed distances
        // to the gold recesses are baked from the user's two suit references.
        struct Relief{float u,v,h,d;};
        struct Cache{
            U n=0,m=0;std::vector<Relief> p;
            Cache(){
                std::ifstream inp("assets/wardrobe/crest.bin",std::ios::binary);
                inp.read(reinterpret_cast<char*>(&n),sizeof(U));inp.read(reinterpret_cast<char*>(&m),sizeof(U));
                if(!inp||!n||!m||n>128||m>192)throw std::runtime_error("Run python3 src/wardrobe.py before rendering");
                p.resize((n+1)*(m+1));
                inp.read(reinterpret_cast<char*>(p.data()),p.size()*sizeof(Relief));
                if(!inp)throw std::runtime_error("Truncated crest cache");
            }
        };
        static const Cache crest;
        U base=v.size();
        for(U i=0;i<=crest.n;i++){
            float t=crest.p[i*(crest.m+1)].v;
            float h=lerp(.030f-.144f*(1.09f*t-.09f*t*t),-.037f-.181f*t,plateFlex);
            P dims=thorax(h);
            float bend=lerp(.683f,.052f,sm(.045f,.944f,t));
            for(U j=0;j<=crest.m;j++){
                auto g=crest.p[i*(crest.m+1)+j];
                float x=(.5f-g.u)*.287f*lerp(.905f,1.f,sm(0,.27f,t));
                float z=pec(dims,h,x);
                // The red casting stands proud of a recessed brass field. A
                // rolled reveal separates the raised lip from the stamped mesh.
                float rise=.66f*bump(g.d+5.7f,5.26f)-.29f*bump(g.d-2.4f,3.01f);
                float scale=.00062f+.001f*(g.h+rise);
                scale+=.00056f*bump(g.u-.516f,.25f)*bump(g.v-.498f,.41f)*sm(4.f,-2.f,g.d);
                P p=at(h+scale*bend,z+scale*(1.f-.28f*bend))+right*x;
                v.push_back({p,{},g.u,g.v,59,g.d});
            }
        }
        grid(crest.n,crest.m,base);
        // A narrow continuous rolled metal rim follows the real silhouette
        // of the shield. Its bevel catches light even at the wearer's angle.
        std::vector<U> perimeter;
        for(U j=0;j<=crest.m;j++)perimeter.push_back(base+j);
        for(U i=1;i<crest.n;i++)perimeter.push_back(base+i*(crest.m+1)+crest.m);
        for(U i=crest.n;i>=1;i--)perimeter.push_back(base+i*(crest.m+1));
        U lip=v.size(),count=perimeter.size();
        float arc=0;
        for(U i=0;i<=count;i++){
            V q=v[perimeter[i%count]];
            auto prev=v[perimeter[(i+count-1)%count]],next=v[perimeter[(i+1)%count]];
            P T=norm(norm(q.p-prev.p)+norm(next.p-q.p));
            P N=norm(lerp(q.n,up*.504f+front,.396f));
            P B=norm(cross(N,T));
            if(dot(B,v[base+(crest.m+1)*(crest.n/2)+crest.m/2].p-q.p)<0)B=-B;
            N=norm(N-T*dot(N,T));
            float radius=.00131f*(.66f+.34f*sm(1.f,.923f,q.v));
            if(i>0)arc+=len(q.p-prev.p);
            for(int k=0;k<=12;k++){
                float theta=k*(2.f*PI/12.f);
                P radial=N*cosf(theta)+B*sinf(theta);
                P a=q.p+B*(radius*.318f)-N*.00019f+radial*radius;
                v.push_back({a,radial,arc,k/12.f,58,.5f});
            }
        }
        grid(count,12,lip,false);
        auto edge=[&](U first,int count,int stride){
            U k=v.size();
            for(int i=0;i<=count;i++){
                auto top=v[first+i*stride];
                V below=top;
                below.p=below.p-front*.0066f-up*.0025f;
                below.aux=-38;top.aux=-38;
                v.push_back(top);v.push_back(below);
            }
            grid(count,1,k);
        };
        edge(base,crest.m,1);
        edge(base,crest.n,crest.m+1);
        edge(base+crest.m,crest.n,crest.m+1);
        edge(base+crest.n*(crest.m+1),crest.m,1);
        // A small low-lustre metal buckle, seated into the abdominal panel.
        P belt=at(-.482f,.12f);
        ball(belt,right*.042f,up*.026f,front*.009f,57,.65,10,20);
        for(float side:{-1.f,1.f})for(int j=0;j<3;j++){
            std::vector<Ring> r;
            for(int i=0;i<=26;i++){
                float g=i/26.f;
                float h=-.49f+.16f*g*g+.0106f*j;
                P dims=thorax(h);
                float x=side*(.037f+(dims.x-.042f)*sinf(1.47f*g));
                P p=at(h,pec(dims,h,x)+.0011f)+right*x;
                r.push_back({p,.0041f,.0032f});
            }
            shell(r,up,51,.53,7);
        }
    }

    void cloth(){
        // A single continuous cut of fabric runs from the rolled collar, over the
        // deltoids and down the back. The first trailing row shares its vertices
        // with the yoke. The actor never has a separate neck cap.
        constexpr int m=152,yoke=29,trail=99;
        U base=v.size();
        float wind=sat(q.drag),lift=sm(.1f,.89f,fly);
        float action=sm(.04f,.8f,arm)*max(fly,window(1467,1520,1814,1880));
        float gatherBack=sm(.25f,.98f,action);
        float crosswind=.016f*sinf(t*2.48f)+.011f*cosf(t*5.33f)+.041f*sinf(q.roll);
        float rootOffset=crosswind*gatherBack;
        static constexpr std::array<std::pair<float,P>,10> top={{
            {0,{.041f,.082f,0}},{.045f,{.048f,.091f,0}},{.105f,{.059f,.087f,0}},
            {.216f,{.084f,.066f,0}},{.345f,{.101f,.033f,0}},{.484f,{.106f,-.016f,0}},
            {.61f,{.101f,-.069f,0}},{.774f,{.087f,-.122f,0}},{.914f,{.064f,-.153f,0}},
            {1,{.043f,-.165f,0}}}};
        auto pinDelta=[&](float x){return (axisZ*.126f-axisY*.084f)*(kneel*sm(.086f,.229f,x));};
        auto pleat=[&](float w,float r){
            float x=std::abs(w);
            // Gather three loose fans at each shoulder. The diagonal break
            // and uneven spacing follow the load between the collar and pin.
            float gather=sm(.118f,.595f,x);
            float a=15.983f*w+.92f*sinf(6.57f*w+.41f*r-.34f)
                   +1.15f*sinf(3.64f*w-1.79f*r)+1.173f*r+2.11f*r*w;
            float b=.794f*sinf(a)+.201f*cosf(1.86f*a+.45f)
                   +.109f*sinf(10.37f*w+4.12f*r+.381f);
            return (.26f+.74f*gather)*b;
        };
        for(int j=0;j<=yoke;j++){
            float r=j/float(yoke);
            P form=profile(top,r);
            for(int i=0;i<=m;i++){
                float u=i/float(m),w=u*2-1;
                float width=lerp(.221f,.235f,sm(.07f,.694f,r))
                    +.010f*sm(.72f,1.f,r)-action*.092f*sm(.871f,.500f,r)
                    -(.053f+.013f*lift)*gatherBack*sm(.500f,.871f,r);
                float x=width*w+rootOffset*sm(.47f,1.f,r),ax=std::abs(x);
                float outer=sm(.129f,.224f,ax);
                float center=sm(.172f,.077f,ax);
                float startH=.041f;
                float support=pec(thorax(startH),startH,x);
                float shoulder=sqrtf(max(0.f,.094f*.094f-(ax-.226f)*(ax-.226f)-.031f*.031f))-.016f;
                support=max(shoulder,support);
                float leading=sm(.315f,.0f,r);
                float h=form.x+.006f*outer*sinf(PI*r);
                float z=form.y+(support-.086f)*leading;
                float inset=lerp(center,sm(.159f,.024f,ax),gatherBack*.893f);
                h=lerp(h,.077f+.0161f*sinf(PI*r)-.034f*r*r-.021f*gatherBack*(1-r),inset);
                z=lerp(z,.004f-.169f*r-.069f*gatherBack*(1-r),inset);
                float theta=r*PI;
                float folds=pleat(w,r)*(.0043f+.00075f*wind+.0019f*lift)*sm(0.f,.19f,r);
                folds+=lift*.00176f*sm(.12f,.45f,r)*sinf(18.21f*w-4.9f*r+.73f*sinf(9.88f*w+2.63f*r));
                folds+=.00186f*cosf(9.27f*w-4.6f*r+.41f)*sm(.04f,.35f,r);
                h+=folds*sinf(theta);
                z+=folds*cosf(theta);
                h+=.0037f*sinf(PI*r)*sin(PI*w);
                float surge=.013f*sm(.491f,1.f,r)*gatherBack;
                z-=surge*(.79f+.67f*cosf(6.77f*w+3.17f*t)+.39f*sinf(4.73f*w-4.8f*t));
                h+=surge*.522f*cosf(4.89f*w+2.36f*t);
                // Draw the turned edge back down into the collar. No floating lip.
                z-=.009f*sm(.061f,.0f,r);
                // Invert the chest profile near the neckline. All leading vertices
                // lie against the same continuous clavicle surface as the suit.
                if(r<.831f&&(r<.28f||h<.089f||ax>.12f)){
                    float lo=0,hi=.0832f;
                    for(int k=0;k<9;k++){
                        float mid=(lo+hi)*.5f;
                        P section=thorax(mid);
                        float dx=ax/section.x;
                        float reach=z>=0?pec(section,mid,x):section.z*powf(max(0.f,1.f-powf(dx,2.f/.883f)),.4415f);
                        if(dx<1.f&&reach>=fabsf(z))lo=mid;else hi=mid;
                    }
                    float cap=.009f+sqrtf(max(0.f,.096f*.096f-(ax-.226f)*(ax-.226f)-(z+.018f)*(z+.018f)));
                    float roof=max(lo,cap*sm(.92f,.36f,action));
                    float entry=roof-.002f;
                    float guard=roof+.0038f;
                    float blend=max(.0f,.004f-fabsf(h-guard));
                    h=lerp(entry,max(h,guard)+blend*blend*62.5f,sm(.0f,.071f,r));
                }
                P pin=pinDelta(x)*sm(.86f,.25f,r);
                if(ax>.086f&&r<.984f){
                    P test={x+dot(pin,right),h+dot(pin,up),z+dot(pin,front)};
                    float cap=test.y;
                    for(auto& s:deltoid[x>0]){
                        float dx=test.x-s.c.x,dz=test.z-s.c.z;
                        float d=s.radius*s.radius-dx*dx-dz*dz;
                        if(d>0){
                            float rim=sm(.0f,.0016f,d);
                            float top=s.c.y+sqrtf(d)+.00471f;
                            cap=max(cap,lerp(test.y,min(.139f,top),rim));
                        }
                    }
                    float influence=sm(.0f,.084f,r)*sm(.984f,.78f,r)*sm(.086f,.129f,ax);
                    h+=(cap-test.y)*influence;
                }
                if(lift>0.f){
                    // Shoulder anchors tension the cloth along two separate
                    // bias lines. The diagonals drift with the changing load.
                    float seam=sm(.009f,.174f,r)*sm(1.092f,.771f,r)*lift;
                    float load=sin(3.32f*t-.65f*r);
                    float draw=3.64f*r+1.47f*w+1.07f*load;
                    float bias=.0033f*sinf(5.71f*w-draw)+.0027f*sinf(11.47f*w-1.67f*draw);
                    float flutes=.00381f*sinf(16.179f*w-4.49f*r+1.07f*sinf(6.3f*w+2.1f*r));
                    h+=seam*(.0086f+bias+.96f*flutes);
                    z-=seam*(.013f+.007f*load*w+.62f*bias+flutes);
                    x+=seam*(.0127f*load-.006f*w+.0067f*sinf(draw));
                }
                P point=chest+right*x+up*h+front*z+pin;
                v.push_back({point,{},u,.139f*r,53,.64f});
            }
        }
        float air=sm(.14f,.91f,wind);
        float alpha=max(.164f+.653f*wind,tilt+.125f+.135f*wind);
        alpha=lerp(alpha,1.418f,crash);
        alpha=lerp(alpha,1.613f+.011f*wind,fly);
        float length=lerp(1.602f,1.846f,lift);
        // Let the gathered tail of the cloth unfold over several frames.
        float release=window(1269.f,1269.5f,1270.f,1278.f);
        float floorDistance=min(ground,1.091f+.092f*max(0.f,f-1269.f));
        floorDistance=lerp(ground,floorDistance,release);
        P dir=-axisY*cosf(alpha)-axisZ*sinf(alpha),rise=axisY*sinf(alpha)-axisZ*cosf(alpha);
        // Advect two wavelengths down the free cloth. Their amplitudes are driven
        // by drag and acceleration, while their phase is continuous across edits.
        for(int j=1;j<=trail;j++){
            float s=j/float(trail);
            float ramp=sm(0.f,.193f,s);
            // Relax the collar gathers before the body of the cape opens.
            // Otherwise the same pin displacement would repeat to the hem.
            float relax=sm(.008f,.239f,s)*(.66f+.29f*lift);
            P anchor=v[base+yoke*(m+1)+m/2].p;
            float gust=t-.31f*s;
            float curl=lift*sm(.037f,.515f,s);
            float arc=.51f*sinf(4.275f*gust)+.39f*cosf(3.146f*gust-.8f)
                     +.17f*sinf(6.917f*gust+1.846f);
            float vortex=.57f*cosf(4.111f*gust)+.41f*sinf(2.97f*gust+1.412f);
            float clock=t-s*1.14f,fast=t-s*.227f;
            float lag=lerp(.07f,.178f,wind)*s;
            float swirl=(.118f+.086f*sinf(2.18f*clock)+.039f*sinf(4.33f*clock))*(1-lift);
            swirl+=lift*(.151f*cosf(3.47f*fast)+.104f*sinf(5.68f*fast)+.316f*q.roll);
            float rootWidth=.245f-(.053f+.013f*lift)*gatherBack;
            float width=rootWidth+lerp(.442f,.302f,lift)*powf(s,.766f)+lerp(.092f,.091f,lift)*s*s;
            width+=s*(.043f*cosf(4.75f*fast)+.027f*sinf(5.72f*clock));
            float flow=s*length;
            // Long bias-cut folds spread out from the two shoulder pins.
            float snap=t-.45f*s;
            float bank=.578f*sinf(3.24f*snap-.61f)+.342f*cosf(4.61f*snap+.41f)+.087f*sinf(6.71f*snap);
            float split=sm(.072f,.568f,s);
            float rel=sm(.011f,.241f,s);
            float bias=sinf(2.69f*t-3.66f*s)+.52f*sinf(4.69f*t-2.51f*s);
            width-=lift*.045f*sm(.036f,.85f,s);
            float amplitude=(.016f+.022f*s+.006f*wind)*ramp*(1-.36f*lift);
            float billow=(.038f+.041f*air-.021f*lift)*s*sinf(4.92f*clock-.691f);
            float hem=sm(.78f,1.f,s);
            for(int i=0;i<=m;i++){
                float u=i/float(m),w=2*u-1;
                P pinned=v[base+yoke*(m+1)+i].p;
                pinned=lerp(pinned,anchor+right*(rootWidth*w),relax);
                float side=w*w;
                float weave=w+.029f*s*sinf(6.15f*w+4.447f*fast)+.045f*s*cosf(3.57f*w-6.11f*s+3.5f*clock);
                float longFold=(.721f-.47f*s)*pleat(weave,1.f+s*2.61f)*amplitude;
                float a=9.337f*weave+2.14f*sinf(3.2f*weave+1.113f*s)+1.725f*s+.81f*sinf(clock*1.176f);
                longFold+=ramp*(.015f+.034f*s)*(1-.36f*lift)*(sinf(a)+.19f*cosf(2.04f*a-1.17f*s));
                float flap=s*(.042f+.046f*wind)*sinf(5.447f*w+3.92f*clock-.365f);
                flap+=s*(.037f+.034f*air)*sinf(5.264f*fast-3.73f*w+1.47f*sinf(4.63f*w+.529f));
                flap+=lag*side*(.28f+.39f*wind)*cosf(9.19f*fast+3.76f*w);
                flap+=wind*(.009f+.013f*hem)*sinf(18.7f*fast-5.67f*w)*ramp;
                flap+=hem*(.011f+.016f*air)*sinf(10.44f*fast+12.64f*w);
                float liftOff=(.047f+.035f*wind-.029f*lift)*sinf(PI*s)*(.87f+.16f*cosf(w*5.1f+fast*5.84f));
                float ribbon=lift*sm(.0f,.223f,s)*(.043f*sinf(4.88f*w+3.02f*t-7.955f*s)+.054f*w*cosf(4.31f*t+1.38f*w-8.91f*s));
                ribbon+=lift*sm(.04f,.53f,s)*.071f*sinf(3.27f*w-3.75f*t+5.11f*s+.64f);
                // Asymmetric transverse load when the tail rolls through the
                // wake. The travelling pressure front runs across the bias.
                float braid=6.51f*s-4.03f*t+3.73f*w+.88f*w*w;
                float eddy=curl*(.038f*sinf(braid)+.016f*sinf(1.721f*braid+.49f)
                                 +.010f*side*sinf(7.13f*t-13.7f*s-4.47f*w));
                float wave=longFold+billow+flap+liftOff+ribbon+eddy;
                // The silk can flex in the wake, but sharp cusps cannot carry
                // pressure. Limit their vertical displacement at speed.
                float envelope=.081f+.162f*s;
                wave=lerp(wave,envelope*tanhf(wave/envelope),lift*.87f);
                wave+=lift*sm(0.f,.33f,s)*(.044f*sinf(3.57f*t-6.77f*s+1.11f*w)+.052f*s*sinf(6.68f*t-5.09f*s-1.69f*w));
                // Keep the selvedges under tension. The wide middle billows
                // freely while the rolled outside seams resist curling back.
                float taut=lift*sm(.553f,.958f,std::abs(w))*sm(.139f,.53f,s);
                float edgeWave=billow+.78f*liftOff+.53f*ribbon
                        +s*(.046f*sinf(5.26f*fast-3.73f*w)+.031f*sinf(4.13f*clock+2.2f*w));
                wave=lerp(wave,edgeWave-.027f*s*s,taut*.847f);
                // Elastic edge seams carry an opposing force. One edge rises
                // while the other rolls down, changing sides with the wake.
                wave+=w*curl*(.079f*arc+.044f*vortex*s);
                wave+=side*curl*(.027f*sinf(9.65f*gust-5.419f*s+1.41f*w));
                float path=flow*(1.f-.057f*side)+(.139f-.086f*taut)*side*hem-.045f*hem*cosf(PI*w);
                path-=s*.039f*cosf(w*8.67f+.923f*fast)+s*s*.037f*sinf(5.166f*w+3.43f*clock);
                float x=w*(width-rootWidth)+swirl*s*(1.99f-.116f*taut);
                // The pressure pocket behind the shoulders opens before the tail.
                x+=lift*side*w*.029f*sm(.0f,.26f,s)*sm(.718f,.34f,s);
                x+=lift*(1-.42f*taut)*sm(0.f,.43f,s)*(.078f*sinf(2.62f*t-4.86f*s)+.038f*sinf(5.26f*t-5.1f*s+.29f*w));
                x+=s*(.061f+.026f*wind)*sinf(3.855f*fast+2.81f*w)-.032f*s*side*swirl;
                x+=curl*(.069f*vortex-.047f*arc*side);
                if(lift>0.f){
                    float pocket=sm(.001f,.103f,s)*sm(.537f,.212f,s);
                    float force=sm(.0001f,.144f,s);
                    float a=15.71f*w-6.91f*s+1.62f*sinf(4.27f*w+3.76f*s)+.81f*sinf(3.9f*t-7.1f*s);
                    float stitch=force*(.0102f+.008f*s)*(sinf(a)+.25f*cosf(1.91f*a-.74f));
                    float wake=split*(.063f*sinf(4.87f*t-10.03f*s+4.12f*w)+.058f*cosf(3.37f*t-5.66f*s-2.1f*w));
                    float edge=sm(.48f,.97f,fabsf(w));
                    float luff=cosf(3.79f*t-9.4f*s+3.43f*w);
                    float ripple=.019f*force*(.44f+.56f*edge)*sinf(20.1f*w-6.2f*s+2.3f*fast);
                    float drag=sm(.007f,.223f,s);
                    float braid=sinf(3.51f*t-6.37f*s+2.61f*w+.53f*sinf(3.47f*w));
                    wave+=lift*(.82f*stitch+.38f*wake+.24f*ripple+.056f*w*rel*bank-.013f*pocket+.028f*braid*drag);
                    x+=lift*rel*(.041f*bias+.036f*bank*s-.021f*w*pocket-.011f*w*edge*luff);
                    path+=lift*rel*(.083f*w*bank+.026f*edge*luff*split);
                }
                P point=pinned+dir*path+right*x+rise*wave;
                // Keep the yoke clear of the ribcage during the crouch and fall.
                P q0=point-chest;
                float h=dot(q0,up),ax=std::abs(dot(q0,right));
                float mask=sm(-.80f,-.59f,h)*sm(.36f,.16f,ax);
                float shell=.158f-.027f*sm(.21f,.42f,-h);
                float intrusion=dot(q0,front)+shell;
                float pad=max(0.f,.028f-std::abs(intrusion));
                point=point-front*(mask*(max(0.f,intrusion)+8.92857f*pad*pad));
                if(q.scene==0&&floorDistance<2.14f){
                    float relief=iceHeight(point);
                    float excess=max(0.f,-floorDistance+relief+.009f-point.y);
                    point.y+=excess;
                    point.z-=excess*.79f;
                    point.x+=excess*.17f*w;
                    point.y+=.011f*sm(0.f,.112f,excess)*(1.f+sinf(w*23.8f+s*10.4f));
                    // After the train slides back across a ridge the contact
                    // position is different. Resolve at the displaced point.
                    point.y=max(point.y,iceHeight(point)-floorDistance+.0047f);
                }
                v.push_back({point,{},u,.139f+.861f*s,53,.64f});
            }
        }
        // At speed, tension spreads the load of a vortex into the neighbouring
        // folds. A compact filter rounds the stressed ridges without moving pins.
        if(lift>0.f){
            std::array<P,m+1> row;
            for(int j=1;j<=trail;j++){
                U first=base+(j+yoke)*(m+1);
                float s=j/float(trail);
                float tension=sm(.007f,.163f,s)*lift;
                for(int i=0;i<=m;i++)row[i]=v[first+i].p;
                auto sample=[&](int i){return row[std::clamp(i,0,m)];};
                for(int i=0;i<=m;i++){
                    P p=row[i]*.18f+(sample(i-1)+sample(i+1))*.163f
                         +(sample(i-2)+sample(i+2))*.122f
                         +(sample(i-3)+sample(i+3))*.076f
                         +(sample(i-4)+sample(i+4))*.036f
                         +(sample(i-5)+sample(i+5))*.013f;
                    v[first+i].p=lerp(row[i],p,tension);
                }
            }
        }
        grid(yoke+trail,m,base);
        // A low raised blue-black facing at the collarbone. The cable route shares
        // every sample with the leading edge, so the binding never floats free.
        std::vector<Ring> trim;
        for(int i=0;i<=m;i++){
            float w=(i/float(m))*2-1;
            float r=.00364f*sm(1.f,.936f,std::abs(w));
            P h=v[base+(m+1)+i].p;
            trim.push_back({h+up*.00162f+front*.0007f,r,r*.93f});
        }
        shell(trim,up,51,.38f,8);
    }

    void uniform(){
        tilt=q.tilt;
        watch=window(932,977,1017,1060);
        kneel=window(2920,2983,3232,3244);
        crash=window(1962,1978.25f,2202,2339);
        fly=window(1470,1523,1929,1952)+window(3232,3259,4580,4625)+step(4698,4714);
        twist=sinf(q.phase)*q.walk*.086f+q.roll*.63f*fly;
        right=rotY(rotZ(axisX,twist),-.054f*q.walk*cosf(q.phase));
        up=rotZ(rotX(axisY,tilt),twist);
        front=norm(cross(right,up));up=norm(cross(front,right));
        float lean=.24f*sinf(q.pitch)+.107f*fabsf(q.head);
        chest=lerp(P{0,-.265f,-.047f+lean},P{0,-.269f,-.249f},sm(.495f,1.33f,tilt));
        chest=lerp(chest,P{-.017f,-.144f,-.184f},kneel);
        chest=lerp(chest,P{0,-.072f,-.217f},crash);
        chest+=(axisZ*.029f-axisY*.019f)*window(2988,3039,3227,3236);
        chest.z+=.029f*sm(.093f,.206f,tilt)*sm(.476f,.302f,tilt);
        chest.y-=q.breath;
        if(crash>.01f){up=norm(lerp(up,axisZ,crash*.76f));front=norm(cross(right,up));}
        hip=chest-up*.596f;
        jersey();lower(-1);lower(1);upper(-1);upper(1);cloth();
        // Waist heading and head gaze are independent.
        float yaw=q.yaw-q.head;
        for(auto& a:v){a.p=rotY(rotX(a.p,-q.pitch*.92f*fly),yaw);a.n=rotY(rotX(a.n,-q.pitch*.92f*fly),yaw);}
    }


    void doors(){
        if(f>=930)return;
        float gap=sm(4,136,f)*3.46f+.003f;
        for(float side:{-1.f,1.f}){
            // Etched panel emblems based on the actual supplied hatch.
            float cx=gap*side;
            const int n=33,m=56;U b=v.size();
            for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
                float r=.001f+3.386f*i/n,a=(j/float(m)-.5f)*PI;
                float x=r*cosf(a)*side,y=r*sinf(a),z=.02f-.103f*r*r/11.f;
                P p=P{cx+x,y+1.72f,z}-eye;
                v.push_back({p,axisZ,.434f+.0541f*x,.562f-.1286f*y,42,.5});
            }
            grid(n,m,b);
            float a0=-PI*.5f+.04f;
            for(int i=0;i<=21;i++){
                float a=a0+(PI-.08f)*i/21.f;
                std::vector<Ring> curve;
                for(int j=0;j<=20;j++){
                    float g=j/20.f;
                    float y=lerp(.65f*sinf(a)+.55f,3.36f*sinf(a),g);
                    float x=side*(lerp(.006f,3.36f*cosf(a),g)+.18f*sinf(PI*g));
                    float z=-.023f-.093f*(x*x+y*y)/11.f;
                    float w=(i%4==0?.021f:.008f)*(.13f+.85f*sinf(PI*g));
                    curve.push_back({P{cx+x,1.72f+y,z}-eye,w,w});
                }
                shell(curve,axisZ,43,.61f,5);
            }
            line(P{cx,1.72f-3.32f,-.041f}-eye,P{cx,1.72f+3.32f,-.041f}-eye,.014f,.014f,44,.5);
        }
    }
    #include "fracture.hpp"
    void debris(){
        std::mt19937 gen(1754);
        auto rnd=[&](){return std::generate_canonical<float,23>(gen);};
        if(f>2972&&f<3257){
            float a=step(3036,3215),ramp=step(3158,3236),lift=max(0.f,f-3233)*.29f;
            for(int i=0;i<1174;i++){
                float v=rnd(),b=rnd()*PI*2.0f,r0=.066f+powf(rnd(),1.85f)*1.76f;
                float rad=.00094f+.0122f*powf(rnd(),4.8f);
                float h=280-.006f+v*.148f*a+(.012f+.61f*powf(v,1.8f))*ramp+lift*(.56f+.63f*rnd())+.057f*a*sinf(11.f*t+i);
                float theta=b+(a+ramp*3.1f)/(.65f+r0);
                float r=r0+.036f*a*cosf(t*24+i)+lift*1.05f;
                if(i>519)rad*=.395f;
                // Keep emerging chips outside the loaded fist.
                r+=.054f*sm(.19f,.022f,r0);
                P p={.175f+cosf(theta)*r,h,2529.24f+sinf(theta)*r};
                if(len(p-eye)<.119)continue;
                float k=rnd();
                ball(p-eye,axisX*rad,rotX(axisY*(rad*.83f),a*v*5),axisZ*(rad*1.33f),k<.38f?62:61,k,4,7,.31);
            }
        }
        float shots[]={1271,1321,1378,1470,1976.5f,2107,3234};
        P sources[]={{0,0,35},{-1.6f,0,110},{5,0,228},{-7,0,496},{-.3f,280.f,2496.7f},{.18f,280,2527.95f},{.16f,280,2529.22f}};
        for(int k=0;k<7;k++){
            float age=(f-shots[k])/23.976f,scale=k==4?2.75f:k==5?.22f:k==6?1.86f:1;
            if(age<-.018f||age>(k==4?5.f:1.33f))continue;
            P src=sources[k];
            for(int i=0;i<(k==5?164:k==4?1428:801);i++){
                float b=rnd()*PI*2.f,air=rnd(),rad=.003f+powf(rnd(),4.47f)*.079f*scale;
                float r=(.23f+rnd()*.694f)+age*scale*(2+17.1f*rnd());
                float y=age*(2.5f+air*16.f)*scale-6.3f*age*age*scale;
                P p=src+P{cosf(b)*r,y,sinf(b)*r};
                float m=rnd();
                if(y<-.013f||len(p-eye)<.34f)continue;
                rad*=k==5?.27f:1;
                if(rad>.045f)ball(p-eye,axisX*rad,axisY*rad*.75f,axisZ*rad*1.24f,(m<.1f||k==4&&m<.46f)?62:61,m,4,6,.31);
                else swipe(p-eye,norm(P{cosf(b),.5f-air,sinf(b)})*rad*2.1f,axisY*rad,61,m);
            }
        }
        if(q.scene==0&&(f<1270||f>1958&&f<3235)){
            float wind=.62f+q.drag,xspeed=1.31f+q.drag*1.93f;
            for(int i=0;i<846;i++){
                float X=fmodf(33*rnd()+xspeed*t,33)-16.5f;
                float Y=.044f+5.4f*powf(rnd(),2.54f);
                float Z=fmodf(rnd()*36-eye.z+3600-t*.71f,36)-18.f;
                float size=(.002f+.011f*powf(rnd(),3.29f));float amp=rnd();
                if(eye.z+Z<.22f||len(P{X,Y-ground,Z})<1.2f)continue;
                swipe({X,Y-ground+.079f*sinf(t*2+Z*.41f+i),Z},P{size*2.11f,.001f,-size*.41f},axisY*size*.72f,63,amp);
            }
        }
    }
    void spray(){
        if(f<3893||f>4047)return;
        std::mt19937 r(1539);
        auto rnd=[&](){return std::generate_canonical<float,22>(r);};
        float burst=sm(3976,3995,f)*(1-sm(4003,4029,f));
        float gate=sm(3893,3918,f)*(1-sm(4031,4047,f));
        for(int a=0;a<3600;a++){
            float birth=3880.f+fmodf(a*.128673f+167.f*rnd(),171.f);
            float speed=124.f*rnd();
            float x0=rnd(),y0=rnd(),scale=rnd(),whisk=rnd(),bright=rnd();
            float age=(f-birth)*(1.f/23.976f);
            if(age<0||age>.714f)continue;
            float side=(a%2==0?1.f:-1.f);
            float offset=age*(155.84f-speed);
            float z=q.z-offset;
            float reach=.94f+offset*(.16f+.246f*x0);
            float h=.11f+age*(6.4f+26.7f*y0+19*burst)-age*age*14.f;
            P drop=P{26.f*sinf(.005f*z)+reach*side,h,z}-eye;
            float width=(.0038f+.033f*powf(scale,3.42f))*(1.21f-.56f*age)*gate;
            if(h<0||len(drop)<.45f||len(drop)>72.f||width<.00006f)continue;
            P dir={side*width*(1.2f+x0),width*(1.12f+1.83f*y0),-width*(1.3f+whisk*3.1f)};
            P wide=norm(cross(dir,drop))*width;
            swipe(drop,dir,wide,63,.23f+bright*.68f);
        }
    }
    #include "prairie.hpp"
    void build(Frame data,bool character=true){
        v.clear();tri.clear();q=data;eye={q.x,q.y,q.z};f=q.f;t=q.t;ground=q.y-q.ground;arm=q.arm;
        if(character)uniform();
        if(q.scene==0)doors();
        if(q.scene==0){debris();iceShatter();}
        herd();
        if(q.scene==2)spray();
        if(tri.empty())orb({0,-1e4,0},1.f,0,0);
    }
};

