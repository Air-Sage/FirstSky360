"""Layered mesas & a rock bridge for the existing frame 4050..4589 flight.

Run from film/ with python3 src/ravine.py. Standalone output goes to
work/ravine/work/{set3.idx,set3.vtx,block3.npz}. For regeneration by sets.py,
call canyon(s) in place of its old canyon function. The camera centreline and the set share a single speed integral.
"""
from pathlib import Path
import math
import os
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import PchipInterpolator
from motion import ravine, ravineslope, ramp
from sets import Set, broadcast, fbm, noise, normalize

TAU = math.tau
BRIDGE = 4559.
from v2.run import station,frameAt

# The dry wash crosses mesas, then a few narrow slots, then a broad plunge pool.
# Two banks recede asymmetrically. Distances are measured laterally, in metres.
# f, valley floor, left wall foot, left crown, right wall foot, right crown
BANKS = np.array([
    [3990,  12, 25,127, 59, 64],
    [4045,  19, 10,105, 24,112],
    [4057,   6, 31, 88, 13,131],
    [4075,  -3, 44, 46, 25,114],
    [4085,   8, 33, 70, 48, 66],
    [4098,  10, 14, 81, 67, 43],
    [4110,   5,  9, 68, 16, 54],
    [4124,  10, 46, 27, 24, 33],
    [4144,   8, 83, 14,  9, 42],
    [4155,  12, 70, 25,  7, 29],
    [4169,  21, 90, 30,  9, 34],
    [4180,  24, 78, 26, 11, 48],
    [4193,  15, 42, 36, 27, 82],
    [4204,  24, 25, 63, 39, 57],
    [4215,  33, 36, 49, 23, 52],
    [4224,  21, 83, 54, 63, 43],
    [4244,  20, 74, 65, 46, 40],
    [4262,  16, 34, 74, 24, 36],
    [4277,   2, 63, 89, 18, 54],
    [4289,   4, 21, 39, 35, 41],
    [4301,  -6, 14, 59, 37, 23],
    [4315,   6, 46, 18, 49, 44],
    [4324,  11, 67, 28, 91, 53],
    [4334,  24, 22, 32, 60, 36],
    [4350,  41, 42, 43, 11, 58],
    [4365,  13, 74, 48, 17, 78],
    [4391,   9, 33, 31, 25, 77],
    [4400,  17, 13, 48, 51, 80],
    [4416,   8, 37, 62, 26, 53],
    [4430,   6, 10, 50, 56, 62],
    [4445,  15, 24, 35, 14, 76],
    [4457,   9, 12, 66, 30, 47],
    [4474,  13, 23, 40,  7, 69],
    [4490,   5, 62, 23, 22, 50],
    [4504,   8, 35, 54, 11, 68],
    [4515,  18, 10, 65, 31, 32],
    [4525,  23,  8, 39, 48, 37],
    [4531,   8, 26, 16, 66, 25],
    [4542,  -3, 71, 32, 70, 68],
    [4550,  -8, 47, 29, 44, 75],
    [4559, -19, 49, 35, 58, 95],
    [4567, -13, 70, 24, 77, 62],
    [4581,  10, 95, 51, 80, 53],
    [4608,   5, 74, 32, 53, 52],
    [4730, -10, 34, 84, 41,102],
], dtype=float)
CURVE = PchipInterpolator(station(BANKS[:, 0]), BANKS[:, 1:])
ENDPOINTS = station(BANKS[[0, -1], 0])


def profile(z):
    return np.moveaxis(CURVE(np.clip(z, *ENDPOINTS)), -1, 0)


def bed(x,y,z):
    return y + .013*x-.018*z + 2.24*np.sin(.014*x+.006*z) + .47*np.sin(.036*z+.019*x)


def bevel(layer):
    # Thin recesses between thicker load-bearing shelves.
    return (.73*np.sin(.89*layer+.6*np.sin(layer*.23))+.45*np.cos(.44*layer)
            -.37*np.sin(1.49*layer)+.18*np.cos(2.15*layer))


