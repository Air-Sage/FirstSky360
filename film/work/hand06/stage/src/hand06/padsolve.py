"""Offline trial of contact-conditioned, locally smoothed pressure poses."""
from pinch import *
from rig import Hand,normals
from intersect import Scan
from compliance import contact
from scipy.sparse import csr_matrix
h=Hand()
s=Scan(h)
links=h.t2
def stats(p,q):
    t=links[mask[links].any(axis=1)]
    def norms(v):
        g=v[t]
        return np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0])
    n0,n1=norms(p),norms(q)
    l0,l1=np.linalg.norm(n0,axis=1),np.linalg.norm(n1,axis=1)
    cos=np.sum(n0*n1,axis=1)/l0/l1
    return np.round([np.min(cos),*np.percentile(l1/l0,[0,99.8,100])],2)
def activebase(f):
 i=int((f-2982)*2);return a[i,4:].astype('d')*1000
def solve(p,goal,steps):
 original=p.copy()
 v=p.copy()
 for k in range(steps):
    v+=(goal-p)/steps
    w=contact(h,v,normals,.39)
    falloff=sm(28.,47.,u[:,2])*sm(7,-19,p[:,0])
    falloff=np.where(mask,1.,falloff)
    v+=(w-v)*falloff[:,None]
    # smooth residual local per-vertex translations, preserving the nail bed
    shift=(v-original)
    soften=(1.-.89*h.nail[:,None])
    v+=.45*soften*(h.avg2@shift-shift)
 return v
def pressure(f,ee,ii,opts,full=True):
 p=activebase(f)
 g,w=bend(f,ee,ii)
 if full:
    shift=g-p
    retain=sm(44.,79.,u[:,2])*sm(.01,.5,attr[:,3])*(1.-h.nail)
    # Broad tissue motion before the load reaches the distal thumb.
    for _ in range(12):
        shift+=(h.avg2@shift-shift)*retain[:,None]*.70
    g=p+shift
    q=solve(p,g,opts)
 else:q=g
 return q
def inspect(f,pp,ii,count,tag):
 p=activebase(f)
 q=pressure(f,pp,ii,count)
 i=int((f-2982)*2);src=world[i]*1e3
 out=src+(q-p)@a[i,:3][:,[0,2,1]]
 col=s.check(q)
 print(tag,f,len(col[0]),'height',round(out[mask,2].min()-out[:,2].min(),2),'peak shift',np.linalg.norm(p-q,axis=1).max().round(2),'normal area',stats(p,q),'origin',col[1].most_common(3),flush=True)
 np.save(d/(tag+'.npy'),q-p)
if __name__=='__main__':
 for l,pp in enumerate([(-.185,-.61,-1.9,4.8,-1.5),(-.19,-.51,-2.5,5.,-2.),(-.16,-.57,-3.,6.,-3),(-.09,-.5,-3.5,5.5,-3.8),(-.03,-.48,-3.,7.3,-2.4),(.04,-.48,-1.95,6.,-1.1)]):
    inspect(3050,pp,(0.,0.,0.,0.),6,'t'+str(l))
