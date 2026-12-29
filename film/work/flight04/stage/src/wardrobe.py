"""Bake a continuous quad hand. All joint and sculpt coordinates are in millimetres.
Run once from the film directory. No downloads or external assets are used.
"""
from collections import defaultdict, deque
from pathlib import Path
import struct
from math import sin,cos,pi
import numpy as np
from scipy.sparse import coo_matrix,vstack,diags

dest=Path('assets/wardrobe')
dest.mkdir(parents=True,exist_ok=True)
def norm(p):return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-10)
def mix(a,b,t):return a+(b-a)*t
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1)
 return t*t*(3-2*t)
X,Y,Z=np.eye(3)
def subdiv(inp,npoints):
    # Sparse Catmull-Clark stencil. All skin surfaces are closed two-manifolds.
    faces=np.array(inp,int)
    def combine(src,dst,total):
        rows=np.repeat(np.arange(len(dst)),src.shape[1])
        return coo_matrix((np.ones(len(rows)),(rows,src.flatten())),shape=(len(dst),total)).tocsr()
    def mean(src):return diags(1./np.asarray(src.sum(axis=1)).ravel())@src
    mat=combine(faces,faces,npoints)
    f=mean(mat)
    edges=np.stack((faces,np.roll(faces,-1,axis=1)),axis=-1)
    uniq,seq=np.unique(np.sort(edges,axis=-1).reshape(-1,2),axis=0,return_inverse=True)
    seq=seq.reshape(-1,4)
    ev=combine(uniq,uniq,npoints)
    ef=combine(seq,faces,len(uniq)).T
    assert np.all(ef.sum(axis=1)==2)
    e=(ev+ef@f)*.25
    m=1/np.asarray(mat.sum(axis=0)).ravel()
    v=diags(1-3*m)+diags(m)@(mean(mat.T)@f+mean(ev.T)@ev)
    q=np.stack((faces,npoints+seq,np.broadcast_to((npoints+len(uniq)+np.arange(len(faces)))[:,None],faces.shape),npoints+np.roll(seq,1,axis=1)),axis=-1)
    return q.reshape(-1,4),vstack([v,e,f]).tocsr()
def orient(q,vertex):
    e=defaultdict(list)
    for i,face in enumerate(q):
        for a,b in zip(face,np.roll(face,1)):
            e[(min(a,b),max(a,b))].append((i,a<b))
    adj=defaultdict(list)
    for key,pair in e.items():
        assert len(pair)==2,(key,pair)
        (a,w),(b,s)=pair
        adj[a].append((b,s==w));adj[b].append((a,s==w))
    flags={0:False}
    queue=deque([0])
    while queue:
        a=queue.popleft()
        for b,s in adj[a]:
            val=s!=flags[a]
            if b not in flags:flags[b]=val;queue.append(b)
            assert flags[b]==val
    q=np.array([face[::-1] if flags[i] else face for i,face in enumerate(q)])
    a,b,c=vertex[q[:,0]],vertex[q[:,1]],vertex[q[:,2]]
    if (a*np.cross(b,c)).sum()<0:q=q[:,::-1]
    return q
def normals(v,tri):
    a,b,c=(v[tri[:,i]] for i in range(3))
    g=np.cross(b-a,c-a)
    flat=tri.ravel()
    return norm(np.stack([np.bincount(flat,np.repeat(x,3),minlength=len(v)) for x in g.T],axis=1))
class Cage:
    def __init__(self):
        self.v=[];self.faces=[]
    def put(self,p):
        self.v.append(p)
        return len(self.v)-1
    def connect(self,one,two,skip=()):
        assert len(one)==len(two)
        for k in range(len(one)):
            if k in skip:continue
            self.faces.append([one[k-1],one[k],two[k],two[k-1]])
    def cap(self,loop,center):
        mid=self.put(center)
        for i in range(0,len(loop),2):
            self.faces.append([loop[i-1],loop[i],loop[(i+1)%len(loop)],mid])
    def positions(self):return np.asarray(self.v)
    def controls(self):
        pp=self.positions()
        use=np.unique(np.array(self.faces).flatten())
        remap=np.zeros(len(pp),int)
        remap[use]=np.arange(len(use))
        return pp[use],remap[np.array(self.faces)]

