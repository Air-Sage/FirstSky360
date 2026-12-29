"""Through-fracture in the snow pass. All positions are metric in set 0.

The front, rear, two spall aprons and the bore have shared edge positions.
Apertures are actual openings. Temporary plugs and ejecta are separate actors.
Call add_impact(s) only once on the production Set(0).
"""
import numpy as np
from scipy.spatial import Delaunay, cKDTree
from sets import fbm, ramp

from crossing import A as IN, B as OUT
RUN=OUT[2]-IN[2]
DELTA = OUT-IN
AXIS = DELTA/np.linalg.norm(DELTA)
# At a given Z, an undeformed circle would provide less clearance on a dive.
# Stretch its projection such that normal sections preserve the true radius.
T = AXIS[:2]/np.linalg.norm(AXIS[:2])
PROJ = np.eye(2)+(1./AXIS[2]-1.)*np.outer(T,T)
N = 164
ANGLES = np.arange(N)*2*np.pi/N
RADIAL = np.stack([np.cos(ANGLES),np.sin(ANGLES)],axis=1)
RING = 5.6
TOP = 390.

def strips(rows):
    i = np.arange((rows-1)*N,dtype=np.int32)
    j = i+1-N*(i%N==N-1)
    return np.vstack((np.stack([i,j,j+N],1),np.stack([i,j+N,i+N],1)))

def mesh(s,points,tri,kind,weight,aux):
    points=np.asarray(points).reshape(-1,3)
    tri=np.asarray(tri).reshape(-1,3)
    a,b,c=points[tri].transpose(1,0,2)
    g=np.cross(b-a,c-a)
    # Area-weighted vertex normals preserve long shear faces, while lighting
    # blends in the geometric normal at fracture edges.
    n=np.zeros_like(points)
    for k in range(3):
        np.add.at(n,tri[:,k],g)
    n/=np.maximum(1.e-11,np.linalg.norm(n,axis=1))[:,None]
    uv=np.stack([np.broadcast_to(weight,(len(n),)),np.zeros(len(n))],axis=1)
    s.add(points,tri,kind,normal=n,uv=uv,extra=np.broadcast_to(aux,(len(n),)))

def cut_bore(s,rng):
    # Irregular rings with fractured cells, sampled in a continuous 3-D field.
    steps=388
    dz=np.linspace(0.,RUN,steps)[:,None]
    phi=ANGLES[None,:]+rng.uniform(-.016,.016,(steps,N))
    phi[[0,-1]]=ANGLES
    u,v=5.4*np.cos(phi),5.4*np.sin(phi)
    a=fbm((u+.23*dz)/4.1,(v-.4*dz)/4.36,131,4,.51,.12)
    b=fbm((v+.92*u-.56*dz)/2.45,(dz*.89+.26*v)/2.94,144,4,.53,.36)
    c=fbm((dz+u*.9)/.88,(v-.48*u-.14*dz)/.95,167,3,.54,.68)
    flow=fbm((u-v*.46-.09*dz)/5.4,(v+dz*.11)/3.03,155,3,.53,.21)
    end=ramp(np.minimum(dz,RUN-dz),4.35,0.)
    # Fracture planes are distributed along strike, with discontinuities on
    # the boundaries of adjacent volumes rather than concentric ring steps.
    cells=np.stack([u-.021*dz,v+.473*u,dz*.81+v*.52],axis=-1)
    seeds=rng.uniform([-9.,-10.,-6.],[8.,10.,43.],(3860,3))
    gaps,ix=cKDTree(seeds).query(cells,2)
    breakline=np.exp(-6.*(gaps[...,1]-gaps[...,0]))
    blocks=rng.uniform(-.47,.49,len(seeds))[ix[...,0]]
    drift=1.42*a+.81*b+.35*c+.85*flow+blocks+.24*breakline
    # Unequal rupture wedges and oblique slabs interrupt a round drill profile.
    axial=np.sin(phi*2.0+dz*.064+.35*flow)*.65+np.sin(phi*3.-.26-.121*dz)*.53
    facets=.53*np.abs(np.sin(phi*3.5+dz*.024))-.36
    radius=np.clip(4.89+1.27*drift+.47*end+axial+facets,3.31,7.26)
    # Keep each axial strip increasing in z. The two mouths are chipped
    # independently and can flare on different sides.
    j=rng.uniform(-.028,.028,(steps,N))
    start=np.clip(1.19*a[0]+b[0]+.63*c[0]+.71*blocks[0],-1.45,1.45)
    stop=np.clip(1.17*a[-1]+b[-1]+.73*c[-1]+.68*blocks[-1],-1.45,1.45)
    z=dz+ramp(dz,6.2,0.)*start+ramp(dz,RUN-6.2,RUN)*stop+j
    section=np.stack([np.cos(phi),np.sin(phi)],axis=-1)@PROJ
    P=IN+z[...,None]*(DELTA/RUN)
    P[...,:2]+=radius[...,None]*section
    mesh(s,P,strips(steps),7,1.,np.clip(.48+.56*b+.59*blocks+.21*breakline,0,1).ravel())
    spall(s,P,np.random.default_rng(94927))
    return P[0],P[-1]