def terrace(elevation, interval, proportion):
    u = elevation / interval
    whole = np.floor(u)
    return elevation + proportion * interval * (whole + ramp(u-whole,.27,.74) - u)


def slanted_outcrop(X,H,Z,T):
    z0=station(4355.6)
    rows=np.flatnonzero(abs(Z[:,0]-z0)<80.)
    if not len(rows):return None
    cols=np.flatnonzero(T[0]<=1.16)
    ix=np.ix_(rows,cols)
    x,z=X[ix],Z[rows]
    across=(x-ravine(z))/1.35
    joint=fbm(x/19.,z/17.,571,4,.56,.35)
    veins=fbm(x/4.7,z/6.2,832,4,.59,.49)
    # One slanting plane, broken into short ledges by two fracture scales.
    # The original two banks agree at across=0. End below the wall folds.
    ledge=z-z0-.39*across+5.5*joint+2.35*veins
    cap=54.4+12.*ramp(across,5.,17.)-1.2*ramp(across,0.,-27.)
    cap+=1.18*(1.6*joint+1.14*veins+.6*np.sin(.64*across+.04*z))
    cap-=.069*np.abs(ledge)
    # Break the runout to the right so that the near edge slides laterally.
    tip=ramp(across+.57*veins+.8*joint,1.9,7.)
    cap+=tip*(3.25+1.15*ramp(ledge,9.,24.))
    cap-=7.4*ramp(ledge,13.,44.)*ramp(across,6.,11.)
    weight=(ramp(ledge,-16.2,-2.16)*ramp(ledge,28.08+31.*tip,10.8+21.39*tip)
            *ramp(across,-38.,-15.)*ramp(across,35.,19.)
            *ramp(T[:,cols],1.135,.68+.13*tip))
    # Low upstream shoulder merges into the same rock band. Leave open
    # ground on the line of travel. No second transverse crest.
    toe=-across+1.3*joint+.72*veins+1.4*np.sin(.11*(z-z0))
    reach=z-z0+26.+1.06*(toe-10.)+4.75*joint+3.15*veins
    height=51.35+7.9*ramp(toe,2.8,14.2)-.054*abs(reach)-2.5*ramp(-reach,0.,34.)
    height+=1.29*(2.65*joint+1.54*veins+.73*np.sin(.42*toe+.12*z))
    apron=(ramp(reach,-42.9,-6.24)*ramp(reach,93.6,22.62)
           *ramp(toe,1.25,8.)*ramp(toe,38.18,25.7)*ramp(T[:,cols],1.135,.77))
    rise=np.maximum(np.maximum(0.,cap-H[ix])*weight,np.maximum(0.,height-H[ix])*apron)
    rise*=ramp(abs(z-z0),79.,64.)
    layer=(H[ix]+rise+.013*x-.018*z+.32*joint)/2.76
    parting=np.floor(layer)+ramp(layer%1.,.19,.8)-layer
    H[ix]+=rise+.87*ramp(rise,0.,1.)*parting
    return ix,ramp(rise,.35,2.25)


