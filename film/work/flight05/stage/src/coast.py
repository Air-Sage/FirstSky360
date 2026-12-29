"""Static chalk coast for scene 2. The flight path and sea remain unchanged.

From film/, python3 src/coast.py writes only work/coast/work/{set2.*,block2.npz}.
In sets.py, delegate shore(s) to this module. The first two proxy grids preserve
the row order and equal widths required by spatial/build.py.
"""
from pathlib import Path
import math
import os
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from sets import Set, fbm, noise, broadcast, normalize
from motion import ramp

TAU = math.tau


def course(z):
    return 26*np.sin(z*.005)


def margin(x):
    # Storm-cut bays. The line of flight retains its original headland.
    d = abs(x-20.)
    weather = 17*np.sin(x*.019-.61) + 12*np.sin(x*.037+.24)
    joints = fbm(x*.041,x*.0078,84,5,.51,.37)
    return (9.8*np.sin(x*.057)+10.1*noise(x*.023,0,82)+weather+8.6*joints
            +22*ramp(d,15,310)*np.cos(.014*x))


def chalk(x,z):
    # Pale outcrops break through the turf ahead of the lip (F3848).
    bed=fbm(x*.057,z*.048,45,5,.56,.53)
    rust=fbm((.82*x+.57*z)*.116,(.82*z-.57*x)*.029,66,4,.54,.38)
    scar=fbm((.73*x+.68*z)*.083,(.73*z-.68*x)*.019,396,5,.53,.18)
    track=ramp(abs(x-course(z))+13.*bed+19.*scar,23.,73.)
    window=ramp(z+23.*bed+19.*rust-61.*track,351.,383.)*(1.-.97*track)
    green=ramp(scar+.25*rust,.28,.57)
    return np.clip(window*(.878+bed*.22+rust*.28-.57*green)
                   +ramp(rust+bed,.83,1.12)*.63,0.,1.)


def coordinates(proxy,near):
    if proxy:
        x=np.unique(np.r_[np.linspace(-98,98,109),np.linspace(-576,576,135),np.linspace(-4200,4200,69)])
        z=np.unique(np.r_[np.linspace(-4380,550,66),np.linspace(-630,15,98),np.linspace(-72,77,93),1500.])
    elif near:
        x=np.unique(np.r_[np.linspace(-147,147,535),np.linspace(-730,730,337),np.linspace(-4200,4200,131)])
        z=np.unique(np.r_[np.linspace(-4380,550,106),np.linspace(-580,-88,370),
                         np.linspace(-93,80,288),np.linspace(-39.,44.,244)])
    else:
        x=np.unique(np.r_[np.linspace(-830,830,237),np.linspace(-4200,4200,91)])
        z=np.unique(np.r_[np.linspace(-4380,550,97),np.linspace(-80,80,103)])
    return x,z


