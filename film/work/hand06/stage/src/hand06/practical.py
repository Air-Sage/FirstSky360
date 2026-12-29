from rig import *
from intersect import Scan
from meters import gaps
h=Hand()
s=Scan(h)
for c,t in [(.63,.35),(.96,.55),(1.,.54),(1.,.78),(1.,.85),(1.,.95),(1.,.99),(1.,1.)]:
 v=h.pose(c,0,thumb=t)
 m,stat=s.check(v,False)
 tri=v[h.t2];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 area=np.linalg.norm(n,axis=1);vol=(n*tri[:,0]).sum()/6e3
 print(c,t,len(m),list(stat.items())[:3],np.round(vol,2),round(float(np.min(area)),3))