def add_bank(s,side,z):
    # A smoothly parameterized cross-section lets the wall face fold back on itself.
    if s.low:
        count=(15,21,35,36)
    else:
        count=(53,86,99,118)
    nfloor,nwall,nshelf,nrim=count
    first = np.linspace(0,1,nfloor,endpoint=False)
    face = np.linspace(1,2,nwall,endpoint=False)
    shelf = np.linspace(2,3,nshelf,endpoint=False)
    rim = np.linspace(3,4,nrim)
    T = np.r_[first,face,shelf,rim][None,:]
    Z = z[:,None]
    U = np.clip(T-1,0.,1.)
    V = np.maximum(0,T-2)

    floor,lf,lh,rf,rh = profile(Z)
    foot, crown = (lf,lh) if side==-1 else (rf,rh)
    frame=frameAt(Z)
    def window(a,b,c,d): return ramp(frame,a,b)*ramp(frame,d,c)
    scrape=window(4101,4116,4144,4155)
    low=window(4180,4194,4214,4225)
    speed=window(4295,4309,4316,4324)
    spin=window(4324,4329,4337,4344)
    bend=window(4490,4508,4525,4533)
    opening=window(4525,4531,4538,4545)
    slot=foot
    for mask,width,height in [
        (scrape,12.7 if side<0 else 7.9,37. if side<0 else 18.),
        (low,23.8 if side<0 else 15.6,29. if side<0 else 45.),
        (speed,9.8 if side<0 else 13.1,52. if side<0 else 34.),
        (spin,19.8 if side<0 else 13.5,19. if side<0 else 24.),
        (bend,10.6 if side<0 else 13.7,30. if side<0 else 22.),
        (opening,9.8 if side<0 else 12.1,79. if side<0 else 43.),
    ]:
        foot=foot*(1-mask)+width*mask
        crown=crown*(1-mask)+(floor+height)*mask
    k = 1 if side==1 else 47
    xmid = ravine(Z)
    # Fractures and talus aprons change breadth continuously along the route.
    rib = fbm(Z/31.,Z/95.,k+12,6,.60,.74)
    foot = np.maximum(5.9,foot*(.94+.26*fbm(Z/46,Z/105,k,5,.59,.28)) + 3.7*rib)
    broken = fbm(Z/83,Z/157,k+34,5,.56,.72)
    crown = np.maximum(floor+3,crown + (crown-floor)*(.22*broken+.091*rib))
    height = crown-floor
    reach = 4.5 + height*(.25+.14*broken+.09*np.sin(.013*Z+k))
    reach*=1.-.554*scrape-.473*low-.571*speed-.53*spin-.37*bend-.58*opening
    wall = reach*(.62*ramp(U,0,.34)+.18*U+.20*ramp(U,.83,1.10))
    shelf_d = np.minimum(1.,V)*66 + np.minimum(1.,V)**2*78 + np.maximum(0,V-1)*244 + np.maximum(0,V-1)**3*4520
    D = np.minimum(T,1.)*foot + wall + shelf_d
    X = xmid + side*D
    # Slanted chase along a sunlit right shoulder between F4147 and F4198.
    chase=ramp(Z,station(4121),station(4148))*ramp(Z,station(4205),station(4183))
    if side < 0:
        sink=chase*ramp(D,1,76)*36.
    else:
        bank=chase*ramp(T,0,1.1)*ramp(T,2.6,1.57)
        D-=bank*(D-(7.+U*12.8))*.49
        X=xmid+D
    # The dry floor has irregular low steps, incised braids and dust patches.
    channel = np.zeros_like(X)
    small = slice(None,nfloor+nwall+1)
    xb = X[:,small]
    channel[:,small] = 2.7*fbm(xb/13,Z/21,15,5,.53,.71) + 2.2*fbm(xb/54,Z/44,99,5,.51,.44)
    channel[:,small] += .67*fbm(xb/4.4,Z/4.1,76,3,.53,.58)
    H = floor + (1.-U)*channel + height*U
    if side < 0:H -= sink
    # Bedrock slabs extend across the wash below the outside of the bend.
    # Evaluate in world coordinates. The two halves share height at X=xmid.
    runout=window(4318.,4326.,4359.,4369.)
    if np.any(runout):
        use=np.where(runout[:,0]>0.)[0]
        x0=X[use,small]
        at=Z[use]
        near=x0-xmid[use]
        coarse=fbm(x0/31.,at/24.,239,4,.56,.54)
        grain=fbm(x0/6.8,at/7.7,453,4,.57,.76)
        spine=np.zeros_like(x0)
        for tick,skew,thick,rise in [(4329.7,1.85,29.,12.2),(4335.5,-.81,22.,7.6),
                                      (4345.6,1.23,25.,9.3),(4350.3,-1.46,24.,8.8),
                                      (4356.3,1.28,20.,6.2)]:
            span=(at-station(tick)+skew*near+13.*coarse+5.*grain)/thick
            slab=ramp(span,-1.53,-.18)*ramp(span,1.48,.6)
            spine=np.maximum(spine,rise*slab*(.983+.286*coarse+.26*grain))
        apron=ramp(T[:,small],1.38,.76)
        H[use,small]+=runout[use]*apron*terrace(spine,2.7,.45)

    # Fold joints run the height of the cliff. Weathered seams follow the bed
    # planes, independent of the height field and the direction of the flight.
    edge = slice(nfloor,nfloor+nwall+nshelf)
    local=H[:,edge]
    edgeD=D[:,edge]
    hp=bed(X[:,edge],local,Z)
    cut=fbm((Z+.075*hp)/21,hp/83,k+14,6,.58,.18)
    slab=fbm(Z/9.7+hp*.0141,hp*.049,k+35,5,.61,.12)
    heave=fbm(Z/38,hp/81,k+6,5,.57,.32)
    concave = 12.8*cut + 4.75*slab + 9.15*heave + .19*bevel(hp)
    concave += 5.4*ramp(abs(cut-.072),.12,.013) + 3.1*ramp(abs(slab+.081),.084,.0)
    edgeD += concave*ramp(T[:,edge],1.0,1.18)*ramp(T[:,edge],2.29,1.88)*ramp(height,3.,24.)
    X[:,edge]=xmid + side*np.maximum(6.8,edgeD)
    H[:,edge] += (.95*slab+.38*cut)*ramp(T[:,edge],1.0,1.28)*ramp(T[:,edge],2.27,1.97)
    # Beyond the rim the strata continue as stepped, flat-topped mesas.
    out=slice(nfloor+nwall,None)
    XO = X[:,out]
    dist = shelf_d[:,out]
    wx=XO+26*fbm(XO/84,Z/119,33,4,.55,.35)
    wz=Z+21*fbm(XO/119,Z/65,31,4,.51,.25)
    primary=fbm(wx/241,wz/213,71,6,.51,.23)
    step=fbm(wx/82,wz/65,49,6,.51,.36)
    ridge=fbm(XO/96,Z/97,21,6,.55,.78)
    valley=14+12*step+16*ridge+6*broken
    wall1=24*ramp(primary+.29*step,-.15,-.04)
    wall2=34*ramp(primary+.19*ridge,.13,.30)
    wall3=41*ramp(primary+.31*step,.32,.49)
    mesas=valley+wall1+wall2+wall3
    mesas+=ramp(dist,184,1400)*(95+220*fbm(XO/950,Z/753,43,7,.55,.58))
    mesas=terrace(gaussian_filter(mesas,(.72,.91)),5.4,.39)
    above=ramp(dist,0,6)
    shelfH=crown+above*(8*ridge+5*step)
    blend=ramp(dist,17,90+36*broken)
    if side<0:
        shelfH-=sink[:,out]
        mesas-=chase*np.maximum(mesas-23.,0.)*ramp(dist,711.,81.)*.82
    H[:,out]=shelfH*(1-blend)+mesas*blend
    # Do not expose the end cap of the gully when looking back from high above.
    offmap=np.maximum(-Z-112,Z-station(4622.))

    fill=ramp(offmap,0,330)
    H+=fill*(53+31*np.sin(.033*X+.019*Z)+49*np.sin(.0044*Z+.003*X)*np.sin(.0117*Z+.009*X))
    exposed=slanted_outcrop(X,H,Z,T)
    XYZ=broadcast(X,H,Z)
    # Coarse cavity mask for interlocking ledges. Refined with short rays in Metal.
    grad_z,grad_t=np.gradient(XYZ,axis=(0,1))
    normal=normalize(np.cross(grad_z,grad_t))*side
    local=np.stack([gaussian_filter(a,1.7) for a in (X,H)],-1)-XYZ[:,:,:2]
    gap=(local*normal[:,:,:2]).sum(axis=-1)
    cavity=np.clip(gap*.95,-.33,.86)
    sand=(1.-ramp(T,.90,1.4)) + .24*ramp(T,1.88,2.11)
    sand=np.broadcast_to(sand,X.shape).copy()
    if exposed is not None:
        ix,rock=exposed
        sand[ix]*=1.-.86*rock*ramp(np.abs(normal[:,:,1][ix]),.94,.48)
    variability=np.sin(.031*X+.062*Z)*.24+.45
    s.grid(XYZ,30,uv=np.stack((cavity,variability),axis=-1),extra=sand)
    return XYZ, nfloor, nwall, nshelf


