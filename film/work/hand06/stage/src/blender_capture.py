"""CPU-only sampler shared by the Blender rig and Web geometry checks.
All positions are in metres, XYZ right/up/forward relative to the eye.
The production header is instrumented only in memory during compilation.
No files outside the caller's scratch folder are changed.
"""
from pathlib import Path
import os, subprocess, tempfile
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DIGITS=('Index','Middle','Ring','Little','Thumb')
SIDES=('L','R')
CHAIN=('Shoulder','Elbow','Wrist','Palm','Thigh','Knee','Ankle','Toe',
       'PalmNormal','PalmForward','PalmLateral','SoleNormal','Ball')
NAMES=['Head','Neck','Chest','Hip','Right','Up','Front']
for s in SIDES:
    NAMES.extend([n+'.'+s for n in CHAIN]+['%s%d.%s'%(name,i,s) for name in DIGITS for i in range(4)])
N=7+2*(13+20)
assert len(NAMES)==N

HAND=r"""
        {
            auto store=rig+(side<0?7:40);
            store[3]=wrist+D*.052f;
            store[8]=N;store[9]=D;store[10]=L;
            // Padded centres of the same topological digit stay usable
            // under thumb opposition and ice contact. Compute each stencil
            // once on the neutral manifold, then follow the deformed skin.
            using Stencil=std::vector<std::pair<U,float>>;
            static const auto stencils=[&](){
                std::array<Stencil,20> out;
                constexpr float X[]={-34.1f,-10.8f,12.65f,33.4f};
                constexpr float Y[]={4.1f,6.3f,4.2f,-.7f};
                constexpr float Z[][4]={{81,123,148,169},{85,130,158,180},{81,124,150,171},{72,107.4f,128.4f,146.8f}};
                const P thumb[]={{-29.f,-7.f,27.f},{-49,-20,46},{-62,-17,78},{-68,-9,105}};
                for(unsigned j=0;j<20;j++){
                    int finger=j/4;int seg=j%4;
                    P target=finger==4?thumb[seg]:P{X[finger],Y[finger],Z[finger][seg]};
                    auto& weights=out[j];float sum=0;
                    P axis=finger<4?axisZ:norm(thumb[std::min(3,seg+1)]-thumb[std::max(0,seg-1)]);
                    for(U r=0;r<data.count;++r){
                        P p=data.rest[r]-target;
                        if((seg>0&&finger<4 || seg>1&&finger==4) && data.digit[r]!=finger)continue;
                        float a=dot(p,axis),rad=dot(p,p)-a*a;
                        float sigma=(seg==3?3.5f:seg==0?6.4f:4.0f);
                        float w=expf(-.5f*(a*a/(sigma*sigma)+rad/(finger==4?138.f:84.f)));
                        if(w<.017f)continue;
                        weights.push_back({r,w});sum+=w;
                    }
                    if(sum==0)throw std::runtime_error("empty finger stencil");
                    for(auto& a:weights)a.second/=sum;
                }
                return out;
            }();
            for(U j=0;j<20;j++){
                P point={};
                for(auto& w:stencils[j])point+=v[base+w.first].p*w.second;
                store[13+j]=point;
            }
        }
"""
MAIN=r"""
#include <cstdio>
int main(){
    U mode=0,count=0;
    if(!fread(&mode,4,1,stdin)||!fread(&count,4,1,stdin))return 1;
    std::vector<U> keep(count);
    if(count&&fread(keep.data(),4,count,stdin)!=count)return 2;
    Actor a; Frame q;std::vector<P> sampled;
    while(fread(&q,sizeof(q),1,stdin)){
        a.v.clear();a.tri.clear();a.q=q;a.eye={q.x,q.y,q.z};a.f=q.f;a.t=q.t;
        a.ground=q.y-q.ground;a.arm=q.arm;a.uniform();
        if(mode==1){
            U meta[2]={U(a.v.size()),U(a.tri.size())};
            fwrite(meta,4,2,stdout);
            fwrite(a.v.data(),sizeof(V),a.v.size(),stdout);
            fwrite(a.tri.data(),sizeof(Face),a.tri.size(),stdout);
            return 0;
        }
        a.rig[2]=a.chest;a.rig[3]=a.hip;a.rig[4]=a.right;a.rig[5]=a.up;a.rig[6]=a.front;
        a.rig[1]=a.chest+a.up*.084f;
        const float axial=q.f>=4686.f?q.pad:0.f;
        for(auto &p:a.rig)p=rotY(rotX(rotZ(p,axial),-q.pitch*.92f*a.fly),q.yaw-q.head);
        a.rig[0]=rotY(rotX(rotZ({0,.011f,-.073f},q.f>=4686.f?q.roll:0.f),-q.pitch),q.yaw);
        sampled.assign(a.rig,a.rig+73);
        for(auto i:keep){if(i>=a.v.size())return 3;sampled.push_back(a.v[i].p);}
        if(fwrite(sampled.data(),sizeof(P),sampled.size(),stdout)!=sampled.size())return 4;
    }
}
"""
def _instrument():
    src=(ROOT/'src/body.hpp').read_text().replace('#pragma once','')
    def before(anchor,code):
        nonlocal src
        assert src.count(anchor)==1,anchor
        src=src.replace(anchor,code+'\n'+anchor)
    before('Frame q;P eye;','P rig[73]{};')
    before('sleeve(shoulder,elbow,wrist,side,dir,norm(palmN));',
           '{auto k=rig+(side<0?7:40);k[0]=shoulder;k[1]=elbow;k[2]=wrist;}')
    before('P femur=norm(knee-top),shin=norm(ankle-knee);',
           '''{auto k=rig+(side<0?7:40);k[4]=top;k[5]=knee;k[6]=ankle;
                k[7]=ankle+toe*.234f-shoeUp*.067f;k[11]=shoeUp;k[12]=ankle+toe*.135f-shoeUp*.062f;}''')
    before('for(auto z:data.indices)tri.push_back',HAND)
    return (src+'\n'+MAIN).encode()

