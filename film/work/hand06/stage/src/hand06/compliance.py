"""Paired soft-tissue contacts for the digit pads and the folded palm.
The skin follows pose-space arcs. Collision response is baked offline and
therefore independent of the GPU frame rate. Distances in millimetres.
"""
import numpy as np
from scipy.spatial import cKDTree

def contact(h,p,normals,shell=.36):
    # A local plane fitted to the opposing skin predicts overlap ahead of
    # compression. Adjacent parts of a continuous web are not contact pairs.
    # Use area-weighted normals and relax the displacement over edge rings
    # to prevent dents at samples rotated relative to one another.
    saved=p
    x,y,z=h.rest.T
    d=h.digit2
    inv=1.-h.nail*.85
    for j in range(6):
        a,b=cKDTree(p).query_pairs(4.6,output_type='ndarray').T
        above=(d[a]>=0)&(d[b]>=0)&(z[a]>102)&(z[b]>102)
        active=(d[a]!=d[b])&(above|(np.sum((h.rest[a]-h.rest[b])**2,axis=1)>14.**2))
        a=a[active];b=b[active]
        if not len(a):break
        n=normals(p,h.t2)
        cross=(n[a]*n[b]).sum(1)
        keep=cross<-.41
        a=a[keep];b=b[keep]
        if not len(a):break
        v=p[b]-p[a]
        u=n[a]-n[b];u/=np.linalg.norm(u,axis=1)[:,None]
        dist=np.sum(v*u,axis=1)
        tangent2=np.square(v).sum(1)-dist**2
        # Narrower influence near the rolled edges of the nail.
        delta=shell-dist-.078*tangent2
        pick=(delta>.004)&(tangent2<10.)
        if not pick.any():break
        a=a[pick];b=b[pick]
        m=delta[pick]
        k=inv[a]/(inv[a]+inv[b])
        q=np.r_[a,b]
        val=np.r_[m*k,m*(1.-k)]
        proj=np.zeros(len(p))
        np.maximum.at(proj,q,val)
        shift=n*proj[:,None]
        field=shift.copy()
        for _ in range(7):field=h.avg2@field
        # Both pads take the load, with a softer response on the nail plate.
        w=-.64*shift-.882*field
        for _ in range(2):w=.65*w+.35*(h.avg2@w)
        p=p+w
        if m.max()<.015:break
    return p