def spall(s,P,rng):
    # Sheared plates still embedded in the crushed sides of the hole. Anchor
    # each root on the exact wall. The fragment tips remain outside a 3.2 m
    # tube since the width and rake vectors are tangent to that tube.
    p=P.reshape(-1,3)
    lateral=p-IN-((p-IN)@AXIS)[:,None]*AXIS
    radius=np.linalg.norm(lateral,axis=1)
    ok=radius>3.71
    ends=np.minimum(p[:,2]-IN[2],OUT[2]-p[:,2])<3.4
    n=1034
    chosen=np.r_[rng.choice(np.flatnonzero(ok & ~ends),n,replace=False),
                 rng.choice(np.flatnonzero(ok & ends),252,replace=False)]
    origin=p[chosen]
    U=lateral[chosen]/radius[chosen,None]
    H=np.cross(AXIS,U)
    count=len(chosen)
    turn=rng.uniform(-1.52,1.66,(count,1))
    B=AXIS*np.cos(turn)+H*np.sin(turn)
    V=np.cross(U,B)
    size=.16+.86*rng.random(count)**2+.13*ends[chosen]
    reach=np.minimum(size*rng.uniform(.39,.98,count),radius[chosen]-3.23)
    width=(size*rng.uniform(.36,.83,count))[:,None]*V
    length=(size*rng.uniform(.53,1.43,count))[:,None]*B
    kick=rng.uniform(-.45,.56,(count,1))*width
    # The first five irregular corners surround the root. The other three
    # form an angular break rather than a point or a rectangular cap.
    basis=np.array([[-.78,-.56,-.41],[-1,.19,-.72],[-.38,1.,-.57],[.85,.62,-.61],
                    [1.,-.94,-.37],[-.16,-.76,.56],[.13,.53,.71],[.92,.23,.92]])
    variation=rng.uniform(-.173,.173,(count,8,3))
    variation[:,5:,2]*=.81
    a,b,c=(basis+variation).transpose(2,0,1)
    c=np.minimum(c,1.)
    pos=origin[:,None,:]+length[:,None,:]*a[...,None]+width[:,None,:]*b[...,None]
    pos+=(kick-reach[:,None]*U)[:,None,:]*c[...,None]
    faces=np.asarray([[0,2,1],[0,3,2],[0,4,3],[0,1,5],[1,2,6],[1,6,5],
                      [2,3,6],[3,7,6],[3,4,7],[4,5,7],[4,0,5],[5,6,7]])
    tris=faces[None,:,:]+8*np.arange(count)[:,None,None]
    strength=np.clip(.44+.27*c+.26*rng.random((count,1)),0.,1.)
    mesh(s,pos,tris,8,1.,strength.ravel())

def summit(x):
    knots=[(-343,151),(-304,223),(-246,278),(-194,321),(-172,312),
           (-129,341),(-105,350),(-80,363),(-70,358),(-49,378),(-39,380),
           (-29,388),(-18,391),(-12,390),(10,379),(43,371),(65,350),
           (107,329),(137,308),(181,323),(211,322),(251,287),(292,256),(343,156)]
    guide=np.interp(x,*np.array(knots).T)
    height=guide-1.42+6.55*fbm(x/23.,x/51.,186,6,.54,.54)+1.9*fbm(x/5.,x/9.,199,4,.50,.45)
    crestZ=2337.+.116*x+17.*fbm(x/128.,x/93.,192,5,.56,.64)+4.1*fbm(x/9.,x/23.,156,4)
    return height,crestZ

def escarpment(x,y,portal,sign):
    h,top=summit(x)
    q=x-portal[0];v=y-portal[1]
    rho=np.hypot(q,v)
    k=124 if sign<0 else 78
    u=x+.31*y+19*fbm(x/60.,y/70.,k,4)
    w=y-.18*x+7*fbm(x/48.,y/26.,k+4,4)
    ledges=fbm(u/37.,w/67.,k+8,6,.53,.78)
    shelves=fbm((u-w*.74)/45.,(w+.12*u)/8.6,k+22,5,.51,.85)
    relief=fbm((u+w*.21)/6.,w/8.5,k+17,5,.51,.58)
    ridge=fbm((q+.54*v)/9.7,(v-.31*q)/28.,k+26,4,.57,.78)
    depth=23*ledges+6.3*shelves+3.4*relief+4.4*ridge
    # The winter sun is on the far side. Its slope recedes toward the
    # landing basin and ends before the subsequent flight's clear valley.
    remaining=np.maximum(0.,h-y)
    if sign<0:
        # Tributary buttresses taper into a shared crest instead of forming
        # an overhanging lip. Displaced snow gullies break its silhouette.
        horn=fbm((x-.76*v)/47.,(y+x*.39)/90.,57,5,.53,.75)
        width=.98*remaining+1.49*depth+36.*horn
        width=np.maximum(width,.24*remaining+1.5+2.*relief)
        z=top-width*ramp(remaining,0.,23.+7.*ledges)**.37
    else:
        width=np.minimum(2456.-top+4.*relief,.702*remaining+.91*depth)
        z=top+np.maximum(width,1.+.23*remaining)*ramp(remaining,0.,26.+6.*ledges)**.47
    near=portal[2]+sign*(.73*depth-.71*v)
    z=z+(near-z)*ramp(rho,52.,13.)*ramp(remaining,0.,12.)
    z=portal[2]+(z-portal[2])*(ramp(rho,6.1,17.)*ramp(remaining,0.,9.)+ramp(remaining,9.,0.))
    return z,np.clip(.51+.58*ledges+.45*shelves+.38*relief,.0,1.)

