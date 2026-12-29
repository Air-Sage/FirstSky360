"""Rebuild the offline globe, jump valley and telemetry against release 04.
The render switches out a 900 m floating offset under cloud at F1632. Correct
that GPU optimisation here, before measuring any distances or plotting points.
For space the input Z coordinate is surface arc length, never a Cartesian axis.
"""
import numpy as np,sys,os,json,base64,hashlib
from pathlib import Path
from scipy.interpolate import RegularGridInterpolator
from functools import lru_cache
here=Path(__file__).resolve().parent
root=here.parents[1]
original=root.parents[2]
cache=root/'work/spatial04'
cache.mkdir(exist_ok=True)
os.environ['TMPDIR']=str(cache)
R=6371000.
SHIFT=900.
FPS=24000/1001
def array(s,kind='<f4'):
    return np.frombuffer(base64.b64decode(s),kind)
def pack(x):
    return base64.b64encode(np.asarray(x,dtype='<f4').tobytes()).decode('ascii')
def path04():
    path=np.fromfile(root/'work/path.bin','<f4').reshape(-1,24)
    assert path.shape==(9762,24)
    assert np.max(abs(path[:,3]-np.arange(len(path))*.5))<1e-4
    assert path[3263,2]-path[3264,2]>890.
    path[3264:7084,2]+=SHIFT
    assert np.max(abs(np.diff(path[3260:3269,2])))<2.
    assert np.all(np.isfinite(path))
    return path
def archived():
    """Resolve only the original miniature sets. Preserve all production files."""
    for i in range(1,6):
        p=root/f'work/block{i}.npz'
        if not p.exists():p.symlink_to(os.path.relpath(original/f'work/block{i}.npz',p.parent))
    for name in ['herd.json','reference.mp4']:
        p=root/'work/orbits'/name
        if not p.exists():p.symlink_to(os.path.relpath(original/'work/orbits'/name,p.parent))
@lru_cache(1)
def terrain():
    grid=np.load(root/'work/valley04.npz')
    u,z,h=[grid[k] for k in ('u','z','h')]
    assert h.shape==(len(z),len(u)) and np.all(np.diff(u)>0) and np.all(np.diff(z)>0)
    return RegularGridInterpolator((z,u),h)
def grids(x,z):
    # Keep the jump ridges, crevasses, true landing samples and boot pads.
    # Use nonuniform sampling to limit GPU memory on small displays.
    g=terrain()
    z=np.unique(np.r_[z,np.linspace(-28,60,58),np.linspace(60,600,274),
          np.linspace(600,1428,236),np.linspace(3360,3490,58),np.linspace(3391,3434,135),
          np.linspace(3421,3438,27),[35.08,235.08,595.08,1395.67,3427.836,3429.075],
          np.linspace(3426.75,3430.,99)].astype('f'))
    x=np.unique(np.r_[x,np.linspace(-32,32,34),np.linspace(-4,4,21),np.linspace(-3.2,3.2,49),
                    np.linspace(-389,389,65),np.linspace(-114,114,48),[-7.,-1.6,0.,5.]].astype('f'))
    assert np.all(np.diff(z)>0) and np.all(np.diff(x)>0)
    return x,z
