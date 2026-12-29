"""First Flight 06. Right-hand material coordinates, millimetres, +Y dorsal.

The neutral surface is a reshaped Blender Studio CC0 Hand - Realistic
by Dan Ulrich. Preserve the subdivision layout and nail regions. Flexion
uses separate knuckle arcs, passive cupping and thumb opposition.
"""
from pathlib import Path as P
import sys, numpy as np
import detail
from scipy.sparse import coo_matrix,diags
from scipy.sparse.csgraph import dijkstra
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
sys.path.insert(0,'src')
from wardrobe import subdiv

def unit(x):
    return x/np.maximum(1e-12,np.linalg.norm(x,axis=-1,keepdims=True))
def mix(a,b,t):
    return a+(b-a)*t
def sm(a,b,v):
    k=np.clip((v-a)/(b-a),0,1)
    return k*k*(3-2*k)
def ga(z,w):
    return np.exp(-np.square(z/w))
def basis(d,n):
    d=unit(np.array(d));x=unit(np.cross(n,d));return np.stack([x,np.cross(d,x),d],1)
def tri(q):
    return np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]])
def normals(v,t):
    d=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
    return unit(np.stack([np.bincount(t.ravel(),np.repeat(a,3),minlength=len(v))for a in d.T],1))
def adjacency(p,q):
    ed=np.sort(np.array([q,np.roll(q,1,axis=1)]).reshape(2,-1).T,axis=1)
    i,j=np.unique(ed,axis=0).T
    d=np.linalg.norm(p[i]-p[j],axis=1)
    M=coo_matrix((d,(i,j)),shape=(len(p),len(p))).tocsr()
    M+=M.T
    un=M.copy();un.data[:]=1
    return M,diags(1/np.asarray(un.sum(1)).ravel())@un
def nearest(edges,idx):
    return dijkstra(edges,directed=False,indices=np.asarray(idx),min_only=True)
# Landmarks digitized on the multires level, including the transverse arch.
SRC=np.array([
 [[-33.2,2.,100.2],[-45.0,1.7,141.1],[-51.1,-6.7,166.1],[-53.6,-13.7,189.65]],
 [[-10.,3.6,101.4],[-14.09,2.3,149.2],[-17.34,-7.5,179.6],[-18.4,-14.9,204.57]],
 [[8.8,-.4,98.1],[13.62,-2.0,146.28],[12.87,-12.6,169.6],[12.,-20.9,193.45]],
 [[29.6,-6.7,88.5],[43.87,-10.45,128.7],[48.36,-15.5,145.4],[50.7,-21.,166.4]],
 [[-24.5,-9,16],[-62.55,-18.7,68.3],[-75.4,-23.,90.65],[-87.55,-25.7,113.2]]],float)
MCP=np.array([[-34.,3.8,82.7],[-10.55,5.55,86.2],[12.2,3.0,82.2],[33.32,-1.9,73.8]])
LENGTH=np.array([[42.1,25.7,22.8],[45.4,29.4,23.4],[43.8,26.1,22.4],[36.8,19.4,19.65]])
ROOTS=[[19,16,3],[18,15,4],[17,14,5],[13,12,11],[23,22,21]]
DORSAL=np.array([[.002,.934,.358],[.104,.931,.349],[.158,.897,.413],[.350,.908,.232],[-.751,.462,-.472]])
WIDTH=np.array([[1.10,1.075],[1.09,1.05],[1.115,1.105],[1.11,1.09]])

def axes(i):
    """Bones in the artist's relaxed shape. Retain axial nail rotation."""
    J=SRC[i]
    if i<4:
        ns=[mix(np.array([0,1.,0.]),DORSAL[i],t) for t in [.38,.81,1.]]
    else:ns=[[-.695,.604,-.5],[-.751,.509,-.43],DORSAL[4]]
    return np.stack([basis(J[j+1]-J[j],ns[j]) for j in range(3)])
def coordinates(p,i):
    J=SRC[i];mat=axes(i);lengths=np.linalg.norm(np.diff(J,axis=0),axis=1)
    d=np.array([(p-J[j])@mat[j] for j in range(3)])
    knots=[]
    for j in (1,2):
        axis=unit(mat[j-1,:,2]+mat[j,:,2])
        value=(p-J[j])@axis
        knots.append(sm(-10.,10.,value))
    w=np.stack([1-knots[0],knots[0]*(1-knots[1]),knots[0]*knots[1]],axis=1)
    lengths2=LENGTH[i] if i<4 else np.array([51.,29.,26.4])
    d[:,:,2]*=(lengths2/lengths)[:,None]
    d[:,:,2]+=np.r_[0,np.cumsum(lengths2)[:2]][:,None]
    return (w.T[:,:,None]*d).sum(0)