class Capture:
    def __init__(self,temp):
        root=Path(temp).resolve()
        root.mkdir(parents=True,exist_ok=True)
        self.dir=tempfile.TemporaryDirectory(prefix='sample-',dir=root)
        self.exe=Path(self.dir.name)/'capture'
        self.env={**os.environ,'TMPDIR':self.dir.name}
        subprocess.run(['clang++','-std=c++17','-x','c++','-O3','-fno-modules','-I',str(ROOT/'src'),'-','-o',str(self.exe)],
                       cwd=ROOT,env=self.env,input=_instrument(),check=True)
    def __enter__(self):return self
    def __exit__(self,*args):self.dir.cleanup()
    def _call(self,rows,keep=(),mode=0):
        keep=np.asarray(keep,'<u4').ravel()
        rows=np.ascontiguousarray(rows,'<f4').reshape(-1,24)
        data=np.asarray([mode,len(keep)],'<u4').tobytes()+keep.tobytes()+rows.tobytes()
        return subprocess.run([str(self.exe)],cwd=ROOT,env=self.env,input=data,stdout=subprocess.PIPE,check=True).stdout
    def sample(self,rows,keep=()):
        out=np.frombuffer(self._call(rows,keep),'<f4').reshape(-1,N+len(keep),3)
        return {name:out[:,i,:] for i,name in enumerate(NAMES)},out[:,N:,:]
    def mesh(self,row):
        data=self._call(np.asarray(row).reshape(1,24),mode=1)
        n,f=map(int,np.frombuffer(data,'<u4',2))
        v=np.frombuffer(data,'<f4',10*n,offset=8).reshape(n,10)
        tri=np.frombuffer(data,'<u4',3*f,offset=8+40*n).reshape(f,3)
        return v,tri

def sample(rows,temp):
    indices=[101179+153*i+j for i in (16,64,128) for j in (0,76,152)]
    with Capture(temp) as process:
        joints,pts=process.sample(rows,indices)
        for j,name in enumerate(('CapeTop','CapeMid','CapeHem')):
            for i,side in enumerate(('L','C','R')):
                joints[name+'.'+side]=pts[:,3*j+i]
        return joints

def select(rows,temp,keep):
    with Capture(temp) as process:return process.sample(rows,keep)[1]
