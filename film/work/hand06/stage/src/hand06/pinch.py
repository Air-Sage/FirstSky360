"""Evaluate the two independent articulations against the load case, in mm."""
import numpy as np,sys
from scipy.spatial import cKDTree
from thumb_local import get,d
a,world,attr,u=get()
def sm(l,h,v):
 t=np.clip((v-l)/(h-l),0.,1.);return t*t*(3-2*t)
mask=attr[:,2]==4
digits=np.isin(attr[:,2],[0,1,2,3])
far=mask&(u[:,2]>73)
skin=sm(.27,.88,attr[:,3])
take=skin>.0001
fweight=np.stack([skin*sm(13.,62.,u[:,2]),skin*sm(65.,84.,u[:,2]),skin*sm(69.,92.,u[:,2])],1)[take]
def transform(p,region,T):
    amount=fweight[:,region]
    centre,rx,ry,delta=T
    x,y,z=(p-centre).T
    cx,sx=np.cos(rx*amount),np.sin(rx*amount)
    cy,sy=np.cos(ry*amount),np.sin(ry*amount)
    y,z=cx*y-sx*z,cx*z+sx*y
    x,z=cy*x+sy*z,cy*z-sy*x
    return np.column_stack([x,y,z])+centre+amount[:,None]*delta
def bend(frame,end,initial=(0.,0.,0.,0.),fade=1):
    i=int((frame-2982)*2);ref=a[i,4:]*1.e3
    q=ref.copy();p=q[take].astype('d')
    r=sm(3034.,3043.,frame);w=sm(3012.,3025.,frame)*(1-sm(3026.,3035.,frame))
    ph,ph2,sy,sz=end[:4];sx=end[4]if len(end)>4 else 0
    if w:
        x,y,z,t=initial
        p=transform(p,0,([-47,-29,36],x*w,y*w,[0,z*w,t*w]))
    if r>0:
        p=transform(p,1,([-41,-33,39],0,0,[sx*r,sy*r,sz*r]))
        p=transform(p,1,([-41+sx*r,-35+sy*r,49+sz*r],0,ph*r,[0,0,0]))
        p=transform(p,2,([-34+sx*r,-48+sy*r,62+sz*r],0,ph2*r,[0,0,0]))
    q[take]=p
    w=world[i]*1e3
    delta=q-ref
    return q,w+delta@a[i,:3][:,[0,2,1]]
def evaluate(f,end,initial=(0.,0.,0.,0.)):
    q,w=bend(f,end,initial)
    dist,k=cKDTree(q[digits]).query(q[far])
    delta=w[mask,2].min()-w[:,2].min()
    return np.round([delta,dist.min(),np.percentile(dist,1),np.sum(dist<.45),*w[mask].mean(0)],2)
if __name__=='__main__':
    for f in (3026,3050):
        print(f)
        for v in ([(0,0,0,0),(-.06,.08,0,2),(-.11,.121,1,2),(-.12,.159,1,3),(-.09,.18,0,3),(0,.15,0,3),(0,.11,0,2)]if f==3026 else [(0,0,0,0),(-.35,-.35,0,6),(-.1,-.67,0,5),(-.3,-.55,0,5),(-.2,-.42,-2,7),(-.3,-.53,-3,7),(-.35,-.48,-3,8),(-.3,-.7,-4,6)]):
            print(v,evaluate(f,v,v))