def bend(y,z,s,at,theta,radius):
    """Rounded external joint, shorter volar surface. Rigid between bends.
    Rotate distal segments as a unit even after they come back past this joint.
    """
    if abs(theta)<1.e-6:return y,z
    sign=np.sign(theta);r=sign*radius
    h=r*np.tan(theta*.5)
    t=np.clip(.5+(s-at)/(2*h),0.,1.)
    # Redistribute flesh at the volar joint *before* bending. A reduction
    # applied only once the skin reaches the hinge creates an inverted fold.
    compression=sm(h+15.,h-1.,np.abs(s-at))*sm(.04,.93,abs(theta))
    y=y+sign*compression*np.logaddexp(0.,(3.-radius-sign*y)/1.55)*1.55
    co=np.cos(theta*t);si=np.sin(theta*t)
    zz=z-at
    Y=y*co-zz*si;Z=y*si+zz*co+at
    mask=(s>at-h)&(s<at+h)
    # Inner pad compression is local to the fold.
    radial=r+y
    inside=radial*co-r
    beyond=radial*si-h+at
    return np.where(mask,inside,Y),np.where(mask,beyond,Z)

def move_digits(p,i,c,spread):
    base=MCP[i]
    x,y,z=(p-base).T
    L=LENGTH[i]
    a=np.array([[2.,5.,2.],[1.,6.3,2.7],[4.,9.,3.5],[6.,13.,5.3]])[i]
    end=np.array([[82.,95.4,58.5],[84.,101.,60.],[83.,100.,57.],[81.,96.5,54.7]])[i]
    # The middle joint takes the lead. The knuckles meet the load last.
    roll=c+c*(1-c)*np.array([-.295,.31,.107])+c*(1-c)*(i-1.4)*.06
    flex=np.deg2rad(mix(a,end,roll))
    radii=np.array([[17.4,11.65,9.65],[17.85,11.9,9.6],[17.1,11.18,9.1],[20.3,10.15,8.95]])[i]
    apo=np.r_[0,L[0],L[0]+L[1]]
    s=z.copy()
    # Small dorsal expansion of the metacarpal heads and compressed pad fat.
    y=y+sm(2.,14.,y)*ga(s+1,13.)*ga(x,9.8)*(1.12+c*3.45)
    y+=sm(1.,8.,y)*ga(s-L[0],6.8)*(.53+c*1.26)
    y+=sm(.8,6.,y)*ga(s-L[0]-L[1],5.0)*(.21+c*.56)
    for k in (2,1,0):y,z=bend(y,z,s,apo[k],flex[k],radii[k])
    a=np.deg2rad((1-c)*([-2.33,-.45,1.35,3.9][i]+spread*[-12.,-4.2,5.5,14.9][i]))
    az=a*sm(-14.,18.,s)
    x,z=x*np.cos(az)+z*np.sin(az),z*np.cos(az)-x*np.sin(az)
    twist=np.deg2rad([1.,0.,-3.,-6.][i]+c*[1.3,-.5,-1.3,-1.8][i])*sm(-16,21,s)
    x,y=x*np.cos(twist)-y*np.sin(twist),y*np.cos(twist)+x*np.sin(twist)
    kn=sm(-28.,12.,s)*c
    x=x+kn*[.45,.1,-.37,-2.16][i]
    y=y+kn*[.05,.26,-1.29,-2.94][i]
    z=z+kn*[1.2,.13,-.84,-.67][i]
    return np.stack((x,y,z),axis=1)+base

def qmul(u,v):
    x,w=u[...,0:3],u[...,3:4];y,z=v[...,0:3],v[...,3:4]
    return np.concatenate([w*y+z*x+np.cross(x,y),w*z-(x*y).sum(-1,keepdims=True)],axis=-1)
def dq(p,w,tf):
    rot=Rotation.from_matrix([u for u,t in tf]).as_quat()
    for i in range(1,len(rot)):
        if rot[i]@rot[i-1]<0:rot[i]*=-1.
    dual=qmul(np.array([[*t,0] for u,t in tf]),rot)*.5
    q=w@rot;e=w@dual
    scale=np.linalg.norm(q,axis=-1,keepdims=True)
    q=q/scale;e=e/scale
    inv=q*np.array([-1,-1,-1,1])
    result=qmul(q,np.c_[p,np.zeros(len(p))])+e*2
    return qmul(result,inv)[:,:3]

