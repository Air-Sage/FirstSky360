"""Scan F1977..2364 on the original body mesh. Optional frame numbers override the native scan."""
import sys,os,shutil,resource
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
here=Path(__file__).resolve().parents[2]
scratch=here/"work/revision/rim"
scratch.mkdir(parents=True,exist_ok=True)
root=Path(os.environ.get("CAPE_CHECK_ROOT",here)).resolve()
os.chdir(root)
sys.path.insert(0,str(root/'src'))
def mib(r):
    return round(resource.getrusage(r).ru_maxrss/(2**20 if sys.platform=='darwin' else 2**10),1)
def check():
    if shutil.disk_usage('.').free<2.0*2**30:raise RuntimeError('STOP disk')
    if mib(resource.RUSAGE_SELF)>210:raise RuntimeError('STOP memory')
check()
import numpy as np
from blender_capture import Capture
import ctypes as C,tempfile,subprocess,json
CPP=r"""
#include <vector>
#include <array>
#include <algorithm>
#include <cmath>
using namespace std;
using U=unsigned;
struct P{
  double x,y,z;
  P operator-(P b)const{return {x-b.x,y-b.y,z-b.z};}
  P operator+(P b)const{return {x+b.x,y+b.y,z+b.z};}
  P operator*(double v)const{return {x*v,y*v,z*v};}
};
double cross2(P a,P b){return a.x*b.y-a.y*b.x;}
P cross3(P a,P b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
double dot3(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;}
int bin(double x){return clamp(int(88+36*x),0,175);}
struct Tri{
 P p[3];double x,X,y,Y,z,Z;int a,b,c,d;U idx;
 Tri(const float *v,const U *i):idx(i[0]){
   for(int j=0;j<3;++j){auto q=v+10*i[j];p[j]={q[0],q[1],q[2]};}
   x=min({p[0].x,p[1].x,p[2].x});X=max({p[0].x,p[1].x,p[2].x});
   y=min({p[0].y,p[1].y,p[2].y});Y=max({p[0].y,p[1].y,p[2].y});
   z=min({p[0].z,p[1].z,p[2].z});Z=max({p[0].z,p[1].z,p[2].z});
   a=bin(x);b=bin(X);c=bin(y);d=bin(Y);
 }
};
bool hit(const Tri &a,const Tri &b){
 auto e=b.p[1]-b.p[0],v=b.p[2]-b.p[0];
 for(int i=0;i<3;i++){
   P d=a.p[(i+1)%3]-a.p[i],p=cross3(d,v),t=a.p[i]-b.p[0];
   double det=dot3(e,p);if(abs(det)<1e-13)continue;
   double x=dot3(t,p)/det;if(x<0||x>1)continue;
   P q=cross3(t,e);
   double y=dot3(d,q)/det;if(y<0||x+y>1)continue;
   double at=dot3(v,q)/det;if(at>=0&&at<=1)return true;
 }
 return false;
}
struct Report{
  int collisions=0;double mx=-10;P point{};U idx=0;
  void candidate(double val,P p,U i){if(val>mx){mx=val;point=p;idx=i;}}
  void order(const Tri &a,const Tri &b,int sign){
    auto e=b.p[1]-b.p[0],v=b.p[2]-b.p[0];
    auto den=cross2(e,v);if(abs(den)<1e-13)return;
    for(auto q:a.p){
      P d=q-b.p[0];double u=cross2(d,v)/den,l=cross2(e,d)/den;
      if(u<0||l<0||u+l>1)continue;
      double z=b.p[0].z+e.z*u+v.z*l;
      candidate(sign*(z-q.z),P{q.x,q.y,sign<0?z:q.z},sign>0?b.idx:a.idx);
    }
  }
  void pair(const Tri &a,const Tri &b){
    if(a.Z>=b.z&&a.z<=b.Z&&(hit(a,b)||hit(b,a)))++collisions;
    if(mx>=b.Z-a.z)return;
    order(a,b,1);order(b,a,-1);
    for(int i=0;i<3;i++)for(int j=0;j<3;j++){
      P e=a.p[(i+1)%3]-a.p[i],v=b.p[(j+1)%3]-b.p[j],d=b.p[j]-a.p[i];
      double h=cross2(e,v);if(abs(h)<1e-13)continue;
      double u=cross2(d,v)/h,l=cross2(d,e)/h;
      if(u<0||u>1||l<0||l>1)continue;
      P p=a.p[i]+e*u;
      candidate(b.p[j].z+v.z*l-p.z,p,b.idx);
    }
  }
};
extern "C" int scan(const float *v,const U *idx,int count,double *out){
 vector<Tri> cape;cape.reserve(40000);
 vector<vector<int>> bins(176*176);
 for(int i=0;i<count;i++){
   const U *id=idx+i*3;
   if(v[id[0]*10+8]!=53.f||v[id[1]*10+8]!=53.f||v[id[2]*10+8]!=53.f)continue;
   int k=cape.size();cape.emplace_back(v,id);const auto &b=cape.back();
   for(int m=b.a;m<=b.b;m++)for(int n=b.c;n<=b.d;n++)bins[m*176+n].push_back(k);
 }
 Report stats[4];
 for(int i=0;i<count;i++){
   const U *id=idx+i*3;
   if(id[0]<39041||id[0]>=45405)continue;
   int side=id[0]>=42223;bool boot=v[id[0]*10+8]==52||v[id[1]*10+8]==52||v[id[2]*10+8]==52;
   auto &s=stats[2*side+int(boot)];Tri a(v,id);
   for(int m=a.a;m<=a.b;m++)for(int n=a.c;n<=a.d;n++)for(int k:bins[m*176+n]){
      const Tri &b=cape[k];
      if(m>max(a.a,b.a)||n>max(a.c,b.c)||a.x>b.X||a.X<b.x||a.y>b.Y||a.Y<b.y)continue;
      if(a.z>b.Z+.04)continue;
      s.pair(a,b);
   }
 }
 for(auto &s:stats){
   *out++=s.collisions;*out++=s.mx*1000;*out++=s.point.x*1000;*out++=s.point.y*1000;*out++=s.point.z*1000;*out++=s.idx;
 }
 return cape.size();
}
"""
def main():
    target='cape_388.json' if 'CAPE_CHECK_ROOT' not in os.environ else 'raw-trial.json'
    output=scratch/target
    inputs=sys.argv[1:]
    frames=[int(i) for i in inputs] or list(range(2280,2365))+list(range(1977,2280))
    src=root/'work/path.bin'
    q=np.fromfile(src,'<f4').reshape(-1,24)[::2]
    rr={}
    with tempfile.TemporaryDirectory(dir=scratch,prefix='raw-') as tmp:
        shared=Path(tmp)/'test.dylib'
        subprocess.run(['clang++','-x','c++','-O2','-std=c++17','-dynamiclib','-fno-modules','-','-o',str(shared)],env={**os.environ,'TMPDIR':tmp},input=CPP.encode(),check=True)
        import blender_capture as bc
        # Reuse Capture.mesh's exact in-memory arrays. Returning 24 doubles
        # instead of copying multiple full meshes bounds peak memory.
        hook="""
        if(mode==8){
            static auto lib=dlopen("LIBRARY",RTLD_NOW|RTLD_LOCAL);
            if(!lib)return 6;
            using Scanner=int(*)(const float*,const unsigned*,int,double*);
            static auto test=(Scanner)dlsym(lib,"scan");
            if(!test || a.v.size()!=122293)return 7;
            double results[24]={};
            int capes=test((const float*)a.v.data(),(const unsigned*)a.tri.data(),int(a.tri.size()),results);
            if(capes!=38912)return 8;
            if(fwrite(results,sizeof(double),24,stdout)!=24)return 9;
            continue;
        }
        """
        bc.MAIN='#include <dlfcn.h>\n'+bc.MAIN.replace('if(mode==1){',hook.replace('LIBRARY',str(shared))+'if(mode==1){')
        
        with Capture(scratch) as cap:
            print('compiler max MiB',mib(resource.RUSAGE_CHILDREN),'python',mib(resource.RUSAGE_SELF),flush=True)
            for f in frames:
                check()
                assert q[f,3]==f
                results=np.frombuffer(cap._call(q[f],mode=8),'d').reshape(4,6)
                rr[f]=np.round(results,4).tolist()
                if np.max(results[:,0]) or f in (1977,2016,2077,2138,2279,2280,2320,2364):
                    print(f,'intersections',results[:,0].astype(int).tolist(),'worst Z',np.round(results[:,1],2).tolist(),flush=True)
                del results
    for j,name in enumerate(['leg.L','boot.L','leg.R','boot.R']):
        spans=[]
        for f in sorted(rr):
            if not rr[f][j][0]:continue
            if spans and spans[-1][1]==f-1:spans[-1][1]=f
            else:spans.append([f,f])
        print(name,spans,sorted([(f,r[j]) for f,r in rr.items() if r[j][0]],key=lambda t:-t[1][1])[:3])
    if not inputs and len(rr)==388:
        check()
        output.write_text(json.dumps(rr,separators=(',',':')))
    print('total',len(rr),'Python peak',mib(resource.RUSAGE_SELF),'MiB, free',int(shutil.disk_usage('.').free/2**20),'MiB')
    if any(v[0] for r in rr.values() for v in r):raise RuntimeError('Cape intersection recorded')
if __name__=='__main__':main()

