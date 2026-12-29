"""Detect accidental self-intersections on animated limb meshes in material space."""
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np,itertools,collections
from rig import Hand,P
class Scan:
 def __init__(self,h):
  self.h=h
  self.tri=h.t2
  self.pairs=set()
  self.n=len(h.rest)
  self.pass0=0
 def check(self,v,details=False,setup=False):
  h=self.h
  a=BVHTree.FromPolygons(v.tolist(),self.tri.tolist(),all_triangles=True)
  x=np.asarray(a.overlap(a),dtype=int).reshape(-1,2)
  x=x[x[:,0]<x[:,1]]
  ar=self.tri[x]
  keep=~np.any(ar[:,0,:,None]==ar[:,1,None,:],axis=(1,2))
  x=x[keep];tr=ar[keep]
  u=tr[:,:,0]
  d=np.sort(h.digit2[u],axis=1)
  info=collections.Counter(tuple(map(int,s)) for s in d)
  if details and len(x):
   for pair,n in info.most_common(10):
    t=u[(d==pair).all(axis=1)]
    tags=h.digit2[t]
    rows=np.take_along_axis(t,np.argsort(tags,axis=1),axis=1)
    print(pair,n, '|',' ; '.join(','.join('%d'%round(z)for z in V[rows].min(0)[j])+':'+','.join('%d'%round(z) for z in V[rows].max(0)[j])for V in [h.rest]for j in (0,1)))
  return tr,info
if __name__=='__main__':
 h=Hand()
 a=Scan(h)
 for c in [0,.22,.5,.72,.85,.95,1]:
  pts=h.pose(c)
  print(c,flush=True)
  t,m=a.check(pts,True);print('total',len(t))