def tower(s,frame,side,offset,radius,length,top,key,base=-24):
    # Relict buttes: the original bedding survives across disconnected towers.
    z0=station(frame)
    y=np.linspace(0.,1.,23 if s.low else 72)[:,None]
    a=np.linspace(0,TAU,32 if s.low else 69)[None,:]
    taper=1.07-.24*y+.23*ramp(y,.42,.11)-.06*ramp(y,.84,1)-.77*ramp(y,.941,1)
    u,v=np.cos(a),np.sin(a)

    g=fbm(u*1.78+y*.51,v*1.86+y*.12,key,5,.58,.09)
    shape=fbm(u*4.27+1.13*y,v*3.82+y*2.39,key+2,5,.64,.18)
    t=1.+.45*g+.27*shape+.056*ramp(abs(g-.05),.11,.0)
    h=base+(top-base)*y + ramp(y,.72,1)*(2.54*g+4.3*shape+1.9*v)
    layer=bed(offset+radius*u,h,z0+v*length)
    r=(t*taper+bevel(layer)*min(.031,.39/radius))
    x0=ravine(z0)+side*offset
    z=z0+length*v*r
    x=x0+radius*u*r+ravineslope(z0)*(z-z0)*.56+side*2.3*(1.-y)
    # Pillars may approach but never cut through the flight corridor.
    x=ravine(z)+side*np.maximum(7.4,side*(x-ravine(z)))
    
    if frame>=4561:
        # Broken and slanted upper edges, receding behind the arch.
        rim=ramp(y,.21,.84)*ramp(y,1.,.925)
        h+=rim*(10.5*g+8.2*shape+7.8*v+3.4*u-2.3)
        h[-5:]=np.minimum(h[-5:],top+1.)
        x+=side*(np.sin(y*4.4)*3.3+5.45*(y-.39)+5.6*g)*ramp(y,.04,.95)*ramp(y,1.,.94)
        x+=side*ramp(y,.55,.919)*ramp(y,1.,.94)*(2.67+.15*length*v)
        x=ravine(z)+side*np.maximum(9.1,side*(x-ravine(z)))
    x[-1,:]=x0;z[-1,:]=z0;h[-1,:]=top-1.
    s.grid(broadcast(x,h,z),31,uv=broadcast(shape*.33,g*.2+.5,0)[...,:2],extra=.14)


