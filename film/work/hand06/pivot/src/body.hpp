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
        grid(n,m,base,rough<.25f||mat==75.f||mat==77.f,true);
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
    // Heights use the exact triangles of the crater, headwall and summit.
    // The uniform lookup tables cost one fetch per axis, including for the
    // outboard corners of the cloth when it fans open after the collision.
    float iceHeight(P local)const{
        if(f<1968.f||f>3239.f||q.z<2489.f||q.z>2532.f)return 0.f;
        struct Cache{
            std::vector<float> xx,zz,ht;
            std::array<int,401> ix{};
            std::array<int,3329> iz{};
            Cache(){
                std::ifstream in("work/orig0.vtx",std::ios::binary);
                std::vector<V> block(16384);
                bool done=false;
                while(in&&!done){
                    in.read(reinterpret_cast<char*>(block.data()),block.size()*sizeof(V));
                    size_t n=in.gcount()/sizeof(V);
                    for(size_t i=0;i<n;i++){
                        auto p=block[i].p;
                        if(block[i].m!=1||std::abs(p.x)>2.8f||p.z<2486.f)continue;
                        if(p.z>2535.f){done=true;break;}
                        if(zz.empty()||zz.back()!=p.z)zz.push_back(p.z);
                        if(zz.size()==1)xx.push_back(p.x);
                        ht.push_back(p.y-280.f);
                    }
                }
                if(xx.size()<2||zz.size()<2||ht.size()!=xx.size()*zz.size()){ht.clear();return;}
                auto index=[](const std::vector<float>& v,float k){
                    auto it=std::upper_bound(v.begin(),v.end(),k);
                    return std::clamp(int(it-v.begin())-1,0,int(v.size())-2);
                };
                for(int i=0;i<=400;i++)ix[i]=index(xx,-2.5f+.0125f*i);
                for(int j=0;j<=3328;j++)iz[j]=index(zz,2490.f+.0125f*j);
            }
        };
        static const Cache cache;
        if(cache.ht.empty())return 0.f;
        P p=rotY(local,q.yaw-q.head);
        float x=q.x+p.x,z=q.z+p.z;
        auto cell=[](const std::vector<float>& v,float k,int i){
            while(i>0&&k<v[i])--i;
            while(i+2<int(v.size())&&k>=v[i+1])++i;
            return i;
        };
        auto& xx=cache.xx;auto& zz=cache.zz;
        int i=cell(xx,x,cache.ix[std::clamp(int((x+2.5f)*80.f),0,400)]);
        int j=cell(zz,z,cache.iz[std::clamp(int((z-2490.f)*80.f),0,3328)]);
        float u=sat((x-xx[i])/(xx[i+1]-xx[i])),t=sat((z-zz[j])/(zz[j+1]-zz[j]));
        auto a=cache.ht.data()+j*xx.size()+i,b=a+xx.size();
        float y=u+t<1.f?(1.f-u-t)*a[0]+u*a[1]+t*b[0]
                        :(u+t-1.f)*b[1]+(1.f-u)*b[0]+(1.f-t)*a[1];
        return y+(280.f-q.ground);
    }

    // Pose targets use eye-relative coordinates in the ribcage heading.
    // The ice and the two weight-bearing handholds stay fixed in world space.
    P anchored(P world)const{
        return rotY(world-P{q.x,q.y,q.z},q.head-q.yaw);
    }
    float snow(P p)const{return iceHeight(p)-ground;}
    P wallPoint(float x,float y,float clearance)const{
        float low=-1.92f,high=.714f;
        for(int i=0;i<12;i++){
            float z=.5f*(low+high);
            if(snow({x,y,z})>y)high=z;else low=z;
        }
        return {x,y,low-clearance};
    }
    // At an oversteep lip, lifting every point vertically creates a spike.
    // Resolve in the snow-normal direction first, then round the contact.
    P settleSnow(P p,float margin)const{
        float gap=snow(p)+margin-p.y;
        if(gap<-.007f)return p;
        // The slope steepens while the body is still sliding. Start resolving
        // along the surface normal there, before either knee settles.
        if(f>1987.f&&f<2343.f&&gap>.002f){
            P initial=p;
            for(int k=0;k<3&&gap>.0005f;k++){
                constexpr float e=.0125f;
                float dz=(snow(p+axisZ*e)-snow(p-axisZ*e))/(2.f*e);
                float dx=(snow(p+axisX*e)-snow(p-axisX*e))/(2.f*e);
                if(gap>.062f&&dz<.52f&&snow(p-axisZ*.34f)+margin<p.y){
                    P edge=wallPoint(p.x,p.y-margin,.0011f);
                    p.z=min(p.z,edge.z);
                }else p+=P{-dx,1.f,-dz}*(gap/(1.f+dx*dx+dz*dz));
                gap=snow(p)+margin-p.y;
            }
            if(f<1996.f){
                p=lerp(initial,p,step(1987,1996));
                gap=snow(p)+margin-p.y;
            }
        }
        float pad=max(0.f,.006f-std::abs(gap));
        p.y+=max(0.f,gap)+41.66667f*pad*pad;
        return p;
    }

    // Morph a single closed manifold from extension to full flexion. Each pose shares
    // the same vertices, nail beds and neutral coordinates, including the thumb web.
    void hand(P wrist,P D,P N,float side,float closure,float spread,P shaft={},float grip=0){
        struct Pose {P position,normal;};
        struct Skin {float nail,warm,digit,thumb;};
        static_assert(sizeof(Pose)==24);
        struct Cache {
            U count,faces,steps,version;
            std::vector<P> rest;
            std::vector<int> digit;
            std::vector<Pose> poses,opposition;
            std::vector<Skin> attributes;
            std::vector<Face> indices;
            Cache(){
                std::ifstream inp("assets/wardrobe/hands.bin",std::ios::binary);
                U header[4]={};
                inp.read(reinterpret_cast<char*>(header),sizeof(header));
                count=header[0];faces=header[1];steps=header[2];version=header[3];
                if(!inp||count==0||count>24000||!faces||faces>48000||!steps||steps>32||version!=1)
                    throw std::runtime_error("Missing 06 articulated hand motion cache");
                rest.resize(count);indices.resize(faces);poses.resize(count*(steps+1)*2);
                inp.read(reinterpret_cast<char*>(indices.data()),indices.size()*sizeof(Face));
                inp.read(reinterpret_cast<char*>(rest.data()),rest.size()*sizeof(P));
                inp.read(reinterpret_cast<char*>(poses.data()),poses.size()*sizeof(Pose));
                if(!inp)throw std::runtime_error("Truncated wardrobe mesh cache");
                // The 06 poses already include deformation, contact and surface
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
        // Transport the dorsal axis around a single carpal bend instead
        // of projecting it onto the forearm, which flips at extension.
        float align=dot(D,shaft),severe=sm(.981f,.245f,align);
        float length=.041f+.022f*severe;
        float k=sat(closure)*data.steps;
        U below=min(data.steps-1,U(k));
        k-=below;
        auto a=data.poses.data()+below*data.count;
        auto b=a+(data.steps+1)*data.count;
        const auto n=data.count;spread=sat(spread);
        float floorY=-ground-.0008f;
        std::array<float,5> pad={1e3,1e3,1e3,1e3,1e3};
        const float onBank=(side>0?window(1973.0f,1976.5f,2058,2066):window(1973.0f,1976.5f,2126,2140));
        P padWay=axisY;
        if(onBank>0.f){
            // The pressure acts along the bank normal. A vertical-only
            // correction would lengthen the fingertips on steep inclines.
            float scale=std::clamp(N.y,.195f,1.f);
            padWay=lerp(axisY,N*scale,onBank);
        }
        float catchRight=side>0?window(2079.f,2093.f,2257.f,2274.f):0.f;
        auto blendPad=[&](U id,const std::array<float,5>& values){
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
        // Small independent rotation of the thumb saddle joint, solved
        // on the original local, unloaded hand at each half frame.
        const bool nearIce=side>0.f&&f>2984.f&&f<3043.f;
        static constexpr P twists[]={
            {0.000000000f,0.000000000f,0.000000000f},
            {0.000403736f,0.001177776f,0.000459101f},
            {0.001584439f,0.004622119f,0.001801718f},
            {0.003495718f,0.010197693f,0.003975096f},
            {0.006086886f,0.017756639f,0.006921600f},
            {0.009292079f,0.027106814f,0.010566331f},
            {0.013009069f,0.037950003f,0.014793043f},
            {0.017071755f,0.049801654f,0.019412859f},
            {0.021234674f,0.061945701f,0.024146651f},
            {0.025199258f,0.073511171f,0.028654911f},
            {0.028691922f,0.083699957f,0.032626535f},
            {0.031550396f,0.092038354f,0.035876900f},
            {0.033753421f,0.098463034f,0.038381438f},
            {0.035383234f,0.103208855f,0.040232146f},
            {0.036566383f,0.106628905f,0.041568093f},
            {0.037434126f,0.109063506f,0.042525758f},
            {0.038110791f,0.110782038f,0.043218558f},
            {0.038718148f,0.111972272f,0.043734911f},
            {0.039379124f,0.112751599f,0.044142810f},
            {0.040208059f,0.113187347f,0.044493703f},
            {0.041286099f,0.113320504f,0.044823455f},
            {0.042635123f,0.113187519f,0.045152095f},
            {0.044209859f,0.112834021f,0.045485515f},
            {0.045916782f,0.112316883f,0.045820410f},
            {0.047648929f,0.111696742f,0.046150557f},
            {0.049316513f,0.111027763f,0.046471433f},
            {0.050860959f,0.110350955f,0.046781853f},
            {0.052253809f,0.109692963f,0.047083366f},
            {0.053488892f,0.109068328f,0.047378802f},
            {0.054574500f,0.108482615f,0.047670931f},
            {0.055527821f,0.107935065f,0.047961590f},
            {0.056371162f,0.107420622f,0.048251371f},
            {0.057129077f,0.106931539f,0.048539846f},
            {0.057825971f,0.106458669f,0.048826177f},
            {0.058483818f,0.105992710f,0.049109757f},
            {0.059120210f,0.105525455f,0.049390449f},
            {0.059746902f,0.105051089f,0.049668111f},
            {0.060370523f,0.104569375f,0.049942508f},
            {0.060992247f,0.104084013f,0.050211337f},
            {0.061608523f,0.103599873f,0.050469084f},
            {0.062214731f,0.103123226f,0.050709189f},
            {0.062807358f,0.102659437f,0.050926148f},
            {0.063385077f,0.102211208f,0.051117475f},
            {0.063948494f,0.101778184f,0.051284455f},
            {0.064498890f,0.101357938f,0.051431439f},
            {0.065036805f,0.100947615f,0.051564249f},
            {0.065561232f,0.100545248f,0.051688644f},
            {0.066069873f,0.100150089f,0.051809491f},
            {0.066560395f,0.099761880f,0.051930686f},
            {0.067032408f,0.099379357f,0.052055493f},
            {0.067489621f,0.098998519f,0.052186919f},
            {0.067941413f,0.098611336f,0.052327849f},
            {0.068402952f,0.098205583f,0.052480842f},
            {0.068893497f,0.097766117f,0.052647598f},
            {0.069433568f,0.097277106f,0.052828193f},
            {0.070042466f,0.096724085f,0.053020286f},
            {0.070737437f,0.096094745f,0.053218573f},
            {0.071534507f,0.095378168f,0.053414813f},
            {0.072449801f,0.094563118f,0.053598676f},
            {0.073499992f,0.093636364f,0.053759379f},
            {0.074701535f,0.092581599f,0.053887563f},
            {0.076069604f,0.091378795f,0.053976536f},
            {0.077618123f,0.090003266f,0.054022071f},
            {0.079361531f,0.088423731f,0.054020529f},
            {0.081317514f,0.086599279f,0.053965751f},
            {0.083508057f,0.084476460f,0.053845778f},
            {0.085954951f,0.081989447f,0.053640812f},
            {0.088666228f,0.079067457f,0.053323914f},
            {0.091613347f,0.075653069f,0.052865831f},
            {0.094705612f,0.071730835f,0.052244657f},
            {0.097776130f,0.067355985f,0.051458059f},
            {0.100595158f,0.062661268f,0.050529712f},
            {0.102912737f,0.057819384f,0.049496757f},
            {0.104508002f,0.052962800f,0.048371242f},
            {0.105212856f,0.048100033f,0.047088322f},
            {0.104897783f,0.043081754f,0.045472802f},
            {0.103439042f,0.037646870f,0.043256947f},
            {0.100706145f,0.031541469f,0.040164322f},
            {0.096612357f,0.024673767f,0.036044792f},
            {0.091243310f,0.017243514f,0.031011031f},
            {0.084991386f,0.009767430f,0.025497256f},
            {0.078545093f,0.002957153f,0.020176240f},
            {0.072674426f,-0.002486887f,0.015766264f},
            {0.067956244f,-0.006039251f,0.012845433f},
            {0.064620667f,-0.007413889f,0.011752558f},
            {0.062558358f,-0.006559548f,0.012566204f},
            {0.061422565f,-0.003623854f,0.015129516f},
            {0.060750033f,0.001102930f,0.019107545f},
            {0.060054499f,0.007258475f,0.024070428f},
            {0.058881459f,0.014470299f,0.029580708f},
            {0.056839139f,0.022376225f,0.035250821f},
            {0.053623963f,0.030594823f,0.040751301f},
            {0.049038044f,0.038686641f,0.045787303f},
            {0.042974086f,0.046169844f,0.050083495f},
            {0.035353085f,0.052606177f,0.053395276f},
            {0.026057603f,0.057693267f,0.055525112f},
            {0.014961920f,0.061289790f,0.056327855f},
            {0.002131746f,0.063383951f,0.055737979f},
            {-0.011889253f,0.064082665f,0.053860770f},
            {-0.025969400f,0.063651198f,0.051083412f},
            {-0.038679560f,0.062531485f,0.048073282f},
            {-0.048852723f,0.061260146f,0.045593786f},
            {-0.055983214f,0.060307235f,0.044235454f},
            {-0.060206524f,0.059943365f,0.044230673f},
            {-0.062001457f,0.060220068f,0.045434165f},
            {-0.061875004f,0.061049207f,0.047438637f},
            {-0.060157494f,0.062305673f,0.049750047f},
            {-0.056304673f,0.063174686f,0.051362510f},
            {-0.049817883f,0.062766390f,0.051322024f},
            {-0.040969248f,0.060580452f,0.049203761f},
            {-0.030514795f,0.055974419f,0.044691612f},
            {-0.019896215f,0.048658979f,0.037902355f},
            {-0.010787114f,0.039127757f,0.029581526f},
            {-0.004303399f,0.028599609f,0.020905502f},
            {-0.000624115f,0.018548042f,0.013055848f},
            {0.000795654f,0.010212971f,0.006883684f},
            {0.000813370f,0.004317193f,0.002764400f},
            {0.000302118f,0.001007301f,0.000607006f},
            {0.000000000f,0.000000000f,0.000000000f}
        };
        P stray={};float jcos=1.f,jsin=0.f;
        if(nearIce){
            float r=(f-2984.f)*2.f;int h=std::min(117,int(r));
            P w=lerp(twists[h],twists[h+1],r-h);
            float a=len(w);
            if(a>.0000001f){stray=norm(w);jcos=cosf(a);jsin=sinf(a);}
        }
        const float planted=side>0.f?window(3025.f,3036.f,3225.f,3234.f):0.f;
        // Film-specific opposition. During load the web closes against
        // the curled index, so the distal thumb comes around it instead
        // of pivoting straight into the phalanx.
        const float thumbStart=side>0.f?window(3012.f,3025.f,3026.f,3035.f):0.f;
        const float thumbSeal=side>0.f?window(3034.f,3043.f,3224.f,3233.f):0.f;
        static const std::vector<P> pads=[](){
            std::vector<P> map(13194);
            std::ifstream input("work/fist.bin",std::ios::binary);
            input.read(reinterpret_cast<char*>(map.data()),map.size()*sizeof(P));
            if(!input || input.peek()!=EOF)throw std::runtime_error("Invalid hand pressure sample");
            return map;
        }();
        const float lag=side>0.f?.425f*window(2965.f,3014.f,3026.f,3043.f):0.f;
        auto opposed=[&](U id,float at){
            float t=sat(at)*data.steps;
            U j=min(data.steps-1,U(t));t-=j;
            const auto *o=data.opposition.data()+j*data.count+id;
            return Pose{lerp(o->position,o[n].position,t),lerp(o->normal,o[n].normal,t)};
        };
        for(U i=0;i<n;++i){
            P x=lerp(lerp(a[i].position,a[i+n].position,k),lerp(b[i].position,b[i+n].position,k),spread);
            P nor=lerp(lerp(a[i].normal,a[i+n].normal,k),lerp(b[i].normal,b[i+n].normal,k),spread);
            const auto &attr=data.attributes[i];
            if(lag>0.f&&attr.thumb>.0001f){
                // Four fingers take the load first. Move the opposing digit
                // through its own sampled path, without stretching the nail.
                auto ref=opposed(i,closure),want=opposed(i,closure*(1.f-lag));
                x+=want.position-ref.position;
                // The thumb must arc outside the index before it locks
                // across the second phalanges under load.
                x.x-=.0055f*sm(.015f,.8f,attr.thumb)*sm(14.f,73.f,data.rest[i].z)
                    *window(3018,3026,3038,3043);
                nor=norm(nor+(want.normal-ref.normal));
            }
            if(thumbStart>0.f&&attr.thumb>.27f){
                const float w=thumbStart*sm(.27f,.88f,attr.thumb)*sm(13.f,62.f,data.rest[i].z);
                P c={-.047f,-.029f,.036f};
                x=c+rotY(rotX(x-c,-.022f*w),.071f*w)+P{0.f,0.f,.0015f*w};
                nor=norm(rotY(rotX(nor,-.022f*w),.071f*w));
            }
            if(thumbSeal>0.f)x+=pads[i]*thumbSeal;
            if(nearIce&&attr.thumb>.22f){
                const P origin={-.035f,-.014f,.022f};
                float q=sm(.22f,.92f,attr.thumb)*sm(8.f,60.f,data.rest[i].z);
                auto pivot=[&](P v){
                    return v*jcos+cross(stray,v)*jsin+stray*(dot(stray,v)*(1.f-jcos));
                };
                x=lerp(x,origin+pivot(x-origin),q);
                nor=norm(lerp(nor,pivot(nor),q));
            }
            P p=place(x),skinNormal=place(nor);
            float join=sm(.029f,-.003f,x.z);
            float under=sm(-.006f,-.031f,x.z);
            if(x.z<length){
                // Sweep the carpal section along the bent centreline.
                // A long radius on the compressed side prevents the ulnar
                // edge from buckling into a wedge in the planted hand.
                float b=.48f*sm(length,-.013f,x.z)+.34f*sm(-.005f,-.045f,x.z);
                P t=norm(lerp(D,shaft,b));
                P A=norm(N-(D+t)*(dot(N,t)/max(.16f,1.f+dot(D,t))));
                P B=norm(cross(t,A))*(-side);
                float taper=1.f-(.083f*join+.154f*under)*join;
                float smooth=sm(.025f,-.024f,x.z);
                P center=lerp(D,shaft,smooth)*x.z;
                p=center+(B*x.x+A*x.y)*taper;
                skinNormal=norm(B*nor.x+A*nor.y+t*nor.z);
            }
            P u=data.rest[i],at=wrist+p;
            if(catchRight>0.f){
                // The index, middle and ring fingers fan across the lip,
                // loading the distal joints in sequence as snow yields.
                float spread=sm(74.f,151.f,u.z);
                float bias=blendPad(i,{-.0058f,-.0024f,.0021f,.0064f,-.0052f});
                float rise=blendPad(i,{.0017f,.0031f,.0021f,.0009f,-.0016f});
                spread=lerp(spread,sm(41.f,98.f,u.z),attr.thumb);
                float crown=sm(84.f,119.f,u.z)*sm(161.f,122.f,u.z);
                at+=catchRight*(L*(bias*spread)+axisY*(rise*(.48f*spread+.52f*crown)));
            }
            if(grip>0){
                int j=data.digit[i];
                float k=sm(8.f,72.f,u.z)*(1-sm(84.f,165.f,u.z));
                // Curl for the catch, then open the hand under weight.
                float palmLoad=side>0?window(2104,2107,2261,2269):window(2228,2232.4f,2265,2272);
                at+=padWay*grip*(lerp(.0127f,0.003175f,onBank)-.0041f*catchRight-(side>0?.0097f:.0131f)*palmLoad)*k*(1.f-.7f*sm(-41.f,-56.f,u.x));
                // Compress the heel and metacarpals against the rim without
                // flattening the thumb web or shifting the planted fingertips.
                if(side<0.f)at.y-=.0018f*palmLoad*sm(4.f,31.f,u.z)*sm(102.f,79.f,u.z)*sm(-54.f,-37.f,u.x);
                if(u.z>(j==4?79.f:j==3?118.f:132.f))pad[j]=min(pad[j],at.y-iceHeight(at));
            }
            float skinCode=55.f;
#ifdef RENDER_HAND_ATTRIBUTES
            // m is a float material tag, rounded to nearest by the shader. Its
            // low 18 bits are exact at 55. Decode before interpolation, preserving
            // existing scene buffer strides and the wrist UVs.
            float load=max(grip*sm(-1.f,-12.f,u.y),planted*sm(60.f,91.f,u.z));
            U bits=U(sat(attr.nail)*127.f+.5f)|(U(sat(closure)*63.f+.5f)<<7)
                    |(U(sat(load)*3.f+.5f)<<13)|(U(sat(attr.warm)*6.f+.5f)<<15);
            skinCode=54.5f+float(bits)*(1.f/262144.f);
#endif
            v.push_back({at,skinNormal,u.x,u.z,skinCode,u.y});
        }
        if(grip>0){
            for(U i=base;i<v.size();i++){
                auto& vertex=v[i];auto& p=vertex.p;
                float w=lerp(sm(84.f,146.f,vertex.v),sm(41.f,90.f,vertex.v),data.attributes[i-base].thumb);
                float adjust=std::clamp(floorY-blendPad(i-base,pad),-.018f,.025f)*grip;
                // When the hand is flying just off the snow, do not
                // lengthen the digits to compensate for missing reach.
                // Only the last few millimetres are a fingertip contact.
                if(f<2016.f){
                    float cap=lerp(.004f,.006f,step(1985,1994));
                    cap=lerp(cap,.004f,step(1995,2003));
                    cap=lerp(cap,.055f,step(2007,2016));
                    float up=lerp(.004f,.055f,step(1986.5f,1993.f));
                    adjust=std::clamp(adjust,-cap,up);
                }
                p+=padWay*(w*adjust);
                if(catchRight<.001f)p+=padWay*(grip*std::clamp(floorY+iceHeight(p)-.0008f-p.y,0.f,.0048f));
            }
        }
        float brush=window(1976.f,1976.6f,2340,2356);
        float depth=-.0011f+.00052f*window(1976,1976.5f,1985,1995);
        if(brush>.001f){
            for(U i=base;i<v.size();i++){
                auto& p=v[i].p;
                p=lerp(p,settleSnow(p,depth),brush);
            }
        }
        // Refit the normals of a weight-bearing hand after its individual
        // finger pads have settled on the actual ice surface.
        float plant=side>0?window(3020.f,3028.f,3227.f,3235.f):0.f;
        if(plant>0.f){
            for(U i=base;i<v.size();i++){
                auto& pt=v[i].p;
                float lift=iceHeight(pt)-ground-.00088f-pt.y;
                float pad=max(0.f,.004f-std::abs(lift));
                pt.y+=plant*(max(0.f,lift)+62.5f*pad*pad);
            }
        }
        if(grip>0.f||catchRight>0.f||plant>0.f||brush>0.f||severe>.001f||thumbSeal>0.f||thumbStart>0.f||nearIce){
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
                if(dot(g,g)>.6f)N=norm(lerp(N,g,sat(.872f*grip+.67f*catchRight+.861f*plant+.639f*brush+.955f*severe*sm(74.f,26.f,data.rest[i].z)+max(max(thumbStart,thumbSeal),nearIce?window(2984,2996,3039,3043):0.f)*sm(.1f,.8f,data.attributes[i].thumb))));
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
            s.radius=shoulderR()+.0017f+.0051f*bump(shift-.039f,.03f)-.016f*sm(.054f,.155f,shift);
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
        P plane=norm(lerp(w,handD,.51f));
        P dorsal=norm(back-handD*dot(back,handD));
        if(len(dorsal)<.4f)dorsal=norm(cross(handD,right));
        P normal=norm(dorsal-(handD+plane)*(dot(dorsal,plane)/max(.16f,1.f+dot(handD,plane))));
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
            float under=1.-.087f*privateStance()*sm(466.f,611.f,e);
            float radius=dims.x*under,depth=dims.y*under;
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
                relief+=arm*(5.7f*muscle+2.16f*cosf(3*theta+2.4f));
                float sideWall=dot(radial,right*side);
                float split=e-544.f+36.f*sideWall+8.f*muscle;
                relief+=sm(-.59f,.62f,sideWall)*(-5.7f*bump(split,14.5f)+4.1f*bump(split-34.f,33.f));
                relief-=4.11f*bump(muscle-.26f,.153f)*bump(e-453.f,82.f);
                relief+=3.7f*bump(muscle+.7f,.32f)*bump(e-434.f,64.f);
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
        if(f>=1975.f&&f<=2358.f){
            // Compress only the underside of the cuff where it brushes the
            // changing snow surface. Recompute the mesh normals afterwards.
            for(U i=base;i<v.size();i++){
                auto& p=v[i].p;
                p=settleSnow(p,.0007f);
            }
        }
        grid(int(rows.size())-1,m,base,true,true);
    }

    #include "v2/climb.hpp"
    // As the body brakes into the sun, the fists rise through the field of
    // view, open unevenly, then drift down with the elbows. On the next
    // thrust, lead with the left shoulder and bring the right hand in behind.
    // These guides are in eye space. Transform back to the torso before IK
    // so pitch and bank carry through each change of location continuously.
    void orbitalReach(float side,P& wrist,P& pole,P& palmN,P& handD,float& close,float& splay)const{
        float brake=side<0.f?window(4568.f,4578.f,4640.f,4651.f):window(4579.f,4588.f,4640.f,4651.f);
        float launch=step(4677.f,4684.f);
        float blend=brake+launch;
        if(blend<=0.f)return;
        auto guide=[&](P p){
            p.x*=side;
            P aim=rotX(rotZ(p,q.roll),-q.pitch);
            return rotX(rotY(aim,q.head),q.pitch*.92f*fly);
        };
        float k=f-side*(.81f*brake+.58f*launch);
        static constexpr std::array<std::pair<float,P>,31> path={{
            {4578,{.245f,-.212f,.368f}},{4585,{.251f,-.302f,.333f}},
            {4590,{.239f,-.341f,.349f}},{4595,{.189f,-.243f,.437f}},
            {4601,{.164f,-.096f,.501f}},{4607,{.162f,.012f,.517f}},
            {4612,{.186f,.064f,.474f}},{4616,{.221f,.059f,.468f}},
            {4621,{.318f,.019f,.461f}},{4626,{.401f,-.055f,.442f}},
            {4630,{.498f,-.177f,.381f}},{4634,{.571f,-.378f,.281f}},
            {4639,{.498f,-.662f,.161f}},{4644,{.372f,-.815f,.087f}},
            {4651,{.315f,-.849f,.059f}},{4677,{.309f,-.842f,.048f}},
            {4682,{.363f,-.794f,.133f}},{4686,{.436f,-.599f,.321f}},
            {4690,{.343f,-.304f,.461f}},{4694,{.221f,-.081f,.533f}},
            {4698,{.176f,-.023f,.514f}},{4703,{.188f,-.037f,.529f}},
            {4708,{.216f,-.068f,.483f}},{4713,{.234f,-.113f,.420f}},
            {4719,{.245f,-.129f,.355f}},{4727,{.254f,-.121f,.356f}},
            {4741,{.271f,-.136f,.361f}},{4756,{.278f,-.141f,.351f}},
            {4773,{.293f,-.148f,.354f}},{4790,{.305f,-.148f,.343f}},
            {4811,{.281f,-.154f,.373f}}}};
        P aim=profile(path,k);
        // The left arm leads the climb through the cloud. Let the elbow
        // soften as the shoulders brake, then gather both hands on the rise.
        if(side<0.f&&k<4601.f){
            static constexpr std::array<std::pair<float,P>,8> lead={{
                {4568,{.240f,-.170f,.398f}},{4574,{.231f,-.157f,.385f}},
                {4581,{.224f,-.125f,.395f}},{4586,{.258f,-.157f,.419f}},
                {4590,{.236f,-.182f,.443f}},{4595,{.198f,-.157f,.456f}},
                {4601,{.164f,-.096f,.501f}},{4607,{.162f,.012f,.517f}}}};
            aim=lerp(profile(lead,k),aim,sm(4595.f,4601.f,k));
        }
        float high=window(4594.f,4606.f,4618.f,4634.f);
        float spread=window(4609.f,4622.f,4631.f,4646.f);
        float loose=window(4630.f,4644.f,4683.f,4693.f);
        float lift=window(4684.f,4694.f,4703.f,4716.f);
        float coast=step(4706.f,4721.f);
        aim.y-=side*(.031f*high+.011f*spread+.016f*lift+.019f*coast);
        aim.z+=side*(.011f*high+.018f*spread-.014f*lift-.014f*coast);
        aim.x+=side*(.013f*spread+.026f*coast);
        aim.y+=.017f*step(4738.f,4756.f);
        aim.y+=coast*(.006f*sinf(t*4.33f+side)+.009f*cosf(t*1.69f-.58f*side));
        aim.x+=coast*.008f*sinf(2.12f*t+side);
        P dorsal={.291f,.924f,.114f},direction={-.129f,-.068f,1.f};
        float raise=window(4585.f,4604.f,4619.f,4635.f);
        dorsal=lerp(dorsal,P{.386f,.57f,-.828f},raise);
        direction=lerp(direction,P{-.241f,.748f,.784f},raise);
        dorsal=lerp(dorsal,P{-.421f+.059f*side,.412f,-.877f},spread);
        direction=lerp(direction,P{.056f,.891f,.558f},spread);
        dorsal=lerp(dorsal,P{.94f,.093f,-.068f},loose);
        direction=lerp(direction,P{.113f,-.98f,.236f},loose);
        direction=lerp(direction,P{-.224f,.412f,.913f},lift);
        dorsal=lerp(dorsal,P{.412f,.817f,-.441f},lift);
        // Rotate the open hands over an arc. Blending nearly opposed
        // fingertip vectors would snap through the forward direction.
        float lower=window(4623,4627,4644,4651);
        if(lower>0.f){
            float u=sm(4627.f,4645.f,k);
            float elevation=1.01f-2.35f*u;
            float pronation=-.391f+1.898f*u;
            float c=cosf(elevation),s=sinf(elevation),p=cosf(pronation);
            direction=lerp(direction,P{.078f+.23f*sinf(PI*u),s,c},lower);
            dorsal=lerp(dorsal,P{sinf(pronation),p*c,-p*s},lower);
        }
        dorsal.x+=coast*(.091f*cosf(t*2.7f+side)+.138f*side);
        direction.y+=coast*.036f*sinf(t*3.09f+side);
        P bend={.89f,-.49f,-.14f};
        bend=lerp(bend,P{.718f,-.873f,-.239f},high+lift);
        bend=lerp(bend,P{.413f,-.967f,-.193f},spread);
        bend=lerp(bend,P{.446f,-.421f,-.683f},loose);
        float release=sm(4609.f,4622.f,k),rest=sm(4624.f,4641.f,k);
        float flex=1.f-.156f*raise-.952f*release+.238f*rest;
        flex+=.67f*sm(4677.f,4693.f,k)+.044f*sm(4693.f,4704.f,k);
        // Guide both shoulders onto the new horizon and let the hands
        // leave the field at different times. Keep the wrist on an arc
        // around the shoulder, without discontinuities near the zenith.
        float pull=sm(4702.f,4722.f,k);
        aim.y+=pull*(.093f+.021f*sm(4764.f,4804.f,k));
        aim.x-=.034f*pull;
        aim.z+=.039f*pull;
        direction.y+=.119f*pull;
        float offset=side>0.f?0.f:9.3f;
        float open=sm(4806.f+offset,4826.f+offset,k);
        float sweep=sm(4811.f+offset,4845.f+.46f*offset,k);
        float tail=sm(4841.f,4856.f,k);
        float arc=sweep*2.26f+.42f*tail;
        float dip=(side>0.f?.098f:.264f)*open;
        float u=sm(4802.f,4814.f,k);
        float swing=.126f*sinf(PI*sweep);
        P wing={.203f+(.59f-.104f*tail)*sinf(arc),-.048f-dip+swing-.079f*tail,-.234f+.619f*cosf(arc)};
        aim=lerp(aim,wing,u);
        direction=lerp(direction,P{sinf(arc),.097f-.265f*open,cosf(arc)},u);
        dorsal=lerp(dorsal,P{.017f,.971f,.147f},open);
        bend=lerp(bend,P{.19f,-.91f,-.36f},sweep);
        flex=lerp(flex,.331f-.192f*sweep,open);
        wrist=lerp(wrist,guide(aim),blend);
        pole=lerp(pole,guide(bend),blend);
        palmN=lerp(palmN,guide(dorsal),blend);
        handD=lerp(handD,guide(direction),blend);
        close=lerp(close,sat(flex),blend);
        splay=lerp(splay,.174f+.792f*spread+.153f*loose+.216f*open,blend);
    }


    void upper(float side){
        bool rt=side>0;P R=right*side;
        float ph=q.phase+(rt?0:PI);
        float alt=sinf(t*2.36f+side)*.033f+sinf(t*4.47f)*.014f;
        P shoulder=chest+R*acromion()+up*.009f-front*.018f;
        if(rt)shoulder+=kneel*(axisZ*.069f+axisY*.038f);
        // Sink the loaded shoulder and let the elbow trail the wrist.
        // The palm stays on its original patch as the knee takes over.
        if(rt&&f>2231.f&&f<2276.f)
            shoulder=shoulder-localAxis(axisY*.033f+axisZ*.031f)*window(2231,2255,2263,2276);
        float rise=arm;
        float stride=sinf(ph)*q.walk;
        P wrist=shoulder+R*(.082f+.004f*privateStance()+.014f*sinf(1.68f*t+side))+axisY*(-.595f+.044f*stride*stride)+front*(.087f+.168f*stride);
        P pole=R*.44f-front*.68f-axisY*.4f;
        P palmN=R+axisY*.09f;float close=q.fist;
        P handD=-axisY;float splay=.17f,grip=0;
        // Examine the hands in the sunlight. The open palm rotates to expose the knuckles before closing.
        float exam=watch*(rt?1.f:.84f);
        if(exam>0){
            wrist=lerp(wrist, R*(rt?.16f:.223f)+axisZ*.33f-axisY*(rt?.307f:.39f)+axisY*(.021f*sinf(t*3.4f)),exam);
            handD=lerp(handD,norm(axisZ*.705f+axisY*.77f-R*.224f),exam);
            // Tuck the elbows under the palms while looking at them.
            pole=lerp(pole,norm(R*.175f-axisY),exam);
            palmN=lerp(palmN,norm(axisZ*.781f-axisY*.77f+R*lerp(.36f,1.27f,step(978,1014))),exam);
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
        // Straighten the wrist on the long strokes. Let the knuckles lead
        // without damping the open fingers, loss of lift or orbital roll.
        const float drive=air*(window(1498,1536,1698,1704)+window(1729,1744,1777,1803)+window(3260,3339,4540,4568));
        if(drive>0.f){
            const float ease=max(0.f,-.162f-target.y);
            target+=drive*(axisY*(.012f+.43f*ease)+axisZ*.012f-R*.012f);
        }
        if(air>0){
            wrist=lerp(wrist,target,air);
            pole=lerp(pole,R*.89f-axisY*.331f+front*.06f,air);
            float roll=.036f+.069f*throttle+.173f*sinf(t*2.17f+side*.84f)+side*.43f*sinf(q.roll);
            roll+=.139f*cosf(.92f*t+1.36f*side)-.123f*reachChange-.104f*sm(.1f,.8f,fly);
            // Keep the knuckle arc legible as the lower hand banks. When
            // the elbow retracts, turn the dorsum slightly toward the eyes.
            const float cant=.065f+.57f*roll+1.53f*(-.115f-target.y)-.184f*reachChange;
            roll=lerp(roll,std::clamp(cant,-.46f,.48f),drive);
            // Pronation turns the knuckle line toward both eyes. Retain a
            // slight asymmetry between fists even under sustained thrust.
            roll-=drive*(.482f+.024f*side-.028f*throttle);
            palmN=lerp(palmN,axisY*.938f+R*roll+axisZ*.24f,air);
            handD=lerp(handD,axisZ+axisY*(-.143f+.162f*drive+side*bank*.19f+.045f*sinf(2.71f*t+side))-R*(.12f+.041f*throttle),air);
        }
        if(drift>0){
            wrist=lerp(wrist,R*(.438f+.126f*sinf(t*4+side))*1.17f+axisY*(.265f*sinf(t*6.6f+side)-.179f)+axisZ*(.178f+.134f*cosf(t*5+side)),drift);
            handD=lerp(handD,norm(wrist-shoulder),drift);
            pole=lerp(pole,R-axisY*.234f,drift);
            palmN=lerp(palmN,norm(R+axisY*sinf(t*3.3f)),drift);
            splay=lerp(splay,.92f,drift);
        }
        // In the first ascent the leading fingers fan into the airflow.
        // The right hand closes a beat before the left knuckles roll over.
        if(f>1699.f&&f<1757.f){
            float fan=rt?window(1704,1714,1716,1723):window(1700,1714,1723,1732);
            float lock=rt?window(1716,1721,1747,1757):window(1723,1727.6f,1747,1757);
            float lift=rt?window(1703,1712,1715,1725):window(1701,1715,1726,1740);
            P at=R*(rt?.287f:.231f)+axisZ*(rt?.371f:.332f)-axisY*(rt?.121f:.07f);
            at+=axisY*((rt?.004f:.012f)*cosf(7.3f*t+.71f*side));
            wrist=lerp(wrist,at,lift);
            pole=lerp(pole,R*.779f-axisY*.647f-axisZ*.123f,lift);
            palmN=lerp(palmN,R*(-.393f)+axisY*.54f-axisZ*.865f,fan);
            handD=lerp(handD,axisZ*.396f+axisY*.952f+R*.087f,fan);
            close=lerp(lerp(close,rt?.157f:.029f,fan),.986f,lock);
            splay=lerp(splay,rt?.783f:.989f,fan);
        }
        float climb=rt?window(1963,1975.8f,2326,2356):window(1962,1976.6f,2329,2357);
        if(climb>0){
            // Slide along the actual trench. The palms take the first blow
            // before either elbow can straighten or the torso can rise.
            float run=window(1967,1975.8f,1977,2017);
            float judder=window(1976.2f,1978.4f,1989,2016);
            P aim=R*(.278f+run*(rt?.047f:.074f))+axisZ*(.136f+run*(rt?.115f:.158f));
            aim+=judder*(axisZ*(.018f*sinf(17.29f*t+side))+.014f*R*cosf(13.91f*t+side*.632f));
            aim.y=max(-.695f,snow(aim)+.045f);
            float support=rt?1.f:window(1971.f,1976.f,2012.f,2038.f);
            P guide=lerp(R*.684f+axisY*.87f-axisZ*.97f,R*.49f+axisY*1.217f-axisZ*.85f,support);
            P dorsal=axisY+axisZ*.078f;
            P bearing=axisZ-axisY*.094f-R*(.219f+.108f*run);
            float curl=.074f+.043f*judder*(.56f+.44f*cosf(12.1f*t+side));
            float fan=.99f;
            grip=climb*(1.f-step(2026.5f,2038.7f))*sm(.892f,.724f,ground);
            braceHands(rt,aim,guide,dorsal,bearing,curl,fan,grip);
            if(rt){
                // The first reach clears the lip, hovers for a beat and snaps
                // down. Keep the contact in world space as the eye moves.
                float reach=step(2077.f,2085.5f);
                float forward=step(2081.5f,2104.4f);
                float seat=step(2103.55f,2106.84f);
                float drop=window(2104,2107.1f,2110,2118);
                float loaded=window(2105.15f,2107,2261,2267);
                float release=step(2261.f,2274.f);
                if(reach>0.f){
                    P hold=anchored({.21f,280.04f,2527.866f-.005f*step(2086.f,2104.f)});
                    float crown=snow(hold);
                    hold.y=crown+.0413f-.0034f*drop-.0081f*window(2105.15f,2107,2261,2269);
                    P advance=hold;
                    advance.x+=.026f*(1-forward);
                    advance.z-=.189f*(1-forward)+.113f*window(2071,2079,2081,2086);
                    advance.y+=.067f*(1-seat)-.081f*(1-forward);
                    advance.y+=.0054f*sinf(8.36f*t)*forward*(1-seat);
                    // Raise the index finger first, then roll down onto all
                    // four finger pads while the elbow swings to the side.
                    float extension=step(2078,2093);
                    P nose=axisZ*.981f+R*(.046f+.122f*forward);
                    nose+=axisY*(.31f*(1-extension)+.026f-.031f*drop);
                    P n=axisY+.064f*R+axisZ*.053f;
                    P thrust=R*.73f+axisY*.91f-axisZ*.81f;
                    // Open the elbow outwards as the shoulder comes over the rim.
                    // A purely overhead pull hides the face and folds the wrist back.
                    thrust=lerp(thrust,R*1.118f+axisY*.365f-axisZ*.621f,step(2137,2188));
                    thrust+=window(2137,2161,2171,2197)*(R*.264f-axisY*.371f);
                    thrust=lerp(thrust,localAxis({.24f,-.173f,-1.f}),.91f*window(2229,2251,2264,2275));
                    aim=lerp(aim,advance,reach);
                    guide=lerp(guide,thrust,reach);
                    dorsal=lerp(dorsal,n,reach);
                    bearing=lerp(bearing,nose,reach);
                    curl=lerp(curl,.116f-.044f*seat+.016f*drop+.007f*sinf(5.31f*t)*(1-seat),reach);
                    fan=lerp(fan,1.f,reach);
                    grip=max(grip,loaded);
                    if(release>0.f){
                        P swing=R*(.311f+.092f*sinf(2.51f*t)+.133f*window(2321,2339,2351,2357))+axisY*(-.723f+.074f*cosf(3.42f*t));
                        swing+=axisZ*(.076f-.243f*step(2257,2285)+.412f*window(2287,2315,2327,2351));
                        aim=lerp(aim,swing,release);
                        guide=lerp(guide,R*.72f-axisY*.31f-axisZ*.494f,release);
                        bearing=lerp(bearing,-axisY+axisZ*.13f-R*.194f,release);
                        dorsal=lerp(dorsal,R*.96f+axisZ*.187f,release);
                        fan=lerp(fan,.241f,release);
                        curl=lerp(curl,.218f+.067f*step(2272,2308),release);
                    }
                }
            }else{
                // The left arm sweeps out wide, lightens, then plants on
                // the far side of the opening after the first pull-up.
                float swing=step(2195.f,2221.1f);
                float forward=step(2219.2f,2230.2f);
                float seat=step(2228.25f,2232.33f);
                float release=step(2265.f,2287.f);
                float loaded=window(2230.3f,2232.6f,2265,2272.f);
                if(swing>0.f){
                    P hold=anchored({-.349f,280.05f,2528.071f});
                    hold.y=snow(hold)+.047f-.0192f*window(2228,2232.4f,2265,2272);
                    P wide=R*.541f-axisY*.19f+axisZ*.209f;
                    P advance=hold+axisY*(.137f*(1-seat));
                    aim=lerp(aim,lerp(wide,advance,forward),swing);
                    guide=lerp(guide,R*1.071f+axisY*.31f-axisZ*.837f,swing);
                    dorsal=lerp(dorsal,axisY+R*.127f+axisZ*.149f,swing);
                    bearing=lerp(bearing,lerp(R*.543f+axisZ*.764f-axisY*.132f,axisZ+R*.16f-axisY*.045f,forward),swing);
                    curl=lerp(curl,.178f-.103f*forward+.032f*seat,swing);
                    fan=lerp(fan,.891f+.105f*seat,swing);
                    grip=max(grip,loaded);
                    if(release>0.f){
                        float climbStep=window(2285,2308,2322,2342);
                        float clearKnee=window(2274,2289,2298,2311);
                        P swing=R*(.341f+.063f*climbStep+.214f*clearKnee)+axisY*(-.749f+.172f*climbStep+.244f*clearKnee);
                        swing+=axisZ*(.133f-.371f*climbStep-.202f*clearKnee+.041f*sinf(2.82f*t));
                        aim=lerp(aim,swing,release);
                        guide=lerp(guide,R*.73f-axisY*.24f-axisZ*.53f,release);
                        bearing=lerp(bearing,-axisY+axisZ*.129f-R*.192f,release);
                        dorsal=lerp(dorsal,R*.96f+axisZ*.16f,release);
                        fan=lerp(fan,.192f,release);
                        curl=lerp(curl,.151f+.116f*step(2301,2334),release);
                    }
                }
            }
            // Fixed bearings avoid smearing the planted fingers when
            // the eyes track across the rim independently of the shoulders.
            float locked=rt?window(2096,2106,2260,2271):window(2226,2232,2265,2275);
            bearing=lerp(bearing,localAxis(norm({side*.157f,rt?.007f:-.021f,1.f})),locked);
            dorsal=lerp(dorsal,localAxis(norm({side*.047f,1.f,.037f})),locked);
            float palmLift=rt?window(2261,2267,2271,2279):window(2265,2272,2279,2287);
            aim.y+=.087f*palmLift;
            // Wrist releases under gravity once the knee reaches the shelf.
            // A small outward roll clears the leading thigh.
            float pend=rt?window(2261,2274,2326,2344):window(2265,2278,2321,2341);
            if(pend>0.f){
                float take=window(2287,2298,2307,2318);
                float carry=window(2298,2318,2324,2342);
                float press=window(2268,2276,2279,2290);
                P drop=chest+R*(rt?.299f+.055f*press:.317f+.124f*take);
                drop=drop-axisY*(rt?.593f-.116f*carry:.573f-.139f*take);
                drop+=axisZ*(rt?.059f+.094f*press-.116f*take+.127f*carry:.076f+.063f*press-.183f*take);
                aim=lerp(aim,drop,pend);
                guide=lerp(guide,R*.37f-axisY*.18f-axisZ*.68f,pend);
                bearing=lerp(bearing,-axisY+axisZ*.118f-R*.14f,pend);
                dorsal=lerp(dorsal,R*.907f+axisZ*.238f,pend);
                curl=lerp(curl,.246f+.035f*take,pend);
            }
            if(!rt){
                aim+=(axisY*.127f-axisZ*.076f)*window(2195,2202,2210,2220);
                // Unweight the left hand, keeping the fingertips clear of
                // the rolled edge until the whole palm is above the shelf.
                aim=aim-localAxis(axisZ)*(.133f*window(2150,2183,2197,2211));
            }
            wrist=lerp(wrist,aim,climb);
            pole=lerp(pole,guide,climb);
            palmN=lerp(palmN,norm(dorsal),climb);
            handD=lerp(handD,norm(bearing),climb);
            close=lerp(close,curl,climb);
            splay=lerp(splay,fan,climb);
        }
        // A reflexive cross in front of the face. The right forearm takes
        // the impact, outside of the nearer left forearm. The hands stay
        // open and the line of sight runs above the crossing.
        float guard=rt?window(1936,1945,1970.2f,1976.42f):window(1937,1946,1968.8f,1976.16f);
        if(guard>0.f){
            float crossIn=rt?step(1943.5f,1950.8f):step(1944.1f,1950.2f);
            float strike=window(1951.47f,1953.4f,1954.9f,1958.7f);
            float buckle=window(1952.f,1954.2f,1955.5f,1962.f);
            float shake=window(1951.5f,1952.6f,1957.9f,1961.8f);
            float slip=rt?step(1958.55f,1968.95f):step(1957.9f,1967.3f);
            float fall=rt?step(1959.6f,1974.3f):step(1959.1f,1972.7f);
            float kick=window(1957.f,1959.83f,1960.633f,1965.f);
            float travel=rt?.284f:.118f;
            float farSide=rt?.068f:.065f;
            P block=R*lerp(.221f,-farSide,crossIn);
            block+=axisY*lerp(-.268f,rt?-.167f:-.101f,crossIn);
            block+=axisZ*lerp(rt?.291f:.137f,travel,crossIn);
            block=block-axisZ*((rt?.022f:.033f)*strike+.009f*buckle);
            block+=axisY*(-.019f*buckle+.009f*side*strike+.014f*kick);
            block+=axisX*(-.016f*strike+.0037f*shake*sinf(38.f*t));
            // On clearing the ice the arms lag the head. Gravity takes the
            // wrists first and the relaxed fingers trail the forearms.
            P limp=R*(.303f+.064f*sinf(2.43f*t+side*.72f));
            limp+=axisY*(-.21f-.376f*fall+.034f*sinf(4.7f*t+side));
            limp+=axisZ*(.274f-.15f*fall+.054f*side);
            P reach=lerp(block,limp,slip);
            reach.z+=(rt?.033f:-.088f)*window(1958.2f,1961.15f,1963.2f,1966.7f);
            reach.y-=.096f*fall*(1-slip);
            P direction=lerp(axisZ*.81f+axisY*.41f-R*.219f,
                             axisY*(rt?.64f:.593f)-R*.748f+axisZ*(rt?.258f:.059f),crossIn);
            P loose=axisZ*(.806f-.32f*fall)-axisY*(.225f+.779f*fall)-R*.097f;
            P dorsal=lerp(axisY*.57f-axisZ*.73f+R*.123f,-axisZ+axisY*.232f-R*.128f,crossIn);
            P freeBack=axisY*(1.f-.112f*fall)+axisZ*(.17f+.709f*fall)+R*.337f;
            P guide=rt?R*1.83f-axisY*.174f+axisZ*.61f:R*1.74f-axisY*1.03f+axisZ*.149f;
            wrist=lerp(wrist,reach,guard);
            pole=lerp(pole,norm(guide),guard);
            handD=lerp(handD,norm(lerp(direction,loose,slip)),guard);
            palmN=lerp(palmN,norm(lerp(dorsal,freeBack,slip)),guard);
            float limpCurl=.213f+.045f*sinf(4.69f*t+.77f*side);
            close=lerp(close,lerp(.084f+.048f*strike+.032f*buckle,limpCurl,slip),guard);
            splay=lerp(splay,lerp(.68f+.173f*strike,.345f,slip),guard);
        }
        const float brace=rt?window(2969,2994,3225,3244):0.f;
        if(kneel>0){
            if(rt){
                // The shoulder lowers first. The forearm turns inward as a
                // unit and the knuckles roll on to a fixed patch of snow.
                // The elbow follows the circle of valid two-bone solutions.
                float rollIn=step(3026.f,3046.f);
                float release=step(3225.f,3231.5f);
                float weight=window(3022.f,3039.f,3225.f,3230.f);
                const float down=step(2976.f,3038.f);
                static constexpr std::array<std::pair<float,P>,7> curl={{
                    {2976,{.144f,0,0}},{2990,{.291f,0,0}},{3004,{.44f,0,0}},
                    {3015,{.566f,0,0}},{3021,{.844f,0,0}},{3025,{.986f,0,0}},{3029,{1.f,0,0}}
                }};
                close=lerp(close,profile(curl,f).x,window(2951.f,2979.f,3234.f,3244.f));
                P approach=R*(.294f-.048f*down);
                approach+=axisZ*(.094f+.083f*step(2962,3023)+.026f*sinf(PI*down));
                // The four fingers roll in first, leaving room for the
                // trailing thumb. Contact starts at F3026 and pressure builds.
                splay=lerp(splay,.032f,brace);
                static constexpr std::array<std::pair<float,P>,11> reach={{
                    {2935,{.502f,0,0}},{2965,{.427f,0,0}},{2982,{.363f,0,0}},
                    {2992,{.301f,0,0}},{3005,{.229f,0,0}},{3015,{.162f,0,0}},
                    {3023,{.1101f,0,0}},{3026,{.09428f,0,0}},
                    {3028,{.0916f,0,0}},{3033,{.0901f,0,0}},{3047,{.0897f,0,0}}
                }};
                P lock=anchored({.23f,280.f,2529.074f});
                const float y=profile(reach,f).x-.00037f*window(3022,3026,3028,3034);
                P goal=lerp(approach,lock,step(2984.f,3028.f));
                goal.y=snow(goal)+y;
                P freeArm=R*.201f+axisZ*.253f-axisY*.687f;
                goal=lerp(goal,freeArm,release)+axisY*.067f*window(3225,3231,3232,3239);
                wrist=lerp(wrist,goal,kneel);
                float turn=.719f+.149f*step(3004,3032);
                P back=norm(R*cosf(turn)+axisZ*sinf(turn));
                back=lerp(back,localAxis(norm({.65f,0.f,.76f})),weight);
                const float tuck=.05f+.56f*step(3003,3026);
                back=norm(lerp(back,localAxis({cosf(tuck),0.f,sinf(tuck)}),brace));
                palmN=lerp(palmN,back,kneel);
                P descent=localAxis(norm({.069f-.155f*rollIn,-1.f,.015f+.105f*rollIn}));
                // Carry the fist on a fixed bearing once the knuckles seat.
                descent=norm(lerp(descent,localAxis(norm({-.215f,-1.f,.189f})),brace));
                // The knuckles roll into the support from the outer edge.
                float banking=window(3012.f,3024.f,3026.f,3042.f);
                const P across=localAxis({cosf(0.63800000f),0.f,sinf(0.63800000f)});
                auto rock=[&](P vec){
                    const float a=0.35500000f*banking;
                    float u=dot(vec,across),v=vec.y;
                    return vec+across*(u*(cosf(a)-1.f)-v*sinf(a))
                              +axisY*(u*sinf(a)+v*(cosf(a)-1.f));
                };
                if(banking>0.f){
                    const P fulcrum=across*(-.037f)-axisY*.089f;
                    wrist+=fulcrum-rock(fulcrum);
                    // Match the compliant surface before compression at 48 Hz.
                    static constexpr float height[] = {0.000000000f,0.000000000f,0.000000000f,0.000000000f,0.000000000f,0.000000000f,0.000000000f,-0.000079063f,-0.000183000f,-0.000303750f,-0.000422250f,-0.000501250f,-0.000524250f,-0.000596750f,-0.000626500f,-0.000606938f,-0.000463750f,-0.000256438f,-0.000044250f,0.000152750f,0.000383250f,0.000665625f,0.000971000f,0.001117000f,0.001219000f,0.001305000f,0.001377000f,0.001437000f,0.001484000f,0.001508000f,0.001493000f,0.001454000f,0.001400000f,0.001332000f,0.001264000f,0.001216000f,0.001157000f,0.001092000f,0.001021000f,0.000945000f,0.000866000f,0.000782000f,0.000700000f,0.000611000f,0.000521000f,0.000430000f,0.000339000f,0.000271000f,0.000239000f,0.000207000f,0.000182000f,0.000152000f,0.000124000f,0.000098000f,0.000074000f,0.000053000f,0.000035000f,0.000020000f,0.000009000f,0.000002000f,0.000000000f};
                    float k=std::clamp((f-3012.f)*2.f,0.f,60.f);
                    int i=min(59,int(k));
                    wrist.y+=lerp(height[i],height[i+1],k-i);
                    descent=norm(rock(descent));palmN=norm(rock(palmN));
                }
                handD=lerp(handD,descent,kneel);
                P high=lerp(R*.126f+axisY*.66f+axisZ*.196f,R*.193f+axisY*.693f+.792f*axisZ,step(2966.f,3038.f));
                high=lerp(high,R*.53f+.485f*axisY+.068f*axisZ,release);
                // Route the elbow to the outside of the rib cage. Keeping
                // the upper arm behind the cuff avoids eclipsing the fist.
                high=lerp(high,norm(R+axisY*.12f-axisZ*.156f),brace);
                const float choice=window(2920.f,2968.f,3232.f,3244.f);
                pole=lerp(pole,high,choice);
            }else{
                wrist=lerp(wrist,R*.361f-axisZ*.547f-axisY*.277f,kneel);
                palmN=lerp(palmN,R,kneel);handD=lerp(handD,-axisZ-.24f*axisY,kneel);
                pole=lerp(pole,axisY*.91f-axisZ+.44f*R,kneel);
            }
        }
        if(f>4568.f)orbitalReach(side,wrist,pole,palmN,handD,close,splay);
        if(rt&&f>2058.f&&f<2087.6f){
            // A single reach from the compression point, sliding clear of
            // the vertical bank. Fingers emerge over the line at F2084.
            static constexpr std::array<std::pair<float,P>,10> sweep={{
                {2058,{.292f,-.815f,-.511f}},{2064,{.314f,-.780f,-.538f}},
                {2070,{.336f,-.669f,-.560f}},{2075,{.345f,-.482f,-.536f}},
                {2079,{.332f,-0.302f,-0.504f}},{2082,{.287f,-0.147f,-0.454f}},
                {2084,{.250f,-.05f,-0.405f}},{2085,{.236f,-0.005f,-0.369f}},
                {2086,{.230f,0.028f,-0.328f}},{2088,{.226f,.050f,-.280f}}}};
            float arc=window(2058,2066,2083.6f,2087.6f);
            wrist=lerp(wrist,anchored(P{0.f,280.f,2528.f}+profile(sweep,f)),arc);
            float g=step(2065,2085);
            P guide=localAxis(norm({.66f+.31f*sinf(g*PI),-.51f+1.24f*g,-.741f+.096f*g}));
            pole=lerp(pole,guide,arc);
            handD=lerp(handD,localAxis(norm({-.32f+.39f*g,1.f-.58f*g,.59f+.44f*g})),arc);
            palmN=lerp(palmN,localAxis(norm({.078f,.46f+.54f*g,-.91f+.57f*g})),arc);
        }
        // Unweight the heel of each hand first, then release the fingers.
        // The tangent and dorsal frame travel together into the hanging arm.
        const float unload=rt?2261.f:2265.f;
        if(f>unload&&f<unload+19.f){
            float phase=step(unload,unload+15.0000f);
            float relax=window(unload,unload+1.25f,unload+15.0000f,unload+19.f);
            float azimuth=side*lerp(.1557f,-.855f,phase);
            float pitch=lerp(rt?.007f:-.021f,-1.392f,phase);
            P across=localAxis({cosf(azimuth),0,-sinf(azimuth)});
            P ahead=localAxis({sinf(azimuth),0,cosf(azimuth)});
            P bearing=ahead*cosf(pitch)+axisY*sinf(pitch);
            P normal=axisY*cosf(pitch)-ahead*sinf(pitch);
            float roll=lerp(.047f,2.108f,phase);
            P back=normal*cosf(roll)+across*(side*sinf(roll));
            handD=norm(lerp(handD,bearing,relax));
            palmN=norm(lerp(palmN,back,relax));
            if(rt){
                float stay=window(2261,2263.75,2270,2277);
                float offset=dot(wrist,localAxis(axisZ))+(q.z-2528.f);
                float lead=-.139f+.31f*step(2261,2276);
                wrist+=localAxis(axisZ)*(stay*.82f*(lead-offset));
            }
        }
        if(rt){
            // Shift support to the elbow during the most extended wrist
            // pose. Lead the release with the carpus so the little finger
            // rises clear before the hand pronates across the ice lip.
            pole=lerp(pole,norm(R*.54f+axisY*.125f-axisZ),.46f*window(2166,2186,2203,2224));
            wrist.y+=.018f*window(2261,2266,2268,2274)+.002f*window(2081,2084.5f,2085,2089);
        }
        if(f>=1975.f&&f<2358.f){
            float touch=window(1975,1976.6f,2347,2358);
            wrist=lerp(wrist,settleSnow(wrist,.0347f),touch);
        }
        if(f>4574.f && f<4651.f){
            // During the brake the flight image sweeps up into the sun.
            // Raise the leading shoulder, open to a V, then relax from the
            // elbows. The eyes are already moving down toward the horizon.
            const float lead=f-.93f*side;
            static constexpr std::array<std::pair<float,P>,14> arc={{
                {4574,{-.044f,.462f,.423f}},{4583,{-.035f,.46f,.404f}},
                {4591,{-.073f,.41f,.428f}},{4596,{-.101f,.508f,.358f}},
                {4601,{-.078f,.593f,.226f}},{4607,{-.043f,.628f,.125f}},
                {4612,{.059f,.607f,.117f}},{4617,{.201f,.549f,.172f}},
                {4623,{.467f,.322f,.202f}},{4629,{.531f,.091f,.147f}},
                {4635,{.436f,-.183f,.151f}},{4641,{.263f,-.379f,.106f}},
                {4646,{.161f,-.526f,.134f}},{4651,{.103f,-.602f,.095f}}
            }};
            float w=window(4574.f,4586.f,4641.f,4651.f);
            P local=profile(arc,lead);
            local.x*=side;
            float offset=window(4579.f,4588.f,4596.f,4601.f);
            local.y+=.052f*offset*side;
            local.z-=.067f*offset*side;
            auto toLocal=[&](P v){return rotX(v,q.pitch*.92f*fly);};
            wrist=lerp(wrist,shoulder+toLocal(local),w);
            float free=window(4593.f,4605.f,4622.f,4649.f);
            P liftAxis=norm(local+P{-.133f*side,.093f,.158f});
            handD=norm(lerp(handD,toLocal(liftAxis),.68f*free));
            pole=lerp(pole,toLocal(P{.622f*side,-.39f,-.417f}),.8f*w);
        }


        // The near forearm rests above the lead knee. The far hand swings
        // through once to counterbalance the heel leaving the snow.
        if(f>2287.f&&f<2360.f){
            static constexpr std::array<std::pair<float,P>,17> nearArm={{
                {2288,{.306f,.544f,.095f}},{2294,{.341f,.56f,.177f}},{2300,{.367f,.645f,.251f}},
                {2306,{.337f,.767f,.376f}},{2311,{.291f,.643f,.449f}},{2316,{.263f,.621f,.513f}},
                {2320,{.261f,.64f,.589f}},{2324,{.264f,.653f,.625f}},{2327,{.269f,.681f,.673f}},
                {2330,{.296f,.689f,.756f}},{2333,{.344f,.711f,.762f}},{2336,{.39f,.717f,.736f}},
                {2339,{.366f,.792f,.672f}},{2343,{.333f,.837f,.623f}},{2348,{.287f,.859f,.674f}},
                {2354,{.263f,.902f,.849f}},{2360,{.251f,.91f,.92f}}}};
            static constexpr std::array<std::pair<float,P>,14> farArm={{
                {2314,{-.352f,.446f,.402f}},{2317,{-.328f,.419f,.479f}},
                {2320,{-.264f,.423f,.628f}},{2323,{-.267f,.51f,.823f}},
                {2325,{-.28f,.59f,.908f}},{2327,{-.31f,.644f,.943f}},
                {2329,{-.326f,.675f,.934f}},{2332,{-.322f,.77f,.932f}},
                {2335,{-.31f,.808f,.936f}},{2338,{-.285f,.887f,.956f}},
                {2342,{-.26f,.94f,.998f}},{2347,{-.28f,.922f,1.037f}},
                {2353,{-.267f,.912f,.984f}},{2360,{-.270f,.91f,.939f}}}};
            float mix=window(rt?2288:2314,rt?2299:2320,2352,2360);
            float balance=window(2316,2326,2329,2337);
            float load=window(2294,2303,2326,2335);
            float ahead=rt?.105f+.861f*load:.153f+.287f*balance+.189f*window(2334,2342,2347,2355);
            P goal=rt?profile(nearArm,f):profile(farArm,f);
            float gather=rt?window(2296,2307,2329,2338):window(2316,2324,2332,2340);
            if(rt)goal.x+=.016f*gather;
            if(rt)goal.x+=.016f*window(2345,2349,2352,2356);
            P extension=localAxis({side*.058f,-cosf(ahead),sinf(ahead)});
            P normal=localAxis({side*.96f,.103f,.087f});
            if(rt)normal=lerp(normal,axisY*.63f+R*.667f+axisZ*.376f,load);
            else normal=lerp(normal,axisY*.61f+R*.743f+axisZ*.27f,gather);
            wrist=lerp(wrist,anchored(P{0,280,2528}+goal),mix);
            pole=lerp(pole,localAxis({side*(rt?.432f:1.26f),-.269f,-.92f}),mix);
            handD=norm(lerp(handD,extension,mix));
            palmN=norm(lerp(palmN,normal,mix));
            // Release the grip in the fingertips after the counter-swing.
            close=lerp(close,(rt?.23f:.186f)+.06f*step(2330,2345)+(rt?.277f:.239f)*gather,mix);
            splay=lerp(splay,.105f,gather);
        }
        float span=len(wrist-shoulder);
        float radius=.647f+.0072f*window(2256,2263,2266,2272);
        if(span>radius)wrist=shoulder+norm(wrist-shoulder)*radius;
        P elbow=joint(shoulder,wrist,pole,.346f,.306f);
        P dir=norm(lerp(norm(wrist-elbow),norm(handD),.78f+.21f*max(climb,kneel)));
        // Let each fist follow the descending forearm as the gaze lifts.
        const float settle=window(1020,1045,1060,1110);
        if(drive+settle>0.f)dir=norm(lerp(dir,norm(wrist-elbow),.596f*drive+.53f*settle));
        if(f>2287.f&&f<2360.f){
            float carry=window(2287,2298,2353,2360);
            dir=norm(lerp(dir,norm(wrist-elbow),carry*(rt?.645f:.475f)));
        }
        if(rt&&f>2914.f&&f<3290.f){
            // Axial load through the middle metacarpal. A relaxed hand
            // follows the forearm during descent and immediately after release.
            float support=window(3002,3027,3226,3232);
            P shaft=norm(wrist-elbow);
            const float guide=lerp(.277f+.515f*support,.41f+.59f*support,brace);
            P led=norm(lerp(shaft,dir,guide));
            dir=norm(lerp(dir,led,window(2914,2949,3258,3290)));
        }
        if(!rt&&f>2914.f&&f<3290.f){
            float line=window(2914,2949,3258,3290);
            dir=norm(lerp(dir,norm(wrist-elbow),line*(.683f+.146f*kneel)));
        }
        // Relax the radial deviation at the two changes of thrust.
        if(f>4576.f){
            float align=window(4576,4584,4592,4602)+window(4679,4684,4687,4693)+window(4704,4710,4714,4722);
            dir=norm(lerp(dir,norm(wrist-elbow),.222f*align));
        }
        sleeve(shoulder,elbow,wrist,side,dir,norm(palmN));
        hand(wrist,dir,norm(palmN),side,close,splay,norm(wrist-elbow),grip);
    }


    // The opening walk and launch sites use irregular triangle grids. Preserve
    // the split of each quad so the weighted toe or heel hits the exact face.
    float launchHeight(P local)const{
        struct Field{
            std::vector<float> columns,rows,height;
            Field(){
                std::ifstream in("work/set0.vtx",std::ios::binary);
                std::array<V,2048> block;
                while(in){
                    in.read(reinterpret_cast<char*>(block.data()),sizeof(block));
                    size_t n=in.gcount()/sizeof(V);
                    for(size_t i=0;i<n;i++){
                        auto p=block[i].p;
                        if(block[i].m!=1.f||std::abs(p.x)>12.f||p.z< -14.f)continue;
                        if(p.z>1450.f)return;
                        if(rows.empty()||rows.back()!=p.z)rows.push_back(p.z);
                        if(rows.size()==1)columns.push_back(p.x);
                        height.push_back(p.y);
                    }
                }
            }
        };
        static const Field grid;
        auto& x=grid.columns;auto& z=grid.rows;
        if(x.size()<2||z.size()<2||grid.height.size()!=x.size()*z.size())return 0.f;
        P p=rotY(local,q.yaw-q.head)+eye;
        auto cell=[](const std::vector<float>& v,float x){
            auto at=std::upper_bound(v.begin(),v.end(),x);
            return std::clamp(int(at-v.begin())-1,0,int(v.size())-2);
        };
        int i=cell(x,p.x),j=cell(z,p.z);
        float u=sat((p.x-x[i])/(x[i+1]-x[i])),t=sat((p.z-z[j])/(z[j+1]-z[j]));
        auto a=grid.height.data()+j*x.size()+i,b=a+x.size();
        float h=u+t<1.f?(1.f-u-t)*a[0]+u*a[1]+t*b[0]
                        :(u+t-1.f)*b[1]+(1.f-u)*b[0]+(1.f-t)*a[1];
        // The level metal ramp covers the snow under the doorway.
        h=lerp(max(0.f,h),h,sm(.05f,.45f,p.z));
        return h-q.ground;
    }
    float upright()const{
        return (1.f-step(1238.f,1262.f))+window(2327.f,2354.f,2917.f,2964.f)
                +window(4594.f,4627.f,4695.f,4712.f);
    }

// At the launch the rear knee is released a few frames before the front
// sole. Relative hip offsets avoid a world-space target dragging the leg
// as the camera accelerates. Angles are measured from the downward normal.
struct Departure {P knee,ankle;};
Departure clearBank(P top)const{
    static constexpr std::array<std::pair<float,P>,10> arc={{
        {3226,{1.21f,-1.662f,.063f}},{3228,{1.36f,-1.636f,.081f}},
        {3230,{1.447f,-1.57f,.091f}},{3231,{1.442f,-1.531f,.098f}},
        {3232,{1.263f,-1.48f,.115f}},{3234,{.924f,-1.24f,.112f}},
        {3238,{.624f,-.876f,.091f}},{3242,{.527f,-.525f,.079f}},
        {3245,{.48f,-.489f,.076f}},{3253,{.263f,-.794f,.079f}}}};
    float straight=step(3232,3246);
    P j=profile(arc,f);
    auto segment=[](float a,float x,float length){
        float r=sqrtf(max(.0001f,length*length-x*x));
        return P{x,-r*cosf(a),r*sinf(a)};
    };
    P k=top+localAxis(segment(j.x,j.z,.418f+.083f*straight));
    return {k,k+localAxis(segment(j.y,.177f-.215f*step(3232,3241),.423f+.087f*straight))};
}
struct Takeoff {
    float w=0.f, turn=0.f, pressure=0.f, clear=0.f;
};
Takeoff takeoffSole(bool rt,P top,P& ankle,float& angle)const{
    Takeoff p;
    p.w=window(2914,2915,3242,3254);
    if(p.w<=0.f)return p;
    float stride=step(2924.5f,2977);
    p.turn=.0947f*(rt?1.f:-1.f)-(rt?.39f*stride:0.f);
    float pitch=rt?-2.51f*stride+1.0f*step(3230,3245):-1.48f*step(3231,3242);
    angle=lerp(angle,pitch,p.w);
    P contact=rt?P{.154f+.132f*stride,.105f,.721f-.438f*(stride+.197f*sinf(PI*stride))}:P{-.188f,.105f,.882f};
    P goal=anchored(contact+P{0.f,280.f,2528.f});
    if(rt){
        p.clear=.052f*window(2921,2951,2956,2985.5f);
        p.pressure=1.f-step(3226,3226.5f);
        if(f>3226.f){
            P heel=anchored({.286f,280.092f,2528.283f});
            goal=lerp(heel,clearBank(top).ankle,step(3226,3230));
        }
    }else{
        p.pressure=1.f-step(3231,3231.5f);
        if(f>3231.f){
            static constexpr std::array<std::pair<float,P>,9> action={{
                {3231,{.11f,-.136f,.504f}},{3231.5f,{.126f,-.168f,.489f}},
                {3232,{.097f,-.236f,.461f}},{3233,{.018f,-.382f,.416f}},
                {3235,{-.053f,-.566f,.365f}},{3238,{-.079f,-.705f,.282f}},
                {3242,{-.061f,-.861f,.077f}},{3245,{-.046f,-.908f,-.114f}},
                {3253,{-.025f,-.89f,-.364f}}}};
            goal=lerp(goal,top+localAxis(profile(action,f)),step(3230.9f,3231.5f));
        }
    }
    ankle=lerp(ankle,goal,p.w);
    return p;
}
P takeoffKnee(bool rt,P top,P ankle,P knee){
    float w=window(2914,2933,3242,3254);
    if(w<=0.f)return knee;
    float down=step(2924,2973);
    P pole=localAxis(rt?P{.11f-.305f*down,-.27f*down,.96f}:P{-.314f-.63f*step(2950,3013)-.38f*window(3224,3230,3233,3245),.72f*down,.956f});
    const float straighten=step(3232,3245);
    float upper=.442f+.059f*straighten,lower=.426f+.084f*straighten;
    P bend=joint(top,ankle,pole,upper,lower);
    if(rt){
        P plant=anchored({.109f,280.0572f-.00135f*window(2962,2973.5f,2973.5f,2983),2528.669f});
        if(f>3226.f)plant=lerp(plant,clearBank(top).knee,step(3226,3230));
        bend=lerp(bend,plant,window(2956,2973.5f,3237,3245));
    }
    return lerp(knee,bend,w);
}

    void lower(float side){
        bool rt=side>0;P R=right*side;
        float tall=upright();
        P top=hip+R*.09f+up*(.037f*tall);
        float phase=q.phase+(rt?0:PI);
        float ph=remainderf(phase,2.f*PI);
        // A planted foot travels backwards in actor space at exactly the camera's
        // walking speed. Lift and heel roll only occur during the return stroke.
        constexpr float contact=1.574f,stride=.746f/PI;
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
        float bound=window(1269,1281,1306,1319)+window(1322,1336,1361,1377)+window(1379,1396,1447,1461);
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
        float scramble=window(2138,2158,2343,2357);
        if(scramble>.0f){
            P brace=wallPoint(side*.193f,-1.596f+.046f*side,.133f);
            brace.z=std::clamp(brace.z,-1.21f,.044f);
            brace=settleSnow(brace,.112f);
            P push=R*.674f+axisZ*.526f+axisY*.205f;
            // The leading knee breaks over the lip first. The weight then
            // shifts onto that foot, freeing the trailing boot to step up.
            float kick=rt?step(2280,2305):step(2241,2261);
            float clear=rt?step(2304,2326):step(2275,2298);
            float plant=rt?step(2331,2347):step(2300,2316);
            if(kick>0.f){
                static constexpr std::array<std::pair<float,P>,7> leftBoot={{
                    {2255,{-.19f,279.649f,-.55f}},{2268,{-.237f,279.799f,-.498f}},
                    {2278,{-.265f,279.949f,-.434f}},{2291,{-.281f,280.229f,-.09f}},
                    {2304,{-.20f,280.27f,.47f}},{2315,{-.154f,280.105f,.77f}},
                    {2321,{-.154f,280.105f,.77f}}}};
                static constexpr std::array<std::pair<float,P>,6> rightBoot={{
                    {2294,{.18f,279.857f,-.54f}},{2305,{.173f,279.935f,-.418f}},
                    {2322,{.203f,280.163f,-.08f}},{2333,{.164f,280.235f,.43f}},
                    {2346,{.153f,280.105f,.856f}},{2350,{.153f,280.105f,.856f}}}};
                P planted=rt?profile(rightBoot,f):profile(leftBoot,f);
                planted.z+=2528.f;
                planted=anchored(planted);
                planted.y=lerp(planted.y,snow(planted)+.104f,plant);
                brace=lerp(brace,planted,kick);
                P ahead=rt?axisZ*.719f+R*.301f:axisZ*.796f+R*.234f+axisY*(1.472f*window(2284,2305,2319,2343));
                push=lerp(push,ahead,clear);
            }
            ankle=lerp(ankle,brace,scramble);
            pole=lerp(pole,push,scramble);
            toeAngle=lerp(toeAngle,(1.016f+.142f*side)*(1-clear)-.079f*(clear-plant),scramble);
        }
        float bootLoad=0.f;
        braceBoot(rt,ankle,pole,toeAngle,bootLoad);
        if(rt)rearStep(ankle,toeAngle,bootLoad);else leadStep(ankle,pole,toeAngle,bootLoad);
        toeHold(rt,ankle,pole,toeAngle,bootLoad);
        if(rt&&f>2312.f&&f<2338.f){
            float carry=1.f-step(2328,2338);
            toeAngle=lerp(toeAngle,-.91f-.395f*step(2314,2323),carry);
            ankle.y+=.15f*window(2318,2324,2325,2334);
        }
        if(f>4571.f && f<4643.f){
            // The feet lag the shoulders briefly, then the weight of the
            // boots lengthens the knees. Let one boot fall before the other.
            float ease=window(4571.f,4591.f,4619.f,4643.f);
            float drop=step(4586.f,4610.f);
            P hang=top-up*(.991f+.009f*drop-.007f*side)
                    +R*(.038f+.017f*drop)
                    +front*(.003f+.032f*side-.079f*window(4575.f,4587.f,4592.f,4617.f));
            ankle=lerp(ankle,hang,ease);
            toeAngle=lerp(toeAngle,-1.093f-tilt+.55f*drop+.055f*side,ease);
        }

        if(rt&&f>2261.f&&f<2325.f){
            // Carry the entire shin over the convex ice edge before the
            // patella settles. The foot leaves its last foothold *behind* the
            // knee. Keeping the toe pinned here would fold the boot on the rim.
            static constexpr std::array<std::pair<float,P>,13> rearArc={{
                {2261,{.160f,-.486f,-.580f}},{2264,{.174f,-.356f,-.552f}},
                {2266,{.182f,-.242f,-.556f}},{2268,{.190f,-.112f,-.596f}},
                {2270,{.193f,.022f,-.592f}},{2273,{.190f,.091f,-.539f}},
                {2276,{.181f,.112f,-.516f}},{2280,{.177f,.109f,-.515f}},
                {2312,{.177f,.109f,-.515f}},{2316,{.185f,.147f,-.475f}},
                {2320,{.201f,.213f,-.352f}},{2323,{.213f,.278f,-.209f}},
                {2326,{.213f,.319f,.001f}}}};
            float shift=window(2261,2265,2321,2325);
            ankle=lerp(ankle,anchored(P{0.f,280.f,2528.f}+profile(rearArc,f)),shift);
            toeAngle=lerp(toeAngle,-.627f-.997f*step(2263,2273)+.301f*step(2311,2324),shift);
            bootLoad*=1.f-shift;
        }
        ankle=weightShift(rt,false,ankle);
        bootFollow(rt,toeAngle,bootLoad);
        auto exit=takeoffSole(rt,top,ankle,toeAngle);
        P toe=norm(axisZ*cosf(toeAngle)+axisY*sinf(toeAngle)+R*(.132f-.077f*flight));
        P shoeRight=norm(lerp(right,localAxis(axisX),window(1999,2016,2915,2933)));
        toe=norm(lerp(toe,localAxis(norm({side*.095f*cosf(toeAngle),sinf(toeAngle),cosf(toeAngle)})),window(1999,2016,2915,2933)));
        if(exit.w>0.f){
            const float sy=sinf(exit.turn),cy=cosf(exit.turn);
            P forward=localAxis({sy,0,cy});
            shoeRight=norm(lerp(shoeRight,localAxis({cy,0,-sy}),exit.w));
            toe=norm(lerp(toe,forward*cosf(toeAngle)+axisY*sinf(toeAngle),exit.w));
        }
        P shoeUp=norm(cross(toe,shoeRight));
        static constexpr std::array<std::pair<float,P>,16> shoe={{
            {-76,{.05f,-54,-54}},{-72,{16,-27,-76}},{-65,{29,-12,-94}},{-56,{36,5,-101}},
            {-37,{39,18,-104}},{0,{42,30,-104}},{31,{42,18,-101}},{67,{42,-2,-98}},
            {97,{48,-21,-100}},{127,{53,-33,-104}},{156,{52,-38,-104}},{181,{49,-41,-101}},
            {202,{43,-45,-96}},{218,{32,-49,-91}},{229,{19,-55,-84}},{234,{.05f,-67,-67}}}};
        // A cutaway under the medial arch and a toe box which follows the
        // first metatarsal. Use this identical surface in the contact solve.
        auto contour=[&](float dist,P dims,float a){
            float x=sgnPow(sinf(a),.749f),y=sgnPow(cosf(a),.537f);
            float inner=-side*x,arch=bump(dist-49.f,44.f);
            float box=sm(93.f,215.f,dist),cap=sm(234.f,218.f,dist);
            float brim=sm(-.94f,-.61f,y)*sm(-.31f,-.55f,y);
            float instep=sm(-.37f,.90f,y);
            float amount=.5f*(1.f+y);
            float width=dims.x*(1.f-.092f*instep+.022f*brim);
            width-=arch*(2.4f+4.7f*max(0.f,inner))*(1.f-.69f*instep);
            float across=x*width-side*(10.3f*box+2.7f*arch*instep);
            float height=lerp(dims.z,dims.y,amount)+cap*(3.25f*inner*box*instep
                         +5.8f*arch*max(0.f,inner)*sm(.13f,-.84f,y));
            return P{across,height,dist}*.001f;
        };
        float pad=1.f-step(1269.5f,1271.f)
                 +window(1319.4f,1320.83f,1321.1f,1322.5f)
                 +window(1376.6f,1377.83f,1378.1f,1379.44f)
                 +window(1461.17f,1462.f,1467.5f,1469.2f)+(rt?window(2350,2357,2912,2939):window(2350,2357,3227,3237));
        // The trailing ankle rests at the edge of the shelf. As the foot
        // rotates over, the instep takes the contact rather than the sole.
        float instep=rt?window(2959,2979,3227,3235):0.f;
        pad=max(pad,max(bootLoad,instep));
        pad=lerp(pad,exit.pressure,exit.w);
        // The sole turns past vertical during the braking slide. Carry the
        // whole boot up with the rising snow before the toe anchor takes over.
        pad=max(pad,window(1997.5f,1998.5f,2012.f,2013.f));
        if(pad>0.f&&ground<2.06f){
            // Set both feet on the final shelf while the pelvis keeps
            // moving forward through compression and rebound.
            float planted=window(1461.55f,1462.f,1467.5f,1469.2f);
            float takeoff=window(1176.f,1219.f,1269.5f,1272.f);
            if(takeoff>0.f){
                P track=anchored({.15f*side,0.f,34.767f+side*.074f});
                ankle.x=lerp(ankle.x,track.x,takeoff);
                ankle.z=lerp(ankle.z,track.z,takeoff);
            }
            if(planted>0.f){
                P track=anchored({-7.f+.15f*side,0.f,1395.722f+side*.074f});
                ankle.x=lerp(ankle.x,track.x,planted);
                ankle.z=lerp(ankle.z,track.z,planted);
            }
            P across=norm(shoeRight-toe*dot(shoeRight,toe));
            float gap=1e3f;
            for(auto [dist,r]:shoe){
                bool wrap=exit.w>0.f||instep>0.f||(f>=1998.f&&f<=(rt?2316.f:2227.f));
                for(int j=wrap?0:9;j<=(wrap?35:27);j++){
                    P c=contour(dist,r,j*(2.f*PI/36.f));
                    P p=ankle+toe*c.z+across*c.x+shoeUp*c.y;
                    gap=min(gap,ground+p.y-(f<1500.f?launchHeight(p):iceHeight(p)));
                }
            }
            float air=f<1500.f?max(liftFoot,(ankle.y+ground-.104f)*step(1269.5f,1270.f)):0.f;
            air+=exit.clear*exit.w;
            if(instep>0.f&&exit.w<=0.f)gap=min(gap,.061f);
            ankle.y+=pad*(air-gap-.00048f);
        }
        if(q.scene==0&&ground<2.06f&&pad<=0.f){
            // Plant the actual heel or toe, including on the sloped crash site.
            float clearance=0.f;
            for(auto dims:std::array<P,7>{{{-.06f,-.005f,-.099f},{-.032f,.016f,-.104f},{.0f,.030f,-.104f},
                {.09f,-.017f,-.098f},{.16f,-.038f,-.104f},{.204f,-.045f,-.096f},{.23f,-.055f,-.084f}}}){
                P pt=ankle+toe*dims.x+shoeUp*(shoeUp.y>0?dims.z:dims.y);
                clearance=max(clearance,iceHeight(pt)-ground-pt.y-.0009f);
            }
            ankle.y+=clearance;
        }
        float length=len(ankle-top);
        if(length>1.006f)ankle=top+norm(ankle-top)*1.006f;
        P knee=joint(top,ankle,pole,.501f,.51f);
        float climbing=window(2003,2016,2207,2243);
        if(climbing>0.f){
            // Ease the knee through extension as weight leaves the rear toe.
            float rest=.857f+.083f*window(2003,2016,2224,2243);
            float gap=rest-len(ankle-top)-.0031f;
            float radius=.058f*window(1999,2011,2222,2242);
            float span=rest+.5f*(sqrtf(gap*gap+radius*radius)-gap);
            knee=lerp(knee,joint(top,ankle,pole,span*.511f,span*.489f),climbing);
        }
        if(tall>0.f){
            // Use a nearly straight supporting knee. After heel strike the
            // stance absorbs weight, extends, then bends for toe clearance.
            float swing=bump(remainderf(ph-2.585f,2.f*PI),1.032f);
            float recovery=bump(remainderf(ph-3.45f,2.f*PI),.697f);
            float load=bump(ph+.852f,.493f);
            float stance=.077f+.019f*side+.012f*sinf(1.89f*t+side);
            float angle=lerp(stance,.107f+.154f*load+.821f*swing+.177f*recovery,q.walk);
            P span=ankle-top,axis=norm(span);
            P facing=norm(axisZ+R*.142f);
            P flex=norm(facing-axis*dot(facing,axis));
            float kneeLine=.511f;
            P extended=top+span*kneeLine+flex*(len(span)*.5f*tanf(angle*.5f));
            knee=lerp(knee,extended,tall);
        }
        if(kneel+crash>.01f){
            // Ease out of the impact floor as the knees start following the bank.
            float floor=max(.082f-.014f*instep+iceHeight(knee)-ground,knee.y);
            knee.y=crash>0.f?lerp(floor,knee.y,step(2009,2015)):floor;
        }
        propKnee(rt,top,ankle,knee);
        if(!rt&&f>=2228.f&&f<2249.f){
           float w=window(2228,2234,2240,2249);
           P projected=joint(top,ankle,knee-top,.469f,.461f);
           knee=lerp(knee,projected,w);
        }
        if(rt&&f>2261.f&&f<2318.f){
            static constexpr std::array<std::pair<float,P>,10> landing={{
                {2261,{.349f,-.083f,-.471f}},{2264,{.406f,.009f,-.435f}},
                {2266,{.440f,.070f,-.363f}},{2268,{.394f,.102f,-.267f}},
                {2270,{.322f,.078f,-.166f}},{2272,{.226f,.055f,-.106f}},
                {2275,{.171f,.033f,-.063f}},{2278,{.171f,.033f,-.063f}},
                {2312,{.171f,.033f,-.063f}},{2318,{.266f,.120f,.001f}}}};
            P g=anchored(profile(landing,f)+P{0.f,280.f,2528.f});
            knee=lerp(knee,g,window(2261,2265,2312,2318));
        }
        if(!rt&&f>2238.f&&f<2252.f){
            // Sweep the unloaded knee outward before setting it on top. A straight
            // interpolation from the wall would compress the thigh at the corner.
            static constexpr std::array<std::pair<float,P>,12> arc={{
                {2238,{-.347f,-.273f,-.339f}},{2240,{-.359f,-.187f,-.307f}},
                {2242,{-.383f,-.108f,-.291f}},{2244,{-.409f,-.034f,-.277f}},
                {2245,{-.416f,.000f,-.266f}},{2246,{-.413f,.031f,-.250f}},
                {2247,{-.398f,.053f,-.227f}},{2248,{-.369f,.062f,-.194f}},
                {2250,{-.267f,.051f,-.122f}},{2251,{-.231f,.047f,-.100f}},
                {2252,{-.216f,.046f,-.091f}},{2253,{-.216f,.046f,-.091f}}}};
            P aim=anchored(profile(arc,f)+P{0,280,2528});
            knee=lerp(knee,aim,window(2238,2240,2251.94f,2252));
        }
        if(f>=1976.f&&f<2358.f){
            knee=weightShift(rt,true,knee);
            float loaded=rt?window(2265,2272,2284,2295):window(2242,2252,2313,2322);
            // The leading kneecap compresses into the snow as the hands let go.
            float compress=rt?.008f*window(2271,2274,2284,2289):.0079f*window(2261,2270,2311,2317);
            if(!rt)knee.y-=compress;
            knee=settleSnow(knee,.084f-.044f*loaded-compress);
        }
        knee=takeoffKnee(rt,top,ankle,knee);
        P femur=norm(knee-top),shin=norm(ankle-knee);
        // A deep fold brings the inner calf against the underside of the
        // thigh. Compress only the facing fabric along the bend bisector.
        const float tuck=rt?window(2916,2930,3238,3253)*sm(.2f,-.3f,dot(femur,shin)):0.f;
        P seamAxis=norm(femur+shin);
        float shoulder=dot(femur,seamAxis);

        float bend=sm(.947f,-.62f,dot(femur,shin));
        float arc=.046f+.123f*bend;
        float s1=len(knee-top),s2=len(ankle-knee);
        static constexpr std::array<std::pair<float,P>,23> sizes={{
            {-104,{.05,.05,0}},{-83,{61,54,0}},{-50,{88,94,0}},{0,{98,114,0}},
            {56,{106,126,0}},{127,{107,118,0}},{220,{98,111,0}},{308,{85,101,0}},
            {375,{75,87,0}},{438,{65,72,0}},{477,{62,66,0}},{505,{61,65,0}},
            {545,{59,61,0}},{583,{62,68,0}},{617,{65,74,0}},{677,{63,73,0}},
            {743,{57,67,0}},{807,{47,55,0}},{911,{37,41,0}},{978,{39,42,0}},
            {1012,{40,42,0}},{1047,{34,31,0}},{1064,{.05,.05,0}}}};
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
                if(tuck>0.f){
                    float sign=delta<0.f?-1.f:1.f;
                    float d=sign*dot(point-knee,seamAxis);
                    float cap=shoulder*std::abs(delta), near=sm(102.f,62.f,std::abs(e-501.f));
                    float shift=lerp(max(0.f,.54f*cap-d),cap-d,near*sm(.06f,-.23f,dot(rad,norm(femur-shin))));
                    point+=seamAxis*(sign*shift*tuck);
                }
                bool boot=e>=608.f;
                v.push_back({point,{},u,e*.001f,boot?52.f:50.f,boot?.62f:.213f});
            }
        }
        if(f>=1976.f&&f<2358.f)for(U i=base;i<v.size();i++)
            v[i].p=settleSnow(v[i].p,-.0007f);
        if(instep>0.f)for(U i=base;i<v.size();i++)
            v[i].p=settleSnow(v[i].p,-.00048f);
        grid(int(rows.size())-1,m,base,true,true);
        // The shoe frame rotates continuously through plantar extension. A flat sole,
        // toe spring, ankle counter and soft instep share the same closed surface.
        P A=norm(shoeRight-toe*dot(shoeRight,toe)),B=shoeUp;
        base=v.size();
        for(U i=0;i<shoe.size();i++){
            auto [dist,r]=shoe[i];
            for(int j=0;j<=m;j++){
                float u=j/float(m),a=2.f*PI*u;
                P c=contour(dist,r,a);
                float y=sgnPow(cosf(a),.537f);
                P p=ankle+toe*c.z+A*c.x+B*c.y;
                v.push_back({p,{},u,dist*.001f,52,.31f+.137f*y});
            }
        }
        if(f>=1976.f&&f<2358.f)for(U i=base;i<v.size();i++)
            v[i].p=settleSnow(v[i].p,-.0007f);
        grid(int(shoe.size())-1,m,base,true,true);
    }

    // Cross sections share a fixed transverse frame, so pectoral curvature does not
    // scramble the emblem's UVs as the shoulder line tilts forward into flight.
    #include "v2/hero.hpp"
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
                if(!inp||!n||!m||n>128||m>192)throw std::runtime_error("Missing or invalid crest.bin");
                p.resize((n+1)*(m+1));
                inp.read(reinterpret_cast<char*>(p.data()),p.size()*sizeof(Relief));
                if(!inp)throw std::runtime_error("Truncated crest cache");
            }
        };
        static const Cache crest;
        U base=v.size();
        for(U i=0;i<=crest.n;i++){
            float t=crest.p[i*(crest.m+1)].v;
            float h=lerp(.012f-.168f*(1.07f*t-.07f*t*t),-.025f-.181f*t,plateFlex);
            P dims=thorax(h);
            float bend=lerp(.683f,.052f,sm(.045f,.944f,t));
            for(U j=0;j<=crest.m;j++){
                auto g=crest.p[i*(crest.m+1)+j];
                float x=(.5f-g.u)*.302f*lerp(.949f,1.f,sm(0,.27f,t));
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
        P belt=at(-.482f,pec(thorax(-.482f),-.482f,0.f)+.0042f);
        ball(belt,right*.037f,up*.0246f,front*.0072f,57,.65,10,20);
        for(float side:{-1.f,1.f})for(int j=0;j<3;j++){
            std::vector<Ring> r;
            for(int i=0;i<=26;i++){
                float g=i/26.f;
                float h=-.488f+.145f*g*g*g+.0103f*j-.0058f*sinf(4.f*g);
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
        auto pinDelta=[&](float x){return (axisZ*.069f+axisY*.038f)*(kneel*sm(.086f,.229f,x));};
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
                float shoulder=sqrtf(max(0.f,shoulderR()*shoulderR()-(ax-acromion())*(ax-acromion())-.031f*.031f))-.016f;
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
                    float cap=.009f+sqrtf(max(0.f,shoulderR()*shoulderR()-(ax-acromion())*(ax-acromion())-(z+.018f)*(z+.018f)));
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
                // Roll the right collar under the raised deltoid. Carry the
                // bend across the yoke, easing off before the piping and hem.
                if(i>121&&i<152&&j>1&&j<17){
                    float tuck=.0054f*window(2965.f,2972.f,2978.f,2989.f)
                              +.0059f*window(3229.f,3234.f,3235.f,3236.25f);
                    float band=sm(121,138,i)*sm(152,146,i)*sm(1,3,j)*sm(17,11,j);
                    h-=tuck*band;
                }
                P point=chest+right*x+up*h+front*z+pin;
                v.push_back({point,{},u,.139f*r,53,.64f});
            }
        }
        float air=sm(.14f,.91f,wind);
        float alpha=max(.164f+.653f*wind,tilt+.125f+.135f*wind);
        alpha=lerp(alpha,1.418f,crash);
        // The hem hangs down the wall, lifts on the high step and settles
        // behind the planted rear boot as the wearer stands.
        float summit=window(2018,2054,2339,2358);
        float standing=upright()*sm(2.32f,1.9f,ground);
        float gathered=standing*(1.f-.324f*q.walk);
        float drape=max(tilt+.084f,.376f+.068f*sinf(2.16f*t)+.232f*tilt);
        // On the incline keep the cloth streaming behind the trailing
        // boots until both heels have rotated toward the wall.
        drape=max(drape,.616f*window(2021,2042,2147,2194)+.132f*window(2045,2066,2088,2112)
                  +.224f*window(2035,2047,2053,2066));
        alpha=lerp(alpha,drape+.129f*window(2295,2324,2339,2355),summit);
        alpha=lerp(alpha,1.613f+.011f*wind,fly);
        float length=lerp(1.618f,1.779f,lift);
        // With no slipstream, the cape bears against the shoulder blades,
        // pelvis, bent knees and trailing boots. Take the taut upper envelope
        // of those surfaces in a sagittal section. A diagonal basis covers
        // prone, crouched and upright poses without a vertical singularity.
        // Release the remaining length vertically at the last tangent.
        float weight=window(2017,2040,2336,2357)+.94f*window(2911,2941,3076,3224);
        std::array<P,trail+1> fall;
        if(weight>0.f){
            P root=v[base+yoke*(m+1)+m/2].p;
            constexpr float diag=.7071067812f;
            constexpr int count=257;
            std::array<P,count> bins{},hull{};
            for(auto& k:bins)k.y=-10.f;
            for(U i=0;i<base;i++){
                auto& p=v[i];
                if(p.m!=52.f&&(p.m!=50.f||p.aux>.24f))continue;
                P d=p.p-root;
                float along=-(d.y+d.z)*diag;
                if(along<.022f||along>=2.f)continue;
                // The heel is loaded while the knee comes under the body.
                // Include the boot welt in the supporting hull so the rounded
                // folds retain clearance even after spatial decimation.
                float welt=p.m==52.f?.016f*window(2087,2108,2163,2186)*sm(.67f,.95f,-d.y):0.f;
                float back=(d.y-d.z)*diag+.013f+welt;
                int bin=int(128.f*along);
                if(back>bins[bin].y)bins[bin]={along,back,0};
            }
            int size=1;
            for(auto p:bins){
                if(p.y<-9.f)continue;
                while(size>=2){
                    P a=hull[size-1]-hull[size-2],b=p-hull[size-1];
                    if(a.y*b.x>a.x*b.y)break;
                    size--;
                }
                hull[size++]=p;
            }
            P station;
            float arc=0;
            int seg=1;
            for(int j=0;j<=trail;j++){
                float target=length*j/float(trail);
                while(seg<size){
                    P delta=hull[seg]-hull[seg-1];
                    if(delta.y<=-delta.x||arc+len(delta)>target)break;
                    arc+=len(delta);
                    station={0,(hull[seg].y-hull[seg].x)*diag,-(hull[seg].x+hull[seg].y)*diag};
                    seg++;
                }
                P tangent=-axisY;
                if(seg<size){
                    P d=hull[seg]-hull[seg-1];
                    if(d.y>-d.x)tangent=norm({0,d.y-d.x,-d.x-d.y});
                }
                fall[j]=root+station+tangent*(target-arc);
            }
            // Short spans sag between two contact points. Bound that sag by
            // the rear surface of the leg as the weight crosses to the knee.
            float loose=1.f-step(2145,2197);
            // As the boots come level the fabric loses tension and follows
            // the lumbar curve, before the lower edge catches the wind.
            float settle=window(2258.f,2281.f,2316.f,2332.f);
            float slack=.138f*loose+.028f+.119f*settle;
            for(int j=1;j<trail;j++){
                P d=fall[j]-root;
                float s=j/float(trail),along=-(d.y+d.z)*diag;
                float height=(d.y-d.z)*diag;
                float safe=height-slack;
                int centre=int(128.f*along);
                for(int k=max(0,centre-18);k<min(count,centre+19);k++)
                    safe=max(safe,bins[k].y-1.18f*std::abs(along-bins[k].x));
                float sag=sm(.043f,.211f,s)*sm(.52f+.411f*loose+.241f*settle,.34f+.246f*loose+.142f*settle,s);
                fall[j]+=(axisZ-axisY)*(diag*sag*max(0.f,height-safe-.015f));
            }
            // Round the transition over the hips, preserving both endpoints.
            for(int k=0;k<15;k++){
                auto prior=fall;
                for(int j=1;j<trail;j++)
                    fall[j]=prior[j]*.42f+(prior[j-1]+prior[j+1])*.29f;
            }
        }
        // During the high step, the train clears the ice a few frames
        // after the spine starts to rise. Solve the mean inclination of
        // an inextensible strip against the height of its lower edge.
        const float shed=window(2317.f,2331.f,2351.f,2377.f);
        const float bow=window(2320.f,2337.f,2337.f,2358.f);
        std::array<P,trail+1> sweep;
        if(shed>0.f){
            P anchor=v[base+yoke*(m+1)+m/2].p;
            // Metres above the fixed shelf. The corner still hangs in the
            // depression until the rear knee moves forward.
            float clearance=-.269f+.298f*step(2317.f,2329.f)
                            +.229f*window(2322.f,2337.f,2337.f,2355.f);
            float fallTo=q.y-280.f+anchor.y-clearance;
            float ds=length/float(trail);
            float roll=(f-2337.f)*.033f;
            std::array<float,trail+1> shape;
            for(int j=1;j<=trail;j++){
                float u=(j-.5f)/float(trail);
                // The lift passes the waist before the heavy lower edge.
                float bend=sm(.281f,.567f,u)-1.51f*sm(.64f,.972f,u);
                shape[j]=(.119f+.451f*bow)*bend
                        +.068f*bow*sinf(7.42f*u-2.31f*roll-2.26f);
            }
            float angle=.67f;
            for(int n=0;n<4;n++){
                float h=0.f,slope=0.f;
                for(int j=1;j<=trail;j++){
                    float a=angle+shape[j];
                    h+=cosf(a);slope+=sinf(a);
                }
                angle=std::clamp(angle+(h-fallTo/ds)/max(slope,.1f),.084f,1.109f);
            }
            sweep[0]=anchor;
            for(int j=1;j<=trail;j++){
                float a=angle+shape[j];
                sweep[j]=sweep[j-1]-(axisY*cosf(a)+axisZ*sinf(a))*ds;
            }
        }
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
            swirl*=1.f-.79f*gathered;
            float rootWidth=.245f-(.053f+.013f*lift)*gatherBack;
            float width=rootWidth+lerp(.442f,.302f,lift)*powf(s,.766f)+lerp(.092f,.091f,lift)*s*s;
            width+=s*(.043f*cosf(4.75f*fast)+.027f*sinf(5.72f*clock));
            width-=s*(.203f*gathered+.027f*standing*s);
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
                path-=standing*s*s*(.033f+.091f*side);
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
                x-=summit*s*(.166f*w+.761f*swirl);
                P point=pinned+dir*path+right*x+rise*wave;
                if(weight>0.f){
                    P edge=v[base+yoke*(m+1)+i].p-anchor;
                    P tangent=norm(fall[min(j+1,trail)]-fall[j-1]);
                    P normal=norm(cross(axisX,tangent));
                    float lean=sm(.011f,.225f,s);
                    float sway=.021f*sinf(3.2f*clock)+.024f*cosf(1.88f*clock+.87f*s);
                    float dropWidth=.245f+.109f*s+.057f*s*s;
                    float flute=15.7f*w+.86f*cosf(4.53f*w+1.44f*s)+1.51f*s+.52f*sin(1.4f*clock);
                    float fold=.71f*sinf(flute)+.32f*cosf(flute*1.94f-1.42f*s);
                    float wing=sm(.37f,.987f,std::abs(w));
                    float loft=.014f+.007f*s+.006f*wing+.006f*sm(.71f,.99f,s);
                    float flap=.017f*s*s*sinf(2.37f*clock+5.4f*w);
                    float slant=.024f*sinf(8.4f*w-2.34f*clock)+.014f*cosf(3.6f*w+1.69f*clock);
                    float arc=.015f+.019f*s+.006f*wing+loft*fold+flap;
                    P span=axisX*(dropWidth*w+s*sway+.019f*s*sinf(4.23f*w+3.91f*s+2.4f*clock));
                    P hang=fall[j]+lerp(edge,span,lean);
                    hang+=normal*(lean*arc)-axisY*(s*s*(slant-.053f*side));
                    point=lerp(point,hang,weight);
                }
                if(shed>0.f){
                    P edge=v[base+yoke*(m+1)+i].p-anchor;
                    P tangent=norm(sweep[min(j+1,trail)]-sweep[j-1]);
                    P normal=norm(cross(axisX,tangent));
                    float freed=sm(.011f,.225f,s);
                    float lag=(f-2337.f)*.102f-2.4f*s;
                    float width=.245f+.115f*s+.059f*s*s;
                    float shift=s*(.023f*sinf(3.2f*clock)+.023f*cosf(1.88f*clock+.87f*s));
                    float breathing=.011f*s*sinf(4.23f*w+3.91f*s+2.4f*clock);
                    breathing+=bow*sm(.102f,.72f,s)*(.016f*sinf(10.81f*w-3.6f*s+lag)+.011f*cosf(7.76f*w+lag));
                    P span=axisX*(width*w+shift+breathing+.051f*s*bow*sinf(lag));
                    float fullness=sm(.169f,.716f,s)*(.071f+.031f*hem)*bow;
                    float bias=.83f*sinf(2.71f*w+lag+1.03f)+.24f*w+.23f*sinf(5.32f*w-2.16f*s+.7f*lag);
                    float flute=15.7f*w+.86f*cosf(4.53f*w+1.44f*s)+1.51f*s+.52f*sin(1.4f*clock);
                    float fold=.71f*sinf(flute)+.32f*cosf(flute*1.94f-1.42f*s);
                    float arc=.015f+.012f*s+(.014f+.013f*s)*fold+fullness*bias;
                    arc+=.036f*bow*sm(.372f,.787f,s)*sinf(8.8f*w-3.f*s+.91f*lag);
                    arc+=.034f*bow*hem*sinf(13.2f*w+2.7f*s+1.6f*lag);
                    float hemline=s*s*(.052f*side+.024f*sinf(5.4f*w-.84f*lag)+.013f*cosf(8.4f*w-2.34f*clock));
                    hemline+=bow*sm(.617f,.987f,s)*(.041f*sinf(6.41f*w-.738f*lag-1.742f)
                                   +.023f*cosf(11.5f*w-2.22f*s+1.21f*lag-.737f));
                    P billowed=sweep[j]+lerp(edge,span,freed)+normal*(freed*arc)+axisY*hemline;
                    // Pressure near the spine leads the heavier bias seams.
                    float lagging=sm(.24f,.968f,std::abs(w))*(.766f+.145f*sinf(lag+1.46f*w+.89f));
                    float lead=sm(.086f,.502f,s);
                    float catchup=sm(.698f,.961f,s);
                    float pressure=lead*(1.f-lagging*(1.f-.337f*catchup));
                    point=lerp(point,billowed,shed*pressure);
                    float wrap=sm(.66f,.97f,std::abs(w))*sm(.034f,.276f,s)*sm(.704f,.409f,s);
                    point+=axisZ*(wrap*.059f*shed*(.63f+.37f*bow));
                    point+=axisY*(.038f*shed*bow*lagging*sm(.602f,.929f,s));
                }
                // Keep the yoke clear of the ribcage during the crouch and fall.
                P q0=point-chest;
                float h=dot(q0,up),ax=std::abs(dot(q0,right));
                float mask=sm(-.80f,-.59f,h)*sm(.36f,.16f,ax);
                float shell=.158f-.027f*sm(.21f,.42f,-h);
                float intrusion=dot(q0,front)+shell;
                float pad=max(0.f,.028f-std::abs(intrusion));
                point=point-front*(mask*(max(0.f,intrusion)+8.92857f*pad*pad));
                // During impact the cape glides over the lower ribs and
                // the far shoulder blade. Distribute the transient lift over
                // neighbouring pleats, without moving the neck attachment.
                if(f>1966.0f && f<2004.f){
                    float ridge=window(1966.0f,1976.5f,1979.f,1985.0f);
                    float drag=window(1989.f,1995.f,1998.f,2004.f);
                    float bank=sm(0.281f,0.156f,std::abs(w+.206f+.061f*ridge));
                    float a=sm(.119f,.048f,std::abs(s-0.4f))*0.0157f*ridge;
                    float b=sm(.135f,.045f,std::abs(s-0.424f))*0.0117f*drag;
                    point.y+=bank*(a+b);
                }
                // As the rear ankle rolls through the hem, the right pleat
                // takes up the height of the boot welt. Positions relative
                // to the eye keep the yoke and opposite leg unmodified.
                if(f>2307.f && f<2331.f){
                    float heel=sm(.02f,.12f,point.x)*sm(.425f,.32f,point.x)
                               *sm(.58f,.80f,-point.y);
                    point.z-=.018f*window(2307.f,2316.f,2322.f,2331.f)*heel;
                }
                if(q.scene==0&&floorDistance<2.14f){
                    auto snowline=[&](P p){
                        return f<1500.f&&s>.48f?launchHeight(p):iceHeight(p);
                    };
                    float relief=snowline(point);
                    float excess=max(0.f,-floorDistance+relief+.012f-point.y);
                    if(weight>0.f){
                        float radius=.093f*weight;
                        float d=-floorDistance+relief+.012f-point.y;
                        // Resolve along the sliding cloth instead of lifting
                        // the hem the full cliff height in a single frame.
                        if(d>.001f){
                            P along={(.17f-.256f*standing)*w,1.f,-(.79f-.611f*standing)};
                            float lo=0.f,hi=d;
                            for(int j=0;j<8;j++){
                                float mid=.5f*(lo+hi);
                                P test=point+along*mid;
                                if(test.y<snowline(test)-floorDistance+.012f)lo=mid;
                                else hi=mid;
                            }
                            d=lerp(d,hi,weight);
                            excess=d;
                        }
                        float bend=max(0.f,radius-std::abs(d));
                        excess+=.25f*bend*bend/radius;
                        float curl=weight*sm(.0f,.146f,excess);
                        point.z-=curl*(.024f+.013f*sinf(w*8.37f+.87f*t));
                        point.x+=curl*(.026f*w-.021f*cosf(w*4.13f+1.73f*t));
                    }
                    point.y+=excess;
                    point.z-=excess*(.79f-.611f*standing);
                    point.x+=excess*(.17f-.256f*standing)*w;
                    point.y+=.011f*sm(0.f,.112f,excess)*(1.f+sinf(w*23.8f+s*10.4f));
                    // After the train slides back across a ridge the contact
                    // position is different. Resolve at the displaced point.
                    point.y=max(point.y,snowline(point)-floorDistance+.0077f);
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
        // Full axial turns are rigid rotations of the flight rig. Keep the
        // short bank, forearm and spine adjustments in the pilot's frame.
        const float fullRoll=q.f>=4686.f?q.pad:0.f;
        const float opticalRoll=q.roll;
        q.roll-=fullRoll;
        tilt=q.tilt;
        watch=window(932,977,1017,1060);
        kneel=window(2920,2983,3232,3244);
        crash=window(1962,1978.25f,1993,2016);
        fly=window(1470,1523,1929,1952)+window(3232,3259,4580,4625)+step(4698,4714);
        twist=sinf(q.phase)*q.walk*.086f+q.roll*.63f*fly;
        float ascent=window(1993,2016,2332,2357);
        if(ascent>0.f){
            // A hunch while hauling the torso over the rim. Opposite sides
            // of the shoulder girdle bear the load on successive beats.
            float pull=window(2059,2083,2165,2208);
            float liftLeft=window(2184,2218,2247,2280);
            twist+=ascent*(.147f*pull-.092f*liftLeft+.026f*sinf(t*4.13f));
            tilt+=.236f*window(2191,2247,2269,2298)+.134f*window(2293,2310,2327,2354);
            twist*=1.f-.8f*window(2224,2247,2266,2287);
            twist+=.232f*window(2138,2164,2197,2227);
            tilt+=.057f*window(2088,2104,2115,2140);
        }
        if(ascent>0.f)reachOver();
        if(f>4560.f&&f<4626.f){
            // Match the spine at the exit across the source cut. The
            // silhouette eases upright while the eyes lead the change.
            static constexpr std::array<std::pair<float,P>,10> posture={{
                {4560,{80.7f,0,0}},{4566,{71.f,0,0}},{4572,{49.5f,0,0}},
                {4579,{22.1f,0,0}},{4585,{8.6f,0,0}},{4589,{6.2f,0,0}},
                {4597,{10.6f,0,0}},{4607,{12.6f,0,0}},{4619,{7.4f,0,0}},
                {4626,{1.6f,0,0}}
            }};
            tilt=lerp(tilt,profile(posture,f).x*(PI/180.f)+q.pitch*.92f*fly,window(4560.f,4568.f,4614.f,4626.f));
        }

        right=rotY(rotZ(axisX,twist),-.054f*q.walk*cosf(q.phase));
        up=rotZ(rotX(axisY,tilt),twist);
        front=norm(cross(right,up));up=norm(cross(front,right));
        float lean=.24f*sinf(q.pitch)+.107f*fabsf(q.head);
        chest=lerp(P{0,-.265f,-.047f+lean},P{0,-.269f,-.249f},sm(.495f,1.33f,tilt));
        chest=lerp(chest,P{-.017f,-.144f,-.184f},kneel);
        chest=lerp(chest,P{0,-.072f,-.217f},crash);
        chest+=(axisZ*.029f-axisY*.019f)*window(2988,3039,3227,3236);
        chest.z+=.029f*sm(.093f,.206f,tilt)*sm(.476f,.302f,tilt);
        // Treat the pause at cloud level as a change of spine angle.
        // Set the sternum from a neck socket and an eye offset in head
        // space. Pure gaze-relative leaning throws the shoulders through
        // the eye axis when lifting from fast prone flight into a hover.
        if((f>4562.f && f<4636.f)||(f>4684.f&&f<4717.f)){
            const float settle=window(4562.f,4579.f,4614.f,4636.f)+window(4684.f,4698.f,4709.f,4717.f);
            const float look=q.pitch*(1.f-.92f*fly);
            P crown=rotX(axisY,-look),sight=rotX(axisZ,-look);
            P landing=-up*.17f-front*.021f-crown*.085f-sight*.102f;
            chest=lerp(chest,landing,settle);
        }

        // During the three jumps the head locates the next foothold
        // independently. Turning up to look at the sun should not slide the
        // shoulder line ahead of the eye and reveal the back of the mantle.
        if((f>1040.f&&f<1518.f)||(f>2596.f&&f<2915.f)){
            const float gaze=window(1040.f,1097.f,1487.f,1518.f)+window(2596.f,2651.f,2881.f,2915.f);
            const float look=q.pitch*(1.f-.92f*fly);
            P crown=rotX(axisY,-look),sight=rotX(axisZ,-look);
            P anchor=-up*.176f-front*.014f-crown*.083f-sight*.101f;
            float hold=sm(-.196f,-.062f,chest.z);
            chest=lerp(chest,anchor,hold*gaze);
        }

        chest.y-=q.breath;
        if(crash>.01f){up=norm(lerp(up,axisZ,crash*.76f));front=norm(cross(right,up));}
        if(ascent>0.f){
            static constexpr std::array<std::pair<float,P>,15> bodyLine={{
                {1993,{0,-.082f,-.217f}},{2004,{-.008f,-.13f,-.167f}},
                {2016,{-.003f,-.177f,-.097f}},{2058,{-.004f,-.176f,-.095f}},
                {2078,{.012f,-.161f,-.068f}},{2086,{.017f,-.149f,-.055f}},
                {2108,{.008f,-.167f,-.054f}},{2137,{.006f,-.174f,-.062f}},
                {2169,{.017f,-.204f,-.122f}},{2199,{.014f,-.223f,-.157f}},
                {2221,{-.029f,-.219f,-.174f}},{2247,{-.025f,-.273f,-.214f}},
                {2278,{-.009f,-.246f,-.151f}},{2317,{.016f,-.256f,-.203f}},
                {2357,{.0f,-.267f,-.055f}}}};
            P body=profile(bodyLine,f)-axisY*q.breath;
            body.z-=.022f*window(2075,2091,2123,2160);
            body.y-=.012f*window(2227,2245,2248,2267);
            chest=lerp(chest,body,ascent);
        }
        if(ascent>0.f)loadShoulders();
        hip=chest-up*.596f;
        jersey();lower(-1);lower(1);upper(-1);upper(1);
        size_t capeRoot=v.size();cloth();
        // Waist heading and head gaze are independent.
        float yaw=q.yaw-q.head;
        if(fullRoll==0.f){
            for(auto& a:v){a.p=rotY(rotX(a.p,-q.pitch*.92f*fly),yaw);a.n=rotY(rotX(a.n,-q.pitch*.92f*fly),yaw);}
        }else{
            // The eye and shoulder sockets share the roll axis. A slight
            // torsion propagates towards the hem, leaving both pins fixed.
            float slip=sm(4687.f,4718.f,q.f)*(1.f-sm(4862.f,4879.f,q.f));
            slip*=.041f+.015f*sm(4843.f,4858.f,q.f);
            for(size_t i=0;i<v.size();++i){
                auto& a=v[i];
                float phi=fullRoll+(i<capeRoot?0.f:slip*sm(.53f,1.98f,-a.p.z));
                a.p=rotY(rotX(rotZ(a.p,phi),-q.pitch*.92f*fly),yaw);
                a.n=rotY(rotX(rotZ(a.n,phi),-q.pitch*.92f*fly),yaw);
            }
        }
        q.roll=opticalRoll;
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
                r=max(.113f,r+.068f*sm(.201f,.022f,r0));
                P p={.2f+cosf(theta)*r,h,2529.073f+sinf(theta)*r};
                if(len(p-eye)<.119)continue;
                float k=rnd();
                ball(p-eye,axisX*rad,rotX(axisY*(rad*.83f),a*v*5),axisZ*(rad*1.33f),k<.38f?62:61,k,4,7,.31);
            }
        }
        float shots[]={1271,1320.33f,1377.21f,1470,1976.5f,2107,3234,1460.3f};
        P sources[]={{0,0,35},{-1.6f,0,235.08f},{5,0,595.08f},{-7,0,1396},{-.3f,280.f,2496.7f},{.18f,280,2527.95f},{.2f,280,2529.073f},{-7,0,1395.96f}};
        for(int k=0;k<8;k++){
            float age=(f-shots[k])/23.976f,scale=k==4?2.75f:k==5?.22f:k==6?1.86f:k==7?1.27f:1;
            if(age<-.018f||age>(k==4?5.f:1.33f))continue;
            P src=sources[k];
            for(int i=0;i<(k==5?164:k==4?1428:801);i++){
                float b=rnd()*PI*2.f,air=rnd(),rad=.003f+powf(rnd(),4.47f)*.079f*scale;
                float r=(.23f+rnd()*.694f)+age*scale*(2+17.1f*rnd());
                float y=age*(2.5f+air*16.f)*scale-6.3f*age*age*scale;
                P p=src+P{cosf(b)*r,y,sinf(b)*r};
                float m=rnd();
                if(y<-.013f||len(p-eye)<.34f)continue;
                rad*=k==5?.22f:(k==4||k==6?.62f:.26f);
                rad=min(rad,len(p-eye)*.012f);
                if(rad>.014f)ball(p-eye,axisX*rad,axisY*rad*.75f,axisZ*rad*1.24f,(m<.1f||k==4&&m<.46f)?62:61,m,4,6,.31);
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
            float offset=age*((q.pad>1.f?q.pad:155.84f)-speed);
            float z=q.z-offset;
            float reach=.94f+offset*(.16f+.246f*x0);
            float h=.11f+age*(6.4f+26.7f*y0+19*burst)-age*age*14.f;
            P drop=P{26.f*sinf(.005f*z)+reach*side,h,z}-eye;
            float width=(.0024f+.0151f*powf(scale,3.42f))*(1.21f-.56f*age)*gate;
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