def mantle(s,portal,sign,inner,rng):
    # A circular inner boundary in parameter space deforms to the actual
    # break. Both escarpments share the same world-space crest vertices.
    ring=portal[:2]+RING*RADIAL
    edge=np.column_stack([np.linspace(-343,343,641),np.full(641,TOP)])
    base=np.column_stack([np.linspace(-343,343,198),np.full(198,145.)])
    side=np.vstack([np.column_stack([np.full(97,x),np.linspace(146.,TOP-1,97)]) for x in [-343,343]])
    fields=[rng.uniform([-343,145],[343,TOP],(46000,2)),
            rng.uniform([-135,242],[114,TOP],(23800,2)),
            rng.uniform([-63,portal[1]-44],[38,min(TOP,portal[1]+44)],(9700,2))]
    phi=rng.uniform(0.,2*np.pi,6800)
    fields.append(portal[:2]+rng.uniform(RING+.12,21.,(6800,1))*np.stack([np.cos(phi),np.sin(phi)],1))
    scatter=np.vstack(fields)
    # Never let an overhanging circular sample become the northern convex hull
    # of the whole mountain. That would fan a single roof triangle across
    # hundreds of metres when a gate is close to the summit.
    scatter=scatter[(scatter[:,1]<TOP-.01)&(np.linalg.norm(scatter-portal[:2],axis=1)>RING+.126)]
    raw=np.vstack([ring,edge,base,side,scatter])
    tri=Delaunay(raw).simplices
    tri=tri[np.any(tri>=N,axis=1)]
    assert np.max(np.ptp(raw[tri],axis=1))<18., "Stretched Delaunay face"
    x,y=raw.T
    h,top=summit(x)
    # Vertical stretch is monotone and zero around the aperture.
    width=np.maximum(9.,(TOP-h)*1.79+3.)
    y=y+(h-TOP)*ramp(y,TOP-width,TOP)
    y[:N]=ring[:,1]

    a,b=x-portal[0],y-portal[1]
    radius=np.hypot(a,b)
    theta=np.arctan2(b,a)*N/(2*np.pi)
    # Extend actual chips on the bore into the surrounding mantle using a
    # radial falloff. Triangulate across the entire fracture as one surface.
    angles=np.arange(N)
    corner=np.stack([np.interp(theta,angles,inner[:,k],period=N) for k in range(3)],1)
    ex=corner[:,:2]-portal[:2]
    radial_extent=np.interp(theta,angles,np.linalg.norm(inner[:,:2]-portal[:2],axis=1),period=N)
    strength=ramp(radius,RING+1.,19.)
    crossed=radius-RING+radial_extent
    xr=portal[0]+ex[:,0]*crossed/radial_extent
    yr=portal[1]+ex[:,1]*crossed/radial_extent
    x=xr+(x-xr)*strength
    y=yr+(y-yr)*strength
    z,bury=escarpment(x,y,portal,sign)
    a,b=x-portal[0],y-portal[1]
    l=fbm((a-b*.74)/3.9,(b+.31*a)/1.73,16+int(sign),4,.51,.63)
    r=fbm(a/.96,b/.98,32+int(sign),3,.56,.57)
    rough=fbm(a/7.7,b/5.6,71+int(sign),4,.48,.68)
    shape=fbm((a-b*.73)/7.3,(a+b*.63)/5.6,212+int(sign),4,.45,.41)
    tear=2.21*l+1.06*r+1.97*rough-.55
    rp=radius+shape*3.8+rough*1.4
    z+=(corner[:,2]-portal[2])*ramp(radius,9.2,RING)
    z+=sign*tear*ramp(radius,RING,7.4)*ramp(rp,23.,9.)
    outer=np.stack([x,y,z],axis=1)
    outer[:N]=inner
    outer[N:N+len(edge),2]=top[N:N+len(edge)]
    ice=ramp(rp+2.11*l+1.87*r+2.47*shape,10.42,5.9)
    ice=np.maximum(ice,ramp(radius,7.2,RING))
    kind=np.where(radius<12.,6,5)
    bury=bury*(1.-ice)+ice*np.clip(.48+.45*l+.44*rough+.23*r,0.,1.)
    mesh(s,outer,tri,kind,ice,bury)

def add_impact(s):
    if s.low:
        return
    rng=np.random.default_rng(187449)
    first,last=cut_bore(s,rng)
    mantle(s,IN,-1.,first,rng)
    mantle(s,OUT,1.,last,rng)