def bridge(s):
    # F4555–4563. The pilot is at y=57m on frame 4559 and already climbing.
    # A slightly skewed opening puts the underside higher on its departure side.
    z0=station(BRIDGE)
    a=np.linspace(-.46,math.pi+.46,84 if s.low else 304)[:,None]
    b=np.linspace(0,TAU,30 if s.low else 118)[None,:]
    u,v=np.cos(a),np.sin(a)
    c,h=np.cos(b),np.sin(b)
    split=fbm(a*3.64+c*.31,h*1.64,67,6,.56,.82)
    broken=fbm(a*7.7+c*1.31,h*3.8,104,5,.58,.53)
    r=(15.1+9.7*u*u + 2.62*np.sin(a*7.3))*(1+.26*split+.21*broken)
    z=z0+.90*r*h+3.4*np.sin(4*a)-6.9*u+1.2*broken
    dx=(69+r*c)*u+5.1*np.sin(a*2.2)-1.8
    x=ravine(z)+dx
    y=12.6+(88+r*c)*v + .082*dx + .21*(z-z0)+1.3*split
    lip=.29*bevel(bed(x,y,z))
    x+=lip*.71*u;y+=lip*.37*v;z+=h*lip*.76
    s.grid(broadcast(x,y,z),31,uv=np.stack((broken*.35,split*.21+.55),-1),extra=.07)


