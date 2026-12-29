// Integrate short hemispherical visibility in palm space in millimetres.
// The same directions are reused for every pose. No screen-space sampling.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <numeric>
#include <vector>
using namespace std;
struct V {
    float x,y,z;
    float operator[](int a) const {return a==0?x:(a==1?y:z);}
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float s)const{return {s*x,s*y,s*z};}
};
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V unit(V a){return a*(1.f/sqrtf(max(1.e-24f,dot(a,a))));}
V low(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
V high(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
using Id=array<int,3>;
struct Face {V a,u,v,center;Id id;};
struct Box {
    V lo={1.e5,1.e5,1.e5},hi={-1.e5,-1.e5,-1.e5};
    int start=0,stop=0,left=0,right=0,axis=0;
};
constexpr float farLimit=63.f;
struct Tree {
    vector<Face> faces;
    vector<Box> nodes;
    int build(int a,int b){
        int idx=nodes.size();nodes.emplace_back();
        Box box;V c0=box.lo,c1=box.hi;
        for(int i=a;i<b;i++){
            auto& f=faces[i];
            box.lo=low(box.lo,low(f.a,low(f.a+f.u,f.a+f.v)));
            box.hi=high(box.hi,high(f.a,high(f.a+f.u,f.a+f.v)));
            c0=low(c0,f.center);c1=high(c1,f.center);
        }
        if(b-a<8){box.start=a;box.stop=b;}
        else {
            V span=c1-c0;
            int axis=(span.x>span.y?(span.x>span.z?0:2):(span.y>span.z?1:2));
            int mid=(a+b)/2;box.axis=axis;
            nth_element(faces.begin()+a,faces.begin()+mid,faces.begin()+b,
                [axis](const Face& A,const Face& B){return A.center[axis]<B.center[axis];});
            box.left=build(a,mid);box.right=build(mid,b);
        }
        nodes[idx]=box;return idx;
    }
    float nearest(V o,V d,int vertex)const{
        V inv={1.f/(d.x+1.e-16f),1.f/(d.y+1.e-16f),1.f/(d.z+1.e-16f)};
        float end=farLimit;int stack[48],n=1;stack[0]=0;
        while(n){
            const auto& q=nodes[stack[--n]];
            V a=q.lo-o,b=q.hi-o;
            float x=a.x*inv.x,X=b.x*inv.x,y=a.y*inv.y,Y=b.y*inv.y,z=a.z*inv.z,Z=b.z*inv.z;
            if(max(max(min(x,X),min(y,Y)),max(min(z,Z),.03f))>
               min(min(max(x,X),max(y,Y)),min(max(z,Z),end)))continue;
            if(!q.stop){
                bool rev=d[q.axis]<0;
                stack[n++]=rev?q.left:q.right;
                stack[n++]=rev?q.right:q.left;
                continue;
            }
            for(int i=q.start;i<q.stop;i++){
                const auto& f=faces[i];
                if(f.id[0]==vertex||f.id[1]==vertex||f.id[2]==vertex)continue;
                V p=cross(d,f.v);
                float det=dot(f.u,p);
                if(fabsf(det)<1e-8f)continue;
                V s=o-f.a;
                float u=dot(s,p)/det;
                if(u<0.f||u>1.f)continue;
                V q=cross(s,f.u);
                float v=dot(d,q)/det;
                if(v<0.f||u+v>1.f)continue;
                float z1=dot(f.v,q)/det;
                if(z1>.03f&&z1<end)end=z1;
            }
        }
        return end;
    }
};
int main(){
    int h[3];if(fread(h,sizeof(int),3,stdin)!=3)return 1;
    int nv=h[0],nf=h[1],na=h[2];if(nv<50||nv>20000||nf!=2*nv-4||na<1)return 2;
    vector<Id> ind(nf);vector<V> p(nv),norm(nv);vector<unsigned char> dst(nv);
    if(fread(ind.data(),sizeof(Id),nf,stdin)!=size_t(nf))return 3;
    vector<vector<int>> near(nv);
    for(auto t:ind)for(int j=0;j<3;j++)near[t[j]].push_back(t[(j+1)%3]);
    constexpr int samples=96;
    // A fixed Fibonacci sphere avoids the pole flips of a local tangent frame.
    vector<V> dirs;
    for(int i=0;i<samples*2;i++){
        float t=float(i)*2.39996323f,z=(i+.5f)/samples-1.f,r=sqrtf(max(0.f,1.f-z*z));
        dirs.push_back({r*cosf(t),r*sinf(t),z});
    }
    for(int frame=0;frame<na;frame++){
        if(fread(p.data(),sizeof(V),nv,stdin)!=size_t(nv))return 4;
        fill(norm.begin(),norm.end(),V{});Tree b;b.faces.reserve(nf);b.nodes.reserve(nf);
        double volume=0;
        for(auto t:ind){
            auto a=p[t[0]],u=p[t[1]]-a,v=p[t[2]]-a,N=cross(u,v);
            volume+=double(dot(a,N))/6.;
            for(int j:t)norm[j]=norm[j]+N;
            b.faces.push_back({a,u,v,a+(u+v)*(1.f/3.f),t});
        }
        if(abs(volume)<45000.)return 5;
        b.build(0,nf);
        vector<float> occ(nv);
        for(int j=0;j<nv;j++){
            V normal=unit(norm[j])*(volume>0?1.f:-1.f);
            V org=p[j]+normal*.27f;
            float visibility=0,weight=0;
            for(V ray:dirs){
                float w=dot(normal,ray);
                if(w<=.015f)continue;
                weight+=w;
                float dist=b.nearest(org,ray,j);
                if(dist<farLimit){
                    float v=dist/farLimit;
                    float fade=1.f-v*v*(3.f-2.f*v);
                    visibility+=w*fade/(1.f+.038f*dist);
                }
            }
            occ[j]=visibility/max(.001f,weight);
        }
        for(int j=0;j<nv;j++){
            // An edge-preserving pass takes the noise out of shallow folds.
            float sum=0,n=0;
            for(int k:near[j]){
                float w=max(0.f,dot(unit(norm[j]),unit(norm[k])));
                w/=1.f+.116f*dot(p[k]-p[j],p[k]-p[j]);
                sum+=w*occ[k];n+=w;
            }
            float m=(.77f*occ[j]+.23f*(sum+.045f*occ[j])/(n+.045f));
            dst[j]=static_cast<unsigned char>(roundf(255.f*clamp(m,0.f,1.f)));
        }
        if(fwrite(dst.data(),1,nv,stdout)!=size_t(nv))return 6;
        fflush(stdout);
    }
    return 0;
}