def move_thumb(raw,baseMask,c,spread):
    """Independent saddle opposition and bending around MCP and IP."""
    root=np.array([-25.,-8.,9.5])
    # Joint centres. Thumb progressively swings under, turns, then presses.
    poses=np.array([
      [[-54.,-14.7,56.3],[-63.2,-18.9,82.5],[-69.65,-20.4,107.2]],
      [[-53.2,-26.1,52.3],[-61.8,-33.0,79.25],[-62.3,-40.6,104.]],
      [[-51.35,-35.9,46.4],[-60.6,-51.,70.9],[-58.6,-62.1,94.]],
      [[-49.,-40.8,43.5],[-51.,-62.,65.4],[-42.5,-72.,86.]],
      [[-47.,-42.5,38.5],[-40.2,-62.1,63.4],[-19.5,-65.7,79.]],
      [[-42.92,-35.9,40.8],[-33.4,-55.75,63.22],[-8.,-46.22,74.]]])
    keys=[0.,.33,.65,.815,.925,1.]
    centres=PchipInterpolator(keys,poses,axis=0)(c)
    centres+=np.array([[-6.,-1.,-4.7],[-12.,.0,-7.5],[-16.,1.,-9.5]])*spread*(1.-c)
    q=np.vstack([root,centres])
    dorsal=PchipInterpolator(keys,[[-.946,.26,-.18],[-.967,.096,-.23],[-.964,-.14,-.34],[-.683,-.40,-.61],[-.62,-.581,-.67],[-.5,-.728,-.67]])(c)
    # The thumb web sees less axial rotation than the nail.
    R=axes(4)
    tf=[(np.eye(3),np.zeros(3))]
    for j in range(3):
        n=mix(np.array([-.812,.428,-.391]),dorsal,[.44,.88,1.][j])
        mat=basis(q[j+1]-q[j],n)@R[j].T
        tf.append((mat,q[j]-mat@SRC[4][j]))
    a=sm(-17.,20.,(raw-SRC[4][1])@unit(R[0,:,2]+R[1,:,2]))
    b=sm(-12.,13.,(raw-SRC[4][2])@unit(R[1,:,2]+R[2,:,2]))
    w=np.stack([1-a,a*(1-b),a*b],axis=1)*baseMask[:,None]
    return dq(raw,np.c_[1-baseMask,w],tf)