def rubble(s,bank,side,rng):
    # Dress the banks, not the empty air above them. Every fragment starts at
    # an actual bed vertex and at least a third of it remains below the surface.
    P,nfloor,nwall,nshelf=bank
    lim=0.11 if s.low else 1.
    picks=np.flatnonzero((P[:,0,2]>-83)&(P[:,0,2]<station(4628.)))
    for count,lo,hi,detail,xmin,xmax in [
        (176,2.1,8.4,1,.73,1.08),(665,.7,3.,0,.43,1.14),
        (2420,.09,1.37,0,.0,1.02),(860,.21,2.6,0,1.95,2.64),
        (670,.22,1.21,2,.12,1.0),(1160,.42,2.8,0,1.08,1.35)]:
        if s.low and hi<2.95:continue
        n=int(count*lim)
        ix=rng.choice(picks,n)
        u=rng.uniform(xmin,xmax,n)
        j=np.clip(np.rint(np.minimum(u,1)*nfloor + np.clip(u-1,0,1)*nwall + np.maximum(u-2,0)*nshelf).astype(int),0,P.shape[1]-1)
        centers=P[ix,j].copy()
        w=lo+(hi-lo)*rng.random(n)**2
        mid=np.abs(centers[:,0]-ravine(centers[:,2]))
        w=np.minimum(w,.275*mid+.35)
        if detail==2:
            # Branching clumps of dry sage in small pockets of deposited sand.
            shrubs(s,rng,centers,w)
            continue
        q=rng.uniform(.45,1.35,n)
        r=rng.uniform(.7,1.54,n)
        # Irregular bevelled fragments, with corners following a tilted joint.
        ns,na=((7,13) if detail==1 else (4,6)) if not s.low else (3,5)
        A=np.linspace(-1.45,math.pi*.5,ns)[:,None]
        B=np.linspace(0,TAU,na)[None,:]
        def block(a):
            return np.sign(a)*np.power(abs(a),.63)
        xx=block(np.cos(A)*np.cos(B));zz=block(np.cos(A)*np.sin(B));yy=block(np.sin(A))
        seed=rng.random((n,1,1))*TAU
        c=np.cos(seed);sn=np.sin(seed)
        rr=1+.18*np.sin(3*B+seed+3*A)+.096*np.sin(5*B-seed-1.6*A)
        sx=rr*(xx+.13*yy*c)
        sz=rr*zz*r[:,None,None]
        sy=(.8*yy+.097*np.cos(3*B+seed-2*A)+.27*xx*c+.18*zz*sn)*q[:,None,None]-.21
        vertices=np.stack((sx*c+sz*sn,sy,sz*c-sx*sn),axis=-1)*w[:,None,None,None]+centers[:,None,None,:]
        # Batch all disconnected solids into one indexed buffer.
        idx=np.arange(n*ns*na,dtype=np.int32).reshape(n,ns,na)[:,:-1,:-1].ravel()
        faces=np.vstack((np.stack((idx,idx+1,idx+na),1),np.stack((idx+na,idx+1,idx+na+1),1)))
        dr,dc=np.gradient(vertices,axis=(1,2))
        normals=normalize(np.cross(dc,dr))
        val=rng.random((n,1,1))
        s.add(vertices,faces,32,normals,extra=val)


def shrubs(s,rng,centers,w):
    n=len(w)
    count=33
    az=rng.uniform(-math.pi,math.pi,(n,count))
    lean=rng.random((n,count))
    reach=.18+.64*lean
    radius=w[:,None,None]
    stalk=broadcast(np.cos(az)*reach, (.33+.5*(1.-lean))*rng.uniform(.52,1.12,(n,count)), np.sin(az)*reach)
    width=broadcast(np.sin(az)*.128,0.,-np.cos(az)*.128)
    M=centers[:,None,:]+radius*stalk*.65
    low=centers[:,None,:]+radius*(stalk*np.array([.25,0,.25])+[0.,-.19,0.])
    high=centers[:,None,:]+radius*stalk
    v=np.stack((low,M+radius*width,high,M-radius*width),axis=-2)
    base=np.arange(n*count,dtype="i")[:,None,None]*4
    tri=base+np.array([[0,1,2],[0,2,3]],dtype="i")
    normals=np.broadcast_to((stalk+[0,.63,0])[:,:,None,:],v.shape)
    s.add(v,tri,33,normals,extra=rng.random((n,count,1)))