def bank(s,q):
    # The upper surface uses one continuous height field. Even in the dense
    # version, both navigation axes remain regular, with no hanging seams.
    base=443. if q==1 else 2659.
    u,v=coordinates(s.low,q==1)
    X,Z=np.meshgrid(u,v)
    world_z=base+q*Z
    dist=abs(X-course(world_z))
    outside=ramp(dist,6.1,27.)
    coast=margin(X[:1])
    D=Z-coast
    W=ramp(abs(X),62.,690.)
    shoulder=100+14*W+3*fbm(X*.023,Z*.028,15,7)+12*W*fbm(X*.008,Z*.006,12,5)+.96*np.sin(X*.04)
    # The original path clearance depends on this profile through the lip.
    old=11.5*np.sin(X*.061)+12.7*noise(X*.023,0,82)+17*fbm(X*.081,Z*.04,31,4)
    base_level=shoulder.copy()
    # Scalloped downs, dry valleys and cross-cutting sea stacks.
    valley=fbm(X*.0053,world_z*.0041,81,5,.56,.28)
    hedge=fbm(X*.031,world_z*.023,32,5,.53,.47)
    dips=(7.4*valley+2.55*hedge+2.4*np.sin(X*.035+world_z*.01))
    back=ramp(-D,77,674)
    shoulder+=dips+W*back*(111+141*fbm(X*.0045,world_z*.0031,14,7,.55,.72))
    shoulder+=(42*valley-27)*ramp(abs(X),137.,434.)
    width=10.1+3.8*np.sin(X*.0131+.3)+4.58*fbm(X*.016,0.,76,4,.61,.4)
    if q==1:
        # Blend the two headland positions before applying the steep drop,
        # so there is only one brink and no thin suspended intermediate lip.
        smooth=11.5*np.sin(X*.061)+12.7*noise(X*.023,0.,82)
        headland=old+(smooth-old)*ramp(dist,6.1,16.3)
        D=Z-(headland+(coast-headland)*outside)
        shoulder=base_level+(shoulder-base_level)*outside
    cuts=fbm(X/19.,D/33.,94,5,.57,.54)
    cracks=fbm(X/5.4+D*.016,D/14.,52,4,.57,.33)
    face=ramp(D,-9.,1.)*ramp(D,25.,4.)
    fault=2.8*ramp(abs(cuts-.12),.128,.02)
    shape=outside if q==1 else 1.
    d=D+(3.02*cuts+1.02*cracks+fault)*face*shape
    lip=ramp(d,-11.+(11.-width)*shape,12.+(width-9.)*shape)
    Y=shoulder-(124.+(shoulder-101.)*shape)*lip
    # Slight horizontal ledges on the cliff, not stretched topographic stripes.
    lith=Y+.035*X+1.55*np.sin(.019*X)
    layers=3.1+1.11*np.sin(.038*X+.4)
    t=lith/layers
    Y+=shape*face*(1.46*cuts+1.71*cracks+.44*layers*(np.floor(t)+ramp(t%1,.22,.74)-t))
    # Preserve the previous continuous profile in the central lane.
    if q==1:
        exposure=chalk(X,world_z)
    else:
        exposure=0.
    datum=shoulder
    cliff=ramp(datum-Y,.27,5.8)
    cover=np.maximum(cliff,exposure)
    if q==1:
        # Storm channels run obliquely across the exposed pavement. These
        # incisions tie the fracture lines on the cap into the erosion below.
        crown=outside*exposure*(1.-cliff)
        slot=fbm((.73*X+.68*world_z)*.083,(.73*world_z-.68*X)*.019,396,5,.53,.18)
        seams=fbm((.78*X-.63*world_z)*.156,(.78*world_z+.63*X)*.043,44,4,.56,.24)
        Y+=crown*(2.38*slot+1.82*seams-.46-2.16*ramp(abs(slot-.15),.11,.021))
    low=gaussian_filter(Y,1.6)
    hollows=np.clip((low-Y)*.19,-.24,.87)
    displayed_z=world_z
    if not s.low:
        # Local undercuts, fluting and hard nodules on exposed chalk. These
        # offsets taper off in the centre lane and at the grass and water edges.
        erode=outside*ramp(datum-Y,1.7,13.4)*ramp(Y,-9.,3.)
        bend=.012*X+.031*Y+.008*Z
        cut=fbm(.107*X+.021*Y,.016*Y+.025*Z,82,5,.62,.49)
        joints=fbm(.29*X-.053*Y,.106*Y+.017*X,18,4,.56,.25)
        flint=.26*np.sin(.96*lith+1.9*bend)+.12*np.sin(2.43*lith-.56*X)
        # The occasional harder layer stands out from the crumbling cliffs.
        ribs=1.31*np.sin(.263*lith+.16*bend)+1.24*np.sin(.072*lith+.36*bend)
        flake=.58*fbm(X*.081,lith*.66,723,3,.63,.41)
        displayed_z=world_z+q*erode*(4.4*cut+1.81*joints+flint+ribs+flake)
    s.grid(broadcast(X,Y,displayed_z),24,uv=np.stack((cliff,hollows),-1),extra=cover)
    if q==1:
        return RegularGridInterpolator((v+base,u),Y,bounds_error=False,fill_value=-30.)


def chalk_blocks(s,rng):
    # Fluted outlying chalk buttresses at the foot of the cliff. The tallest
    # splinters are tethered to the wall and taper toward the open ocean.
    count=62 if s.low else 147
    x=rng.uniform(-690.,690.,count)
    x[:12]=[-144,-103,-81,-61,-49,-24,-10,44,53,70,118,139]
    for j,x0 in enumerate(x):
        if abs(x0-20)<16:continue
        w=min(rng.uniform(4.,26.),.38*abs(x0-20))
        along=w*rng.uniform(.69,1.65)
        z0=443+margin(x0)+rng.uniform(2.,10.)
        H=rng.uniform(26.,89.)
        if j<12:H=[64,59,77,46,83,71,41,47,76,85,38,66][j]
        if j%7==0 and j>=12:
            z0+=rng.uniform(18,54);H*=.54
        nv,nb=(10,14) if s.low else (35,32)
        a=np.linspace(0,1,nv)[:,None]
        b=np.linspace(0,TAU,nb)[None,:]
        u=np.sin(b);v=np.cos(b)
        broad=fbm(u*2.06+a*.33,v*2.29+a*.14,73+j,4,.59,.19)
        joint=fbm(u*3.7+a*1.31,v*4.7+a*2.7,324+j,4,.63,.43)
        cap=rng.uniform(.59,.84)
        shape=1.07+.37*ramp(a,.36,0.)-.16*a-.84*ramp(a,cap,1.)
        height=(H+14)*a-14+1.8*(joint+broad)+ramp(a,.65,1)*(2.6*u-4.1*v)
        ledge=.042*np.sin(.37*height+1.2*u)+.035*np.sin(.67*height-.43*u)
        thickness=shape*(1.+.235*broad+.17*joint+ledge+.014*np.sin(.94*height+1.9*u))
        X=x0+w*u*thickness+.21*a*w
        Z=z0+along*(v*thickness-.68*a)
        X[-1,:]=x0+.21*w;Z[-1,:]=z0-.68*along;height[-1,:]=H-.85
        s.grid(broadcast(X,height,Z),25,uv=np.stack((.96+.04*joint,.25*broad),-1),extra=.98)