class Hand:
    def __init__(self,source=P('work/model/hand1.npz')):
        d=np.load(source)
        p=-d['pos']
        q=d['q'][:,::-1];tags=d['labels']
        self.p=p;self.q=q;self.tags=tags;self.uv=d['uv'][:,::-1]
        self.t=tri(q)
        self.edges,self.avg=adjacency(p,q)
        self.q2,self.split=subdiv(q,len(p))
        self.t2=tri(self.q2)
        x,y,z=p.T
        palm=np.stack([(x+1)*1.074,y*1.007+1.28+.053*x,z-13.7],1)
        zpal=palm[:,2].copy()
        wrist=sm(28.,-6.,zpal)
        palm[:,2]=np.maximum(zpal,-24)+(np.minimum(zpal+24,0.)*.205)
        palm[:,1]+=wrist*(1.-9.55*sm(-6.,-63.,zpal))
        palm[:,0]-=wrist*(1.36+sm(1,-30,zpal)*.6)
        palm[:,:2]*=(1.-.11*sm(1,-86,zpal))[:,None]
        h=sm(-3.,-44.,zpal)
        palm[:,:2]=mix(palm[:,:2],np.stack([x*.907,y*.835],axis=-1),h[:,None])
        self.wrist=wrist
        roots=[];distal=[]
        for label in ROOTS:
            indices=np.unique(q[np.isin(tags,label)])
            roots.append(nearest(self.edges,indices))
            distal.append(nearest(self.edges,np.unique(q[tags==label[2]])))
        branch=np.stack(roots,1);self.branch=branch
        owner=np.argmin(branch,1)
        self.digit=np.where(branch.min(1)<6,owner,-1)
        self.digit[np.unique(q[tags==10])]=owner[np.unique(q[tags==10])]
        w=sm(66.,5.,branch[:,:4].min(1))
        ex=np.maximum(0.,branch[:,:4]-branch[:,:4].min(1,keepdims=True))
        wt=np.exp(-(ex/(2.+(1-w[:,None])*13.))**2)
        wt/=wt.sum(1,keepdims=True)
        # Mix across the metacarpal row without smoothing neighbouring fingertips.
        for j in range(14):wt=mix(wt,self.avg@wt,.52)
        self.w=wt*sm(50.,81.,palm[:,2])[:,None]
        th=sm(48.,-1.,branch[:,4])*sm(-13,-34,x)*np.maximum(sm(114,81,z),sm(-43.,-60.,x))
        for j in range(16):th=mix(th,self.avg@th,.52)
        self.th=th
        self.w*=(1-sm(.08,.93,th))[:,None]
        flat=palm.copy()
        for i in range(4):
            k=coordinates(p,i)
            k[:,:2]*=WIDTH[i]
            # Axial rotation is retained as a small asymmetry across nail beds.
            j=sm(5,54,k[:,2])*np.deg2rad([-.6,-2.3,-4.2,-8.][i])
            a,b=k[:,0].copy(),k[:,1].copy()
            k[:,0]=a*np.cos(j)-b*np.sin(j)
            k[:,1]=b*np.cos(j)+a*np.sin(j)
            amount=self.w[:,i]*sm(-12,39,k[:,2])
            flat+=amount[:,None]*(k+MCP[i]-palm)
        self.blend=sm(25.,3.,branch[:,:4].min(1))*sm(145,112,z)
        for j in range(4):
            flat=mix(flat,self.avg@flat,.41*self.blend[:,None])
        self.flat=flat
        self.palm=palm
        rest=flat.copy()
        thumb=move_thumb(p,self.th,0,.42)
        rest+=thumb-p+self.th[:,None]*(p-palm)
        self.mat=rest
        self._prepare_detail()
        detail.prepare(self,MCP,LENGTH)
    def _prepare_detail(self):
        split=self.split
        P2=split@self.mat;x,y,z=P2.T
        guides=split@self.w
        q=self.q2;t=self.t2
        self.rest=P2
        self.thumb=split@self.th
        labels=self.tags.repeat(4)
        dig=np.full(len(P2),-1,dtype=int)
        for j,lab in enumerate(ROOTS):dig[np.unique(q[np.isin(labels,lab)])]=j
        for k in np.unique(q[labels==10]):dig[k]=4 if self.thumb[k]>.5 else int(np.argmax(guides[k]))
        mask=(dig<0)&(np.max(guides,1)>.6)&(z>82.)
        dig[mask]=np.argmax(guides[mask],1);dig[(dig<0)&(self.thumb>.61)]=4
        self.digit2=dig
        g=self.edges
        edges,self.avg2=adjacency(P2,q)
        rim=np.intersect1d(q[labels==10],q[labels!=10])
        margin=nearest(edges,rim)
        inside=np.zeros(len(P2));inside[np.unique(q[labels==10])]=1.
        d=(inside*2-1)*margin
        self.nail=sm(-1.49,.19,d)
        self.edge=d
        self.warm=np.clip(.43+.11*sm(-1,-15,y)+.16*sm(110,145,z),0.,1.)
        self.fold=np.zeros(len(P2))
    def pose(self,c,s=0,thumb=None,sub=True):
        p=self.flat.copy()
        u=self.mat
        x,y,z=u.T
        for i in range(4):
            goal=move_digits(self.flat,i,c,s)
            p+=self.w[:,i,None]*(goal-self.flat)
        # Modest cupping of the outer metacarpals, deepening towards the fist.
        weight=sm(4.,56.,z)*sm(108.,61.,z)*sm(.0,37.,x)
        p[:,1]-=(1.25+3.15*c)*weight
        p[:,0]-=(.65+1.5*c)*weight
        thumb_points=move_thumb(self.p,self.th,c if thumb is None else thumb,s)
        p+=thumb_points-self.p+self.th[:,None]*(self.p-self.palm)
        p[:,1]-=c*sm(-1,-22,y)*ga(x+21,15)*ga(z-24,28)*3.5
        arc=sm(.59,.95,c)
        sector=ga(x+35.,21.)*ga(z-62.,22.)*sm(5.,-12.,y)
        relief=sector*arc
        p[:,0]-=2.*relief
        p[:,1]+=3.*relief
        p[:,2]-=14.0*relief
        for k in range(5):
            factor=.43*sm(47.,82.,z)*sm(129.,94.,z)+.49*(1.-sm(.0,.51,abs(self.th-.5)))
            p=mix(p,self.avg@p,factor[:,None])
        if sub:return detail.deform(self,self.split@p,c,s,normals,opposition=c if thumb is None else thumb)
        return p

if __name__=='__main__':
    h=Hand()
    print('quad',h.q.shape,h.q2.shape,'vert',h.rest.shape)
    for c,s in [(0.,0.),(0.,1.),(.4,0.),(.65,0.),(.85,0.),(1.,0.)]:
        r=h.pose(c,s)
        print(c,s,r.min(0).round(1),r.max(0).round(1))
        if c==0 and s==0 or c==1:
            for i in range(5):
                k=(h.nail>.61)&(h.digit2==i)
                print(i,k.sum(),'rest',h.rest[k].mean(0).round(1),'pose',r[k].mean(0).round(1))