def canyon(s):
    nz=623 if s.low else 3022
    nk=36 if s.low else 106
    z=np.r_[np.linspace(-5420,-203,nk,endpoint=False),np.linspace(-203,station(4646.),nz,endpoint=False),np.linspace(station(4646.),station(4646.)+4600,nk)]
    rng=np.random.default_rng(55123)
    for side in (-1,1):
        bank=add_bank(s,side,z)
        rubble(s,bank,side,rng)
        del bank
    for i,args in enumerate([
        (4114,1,25,17,29,41),(4120,-1,31,17,33,37),
        (4129,1,18,10,22,37),(4136,-1,21,15,26,32),(4143,1,19,13,18,26),
        (4189,1,28,18,26,58),(4206,1,31,19,34,60),
        (4309,-1,32,22,36,68),(4314,1,26,15,22,49),(4317,-1,29,21,27,52),
        (4327,1,31,19,33,49),(4333,-1,27,16,31,43),(4338,1,24,16,23,52),
        (4507,1,28,19,25,54),(4516,-1,24,15,28,45),(4524,1,23,14,36,47),
        (4533,1,27,20,38,94),(4539,-1,31,22,44,98),
        (4052,-1,34,21,27,121),(4065,1,47,20,23,97),
        (4083,1,68,27,43,88),(4097,-1,46,25,47,72),
        (4117,-1,35,14,21,51),(4145,1,43,17,29,43),
        (4187,1,44,21,25,55),(4198,-1,124,44,63,35),
        (4210,1,98,46,55,74),(4254,-1,87,21,35,72),
        (4285,1,37,16,26,43),(4305,-1,39,23,37,59),
        (4307,1,95,26,38,37),(4316,1,76,21,34,29),
        (4337,-1,60,41,54,34),(4347,1,34,19,32,48),
        (4367,-1,122,34,38,63),(4398,-1,28,17,24,28),
        (4424,-1,35,23,29,51),(4447,1,52,24,31,63),
        (4455,-1,38,22,36,42),(4477,1,29,16,23,48),
        (4501,1,39,19,22,54),(4514,-1,38,19,32,54),
        (4526,-1,28,16,27,33),(4538,-1,79,25,26,41),
        (4558,-1,83,34,43,34),(4559,1,100,35,37,76),
        (4560,-1,102,41,30,27),(4557,1,125,46,65,89),
        # Buttresses on the exit side of the arch. Their raised shoulders
        # support the speed cue on the two edges until the head tilts up.
        (4561,-1,63,31,28,45),(4563,1,70,38,57,65),
        (4564,-1,49,24,52,59),(4568,1,51,29,51,94),
        (4571,-1,94,41,56,48),(4572,1,99,44,41,102),
        # Short outcrops on the outer edge of the turn, fixed in space.
        (4337, -1, 34, 23, 37, 48),(4351, -1, 34, 21, 37, 54)]):
        tower(s,*args,key=i*3+441,base=-44)
    bridge(s)


def export():
    out=Path('work/ravine')
    (out/'work').mkdir(exist_ok=True,parents=True)
    os.chdir(out)
    if any((Path('work')/name).is_symlink() for name in ('block3.npz','set3.idx','set3.vtx')):
        raise ValueError('Refusing to overwrite linked sets')
    for low in (True,False):
        if '--proxy' in sys.argv and not low:continue
        s=Set(3,low)
        canyon(s)
        s.save()
        del s


if __name__=='__main__':
    export()
