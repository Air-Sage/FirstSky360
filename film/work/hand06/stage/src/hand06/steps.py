from rig import *
import time
h=Hand()
print(h.t2.shape)
from intersect import Scan
s=Scan(h)
for c in [0,.21,.44,.62,.71,.78,.85,.92,.975,1]:
 v=h.pose(c)
 t,r=s.check(v,len(sys.argv)>1 and c in list(map(float,sys.argv[1:])))
 print(c,len(t),' '.join(str(int(a))+str(int(b))+'='+str(k)for(a,b),k in r.most_common(5)))
