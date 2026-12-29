"""Wind-carved snowfield and moraine for the first three leaps.
X is camera-right, Z the direction across the valley, elevations in metres.
The contiguous material 1 heightfield remains first in set0. All the landing
triangles and the oblique sun corridors are retained.
"""
import numpy as np
from motion import ramp
from sets import fbm

# X, Z of the four compressed footprints. Keep entire triangles at the
# contact patches, including the uneven existing snow under the soles.
PADS=((0.,35.08),(-1.6,110.),(5.,228.),(-7.,495.67))

def stations(v,low):
    """Refine longitudinal samples only outside the four original pads."""
    # The original 5.899 m grid misses short transverse pressure ridges.
    # Bisect each long span; use thirds in the first two fields. Reuse
    # every old sample, and avoid hairline cells at coincident stations.
    z0,z1=v[:-1],v[1:]
    valid=(z0>76.)&(z1<611.)&((z1-z0)>(3.6 if low else 2.97))
    for _,p in PADS:valid&=(z1<p-3.2)|(z0>p+3.2)
    a,b=z0[valid],z1[valid]
    densely=(a<206.)|((a>246.)&(b<320.))|((a>412.)&(b<468.))
    if low:densely[:]=False
    return np.sort(np.r_[v,.5*(a[~densely]+b[~densely]),
                          (2*a[densely]+b[densely])/3,(a[densely]+2*b[densely])/3])


# The elongated spurs have unequal windward and lee slopes. Larger-scale
# headwalls sit beyond short fans of drifted ice, leaving an open basin.
#   X      Z       height    half-length, cross-slope reach, heading from +Z
SPURS=(
    ( 27.,  81.,   6.3,    42., 17., -32.),
    (-38.,  96.,   8.7,    54., 30.,  17.),
    (-19., 132.,   5.2,    30., 12., -42.),
    ( 55., 157.,  18.6,    75., 42.,  39.),
    ( 25., 175.,  10.1,    36., 18.,  67.),
    (-88., 209.,  31.7,   103., 52., -11.),
    (-35., 202.,  13.4,    52., 27.,  61.),
    (106., 201.,  36.0,    81., 47.,  31.),
    ( 46., 263.,  16.9,    60., 35., -27.),
    (-33., 312.,  22.4,    77., 36.,  42.),
    (-92., 302.,  43.1,   118., 51.,  25.),
    (117., 361.,  67.5,   164., 87., -21.),
    ( 57., 378.,  26.4,    85., 61., -58.),
    (-62., 430.,  27.1,    83., 57., -42.),
    (-145.,459.,  69.6,   146., 81.,  37.),
    ( 56., 509.,  17.8,    92., 51.,  24.),
    (-91., 551.,  39.4,   112., 83.,  66.),
    (193., 489.,  72.0,   151., 92.,  18.),
    (-207.,296.,  62.0,   175., 72., -43.),
)
# Irregular en echelon crevasses. The lip slopes grow from the same
# continuous surface, so even straight-down views have no alpha cards.
# X, Z, half-length along X, dz/dx, half-width of trough, depth, bend
FRACTURES=(
    (  3.,  68.,  23., -.69, 1.65, 2.8,  .12),
    (-11.,  80.,  20., -.43, 2.12, 2.4, -.27),
    ( 15., 143.,  46.,  .52, 4.12, 4.2,  .09),
    (  4., 164.,  51.,  .61, 3.80, 5.5, -.11),
    (-10., 184.,  39.,  .74, 3.04, 4.2,  .19),
    ( 24., 260.,  57., -.51, 4.28, 4.4,  .25),
    ( -9., 287.,  62., -.69, 4.60, 7.9, -.28),
    (-29., 326.,  74., -.44, 4.42, 8.3,  .18),
    (-41., 348., 108., -.60, 5.81,10.8,  .17),
    ( 41., 396.,  88.,  .91, 6.16, 8.7, -.21),
    (-15., 431.,  96.,  .53, 5.22, 8.8,  .12),
    ( 10., 455.,  57.,  .36, 3.13, 5.2, -.24),
    (-31., 559.,  53., -.72, 4.93, 2.4,  .59),
)

