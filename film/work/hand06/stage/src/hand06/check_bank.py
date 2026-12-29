"""Validate the complete offline surface cache and intermediate grip states."""
import numpy as np,sys,struct,json,hashlib
from pathlib import Path as P
from rig import Hand,normals
from intersect import Scan

def cache(root):
    with (root/'hands.bin').open('rb')as f:
        n,m,k,version=map(int,np.fromfile(f,'<u4',4))
        tri=np.fromfile(f,'<u4',m*3).reshape(m,3)
        p=np.fromfile(f,'<f4',n*3).reshape(n,3)
        a=np.fromfile(f,'<f4').reshape(2,k+1,n,6)
    thumb=np.fromfile(root/'opposition.bin','<f4').reshape(k+1,n,6)
    return n,m,k,tri,p,a,thumb
def main(tag,count=2):
    folder=P('work/hand')/tag
    n,m,k,t,rest,a,thumb=cache(folder)
    h=Hand()
    scan=Scan(h)
    assert np.array_equal(h.t2,t)
    assert np.allclose(h.rest,rest,atol=1e-4)
    edges=np.sort(np.stack([t,np.roll(t,1,1)],axis=-1),axis=-1).reshape(-1,2)
    E,counts=np.unique(edges,axis=0,return_counts=True)
    assert counts.min()==2 and counts.max()==2 and n+m-len(E)==2
    report=dict(vertices=n,triangles=m,quads=len(h.q2),pose_count=len(a)*len(a[0]),topology='closed orientable genus 0',
                cache=hashlib.sha256((folder/'hands.bin').read_bytes()).hexdigest(),tests=0,
                smallest_area_mm2=1e6,minimum_normal_dot=1,important='Right and mirrored left share this local surface. Evaluate arm loading separately.',
                self_intersections=[],areas=[],volumes=[],max_delta_mm=0,mean_delta_mm=0)
    for c in np.linspace(0,k,k*count+1):
        lo=min(k-1,int(c))
        frac=c-lo
        pose=a[:,lo]*(1-frac)+a[:,lo+1]*frac
        for b in np.linspace(0,1,1+count):
            p=pose[0]*(1-b)+pose[1]*b
            v=p[:,:3].astype(float)*1000.
            N=p[:,3:]
            assert np.isfinite(p).all()
            overlaps,pairs=scan.check(v)
            if len(overlaps):
                report['self_intersections'].append(dict(closure=c/k,spread=b,count=len(overlaps),pairs=str(pairs)))
            report['tests']+=1
            g=v[t]
            u=np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0])
            areas=.5*np.linalg.norm(u,axis=1)
            volume=float((u*g[:,0]).sum()/6e3)
            report['areas'].append(float(areas.sum()))
            report['volumes'].append(volume)
            report['smallest_area_mm2']=min(report['smallest_area_mm2'],float(areas.min()))
            report['minimum_normal_dot']=min(report['minimum_normal_dot'],float((normals(v,h.t2)*N).sum(1).min()))
    for k in ['volumes','areas']:
        v=report.pop(k)
        report[k]=[min(v),sum(v)/len(v),max(v)]
    delta=np.linalg.norm(np.diff(a[:,:,:,:3],axis=1),axis=-1)*1e3
    report['max_delta_mm']=float(delta.max());report['mean_delta_mm']=float(delta.mean())
    (folder/'qa.json').write_text(json.dumps(report,indent=2))
    print('Tested',report['tests'],'poses:',len(report['self_intersections']),'with overlap, min-area',round(report['smallest_area_mm2'],4),'min-normal dot',round(report['minimum_normal_dot'],4),'volume cm^3',np.round(report['volumes'],1))
    if report['self_intersections']:
        print(report['self_intersections'][:2]);sys.exit(1)
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 2)
