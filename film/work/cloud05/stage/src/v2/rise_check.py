"""Check that the figure bears weight continuously when rising from the rim.
Run from film/ with python3 -B src/v2/rise_check.py after baking path.bin and set 0.
All measurements use world metres, the native skinned boot/knee and the actual snow.
"""
from pathlib import Path
import hashlib,json,os,sys
for var in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[var]='1'
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
import blender_capture as cap

OUT=ROOT/'work/revision/rim'
FIRST,LAST=2272,2915
def sample(rows):
    original=cap.MAIN
    probe=r"""
        if(a.v.size()!=122293)throw std::runtime_error("Update rise mesh ranges");
        auto gap=[&](U first,U last){
            float mm=1e9f;
            for(U i=first;i<last;++i){
                P p=a.v[i].p;
                mm=min(mm,1000.f*(p.y-a.snow(rotY(p,q.head-q.yaw))));
            }
            return mm;
        };
        for(U side=0;side<2;++side){
            U leg=39041+3182*side;
            U hand=45405+27887*side;
            sampled.push_back({gap(leg+70*37,leg+3182),gap(leg+25*37,leg+49*37),
                               gap(hand+12397,hand+27887)});
        }
    """
    anchor='if(fwrite(sampled.data()'
    assert original.count(anchor)==1
    try:
        cap.MAIN=original.replace(anchor,probe+anchor)
        with cap.Capture(OUT) as rig:
            points=np.frombuffer(rig._call(rows),'<f4').reshape(len(rows),cap.N+2,3).astype(float)
    finally:cap.MAIN=original
    assert np.isfinite(points).all()
    return points
def measure(points,rows):
    t=rows[:,3]
    eyes=rows[:,:3].astype(float)-[0,280,2528]
    joints={name:points[:,i]+eyes for i,name in enumerate(cap.NAMES)}
    gaps={part+'.'+side:points[:,cap.N+i,j] for i,side in enumerate('LR') for j,part in enumerate(('boot','knee','hand'))}
    def length(a):return np.linalg.norm(a,axis=-1)
    def take(a,b):return (t>=a)&(t<=b)
    def touch(g):
        spans=[]
        ind=np.flatnonzero(g<1.5)
        for sub in np.split(ind,np.flatnonzero(np.diff(ind)>1)+1):
            if len(sub):spans.append([float(t[sub[0]]),float(t[sub[-1]])])
        return spans
    def drift(name,a,b):
        p=joints[name][take(a,b)]
        return float(length(p-p[0]).max()*1000)
    def peak(name,a,b):
        s=take(a,b)
        diff=length(np.diff(joints[name][s],axis=0))*1000
        return round(float(diff.max()),3),float(t[s][diff.argmax()])
    # This is a test on the blocking, not a measurement of the hidden feet
    # in the film. The trailing knee stays down until the front sole is set.
    expected={'knee.R':[[2272,2287]],'knee.L':[[2272,2313]],
              'boot.R':[[2312,LAST]],'boot.L':[[2344.5,LAST]],
              'hand.R':[],'hand.L':[]}
    contacts={n:touch(g) for n,g in gaps.items()}
    for n,spans in contacts.items():
        assert len(spans)==len(expected[n]),(n,spans)
        if spans:assert np.max(np.abs(np.array(spans)-expected[n]))<=.5,(n,spans)
        assert gaps[n].min()>-1.,(n,gaps[n].min())
    support=np.min(np.stack([g for n,g in gaps.items() if not n.startswith('hand')]),axis=0)
    assert support.max()<1.5,'Both knees and boots lost the rim'
    assert gaps['boot.L'][take(2336,2344)].min()>5.,'Trailing foot dragged through the crust'
    planted={}
    lengths={}
    for side,beg in [('R',2312),('L',2345)]:
        for part in ['Toe','Ankle','Ball']:
            n=part+'.'+side
            planted[n]=round(drift(n,beg,LAST-1),6)
            assert planted[n]<.15,(n,planted[n])
        for k,u in [('Thigh','Knee'),('Knee','Ankle')]:
            segment=length(joints[k+'.'+side]-joints[u+'.'+side])
            change=float(np.abs(np.diff(segment)).max())
            assert .39<segment.min() and segment.max()<.49 and change<.008,(side,k,change)
            lengths[k+'.'+side]=[round(float(x)*1000,3) for x in (segment.min(),segment.max(),change)]
    # A tonic shoulder offset used to vanish at F2357 and caused a single
    # frame snap even when the head and the two soles looked stationary.
    shoulder={}
    for name in ('Head','Neck','Chest','Shoulder.L','Shoulder.R','Hip'):
        shoulder[name]=peak(name,2354,2360)
        assert shoulder[name][0]<8.,(name,shoulder[name])
        assert peak(name,2272,2354)[0]<30.,name
    return dict(contacts=contacts,max_support_gap_mm=round(float(support.max()),4),
                planted_drift_mm=planted,length_min_max_change_mm=lengths,
                release_step_mm_and_frame=shoulder)
def run():
    os.chdir(ROOT)
    OUT.mkdir(exist_ok=True,parents=True)
    rows=np.fromfile('work/path.bin','<f4').reshape(-1,24)[FIRST*2:LAST*2+1]
    assert np.isfinite(rows).all() and np.array_equal(rows[:,3],np.arange(FIRST,LAST+.5,.5))
    pts=sample(rows)
    info=measure(pts,rows)
    key=hashlib.sha256(b''.join(Path(i).read_bytes() for i in ('src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','work/path.bin'))).hexdigest()[:16]
    info.update(key=key,bounds=[FIRST,LAST],samples=len(rows))
    (OUT/'rise.json').write_text(json.dumps(info,indent=2)+'\n')
    print('PASS',key,len(rows),info['contacts'],info['max_support_gap_mm'])
if __name__=='__main__':run()
