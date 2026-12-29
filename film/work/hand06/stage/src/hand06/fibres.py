"""Fine, animated dorsal hairs for the optional Cycles close-up.
Root locations and tangent directions use topology, independent of pose.
"""
import numpy as np
from rig import sm,unit,tri,subdiv
def filaments(h,pos,number=336,seed=417):
    rng=np.random.default_rng(seed)
    q,m=subdiv(h.q2,len(h.rest))
    t=tri(q);faces=(m@h.rest)[t]
    centres=faces.mean(1);x,y,z=centres.T
    theta=sm(5.,15.,y)*sm(-1.,11.,z)*sm(121.,79.,z)
    theta*=sm(45.,30.,abs(x))
    dirs=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    weights=theta*np.maximum(0.,dirs[:,1])
    # Pick roots on the final subdivided control cage. The same thin
    # follicles follow every sampled shape in the two pose banks.
    idx=rng.choice(len(t),number,p=weights/weights.sum(),replace=False)
    loc=t[idx]
    rest=faces[idx]
    bc=rng.dirichlet(np.ones(3),number)
    width=rng.uniform(.014,.033,(number,1))
    angle=rng.normal(.16,.258,(number,1))
    L=rng.uniform(.94,2.88,(number,1))*sm(129.,67.,z[idx,None])
    side=rng.normal(.026,.153,(number,1))
    height=L*rng.uniform(.163,.351,(number,1))
    u=unit(rest[:,1]-rest[:,0])
    normal=unit(dirs[idx]);v=np.cross(normal,u)
    slope=unit(np.hstack([np.sin(angle),np.zeros((number,1)),np.cos(angle)]))
    du,dv=((slope*d).sum(1,keepdims=True)for d in (u,v))
    circle=np.arange(3)*np.pi*2/3
    def project(surface):
        p=(m@(surface*np.array([1000.,-1000.,1000.])))[loc]
        x=p[:,1]-p[:,0];y=p[:,2]-p[:,0]
        norm=unit(np.cross(x,y));U=unit(x);V=np.cross(norm,U)
        forward=unit(du*U+dv*V)
        lateral=unit(np.cross(forward,norm))
        point=(p*bc[...,None]).sum(1)
        controls=[]
        for t,r in [(0.,1.),(.33,.904),(.72,.58),(1.,.1)]:
            fibre=point+forward*L*t+lateral*(L*side*t*t)+norm*(height*(2.2*t-1.2*t*t)-.098*(1-t)**3)
            C=(np.cos(circle)[None,:,None]*lateral[:,None]+np.sin(circle)[None,:,None]*norm[:,None])
            controls.append(fibre[:,None]+width[:,None]*r*C)
        return np.concatenate(controls,axis=1).reshape(-1,3)*[.001,-.001,.001]
    dims=pos.shape[:2]
    banks=np.array([project(s)for s in pos.reshape(-1,*pos.shape[-2:])],'f').reshape(*dims,-1,3)
    poly=[]
    for j in range(3):
        for k in range(3):
            a=3*j+k;b=3*j+(k+1)%3
            poly.extend([(a,a+3,b+3),(a,b+3,b)])
    poly.extend([(0,1,2),(9,11,10)])
    indices=(np.array(poly)[None]+12*np.arange(number)[:,None,None]).reshape(-1,3)
    return banks,indices