def protection(x,z):
    w=ramp(z,41.,63.)*ramp(z,683.,557.)*ramp(abs(x),314.,228.)
    for X,Z in PADS:
        w*=ramp(np.hypot(x-X,z-Z),10.8,23.)
    return w

def sculpt(X,Z,ground):
    index=np.ix_((Z[:,0]>41.)&(Z[:,0]<683.),np.abs(X[0,:])<314.)
    x,z=X[index],Z[index]
    if not x.size:return ground
    mask=protection(x,z)
    # Separate long glacier shear, narrow incision noise and wind flutes.
    # Evaluate noise only for the 640 m local footprint, never the outer DEM.
    ice=fbm(x*.023,z*.019,177,6,.535,.33)
    shear=fbm(.048*x+.016*z,.021*z-.017*x,186,5,.563,.61)
    crag=fbm(x*.087+.026*z+shear*.54,.044*z-.042*x,196,5,.538,.77)
    frost=fbm(.21*x-.082*z,.168*z+.06*x,218,4,.55,.44)
    broad=fbm(x*.012,z*.014,234,4,.50,.53)
    flank=fbm(x*.043+.014*z,z*.066,258,5,.55,.57)
    crest=np.zeros_like(x)
    for i,(cx,cz,h,a,b,theta) in enumerate(SPURS):
        t=np.deg2rad(theta)
        sub=(abs(x-cx)<a+b*1.5)&(abs(z-cz)<a+b*1.5)
        u=x[sub]-cx;v=z[sub]-cz
        l=(v*np.cos(t)+u*np.sin(t))/a
        c=(u*np.cos(t)-v*np.sin(t))/b
        l+=.163*ice[sub]+.035*crag[sub]
        # Split the upper edge into a few interrupted, offset ledges.
        sign=1. if cx<0. else -1.
        c=sign*(c+.331*shear[sub]+.216*ice[sub]+.281*np.sin(3.43*l+i)+.132*crag[sub])
        slope=np.abs(c)*np.where(c<0.,.865,1.52)
        w=ramp(abs(l),1.,.51)*ramp(slope,1.57,.79)
        rock=(1.-np.minimum(1.,abs(l))**1.7)
        rock*=np.maximum(0.,1.-np.sqrt(slope*slope+.007)**.87)
        folds=(.295*ice[sub]+.28*shear[sub]+.271*crag[sub]+.054*frost[sub])
        ridge=np.maximum(0.,rock+(.213+1.07*rock)*folds)
        crest[sub]=np.maximum(crest[sub],h*ridge*w)
    lane=x-np.interp(z,[35.,110.,228.,496.,614.],[0.,-1.6,5.,-7.,-11.])
    # At the snowfield's centre there are low pressure folds and gullies,
    # never a paved runway or two straight walls parallel to the motion.
    margin=ramp(abs(lane+4.91*ice),2.,23.+ramp(z,168.,442.)*19.)
    bench=crest*(.078+.922*margin)
    bench+=(1.2+5.1*margin)*(1.12*ice+.507*shear+.23*crag+.56*broad)
    bench+=(.16+.91*margin)*frost
    deposit=np.zeros_like(x)
    slot=np.zeros_like(x)
    for j,(cx,cz,length,dz,width,depth,bend) in enumerate(FRACTURES):
        region=(abs(x-cx)<length)&(abs(z-cz)<length*abs(dz)+length*abs(bend)+6*width)
        t=(x[region]-cx)/length
        edge=(z[region]-cz)-length*t*(dz+t*bend)
        # A distorted crack can close and open along its length. Wind packs
        # the lee lip and rounds the opposite one without repeating a profile.
        line=edge/width-1.11*ice[region]+.42*crag[region]+.79*flank[region]
        line+=.36*broad[region]+.37*shear[region]+.14*np.sin(10.*t+j*1.76)
        widthmod=np.clip(.845+1.23*shear[region]+.52*frost[region]+.574*flank[region],.33,1.53)
        d=line/widthmod
        bridge=.56+.72*flank[region]+.61*crag[region]+.19*np.sin(t*13.+j)+.25*ice[region]
        fade=ramp(abs(t),1.,.49)*ramp(bridge,-.045,.64)*np.clip(bridge+.16,.0,1.09)
        cut=ramp(abs(d),1.12,.21)**.85
        slot[region]=np.maximum(slot[region],cut*depth*fade)
        lip=.134*np.exp(-((line-1.16)/.76)**2)+.078*np.exp(-((line+1.26)/1.27)**2)
        lip+=.024*np.exp(-((line-2.67)/.41)**2)
        deposit[region]+=lip*depth*fade*(1.14+.59*crag[region]+.48*frost[region])
    delta=bench+deposit-slot
    # Leave the opening skyline low. An angular softly tapered cap keeps
    # the sunrise visible at each stop but casts long lateral shadows.
    dist=np.hypot(x,z-35.)
    limit=dist*.036+.386*abs(x)+(.38+.55*ramp(abs(x),35.,98.))*np.maximum(0.,ice)
    for cx,cz in (*PADS,(0.,0.)):
        along=z-cz
        d=np.hypot(x-cx,along)
        edge=abs((x-cx)+.42447*along)
        w=ramp(along,.5,9.)*ramp(edge,.32*d+12.,.062*d+3.5)
        if cz>400.:
            rim=edge-.049*d-2.95
            softcap=np.maximum(0.,rim+np.minimum(4.,.23*rim)*(1.77*ice+.91*crag+shear))
            collar=.27+(.084+.012*ice)*d+softcap*(.418+.175*shear+.207*ice)
            limit=np.minimum(limit,collar+(1.-ramp(along,-35.,6.))*111.)
        else:
            limit=np.minimum(limit,d*.084+.27+(1.-w)*111.)
    original=ground[index]
    gap=np.maximum(.18,limit-original)
    raised=gap*np.tanh(np.maximum(delta,0.)/gap)
    ground[index]=original+mask*(raised+np.minimum(delta,0.))
    return ground