def polar():
    """Original cabin and distant mass. Foreground rocks come from current mesh.
    The exact production geometry of the small impact ridge is included in
    overview. Inside the impact section the original animated portal takes over.
    """
    out=root/'work/block0.npz'
    token=cache/'block0.sha256'
    marker=hashlib.sha256(Path(__file__).read_bytes()+(root/'work/valley04.npz').read_bytes()).hexdigest()
    if out.exists() and token.exists() and marker==token.read_text():return
    sys.path.insert(0,str(original/'work/hero/py'))
    import meshoptimizer
    V=[];F=[];M=[];offset=0
    def add(v,tri,mat):
        nonlocal offset
        V.append(v.astype('<f4'));F.append(tri.astype('<i4')+offset);M.append(mat.astype('<i4'))
        offset+=len(v)
    def take(points,faces,ids,count=None):
        slots,dense=np.unique(faces.ravel(),return_inverse=True)
        verts=np.ascontiguousarray(points[slots,:3],'<f4'); dense=np.ascontiguousarray(dense.ravel(),'<u4')
        if count and len(dense)>count*3:
            dst=np.empty_like(dense)
            num=meshoptimizer.simplify(dst,dense,verts,target_index_count=count*3,target_error=.025)
            kept,dense=np.unique(dst[:num],return_inverse=True)
            verts=verts[kept,:];ids=np.full(num//3,ids[0],dtype='i')
        add(verts,dense.reshape(-1,3),ids)
    # Include the updated valley height field in the self-contained proxy too.
    u,z=grids(np.linspace(-2050,2050,114),np.linspace(-430,8480,238))
    X,Z=np.meshgrid(u,z);g=terrain()
    pts=np.stack((X,g((Z,X)),Z),axis=-1).reshape(-1,3)
    n=len(u);i=np.arange(len(pts)).reshape(Z.shape)[:-1,:-1].ravel()
    tri=np.vstack((np.c_[i,i+1,i+n],np.c_[i+n,i+1,i+n+1]))
    add(pts,tri,np.ones(len(tri)))
    base=dict(np.load(original/'work/block0.npz'))
    v,t,m=base['v'],base['tri'],base['mat']
    keep=(m>=10)&(m<=15)
    take(v,t[keep],m[keep])
    v=v.copy();v[:,2]+=SHIFT
    take(v,t[m==5],m[m==5])
    v=np.memmap(root/'work/set0.vtx','<f4',mode='r').reshape(-1,10)
    t=np.memmap(root/'work/set0.idx','<i4',mode='r').reshape(-1,3)
    m=v[t[:,0],8]
    for kind,limit in [(2,37900),(3,4600),(4,10400),(6,7400)]:
        keep=m==kind
        if kind<6:keep&=v[t[:,0],2]<2350
        if np.any(keep):take(v,t[keep],m[keep],limit)
    outtmp=cache/'block0.tmp.npz'
    np.savez_compressed(outtmp,v=np.vstack(V),tri=np.vstack(F),mat=np.concatenate(M))
    outtmp.replace(out)
    token.write_text(marker)
    print('Valley mesh',offset,'vertices',out.stat().st_size,'bytes')
def metrics(q):
    """Compute speeds in the world frame. Skip only the four true edits.
    F4718 -> F4719 is a change of scale without a teleport.
    """
    sys.path.insert(0,str(root/'src'))
    from track_speed import KEYS
    keys=list(KEYS)
    keys[-2]=(4690,'冲出大气层')
    keys[-1]=(4719,'掠过地球')
    native=q[::2].copy()
    xyz=native[:,:3].astype('d')
    earth=xyz[4590:]
    phi=earth[:,2]/R
    r=R+earth[:,1]
    earth[:,2]=r*np.sin(phi)
    earth[:,1]=r*np.cos(phi)-R
    cuts=[3542,3793,4050,4590]
    d=np.linalg.norm(np.diff(xyz,axis=0),axis=1)
    d[np.array(cuts)-1]=0
    length=np.r_[0.,d.cumsum()]
    speed=np.empty(len(native))
    for a,b in zip([0]+cuts,cuts+[len(native)]):
        speed[a:b]=np.linalg.norm(np.gradient(xyz[a:b],1/FPS,axis=0),axis=1)
    stages=[]
    for (f,title),(e,_) in zip(keys,keys[1:]+[(len(native),'')]):
        last=e-int(e in cuts or e==len(native))
        dist=length[last]-length[f]
        stage=dict(f=f,e=e,label=title,scene=int(native[f,7]),length=dist,mean=dist*FPS/(last-f),
                   peak=speed[f:e].max(),h0=float(native[f,1]),h1=float(native[e-1,1]))
        stages.append(stage)
    assert abs(sum(p['length']for p in stages)-length[-1])<.01
    assert speed[1632]<400 and speed[4719]<125000 and np.all(np.diff(length)>=0)
    print('04 route',round(length[-1],3),'metres. Exit speed',speed[4719],'Burst peak',speed.max(),'at',speed.argmax())
    result=dict(speed=speed.round(6).tolist(),distance=length.round(6).tolist(),stages=stages)
    (root/'work/track_speed.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))
    return result
def assemble(geography):
    import landing,pose04,suit
    state=json.loads((cache/'pose.sha256.json').read_text())
    assert pose04.fingerprint()==state and state==json.loads((cache/'bones.sha256.json').read_text()),'Rebake using src/spatial/pose04.py'
    archived();polar()
    q=path04()
    data=metrics(q)
    p=np.fromfile(original/'work/path_insert.bin','<f4').reshape(-1,24)[::2].copy()
    # Source interval F1952-2016 is identical in 03 and 04. Preserve the old
    # artistically fitted 96-frame bore traversal on the alternate clock.
    source=np.fromfile(original/'work/path.bin','<f4').reshape(-1,24)
    raw=np.fromfile(root/'work/path.bin','<f4').reshape(-1,24)
    assert np.array_equal(source[3904:4034],raw[3904:4034])
    p[:1952]=q[::2][:1952]
    p[1952:2112,2]+=SHIFT
    p[2112:]=q[::2][2016:]
    assert np.all(np.diff(p[:,3])>0)
    data.update(release='04',origins={'polarZ':SHIFT,'radius':int(R),'worldReset':1632},
                poseSHA=state,sets=geography(),inset=pack(p),keys=pack(q[::2]),score=json.loads((root/'work/score04.json').read_text()))
    data['sets'][0]['delta']=SHIFT
    # Keep small increments only in the original contact frame. Shift the
    # longitudinal stations as one group after the sub-mm quantization.
    contact=landing.ground()
    contact['z']=pack(array(contact['z'])+SHIFT)
    legs=q[::2][1264:1471]
    h=legs[:,1]-terrain()(legs[:,[2,0]])
    assert h.min()>.8
    starts=[1269,1321,1378,1462]
    jumps={'first':1264,'heights':pack(h),'distances':[],'apex':[]}
    for l,r in zip(starts,starts[1:]):
        a=q[2*l];b=q[2*r]
        jumps['distances'].append(round(float(np.linalg.norm((a-b)[[0,2]])),2))
        jumps['apex'].append(l+int(q[::2][l:r+1,1].argmax()))
    print('World distances',jumps['distances'],'eye apices',jumps['apex'])
    data.update(landing=contact,bones=json.loads((cache/'bones.json').read_text()),jumps=jumps,
                suit=suit.build(existing=True),herd=json.loads((root/'work/orbits/herd.json').read_text()))
    return data