def stone(s,rng,centers,radii,strength,detail):
    # Batch irregular angular slabs in a single buffer.
    nw,nh=detail
    n=len(centers)
    a=np.linspace(-1.55,1.55,nh)[:,None]
    b=np.linspace(0,TAU,nw)[None,:]
    def bevel(v):return np.sign(v)*np.abs(v)**.69
    x=bevel(np.cos(a)*np.cos(b))
    z=bevel(np.cos(a)*np.sin(b))
    y=bevel(np.sin(a))
    az=rng.uniform(0,TAU,(n,1,1))
    c=np.cos(az);t=np.sin(az)
    wobble=1+.14*np.cos(b*3+2.1*a+az)+.085*np.sin(b*5-2.6*a+.43*az)
    xp=x*wobble+.23*y*c
    zp=z*wobble
    yp=.81*y+.24*x*c+.14*z*t+.093*np.cos(2*a+3*b+az)
    p=np.stack((xp*c+zp*t,yp,zp*c-xp*t),-1)*radii[:,None,None,:]+centers[:,None,None,:]
    idx=np.arange(n*nw*nh,dtype=np.int32).reshape(n,nh,nw)[:,:-1,:-1].ravel()
    tri=np.vstack([np.stack((idx,idx+1,idx+nw),1),np.stack((idx+nw,idx+1,idx+nw+1),1)])
    dr,dc=np.gradient(p,axis=(1,2))
    normal=normalize(np.cross(dc,dr))
    s.add(p,tri,25,normal,extra=np.broadcast_to(np.asarray(strength).reshape(-1,1,1),(n,1,1)))