def fragments(scene,ground_at):
    """Short runs of exposed angular ice along active fracture margins.
    Each root ring follows the relief and is embedded below the surface.
    Fine debris is omitted in the blocking mesh.
    """
    g=np.random.default_rng(814625)
    runs=[]
    for j,(cx,cz,span,dz,width,h,bend) in enumerate(FRACTURES):
        for _ in range(int(.061*span)+4):
            t=g.uniform(-.86,.86)
            u=cx+t*span
            w=cz+span*t*(dz+t*bend)+g.choice([-1.,1.])*g.uniform(.66,1.9)*width
            aim=np.arctan(dz+2*t*bend)+g.normal(0.,.21)
            length=g.uniform(.13,.41)*width*(.72+g.random()*.62)
            # Clusters contain one long pressure slab with several smaller
            # eroded shoulders, and occasional gaps filled by windblown snow.
            runs.append((u,w,length,aim))
            for _ in range(int(g.integers(3,10))):
                du,dw=g.normal(0.,2.34),g.normal(0.,1.13)
                runs.append((u+length*(du*np.cos(aim)-dw*np.sin(aim)),
                             w+length*(du*np.sin(aim)+dw*np.cos(aim)),
                             length*g.uniform(.046,.70),aim+g.normal(0.,.46)))
    for i,(cx,cz,h,a,b,theta) in enumerate(SPURS):
        for _ in range(int(h*.36)+4):
            d=g.uniform(-.61,.61)*a
            e=g.uniform(.146,.72)*b*np.sign(-cx)
            t=np.deg2rad(theta)
            u=cx+np.sin(t)*d+np.cos(t)*e
            w=cz+np.cos(t)*d-np.sin(t)*e
            size=np.interp(h,[4,21,65],[1.,2.3,4.6])*g.uniform(.09,.82)
            runs.append((u,w,size,1.57-t+g.normal(0.,.53)))
    x,z,l,a=np.asarray(runs).T
    valid=(protection(x,z)>.81)&(abs(x)>(1.9+l*1.63))
    # Protect low morning light from all four viewing directions.
    for cx,cz in (*PADS,(0.,0.)):
        valid&=(z<cz-2.)|(abs((x-cx)+.42447*(z-cz))>4.+2.3*l+.036*np.maximum(0.,z-cz))
    if scene.low:valid&=l>1.17
    x,z,l,a=[p[valid,None] for p in (x,z,l,a)]
    n=len(x)
    if n==0:return
    m=6 if scene.low else 9
    az=np.arange(m)[None,:]*(np.pi*2/m)+g.uniform(-.24,.24,(n,m))
    u=np.cos(az)*g.uniform(.84,1.19,(n,m))
    w=np.sin(az)*g.uniform(.81,1.14,(n,m))*g.uniform(.35,.85,(n,1))
    # A scarp has one steeper face. A slight tilt preserves wind direction.
    top=g.uniform(.39,.91,(n,1))
    off=g.uniform(-.23,.23,(n,1))
    lean=g.uniform(-.41,.41,(n,1))
    height=l*g.uniform(.27,.96,(n,1))
    wave=g.uniform(-.14,.14,(n,m))-.08*u+.17*w
    if scene.low:
        uu=np.c_[1.11*u,top*u+off,off]
        ww=np.c_[1.21*w,top*w+lean,lean]
        rise=np.c_[np.full_like(u,-1.2),wave+.81,np.ones_like(off)]
    else:
        uu=np.c_[1.16*u,u+.34*off,top*u+off,.78*top*u+off,off]
        ww=np.c_[1.19*w,w+.35*lean,top*w+lean,.68*top*w+lean,lean]
        rise=np.c_[np.full_like(u,-1.2),wave*.71+.224,wave+.704,.62*wave+.861,np.ones_like(off)]
    xx=x+l*(uu*np.cos(a)-ww*np.sin(a))
    zz=z+l*(uu*np.sin(a)+ww*np.cos(a))
    y=ground_at((z,x))
    under=ground_at((zz[:,:m],xx[:,:m]))
    yy=y+height*rise
    yy[:,:m]=np.minimum(under-.057-height*.27,yy[:,:m])
    data=np.stack([xx,yy,zz],axis=2)
    nf=xx.shape[1]
    faces=[]
    for c in range(m):
        d=(c+1)%m
        for k in range(0,nf-1-m,m):
            faces.extend(((k+c,k+c+m,k+d),(k+d,k+c+m,k+d+m)))
        faces.append((nf-1-m+c,nf-1,nf-1-m+d))
    faces=(np.arange(n,dtype='i')[:,None,None]*nf+np.array(faces,'i')[None,:,:]).reshape(-1,3)
    # Tilt the upper normals upward for a rounding of deposited powder;
    # small facets stay visible in the rock and snow shader.
    dirs=np.stack([uu*np.cos(a)-ww*np.sin(a),np.clip(rise+.155,-.15,1.),
                   uu*np.sin(a)+ww*np.cos(a)],axis=-1)
    dirs[:,2*m:,1]*=1.5
    dirs/=np.maximum(1.e-6,np.linalg.norm(dirs,axis=2,keepdims=True))
    kind=np.repeat(np.where(g.random((n,1))<.32,4,2),nf,axis=1)
    scene.add(data.reshape(-1,3),faces,kind.ravel(),normal=dirs.reshape(-1,3))