# Index, long finger, ring finger and little finger. Width is a cage radius.
X0=np.array([-34.1,-10.8,12.65,33.4])
Z0=np.array([81.,85.,81.,72.])
Y0=np.array([4.1,6.3,4.2,-.7])
W0=np.array([12.1,12.65,11.95,10.7])
L=np.array([[42.,25.,21.],[45.,28.,22.],[43.,26.,21.],[35.4,21.,18.4]])
def finger_basis(elev,yaw):
    d=Z*cos(elev)-Y*sin(elev)
    n=Y*cos(elev)+Z*sin(elev)
    return d*cos(yaw)+X*sin(yaw),n,X*cos(yaw)-d*sin(yaw)
def joint_sweep(cage,prev,q,d,n,l,d2,n2,l2,r,l_in,l_out,k=1,thumb=False,angle0=0):
    angles=np.arange(len(prev))*2*pi/len(prev)+angle0
    for s in (0.,.245,.51,.775,1.):
        D=norm(mix(d,d2,s));N=mix(n,n2,s);N=norm(N-D*(D@N));T=norm(mix(l,l2,s))
        mid=q-d*l_in*(1-s)**2+d2*l_out*s*s
        nxt=[]
        for a in angles:
            x,y=sin(a),cos(a)
            width=r*((.936+.104*sin(s*pi)) if not thumb else (.931+.098*sin(s*pi)))
            h=(.922+.079*sin(s*pi))*r*k
            t=mid+T*x*width+N*y*h
            # Flexion compresses the inner crease. Preserve the outer volume.
            e=smooth(.8,-.24,d@d2)*smooth(-.12,-.8,y)
            p0=q-d*l_in+n*y*h+l*x*width
            p1=q+d2*l_out+n2*y*h+l2*x*width
            m=mix(p0,p1,s)
            t=mix(t,m,e*.87)
            t+=N*max(0.,y)*sin(s*pi)*2.18*(1-d@d2)
            nxt.append(cage.put(t))
        cage.connect(prev,nxt);prev=nxt
    return prev
def shaft(cage,prev,o,l,n,w,h,angle):
    nxt=[]
    for j in range(len(prev)):
        phi=j*2*pi/len(prev)+angle
        s=sin(phi);c=cos(phi)
        nx=np.sign(s)*abs(s)**.94;ny=np.sign(c)*abs(c)**.94
        nxt.append(cage.put(o+l*(nx*w)+n*(ny*h)))
    cage.connect(prev,nxt)
    return nxt
def tip(cage,prev,q,d,n,l,rad,length,ang):
    for t,w,h,offset in [(.51,.916,.883,-.045),(.697,.897,.854,-.044),(.853,.798,.766,-.045),(.964,.561,.549,-.05)]:
        prev=shaft(cage,prev,q+d*length*t+n*rad*offset,l,n,rad*w,rad*h,ang)
    cage.cap(prev,q+d*(length*1.042)-n*(rad*.123))
