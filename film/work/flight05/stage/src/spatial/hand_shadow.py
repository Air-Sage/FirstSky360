"""Bake local hand-to-hand-surface occlusion for the existing web figure.
The rigid pose is removed first. Only changes of finger shape require new
samples. Joints, silhouettes and contact points are read only throughout.
"""
from pathlib import Path
import base64,hashlib,json,subprocess as sp,sys,os,shutil,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
cache=ROOT/'work/spatial04/finger_shadow.json'
def unpack(s,fmt='<f4'):
    return np.frombuffer(base64.b64decode(s),fmt)
def span(frames,poses,tol=2.1):
    # Douglas-Peucker in the local hand space, not in screen coordinates.
    # A small fraction of the surface may move a lot in a single fingertip.
    keep={0,len(frames)-1}
    for t in (0,977,1268,1946,1977,2016,2058,2084,2107,2158,2169,2217,2232,2252,2355,
              2975,3004,3015,3025,3030,3040,3054,3224,3225,3228,3233,3541,3542,
              3792,3793,4049,4050,4589,4590,4718,4719):
        if frames[0]<=t<=frames[-1]:keep.add(int(np.argmin(abs(frames-t))))
    stack=list(zip(sorted(keep)[:-1],sorted(keep)[1:]))
    while stack:
        a,b=stack.pop()
        if b-a<2:continue
        k=(frames[a+1:b]-frames[a])/(frames[b]-frames[a])
        err=poses[a+1:b]-poses[a]-k[:,None,None]*(poses[b]-poses[a])
        d=np.linalg.norm(err,axis=-1)
        score=np.sqrt(np.mean(np.partition(d,-8,axis=1)[:,-8:]**2,axis=1))
        i=int(score.argmax())
        if score[i]<tol:continue
        mid=i+a+1;keep.add(mid);stack.extend([(a,mid),(mid,b)])
    return np.array(sorted(keep))
def prepare(blob,r):
    frames=np.array(blob['time'],dtype=np.float64)
    n=r['n'];start=r['st'];k=r['k'];nt=len(frames)
    ind=unpack(blob['index'],'<u2').reshape(-1,3)
    tri=ind[(ind[:,0]>=start)&(ind[:,0]<start+n)].astype('i')-start
    assert tri.min()>=0 and tri.max()<n and len(tri)==2*n-4
    W=unpack(r['weights'],'<i2').reshape(nt,k)*unpack(r['factor'])
    B=unpack(r['basis'],'<i2').reshape(k,n,3).astype('f')
    M=unpack(r['mid']).reshape(n,3)
    offset=unpack(r['offset'],'<u4')
    fix=unpack(r['corr'],'<i2').reshape(-1,4)
    assert len(offset)==nt+1 and offset[-1]==len(fix)
    def pose(i):
        p=M+(W[i]@B.reshape(k,-1)).reshape(n,3)
        z=fix[offset[i]:offset[i+1]]
        p[z[:,0]]+=z[:,1:]/80000.
        return p*1000.
    ids=np.linspace(0,n-1,min(168,n)).astype(int)
    A=unpack(blob['attrs']).reshape(-1,3)[start:start+n,:,][:,[0,2,1]]
    palm=np.where((A[:,2]>9)&(A[:,2]<63)&(abs(A[:,0])<43))[0]
    assert len(palm)>20
    # Kabsch on the carpal/metacarpal portion. This removes gross rotation
    # from both key selection and directional sampling of the occlusion.
    ref=pose(int(np.argmin(abs(frames-977))))[palm]
    ref=ref-ref.mean(axis=0)
    def align(i):
        P=pose(i)
        P-=P[palm].mean(axis=0)
        u,_,v=np.linalg.svd(P[palm].T@ref)
        Q=u@v
        assert np.linalg.det(Q)>.99
        return P@Q
    measurements=np.stack([align(i)[ids] for i in range(nt)])
    ticks=span(frames,measurements)
    print(r['name'],len(ticks),'adaptive local poses,',n,'vertices,',len(palm),'palm anchors',flush=True)
    # Posed fists recur in many shots. Reuse only a genuinely similar
    # shape in palm space, keeping the native time keys in the lookup.
    dictionary=[]
    codes=[]
    for ix in ticks:
        best=len(dictionary)
        if dictionary:
            delta=measurements[dictionary]-measurements[ix]
            sq=np.sum(delta*delta,axis=-1)
            rms=sq.mean(axis=1)
            q=int(rms.argmin())
            if rms[q]<.65**2 and np.max(sq[q])<1.92**2:
                best=q
        if best==len(dictionary):dictionary.append(ix)
        codes.append(best)
    print(len(dictionary),'unique, storage',len(dictionary)*n,flush=True)
    return dict(n=n,st=start,time=frames[ticks].tolist(),codes=codes),tri,(align(i) for i in dictionary)
def stamp(data):
    h=hashlib.sha256()
    for p in (Path(__file__),Path(__file__).with_suffix('.cpp')):h.update(p.read_bytes())
    h.update(data['id'].encode());h.update(data['index'].encode())
    return h.hexdigest()[:20]
def bake(data,proof=False):
    target=ROOT/'work/spatial04/finger_shadow'
    if not proof:
        sp.run(['clang++','-std=c++17','-O3','-ffast-math',str(Path(__file__).with_suffix('.cpp')),'-o',str(target)],check=True)
    result={'stamp':stamp(data) if not proof else 'test','id':data['id'],'hands':[]}
    timer=time.monotonic()
    for r in data['ranges']:
        if r['name'] not in ('handL','handR'):continue
        h,faces,poses=prepare(data,r)
        if proof:continue
        frames=range(1+max(h['codes']))
        samples=[]
        proc=sp.Popen([str(target)],stdin=sp.PIPE,stdout=sp.PIPE)
        try:
            proc.stdin.write(np.array([h['n'],len(faces),len(frames)],'<i4').tobytes())
            proc.stdin.write(faces.astype('<i4',copy=False).tobytes())
            for i,pts in enumerate(poses):
                proc.stdin.write(pts.astype('<f4',copy=False).tobytes());proc.stdin.flush()
                row=proc.stdout.read(h['n']);assert len(row)==h['n']
                samples.append(np.frombuffer(row,'u1'))
                if i%32==0:
                    assert shutil.disk_usage(cache.parent).free>1770*2**20
                    print(r['name'],i,'/',len(frames),'elapsed',round(time.monotonic()-timer,1),'s',flush=True)
            proc.stdin.close();assert proc.wait()==0
        finally:
            if proc.poll() is None:proc.terminate();proc.wait()
            proc.stdout.close()
        vals=np.vstack(samples)
        print('occlusion',np.percentile(vals,[0,25,50,75,95,99,100]).round(2),flush=True)
        assert 0<=vals.min()<30 and vals.max()>135 and vals.mean()<145
        h.update(values=base64.b64encode(vals).decode('ascii'))
        result['hands'].append(h)
    if proof:return
    tmp=cache.with_suffix('.writing')
    tmp.write_text(json.dumps(result,separators=(',',':')))
    tmp.replace(cache)
    print('Saved',cache,cache.stat().st_size,flush=True)
    return result
def load(data):
    if cache.is_file():
        r=json.loads(cache.read_text())
        if r['stamp']==stamp(data):return r
    return bake(data)
if __name__=='__main__':
    bake(json.loads((ROOT/'work/spatial04/perform.json').read_text()),'--plan' in sys.argv)

