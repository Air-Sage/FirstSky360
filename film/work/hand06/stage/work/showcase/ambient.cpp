// Cosine-weighted geometric accessibility per pose, measured in model space.
// Each estimate sees both sides of every finger, including unseen webbing.
// A fixed Fibonacci sphere and one-ring denoising keep contacts stable on motion.
#include <cmath>
#include <array>
#include <vector>
#include <algorithm>
#include <thread>
#include <atomic>
#include <cstdint>
using namespace std;
struct Vec{float x,y,z;};
struct Vertex{Vec p,n;};
struct Face{int a,b,c;};
inline Vec cross(Vec u,Vec v){return {u.y*v.z-u.z*v.y,u.z*v.x-u.x*v.z,u.x*v.y-u.y*v.x};}
inline float dot(Vec u,Vec v){return u.x*v.x+u.y*v.y+u.z*v.z;}
inline void triangle(Vec a,Vec b,Vec c,float* z,int W){
    int l=max(0,(int)ceilf(min(a.x,min(b.x,c.x))));
    int r=min(W-1,(int)floorf(max(a.x,max(b.x,c.x))));
    if(l>r)return;
    int btm=max(0,(int)ceilf(min(a.y,min(b.y,c.y))));
    int top=min(W-1,(int)floorf(max(a.y,max(b.y,c.y))));
    if(btm>top)return;
    float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y,det=bx*cy-by*cx;
    if(fabsf(det)<1.e-7f)return;
    float inv=1.f/det,dx=cy*inv,dy=-by*inv;
    for(int y=btm;y<=top;y++){
        float *line=z+y*W;
        float u=((l-a.x)*cy-(y-a.y)*cx)*inv,v=(bx*(y-a.y)-by*(l-a.x))*inv;
        for(int x=l;x<=r;x++,u+=dx,v+=dy){
            if(u>=-.00001f && v>=-.00001f && u+v<=1.00001f){
                float dep=a.z+u*(b.z-a.z)+v*(c.z-a.z);
                line[x]=max(line[x],dep);
            }
        }
    }
}
static void frame(int n,int m,int samples,int W,const Vertex* data,const Face* faces,float* dst){
    vector<Vec> xyz(n);
    vector<float> weights(n),sum(n),depth(W*W);
    const float px=W/336.f;
    for(int k=0;k<samples;k++){
        const float p=2.39996322972865332f*(k+.5f),y=2.f*(k+.5f)/samples-1.f;
        const float s=sqrtf(max(0.f,1.f-y*y)),l=cosf(p),r=sinf(p);
        Vec N={s*l,y,s*r},A={-r,0,l},B=cross(A,N);
        fill(depth.begin(),depth.end(),-10000.f);
        for(int i=0;i<n;i++){
            Vec pos=data[i].p;pos.z-=65.f;
            xyz[i]={px*dot(pos,A)+W/2.f,px*dot(pos,B)+W/2.f,dot(pos,N)};
        }
        for(int j=0;j<m;j++){
            const Face t=faces[j];triangle(xyz[t.a],xyz[t.b],xyz[t.c],depth.data(),W);
        }
        for(int i=0;i<n;i++){
            Vec g=data[i].n;
            float cosT=dot(N,g);
            if(cosT<.025f)continue;
            Vec c=xyz[i];
            float nx=dot(A,g),ny=dot(B,g);
            float u=c.x+.47f*nx*px,v=c.y+.47f*ny*px;
            int ix=(int)floorf(u),iy=(int)floorf(v);
            if(ix<0||iy<0||ix>=W-1||iy>=W-1)continue;
            float occ=0;
            for(int j=0;j<4;j++){
                int x=ix+(j&1),y=iy+(j>>1);
                float weight=(1.f-abs(float(x)-u))*(1.f-abs(float(y)-v));
                float z=depth[y*W+x];
                if(z<-1000.f)continue;
                float d=(z-c.z)*cosT+((x-c.x)*nx+(y-c.y)*ny)/px;
                float close=clamp((d-.36f)/.7f,0.f,1.f),r=max(z-c.z,0.f)/59.f;
                occ+=weight*close*(.22f+.78f/(1.f+r*r));
            }
            weights[i]+=cosT;
            sum[i]+=cosT*occ;
        }
    }
    vector<float> occ(n),adj(n);vector<float> cnt(n);
    for(int i=0;i<n;i++)occ[i]=sum[i]/max(weights[i],.1f);
    for(int j=0;j<m;j++){
        const Face t=faces[j];
        float weight=occ[t.a]+occ[t.b]+occ[t.c];
        for(int k:{t.a,t.b,t.c}){adj[k]+=weight-occ[k];cnt[k]+=2;}
    }
    for(int i=0;i<n;i++)dst[i]=clamp(1.f-.63f*occ[i]-.37f*adj[i]/max(1.f,cnt[i]),0.f,1.f);
}
extern "C" void irradiance(int n,int m,int steps,int samples,int width,int nt,const Vertex* p,const Face* t,float* a){
    vector<thread> workers;
    atomic<int> next{0};
    for(int i=0;i<nt;i++)workers.emplace_back([&](){
        for(;;){
            int f=next.fetch_add(1);
            if(f>=steps)return;
            frame(n,m,samples,width,p+size_t(n)*f,t,a+size_t(n)*f);
        }
    });
    for(auto& w:workers)w.join();
}