def hand(c,spread,neutral=False):
    cage=Cage()
    # Carpal tunnel, metacarpals and the first dorsal interosseous.
    sections=[(-34,29,18,19),(-17,31,20,21),(-8,32,21,21),(-2,32,21,21),(6,33.5,21,22),(19,36,21.8,22),
              (35,40,22,22),(51,43,21.6,20.7),(61,46.1,21,19.6),(70,47.8,20.4,19.6),(82,47.1,20.4,16.6)]
    p=[]
    F=[]
    for j in range(4):
        cr=0 if neutral else c+(1-c)*[.012,.009,.042,.091][j]
        ab=0 if neutral else (1-cr)*(-.033+.013*j+(j-1.49)*(.016+.118*spread))+ [.014,.005,-.009,-.042][j]*cr
        a1=0 if neutral else mix([-.058,-.027,.019,.076][j],[1.39,1.435,1.49,1.52][j],cr)
        a2=0 if neutral else a1+mix(.067+.025*j,[1.953,1.913,1.891,1.856][j],cr)
        a3=0 if neutral else a2+mix(.057+.018*j,1.213,cr)
        k=np.array([X0[j]*(1.-.053*c)-c*.43*j,Y0[j]+c*(1.9-.21*j),Z0[j]-(2.1 if j==3 else .12)*c])
        f1=finger_basis(a1,ab);f2=finger_basis(a2,ab*.53);f3=finger_basis(a3,ab*.32)
        F.append((k,f1,f2,f3,a1,ab))
    for iz,(z,W,A,B) in enumerate(sections):
        row=[]
        for i in range(20):
            k=i if i<=8 else 8 if i==9 else 18-i if i<=18 else 0
            x=[-.917,-.736,-.481,-.238,.016,.268,.514,.736,.921][k]
            face=1 if i<9 else -1 if 10<=i<=18 else 0
            y=(A if face>0 else -B if face<0 else 0)*(1.-abs(x)**2.86)**.504
            if face==0:x=-1.02 if i==19 else 1.02
            rel=x*W
            f=smooth(4,50,z)
            side=smooth(0,42,-rel)
            if face<0:
                y+=f*(6.8*np.exp(-((rel-1)/14.)**2)-3.1*np.exp(-((rel-24)/10.)**2))
                y-=side*f*(7.1+3.8*c)
                y-=3.1*np.exp(-((z-16)/21)**2)
            if face>0:
                y+=f*1.95*(1-abs(x))
                y-=f*(3.3*max(0.,x)+2.9*max(0.,-x))
                y+=(-2.3 if k%2==0 else 1.1)*smooth(30,77,z)
            if x<-.91 and 4<=iz<=8:
                # Thumb opening and thenar root. Dorsal edge stays on the palm.
                rel+=([2.,4.3,6.2,5.2,2.1][iz-4])*(1 if face<=0 else .55)
                y-=([1.,4.,5.,4.,1.][iz-4])*(1.6 if face<=0 else .46)
            if i==19 and iz in (4,8):rel-=2.
            coord=np.array([rel-.85+1.2*f,y,z])
            if iz>=8:
                js=[(k-1)//2] if k%2 else list(range(max(0,k//2-1),min(4,k//2+1)))
                points=[]
                for j in js:
                    K,f1,_,_,a1,ab=F[j]
                    off=(k-2*j-1)
                    r=W0[j]
                    if iz==8:
                        p0=coord+Z*(K[2]-82)*.55;points.append(p0);continue
                    if iz==9:
                        p0=coord+Z*(K[2]-82)*.92
                        if face>0:p0+=Y*((2.1+2.1*c) if not off else (-1.3-c))
                        if face<0:p0+=Y*(-.45 if off else -3.71)-Z*(c*8.)
                        points.append(p0);continue
                    dir,n,l=finger_basis(a1*.27,ab*.3)
                    if face>0:
                        p0=K+n*(r*(1.43 if off==0 else .88))+l*(off*r*.95)+Z*1.15
                    elif face<0:
                        p0=K+Y*((-1.834 if not off else -1.473)*r-1.1)-Z*(mix(-2.7 if not off else -5.62,17.3,c))+X*(off*r*.953)
                    else:
                        p0=K+X*(off*r*1.09)+Y*mix(-4.,-10.,c)+Z*mix(9.,-1.4,c)
                    points.append(p0)
                coord=np.mean(points,axis=0)
            row.append(cage.put(coord))
        if p:cage.connect(p[-1],row,skip=(0,19) if 4<iz<=8 else ())
        p.append(row)
    cage.cap(p[0],-Z*34)
    # Graft each finger onto the shared interdigital web.
    end=p[-1];gaps=[end[19]]
    for j in range(3):
        a,b=F[j][0],F[j+1][0]
        gaps.append(cage.put((a+b)*.5+Y*mix(-2.1,-9.5,c)+Z*mix(12.59,1.3,c)))
    gaps.append(end[9])
    for j in range(4):
        K,(d,n,l),f2,f3,a1,ab=F[j]
        d2,n2,l2=f2;d3,n3,l3=f3
        rad=W0[j]*(1.+.036*c);b=K+d*L[j,0];h=b+d2*L[j,1]
        start=[end[2*j+k] for k in range(3)]+[gaps[j+1]]+[end[18-2*j-k] for k in (2,1,0)]+[gaps[j]]
        da,na,la=finger_basis(a1*.718,ab*.78)
        ring=[]
        for k in range(8):
            angle=(k-1)*pi/4
            x,y=sin(angle),cos(angle)
            p0=K+da*6.1+la*x*rad*1.004+na*y*rad*1.209
            if y<0:p0=mix(p0+d*(3.71-1.2*c),K+d*17.5+l*x*rad+n*y*rad*1.12,.79*c)
            if abs(y)<.1:p0=mix(p0,K+d*13.3+l*x*rad*.99,.68+.18*c)
            ring.append(cage.put(p0))
        cage.connect(start,ring)
        ring=shaft(cage,ring,K+d*16,l,n,rad*.993,rad*1.127,-pi/4)
        ring=shaft(cage,ring,K+d*(L[j,0]*.564),l,n,rad*.916,rad*.964,-pi/4)
        ring=joint_sweep(cage,ring,b,d,n,l,d2,n2,l2,rad*.989,rad*.948,rad*.961,angle0=-pi/4)
        ring=shaft(cage,ring,b+d2*L[j,1]*.51,l2,n2,rad*.861,rad*.928,-pi/4)
        ring=joint_sweep(cage,ring,h,d2,n2,l2,d3,n3,l3,rad*.867,rad*.752,rad*.692,angle0=-pi/4)
        tip(cage,ring,h,d3,n3,l3,rad*.929,L[j,2],-pi/4)
    # Opposable thumb. The interphalangeal joint turns in as the palm closes.
    loop=[p[j][0] for j in range(4,9)]+[p[8][19]]+[p[j][18] for j in range(8,3,-1)]+[p[4][19]]
    # Opposition is delayed until the distal phalanges have moved clear.
    # Trace a curved route outside the index rather than through it.
    relaxed=np.array([[-49.-7.83*spread,-20.-1.5*spread,46.],
                      [-62.-17.21*spread,-17.+1.12*spread,78.-.86*spread],
                      [-68.-29.4*spread,-9.+4.4*spread,105.-2.28*spread]])
    from scipy.interpolate import PchipInterpolator
    route=np.array([relaxed,
        [[-50.,-23.,45.],[-63.,-28.,75.],[-65.,-27.,102.]],
        [[-51.,-24.,45.],[-64.,-36.,71.],[-61.,-40.,98.]],
        [[-51.,-27.,45.],[-59.,-43.,68.],[-53.,-52.,92.]],
        [[-49.,-30.,45.],[-52.,-49.,67.],[-39.,-61.,87.]],
        [[-47.,-30.,45.],[-43.,-54.,65.],[-24.,-62.,81.]],
        [[-44.,-31.,45.],[-33.,-54.,64.],[-10.,-59.,76.]],
        [[-41.6,-30.,45.],[-25.,-51.9,68.],[.9,-53.1,76.8]]])
    b,h,r=PchipInterpolator([0.,.31,.48,.59,.685,.765,.875,1.],route,axis=0)(c)
    d=norm(h-b);D=norm(r-h)
    N=mix(norm(Y*.36-X*.9),norm(-X*.32-Y+Z*.2),c)
    n=norm(N-d*(N@d));nn=norm(N-D*(N@D))
    l=norm(np.cross(n,d));ll=norm(np.cross(nn,D))
    a=cage.positions()[loop].mean(axis=0)
    tangent=norm(b-a)
    # Transport the phase of the oval radial web along the thenar saddle.
    for amt,orient,width,height in [(.41,.23,20.7,21.),(.776,.48,19.6,19.),(1.,.73,17.5,16.93),(1.31,.955,14.97,14.8),(1.49,1.,13.48,13.9)]:
        if amt<=1:origin=mix(a,b,amt)+Z*(2.7*sin(amt*pi))-X*(2.91*sin(amt*pi))
        else:origin=mix(b,h,amt-1)
        g=norm(mix(tangent,d,orient))
        ls=norm(np.cross(n,g));ns=norm(np.cross(g,ls))
        theta=np.arange(len(loop))*2*pi/len(loop)
        coords=cage.positions()[loop]
        u,v=(coords-origin)@ns,(coords-origin)@ls
        angle=np.arctan2((v*np.cos(theta)-u*np.sin(theta)).sum(),(u*np.cos(theta)+v*np.sin(theta)).sum())
        loop=shaft(cage,loop,origin,ls,ns,width,height,angle)
    loop=joint_sweep(cage,loop,h,d,n,l,D,nn,ll,13.1,10,9,1.,True,angle)
    tip(cage,loop,h,D,nn,ll,12.72,np.linalg.norm(r-h),angle)
    return cage.controls()
def sculpt(rest,n):
    # Relief on the dorsal and palmar surfaces is defined in material coordinates.
    x,y,z=rest.T
    def G(k,b):return np.exp(-.5*(k/b)**2)
    def box(a,b,k):return smooth(a-4,a+3,k)*smooth(b+5,b-2,k)
    def slant(a,b,c,d,xx,zz):
        u=np.clip(((xx-a)*(c-a)+(zz-b)*(d-b))/((a-c)**2+(b-d)**2),0,1)
        return np.hypot(a+u*(c-a)-xx,b+u*(d-b)-zz)
    back=0.;palm=0.;fold=0.
    # Extensors from the dorsal carpal ligament towards individual MCP heads.
    for j in range(4):
        x0,z0=X0[j],Z0[j]
        dist=x-x0*(.481+.519*np.clip((z-7)/z0,0,1))-.88*np.sin(.047*z+j*.39)
        back+=smooth(-18,17+4*j,z)*smooth(z0+7,z0-11,z)*(1.76*G(dist,2.48)+.41*G(dist,4.42)-.41*G(dist+5.2,2.11))
        back+=G(x-x0,5.95)*G(z-z0+1,5.6)*1.88
        back+=G(x-x0+.3,3.91)*G(z-z0+14,8.8)*.63
        for k,amp in [(z0+L[j,0],.51),(z0+L[j,0]+L[j,1],.34)]:
            band=G(x-x0,6.)
            back+=amp*band*G(z-k,3.31)
            fold-=.38*band*G(z-k+.047*(x-x0)**2,1.11)
        # Pad above the palmar digital flexion crease.
        palm+=G(x-x0,7.1)*(G(z-z0+5.1,7.8)*2.14-G(z-z0-9.2+.027*(x-x0)**2,2.4)*1.39)
    # Dorsal carpal arch, anatomical snuffbox and a subtle branching vein.
    back+=1.25*G(x-11.6,7.6)*G(z-11,10.3)
    back-=1.53*G(x+21.,5.3)*G(z-8,7.2)
    back+=1.91*G(x-24.,5.4)*G(z-5.,6.2)
    for path,amp,width in [
        ([(-7,-8),(-13,16),(-9,30),(3,47),(6,57),(3,66)],.93,1.79),
        ([(-8,32),(-19,46),(-17,62),(-12,68)],.81,1.44),
        ([(11,9),(16,23),(15,39),(21,52),(20,63)],.72,1.63),
        ([(16,39),(4,46)],.54,1.43),
        ([(22,49),(32,44),(33,40)],.49,1.68)]:
        r=np.minimum.reduce([slant(*a,*b,x,z) for a,b in zip(path,path[1:])])
        back+=amp*(G(r,width)-.23*G(r-3.6,1.43))
    # Thenar and hypothenar pads, distal transverse crease and palmar arch.
    palm+=5.1*G(x+19,12.8)*G(z-31,15.7)+3.25*G(x-23.4,10.5)*G(z-35.5,17.6)
    palm-=2.35*G(x+5+.016*(z-33)**2,2.16)*box(9,58,z)
    palm-=1.6*G(z-63-.196*x+.0041*x*x,2.3)*box(-32,42,x)
    palm-=1.47*G(z-48+.25*x+.0017*x*x,2.3)*box(-26,22,x)
    palm-=.73*G(z-6-.078*x,1.4)+.55*G(z-1.3-.04*x,1.7)
    # Sculpt in the local normal direction, then rebake strand normals for each pose.
    return back*smooth(.24,.79,n[:,1])*smooth(-4.,10.,y)+(palm+fold)*smooth(-.11,-.68,n[:,1])


def crest():
    # Relief of the House of El from the user's frame 1070 and the foreshortened
    # second view in 1550. Paths describe the negative spaces inside the casting.
    import cv2
    factor=3
    aperture=np.zeros((521*factor,801*factor),'uint8')
    def path(start,*strokes):
        rows=[start];u=np.linspace(.0,1.,49)[:,None]
        for seg in strokes:
            p=[np.array(rows[-1])[None,:]]+[np.array(seg[i:i+2])[None,:] for i in range(0,len(seg),2)]
            while len(p)>1:p=[a*(1-u)+b*u for a,b in zip(p,p[1:])]
            rows.extend(p[0].tolist())
        cv2.fillPoly(aperture,[np.round(np.array(rows)*factor).astype("i")],1)
    path((235,82),(258,45,395,47,501,71),(609,94,670,147,710,209),
         (658,260),(665,205,578,178,443,161),(338,149,206,132,235,82))
    path((431,26),(626,26),(619,57),(565,40,504,34,431,26))
    path((659,51),(764,137),(735,166),(719,129,692,89,659,51))
    path((34,136),(134,46),(91,86,73,124,75,174),(34,136))
    path((184,278),(215,306,282,312,356,311),(447,309,507,337,487,379),
         (472,407,429,417,361,406),(283,393,216,352,184,278))
    path((305,411),(348,426,392,438,449,436),(400,482),(305,411))
    row,col=np.ogrid[:aperture.shape[0],:aperture.shape[1]]
    aperture *= (400*(520-row/factor)/385-np.abs(col/factor-400) > 28.)
    # Signed distance lets bevels, hammered alloy and the red rolled lip share a boundary.
    dist=(cv2.distanceTransform(aperture,cv2.DIST_L2,5)-cv2.distanceTransform(1-aperture,cv2.DIST_L2,5))/factor
    n=116;m=178
    rows=np.concatenate([np.linspace(0,135,34),np.linspace(135,519.82,n+2-34)[1:]])
    half=np.minimum(250+rows*150/135,400*(520-rows)/385)
    x=400+half[:,None]*np.linspace(-1.,1.,m+1)[None,:]
    y=np.broadcast_to(rows[:,None],x.shape)
    # The border and emblem are cast as a solid piece with an inset gold mesh.
    gold=cv2.remap(dist,(x*factor).astype('f'),(y*factor).astype('f'),cv2.INTER_LINEAR)
    edge=np.minimum(y,np.minimum((250+y*(150/135)-np.abs(x-400))*.669,(400*(520-y)/385-np.abs(x-400))*.694))
    def raised(a,b):return np.exp(-(a/b)**2)
    height=1.87+3.21*smooth(1.7,-6.2,gold)+.68*raised(gold+5.2,4.5)
    height+=1.28*raised(edge-10.8,4.4)-.82*raised(edge-19.7,3.6)
    height*=.29+.71*smooth(.1,6.,edge)
    # A thin raised outline reads at oblique angles in the headset.
    data=np.stack([x/800,y/520,height,np.clip(gold,-42,42)],axis=-1).astype('<f4')
    with (dest/'crest.bin').open('wb') as fp:
        fp.write(struct.pack('<II',n,m))
        data.tofile(fp)


def contacts():
    """Resample the actual static summit mesh under both hands."""
    from scipy.interpolate import RegularGridInterpolator
    mesh=Path('work/set0.vtx')
    if not mesh.exists():
        raise RuntimeError('Generate set0 with python3 src/sets.py 0 before baking costume contacts')
    data=np.memmap(mesh,'<f4',mode='r').reshape(-1,10)
    pick=(data[:,8]==1)&(abs(data[:,0])<1.5)&(abs(data[:,2]-2528)<4)
    xyz=data[pick,:3]
    xs,ix=np.unique(xyz[:,0],return_inverse=True)
    zs,iz=np.unique(xyz[:,2],return_inverse=True)
    ht=np.full((len(zs),len(xs)),np.nan)
    ht[iz,ix]=xyz[:,1]-280.
    assert np.isfinite(ht).all()
    sample=RegularGridInterpolator((zs,xs),ht)
    z,x=np.meshgrid(np.linspace(2526.,2530.,161),np.linspace(-.79,.79,81),indexing='ij')
    sample((z,x)).astype('<f4').tofile(dest/'ridge.bin')


if __name__=='__main__':
    contacts()
    crest()
    base,quads=hand(0.,0.,True)
    print('cage',base.shape,quads.shape)
    quads=orient(quads,base)
    q1,m1=subdiv(quads,len(base))
    q2,m2=subdiv(q1,m1.shape[0])
    matrix=(m2@m1).tocsr()
    rest=matrix@base
    tri=np.vstack((q2[:,[0,1,2]],q2[:,[0,2,3]])).astype('<u4')
    print('subdivided',rest.shape,tri.shape)
    # Skin follows the unstretched surface, including when a fist closes.
    height=sculpt(rest,normals(rest,tri))
    last=20
    with (dest/'hands.bin').open('wb') as fp:
        fp.write(struct.pack('<4I',len(rest),len(tri),last,1))
        tri.tofile(fp);rest.astype('f').tofile(fp)
        for spread in (0,1):
            for i in range(last+1):
                cage,_=hand(i/last,spread)
                v=matrix@cage
                v+=normals(v,tri)*height[:,None]
                n=normals(v,tri)
                np.hstack([v*.001,n]).astype('f').tofile(fp)

