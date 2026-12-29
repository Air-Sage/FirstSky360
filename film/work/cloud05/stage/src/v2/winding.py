from perform import Capture,topology,os,np,cache,base64,json
from pathlib import Path
q=np.fromfile('work/path.bin','f').reshape(-1,24)[::2]
st=0
with Capture(cache) as c:
   keep,groups,u=topology(c,q)
   def report(k):
      v,a=c.mesh(q[k])
      w=v[keep];p=w[:,:3];n=w[:,3:6]
      keys=np.frombuffer(base64.b64decode(u['index']),'<u2').reshape(-1,3)
      i,j,l=keys.T
      cp=np.cross(p[j]-p[i],p[l]-p[i])
      lens=np.maximum(1e-10,np.linalg.norm(cp,axis=1));cp/=lens[:,None]
      r=np.average(np.stack([(cp*n[t]).sum(axis=1) for t in (i,j,l)]),axis=0)
      base=0;print('Frame',k)
      for name,count in u['parts']:
         end=base+count//3
         angle=r[base:end];s=lens[base:end]
         print(name,'% .3f c / % .2f%% positive area / %.2f%% count'%(np.average(angle,weights=s),100*s[angle>.08].sum()/max(1e-9,s.sum()),100*(angle>0).mean()))
         base=end
   report(2252)
   report(978)
   report(4570)

