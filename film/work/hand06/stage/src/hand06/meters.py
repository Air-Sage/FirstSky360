import numpy as np
from rig import Hand,tri,normals
from scipy.spatial import cKDTree
def gaps(h,p):
 x,y,z=h.rest.T;d=h.digit2; palm=(d<0) & (z <78) & (z>5) & (y<-5)
 v=p[palm];tree=cKDTree(v[:,(0,2)])
 for i in range(4):
    mask=(d==i)&(z>(np.max(z[d==i])-30))
    q=p[mask];dst,idx=tree.query(q[:,(0,2)],k=5)
    w=np.exp(-dst**2*.125)+1.e-22
    yn=(v[idx,1]*w).sum(1)/w.sum(1)
    gap=yn-q[:,1];gap[dst[:,0]>6]=100
    point=q[np.argmin(gap)]
    thumb=cKDTree(p[(d==4)&(z>60)]);dist,ix=thumb.query(p[d==i]);contact=dist.argmin()
    print(i,'palm',round(gap.min(),2),point.round(1),'thumb',round(dist.min(),2),p[d==i][contact].round(1))
 t=(d==4)&(z>69)
 tree2=cKDTree(p[(d<4)&(d>=0)])
 desc,idx=tree2.query(p[t]);print('thumb',p[t][desc.argmin()].round(2),round(min(desc),3))
if __name__=='__main__':
 h=Hand()
 for c in [.7,.82,.92,1]:
    p=h.pose(c);print('closure',c);gaps(h,p)
