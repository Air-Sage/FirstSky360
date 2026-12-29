"""CPU articulation check. Sample in the frame used by the final sphere, before any Web simplification."""
import os,subprocess as sp,sys
from pathlib import Path
import numpy as np, json
root=Path(__file__).resolve().parents[2]
os.chdir(root);sys.path.insert(0,str(root/'src'))
import blender_capture as cap
stage=Path('work/revision/plume')
shot=np.fromfile('work/path.bin','f').reshape(-1,24)[::2]
solve=r'''
        auto cast=[&](P d){
            float nearHit=12.f;
            U base=0;
            for(const auto& ix:a.tri){
                auto p=a.v[ix.i].p;
                auto edge=a.v[ix.j].p-p;
                auto b=a.v[ix.k].p-p;
                auto dir=cross(d,b);
                float det=dot(dir,edge);
                if(fabsf(det)<1.e-14f)continue;
                float u=-dot(p,dir)/det;
                if(u<0.f||u>1.f)continue;
                auto w=cross(edge,p);
                float v=dot(w,d)/det;
                if(v<0.f||v+u>1.f)continue;
                float z=dot(b,w)/det;
                if(z>.048f&&z<nearHit){nearHit=z;base=ix.i;}
            }
            return P{nearHit,(float)base,base?(float)a.v[base].m:0.f};
        };
        P rays[6];
        int which=0;
        for(float angle:{45.f,60.f,75.f,90.f,120.f,-87.f}){
            float tilt=angle<0.f?angle*(PI/180.f):q.pitch-angle*(PI/180.f);
            rays[which++]=cast(rotY(rotX(axisZ,-tilt),q.yaw));
        }
        sampled.insert(sampled.end(),rays,rays+6);
'''
base=cap._instrument()
def program(mark,source=base):
    if mark=='master':return source
    change=(stage/(mark+'.txt')).read_bytes()
    marker=b'        chest.y-=q.breath;'
    assert source.count(marker)==1
    source=source.replace(marker,change+marker)
    for extra,anchor in [('-boots',b'        ankle=weightShift(rt,false,ankle);'),('-wrists',b'        float span=len(wrist-shoulder);'),('-sight',b'        right=rotY(rotZ(axisX,twist),-.054f*q.walk*cosf(q.phase));')]:
        optional=stage/(mark+extra+'.txt')
        if not optional.exists():continue
        assert source.count(anchor)==1
        source=source.replace(anchor,optional.read_bytes()+anchor)
    return source
def compile_as(mark,probes=True):
    code=program(mark)
    anchor=b'        if(fwrite(sampled.data()'
    if probes:code=code.replace(anchor,solve.encode()+anchor)
    cap._instrument=lambda:code
    return cap.Capture(stage)
def run(mark,whole=False):
    if whole:frames=np.arange(0,len(shot),5)
    else:frames=np.arange(4550,4651)
    sub=shot[frames]
    with compile_as(mark) as c:
        pack=np.frombuffer(c._call(sub),'<f4').reshape(-1,cap.N+6,3)
    J={n:pack[:,i] for i,n in enumerate(cap.NAMES)}
    sight=pack[:,cap.N:]
    vec=J['Chest']
    forward=np.stack([np.sin(sub[:,4]),np.zeros(len(sub)),np.cos(sub[:,4])],axis=1)
    neck=np.linalg.norm(J['Neck']-J['Head'],axis=1)
    d=np.sum(vec*forward,axis=1)
    cape=(sight[:,:,1]>=101179)&(sight[:,:,1]<122293)
    normals=np.linalg.norm(J['Front'],axis=1)
    wrist=J['Wrist.L']-J['Shoulder.L']
    r=np.linalg.norm(wrist,axis=1)
    r2=np.linalg.norm(J['Wrist.R']-J['Shoulder.R'],axis=1)
    ar=np.c_[frames,sub[:,5]*57.3,sub[:,8]*57.3,neck*1000,d*1000,vec[:,1]*1000,r*1000,r2*1000,sight[:,:,1],sight[:,:,0]]
    np.savetxt(stage/(mark+('_global' if whole else '')+'posture.csv'),ar,'%7.3f',delimiter=',',header='frame,pitch,lean,neck,fore,up,spanL,spanR,i45,i60,i75,i90,i120,vertical,d45,d60,d75,d90,d120,dvertical')
    print(mark,len(sub),'cape',cape.sum(0),'eye to chest (mm)',np.round([d.min()*1000,d.max()*1000]),'base neck to head mm',np.round([neck.min()*1000,neck.max()*1000]))
    def spans(ok):
        idx=np.where(ok)[0]
        if len(idx)==0:return []
        return [(int(frames[b[0]]),int(frames[b[-1]])) for b in np.split(idx,np.where(np.diff(idx)>1)[0]+1)]
    for k in (3,5):print('cape at',k,spans(cape[:,k]))
    print('positive chest z > 75',spans(d>.075))
    print('neck > 24cm',spans(neck>.24))
    if not whole:
        print(' f neck fore  up reachL,R in mm; 90° & vertical hit index')
        print(np.rint(ar[::10,[0,3,4,5,6,7,11,13]]).astype(int))
    return ar
if __name__=='__main__':
    for mark in sys.argv[1:]:
        if not mark.startswith('--'):run(mark,'--full' in sys.argv)

