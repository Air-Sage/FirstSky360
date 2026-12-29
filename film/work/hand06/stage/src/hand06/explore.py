from rig import *
from intersect import Scan
from meters import gaps
import sys
h=Hand()
for c in [float(x)for x in sys.argv[1:]] or [1.]:
 v=h.pose(c)
 g=h.digit2
 print('bounds',c)
 for y in [-5,-14,-22,-30,-38,-44]:
    k=[]
    for j in range(4):
        r=v[(g==j)&(abs(v[:,1]-y)<3)&(v[:,2]>70)]
        if len(r):k.append((round(r[:,0].min(),1),round(r[:,0].max(),1),round(r[:,2].max(),1)))
        else:k.append(())
    print(y,str(k).replace('np.float64(','').replace('),',',').replace('))',')'))
 ss=Scan(h);ar,count=ss.check(v)
 a=ar[:,:,0]
 sub=((g[a]==0).any(1)&(g[a]==4).any(1))
 e=a[sub]
 e=e[np.argsort(h.rest[e].mean(1)[:,2])]
 for z in e[::max(1,len(e)//8)]:
    print('contact',np.rint(h.rest[z]).ravel().astype(int).tolist(),'space',v[z].mean(0).round(1))
 gaps(h,v)
