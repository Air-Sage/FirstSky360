"""Bake the same in-camera actor for a browser. Retain shared vertex IDs;
perform PCA per anatomical region and audit the error in millimetres."""
from pathlib import Path
import sys,os,base64,json,time,hashlib
root=Path(__file__).resolve().parents[2];os.chdir(root)
cache=Path("work/hero");cache.mkdir(exist_ok=True)
sys.path[:0]=[str(cache/'py'),str(root/'src')]
import numpy as np,meshoptimizer,cv2
from scipy.linalg import eigh
from blender_capture import Capture
def bin64(a,t='<f4'):
 return base64.b64encode(np.ascontiguousarray(a,dtype=t)).decode('ascii')
ranges=[
 # begin end, triangles, material, group
 (0,10044,3860,'jersey','torso'),(10044,30987,4620,'crest','torso'),(30987,36330,1340,'bevel','torso'),
 (36330,37514,602,'bevel','torso'),(37514,37745,270,'metal','torso'),(37745,39041,1190,'trim','torso'),
 (39041,40558,1440,'leg','lowerL'),(40558,42223,1750,'boot','lowerL'),
 (42223,43740,1440,'leg','lowerR'),(43740,45405,1750,'boot','lowerR'),
 (45405,57802,3390,'sleeve','sleeveL'),(57802,73292,6312,'hand','handL'),
 (73292,85689,3390,'sleeve','sleeveR'),(85689,101179,9584,'hand','handR'),
 (101179,120916,5820,'cape','cape'),(120916,122293,570,'collar','collar')]