def rubble(s,surface,rng):
    # An eroded shore shelf instead of scattered large boulders in open water.
    n=136 if s.low else 1860
    x=rng.uniform(-748,748,n)
    x[:n//2]=rng.uniform(-176,176,n//2)
    delta=rng.random(n)**1.7
    z=443+margin(x)+rng.uniform(4,17,n)+delta*(47+36*np.cos(.032*x))
    w=(.42+rng.random(n)**3*(18 if s.low else 13))*(1-.64*delta)
    w=np.minimum(w,abs(x-course(z))*.40)
    h=w*rng.uniform(.18,.85,n)
    ok=(w>.35)&(abs(x-course(z))>7.)
    stone(s,rng,broadcast(x,-.18*h,z)[ok],broadcast(w,h,w*rng.uniform(.63,1.22,n))[ok],
          rng.uniform(.29,1.,n)[ok],(7,4) if s.low else (12,7))
    # Fractured chalk seams visible directly below the hands before the dive.
    n=55 if s.low else 1180
    z=rng.uniform(351.,439.,n)
    x=rng.uniform(-115.,145.,n)
    h=surface(np.stack([z,x],-1))
    w=.12+rng.random(n)**3*(2.58 if s.low else 2.26)
    ok=(h>90.)&(abs(x-course(z))>5.6)&(chalk(x,z)>.50)
    stone(s,rng,broadcast(x,h-w*.17,z)[ok],broadcast(w,w*rng.uniform(.28,.48,n),w*1.22)[ok],
          rng.uniform(.47,.95,n)[ok],(7,4) if s.low else (11,8))

def tuft(s,rng,surface):
    # The rooted fan cards represent small clusters of blades. The rest of the
    # sward is sampled in the terrain shader, with the same direction of growth.
    n=192000
    z=rng.uniform(-75.,388.,n)
    x=course(z)+np.sign(rng.random(n)-.5)*rng.random(n)**1.14*48.
    g=surface(np.stack((z,x),-1))
    weight=fbm(x*.14,z*.11,27,4,.59,.31)
    ok=(weight+rng.uniform(.0,1.,n)>.29)&(g>93.)&(chalk(x,z)<.61)
    x,z,g,weight=x[ok],z[ok],g[ok],weight[ok]
    n=len(x)
    az=rng.uniform(0,TAU,n)
    length=rng.uniform(.115,.31,n)*np.clip(1.+.52*weight,.65,1.33)
    width=length*rng.uniform(.084,.21,n)
    P=broadcast(x,g-.07,z)
    U=broadcast(width*np.cos(az),.0,width*np.sin(az))
    V=broadcast(-.27+.41*np.sin(az),1.,.19+.32*np.cos(az))*length[:,None]
    tip=P+V
    points=np.stack((P-U,P+U,tip),1)
    faces=np.arange(n*3,dtype=np.int32).reshape(-1,3)
    normals=np.broadcast_to(broadcast(.49*np.sin(az),.72,.59*np.cos(az))[:,None,:],points.shape)
    uv=np.broadcast_to(np.array([[0.,0.],[0.,1.],[1.,.5]]),(n,3,2))
    s.add(points,faces,23,normals,uv,extra=rng.random((n,1)))


def bushes(s,rng,surface):
    # Wind-shaped clusters of gorse. Each plant consists of many small folded
    # leaf sprays, interleaved in space instead of a single faceted solid.
    for count,density,reach,spread in [(265,226,75,2.28),(618,92,370,3.22)]:
        groups=count//5
        x=rng.uniform(-reach,reach,groups)
        z=rng.uniform(-145 if reach<90 else -353,355,groups)
        if reach<90:
            x+=course(z)
            z[:9]=[46.,91.,157.,184.,222.,260.,288.,319.,338.]
            x[:9]=course(z[:9])+[-14.7,16.4,-21.2,12.7,-9.7,24.7,12.6,-17.7,12.]
        indices=rng.integers(0,groups,count)
        indices[:groups]=np.arange(groups)
        x=x[indices]+rng.normal(0,3.48,count)
        z=z[indices]+rng.normal(0,4.8,count)
        w=rng.uniform(.59,spread,count)
        h=w*rng.uniform(.415,.91,count)
        ok=(abs(x-course(z))>6+1.6*w)&(chalk(x,z)<.53)
        x=x[ok];z=z[ok];h=h[ok];w=w[ok]
        n=len(x)
        a=rng.uniform(0,TAU,(n,density))
        reach=np.sqrt(rng.random((n,density)))
        amp=w[:,None]*reach
        dx=amp*np.sin(a)
        dz=amp*np.cos(a)*.83
        shade=.89+.225*rng.random((n,density))+.15*np.sin(3*a+reach*5.)
        tall=h[:,None]*shade*(1.-.72*reach**2)
        X=x[:,None]+dx
        Z=z[:,None]+dz
        G=surface(np.stack((Z,X),-1))
        root=broadcast(X,G-.13,Z)
        stem=broadcast(-.24*tall+.19*dx,tall,.14*tall+.12*dz)
        top=root+stem
        radius=w[:,None]*rng.uniform(.053,.154,(n,density))
        R=broadcast(radius*np.cos(a),.12*radius,-radius*np.sin(a))
        T=broadcast(radius*np.sin(a),-.23*radius,radius*np.cos(a))
        P=root+.71*stem
        points=np.stack((root,P-R,top,P+R,P+.85*T,-.95*T+top-.12*stem),axis=2)
        base=np.arange(n*density,dtype='i')[:,None,None]*6
        tri=base+np.array([[0,1,4],[0,4,3],[1,2,4],[2,3,4],[1,5,2],[2,5,3]],dtype='i')
        normals=normalize(broadcast(.83*np.sin(a),.49+.51*shade,.83*np.cos(a)))
        normals=np.broadcast_to(normals[:,:,None,:],points.shape)
        tint=rng.uniform(.02,.78,(n,1,1))+rng.uniform(.0,.26,(n,density,1))
        uv=np.broadcast_to(np.array([[.0,.4],[.62,0],[1,.48],[.62,1.],[.62,.35],[.87,.56]]),(n,density,6,2))
        s.add(points,tri,21,normals,uv,extra=tint)


def shore(s):
    # Keep the two material 24 banks first in both meshes.
    surface=bank(s,1)
    bank(s,-1)
    chalk_blocks(s,np.random.default_rng(4100))
    rubble(s,surface,np.random.default_rng(1021))
    if s.low:
        s.grid(np.array([[(-3500,0,-150),(3500,0,-150)],[(-3500,0,2700),(3500,0,2700)]]),26)
    else:
        bushes(s,np.random.default_rng(76),surface)
        tuft(s,np.random.default_rng(735),surface)


if __name__=='__main__':
    folder=Path('work/coast')
    (folder/'work').mkdir(exist_ok=True,parents=True)
    os.chdir(folder)
    if any((Path('work')/name).is_symlink() for name in ('block2.npz','set2.idx','set2.vtx')):
        raise ValueError('Refusing to overwrite a linked file')
    for low in (True,False):
        if '--proxy' in sys.argv and not low:continue
        s=Set(2,low)
        shore(s)
        s.save()
        del s