def topology(c,q):
    v,tri=c.mesh(q[977])
    assert len(v)==122293 and len(tri)>150000
    cap,_=c.mesh(q[3405])
    # Preserve the silhouette and nail beds through the entire curl as well
    # as the flat palm. Open-hand geometry alone loses the knuckle relief.
    contacts=[c.mesh(q[f])[0] for f in (2252,3015,3040)]
    # This build of the Python package declares only the basic entry point.
    from ctypes import c_size_t as Size,c_uint as U,c_float as F,c_ubyte,POINTER
    from meshoptimizer.simplifier import lib
    fn=lib.meshopt_simplifyWithAttributes
    if fn.argtypes is None:
        fn.argtypes=[POINTER(U),POINTER(U),Size,POINTER(F),Size,Size,POINTER(F),Size,
                     POINTER(F),Size,POINTER(c_ubyte),Size,F,U,POINTER(F)]
        fn.restype=Size
    kept=[];slots=[];groups={};faces=[];first=0;attr=[]
    for st,en,count,key,name in ranges:
        chosen=tri[(tri.min(1)>=st)&(tri.min(1)<en)]
        assert chosen.min()>=st and chosen.max()<en+180,(key,chosen.min(),chosen.max())
        en=max(en,int(chosen.max())+1)
        ids=np.ascontiguousarray(chosen-st,'<u4').reshape(-1);result=np.empty_like(ids)
        pos=np.ascontiguousarray((cap if key=='cape' else v)[st:en,:3],'<f4')
        # Expose the actual cast relief; preserve a regular distribution on
        # the cloth to avoid stretching across elbows in the lowered pose.
        if key=='crest':
            pos=pos.copy();pos[:,:2]=v[st:en,6:8]*np.array([[.30,.17]])
            pos[:,2]=.00075*np.clip(v[st:en,9],-5,4)
        if key=='cape':
            coords=np.indices((129,153))
            pos=.53*pos.copy()
            pos[:,0]+=.0027*coords[1].ravel()
            pos[:,1]-=.004*coords[0].ravel()
        if key=='hand':
            attrs=np.ascontiguousarray(np.hstack([a[st:en,:6] for a in contacts]),'<f4')
            weights=np.array([3.8,3.8,3.8,.048,.048,.048]*3,'<f4')
            n=meshoptimizer.simplify_with_attributes(result,ids,pos,attrs,weights,
                target_index_count=count*3,target_error=.053,options=0)
            assert n>=count*2.75,(name,n)
        else:
            n=meshoptimizer.simplify(result,ids,pos,target_index_count=count*3,target_error=.043,options=0)
        # Reinsert the full cuff topology on very small parts.
        if n<min(count,100)*1.5:n=len(ids);result=ids
        used,remap=np.unique(result[:n],return_inverse=True)
        absolute=st+used
        # The mirrored left hand and the inward-wound crest bevel use
        # authored normals in the ray tracer. Match them when Three derives
        # smooth normals and directional shadow bias from indexed faces.
        portable=(first+remap.reshape(-1,3))
        if name=='handL' or st==30987:portable=portable[:,[0,2,1]]
        faces.extend(portable.tolist())
        slots.append([key,n])
        if name not in groups:groups[name]=[first,first]
        first+=len(used);groups[name][1]=first
        kept.extend(absolute.tolist())
        values=v[absolute,6:10].copy()
        if key=="jersey":
            rows=used//121;cols=used%121
            values[:,0]=cols/120;values[:,1]=np.clip(rows/82,0,1)**1.29
        if key=="cape":
            values[:,0]=(used%153)/152;values[:,1]=(used//153)/128
        attr.append(values[:,[0,1,3]])
    print('topology',first,len(faces),flush=True)
    assert first<65535
    return np.array(kept,'<u4'),groups,dict(parts=slots,index=bin64(faces,'<u2'),attrs=bin64(np.vstack(attr)),count=first)
def schedule():
    # Increasing temporal sampling through every contact, impact and cut.
    key=set(range(0,4881,6))
    for lo,hi,stride in [(0,925,4),(925,1063,2),(1250,1528,1),(1528,1800,3),(1800,2061,1),
            (2060,2497,1),(2640,2695,1),(2914,3250,1),(3250,3460,2),(3542,4601,3),(4560,4636,1),(4688,4777,2)]:
        key.update(range(lo,hi+1,stride))
    for cut in [3542,3793,4050,4590,4719,4880]:
        key.update(range(cut-3,min(4881,cut+3)))
    return sorted(key)
def compact(x,st,en,group,times):
    T=x.shape[0]
    y=np.ascontiguousarray(x[:,st:en,:].reshape(T,-1))
    mid=y.mean(0,dtype='float64').astype('f')
    y-=mid
    # Resolve a temporal basis on the whole sequence, including the scarce
    # hand contacts. A small multi-frame mean then evaluates its residual.
    fit=y if T<460 else y[::3]
    K=fit@fit.T
    rank={'torso':23,'collar':22,'handL':40,'handR':40,'sleeveL':61,'sleeveR':61,'lowerL':45,'lowerR':45,'cape':139}[group]
    ev,B=eigh(K.astype('d'),subset_by_index=(max(len(K)-rank-14,0),len(K)-1),check_finite=False)
    keep=ev>1.e-6
    B=(B[:,keep]/np.sqrt(ev[keep]))[:,::-1].astype('f')
    proj=B.T@fit
    # QR orthogonality in float precision at the smallest singular values.
    proj=np.linalg.qr(proj.T,mode='reduced')[0].T
    rank=min(rank,len(proj))
    proj=proj[:rank]
    W=y@proj.T
    mag=np.maximum(np.max(abs(W),0),.0000001)/32760.
    a=np.rint(W/mag).astype('<i2')
    bscale=np.maximum(abs(proj).max(1),1e-10)/32760.
    b=np.rint(proj/bscale[:,None]).astype('<i2')
    rebuilt=(a.astype('f')*(mag*bscale))@b.astype('f')
    err=np.linalg.norm((rebuilt-y).reshape(-1,en-st,3),axis=2)*1000.
    # The smooth suit uses the temporal basis. Store sparse, quantized
    # corrections for collision deformation and rapid elbow/foot rotation.
    threshold=6.8 if group=='cape' else .97 if group.startswith('hand') else 1.47
    if group.startswith('hand'):
        timeline=np.asarray(times)
        support=(timeline>=2080)&(timeline<=2274)
        if group=='handR':support|=(timeline>=2970)&(timeline<=3233)
        # Quantize contact closeups more tightly than the free flight poses.
        threshold=np.where(support[:,None],.214,threshold)
    offsets=np.r_[0,np.cumsum((err>threshold).sum(1))]
    fi,vi=np.nonzero(err>threshold)
    residual=(y-rebuilt).reshape(T,-1,3)[fi,vi]
    corr=np.c_[vi,np.round(residual*80000.)]
    assert np.max(np.abs(corr),initial=0)<32767
    err[fi,vi]=np.linalg.norm(residual-corr[:,1:]/80000.,axis=1)*1000.
    print(group,rank,len(vi),np.round([np.sqrt(np.mean(err**2)),np.percentile(err,99.9),err.max()],3),flush=True)
    return dict(name=group,st=st,n=en-st,k=rank,mid=bin64(mid),weights=bin64(a,'<i2'),basis=bin64(b,'<i2'),
        factor=bin64(mag*bscale),offset=bin64(offsets,'<u4'),corr=base64.b64encode(corr.astype('<i2').tobytes()).decode('ascii'),rms=round(float(np.sqrt(np.mean(err**2))),4),peak=round(float(err.max()),4))
def run(test=False):
    times=schedule()
    if test:times=sorted(set([0,265,685,900,977,1000,1070,1269,1321,1378,1462,1470,1660,1910,1940,1949,1952,1955,1958,1961,1977,1999,2016,2047,2084,2107,2169,2202,2232,2245,2305,2355,2740,3040,3233,3300,3430,3997,4050,4400,4710,4873]))
    q=np.fromfile('work/path.bin','<f4').reshape(-1,24)[::2]
    t=time.time()
    with Capture(cache) as c:
        keep,groups,blob=topology(c,q)
        x=np.empty((len(times),len(keep),3),'f')
        anchors=[]
        for j in range(0,len(times),67):
            sub=times[j:j+67]
            joints,pts=c.sample(q[sub],keep)
            x[j:j+len(sub)]=pts
            anchors.append(np.stack([joints[t] for t in ['Neck','Chest','Right','Front','Up','Shoulder.L','Shoulder.R']],axis=1))
        assert np.isfinite(x).all()
        print('sampled',len(times),'in',round(time.time()-t,2), flush=True)
    angles=q[times,4:7].copy()
    # Head pitch is independent of the torso, with a stable eye reference.
    blob.update(time=times,anchors=bin64(np.concatenate(anchors)),angles=bin64(angles),
        ranges=[compact(x,*pair,key,times) for key,pair in groups.items()])
    blob['geometry']='hand-curl-2'
    blob['id']=hashlib.sha256(b''.join(Path(n).read_bytes() for n in ['src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','work/path.bin'])).hexdigest()[:16]
    name=cache/('preview.json' if test else 'perform.json')
    name.with_suffix('.pending').write_text(json.dumps(blob,separators=(',',':')))
    os.replace(name.with_suffix('.pending'),name)
    print('elapsed',time.time()-t,'size',name.stat().st_size,flush=True)
if __name__=='__main__':run('test' in sys.argv)
