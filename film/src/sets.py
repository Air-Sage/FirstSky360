"""Build the six static sets for Metal, and a matching low-resolution Blender blocking model."""
from pathlib import Path
import numpy as np, sys, math, random, time, json, os
from scipy.ndimage import gaussian_filter
from motion import ravine,ravineslope,savanna,ramp
from math import sin,cos,pi
from numpy import sin as S,cos as C
TAU=2*pi
def normalize(a):
    return a/np.maximum(1e-10,np.linalg.norm(a,axis=-1,keepdims=True))
def broadcast(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def noise(x,z,k=0):
    a,b=np.floor(x).astype(np.int32),np.floor(z).astype(np.int32)
    u,v=x-a,z-b; u=u*u*(3-2*u); v=v*v*(3-2*v)
    def pick(i,j):
        return RAND[(i+k*71)&1023,(j+k*283)&1023]
    return ((1-u)*pick(a,b)+u*pick(a+1,b))*(1-v)+((1-u)*pick(a,b+1)+u*pick(a+1,b+1))*v
def fbm(x,z,seed=0,n=6,fall=.51,ridge=0):
    v=0;amp=.55
    for i in range(n):
        u=noise(x,z,seed+i)
        if ridge:u=(1-ridge)*u+ridge*(.52-abs(u))*1.5
        v=v+amp*u;amp*=fall
        x,z=x*1.61+z*1.34+4,z*1.61-x*1.34+9
    return v
RAND=np.random.default_rng(9187).uniform(-1,1,(1024,1024)).astype('f')
def rings(r,n,stretch=2):
    t=np.linspace(-1,1,n)
    return r*np.sign(t)*np.abs(t)**stretch
class Set:
    def __init__(self,which,low=False):
        self.i=which;self.low=low;self.pieces=[];self.idx=[];self.count=0
        random.seed(12457);np.random.seed(4321)
    def add(self,pts,tri,kind,normal=None,uv=None,extra=0):
        pos=np.array(pts,'f').reshape(-1,3);n=len(pos)
        attr=np.zeros((n,10),'f');attr[:,:3]=pos
        if normal is not None:attr[:,3:6]=normal.reshape(-1,3)
        if uv is not None:attr[:,6:8]=np.asarray(uv).reshape(-1,2)
        attr[:,8]=kind
        attr[:,9]=np.broadcast_to(extra,np.shape(pts)[:-1]).reshape(-1)
        self.pieces.append(attr);self.idx.append(np.asarray(tri,dtype=np.int32).reshape(-1,3)+self.count);self.count+=n
    def grid(self,points,kind,uv=None,extra=0,smooth=True):
        a,b=points.shape[:2];idx=np.arange(a*b,dtype='i').reshape(a,b)[:-1,:-1].ravel()
        tri=np.vstack([np.stack((idx,idx+1,idx+b),1),np.stack((idx+b,idx+1,idx+b+1),1)])
        normal=None
        if smooth:
            dr,dc=np.gradient(points,axis=(0,1));normal=normalize(np.cross(dc,dr))
        self.add(points,tri,kind,normal,uv,extra)
    def tube(self,centers,radii,kind,extra=0,n=8,axis=None,stretch=1):
        c=np.asarray(centers,dtype=float);r=np.broadcast_to(radii,len(c))[:,None,None]
        if self.low:n=max(4,n//2)
        d=normalize(np.gradient(c,axis=0))
        if axis is None:
            axis=[1,0,0] if abs(d[len(d)//2,0])<.9 else [0,0,1]
        u=normalize(np.cross(d,axis));v=np.cross(u,d)
        theta=np.linspace(0,TAU,n+1)[None,:,None]
        p=c[:,None,:]+r*(C(theta)*u[:,None,:]+S(theta)*v[:,None,:]*stretch)
        self.grid(p,kind,extra=extra)
    def blob(self,pos,r,kind,extra=0,n=9,k=6,warp=0,spin=0):
        if self.low:n=max(5,n//2);k=max(3,k//2)
        p=np.linspace(.002,pi-.002,k+1)[:,None];a=np.linspace(0,TAU,n+1)[None,:]
        dr=1+warp*(.55*S(a*3+p*4+spin)+.33*C(5*a-2*p)+.48*S(p*5+spin))
        P=broadcast(S(p)*C(a)*dr,C(p)*dr,S(p)*S(a)*dr)*np.array(r)
        if spin:
            X,Z=P[...,0].copy(),P[...,2].copy();P[...,0]=X*cos(spin)+Z*sin(spin);P[...,2]=Z*cos(spin)-X*sin(spin)
        self.grid(P+pos,kind,extra=extra,smooth=warp<.25)
    def torus(self,z,y,r,t,k,extra=0,ns=116,nt=12,x=0,stretch=1):
        a=np.linspace(0,TAU,ns//2+1 if self.low else ns+1)[:,None]
        b=np.linspace(0,TAU,nt//2+1 if self.low else nt+1)[None,:]
        self.grid(broadcast(x+(r+t*C(b))*C(a),y+(r+t*C(b))*S(a),z+t*S(b)*stretch),k,extra=extra)
    def save(self,stream=None):
        if not self.pieces:self.add([(0,-1e6,0),(0,-1e6,1),(1,-1e6,0)],[(0,1,2)],0)
        v=np.concatenate(self.pieces);d=np.concatenate(self.idx)
        area=np.linalg.norm(np.cross(v[d[:,1],:3]-v[d[:,0],:3],v[d[:,2],:3]-v[d[:,0],:3]),axis=1)
        d=d[area>1e-10]
        assert np.isfinite(v).all()
        stem='work/'+('block' if self.low else 'set')+str(self.i)
        if self.low:np.savez_compressed(stem+'.npz',v=v[:,:3],tri=d,mat=v[d[:,0],8].astype('i'))
        elif stream is not None:
            import struct
            assert not self.low and v.dtype==np.float32 and d.dtype==np.int32
            stream.write(struct.pack('<QQ',v.nbytes,d.nbytes))
            for arr in v,d:stream.write(memoryview(np.ascontiguousarray(arr)).cast('B'))
            stream.flush()
        else:
            v.tofile(stem+'.vtx.new')
            d.tofile(stem+'.idx.new')
            os.replace(stem+'.vtx.new',stem+'.vtx')
            os.replace(stem+'.idx.new',stem+'.idx')
        print(stem,len(v),'v',len(d),'tri',round((40*len(v)+12*len(d))/1e6,1),'MB',flush=True)
def erratic(s,x,y,z,sx,sy,sz,seed):
    # Rock strata, irregular fractured slopes, lower snow line around the base.
    n,m=(7,12) if s.low else ((17,33) if sx<1.99 else (12,24))
    # Sill rocks fill the outside of the lenses while walking. Resolve
    # their windward surfaces and avoid facets on the snow-laden crowns.
    close=not s.low and abs(x)<15.5 and -5.<z<39.
    if close:n,m=((46,88) if sx>.61 else (29,56))
    a=np.linspace(-.82,1.563,n+1)[:,None];b=np.linspace(0,TAU,m+1)[None,:]
    X=C(a)*C(b);Z=C(a)*S(b);Y=S(a)+0.*X
    rough=fbm(1.76*X+.5*Y,1.56*Z+.8*Y,seed+11,4,.59,.51)
    off=(.076*S(2*X+Y*4+seed)+.139*C(3.5*Z+seed*.47))*(1.26-Y)*.62
    norm=1+rough*.36+off
    Xp=X*sx*norm+.27*Y*sx*S(seed)
    Zp=Z*sz*norm+.19*Y*sz*C(seed)
    Yp=Y*sy*(.775+.32*rough)+.116*sy*(X+Z)+.043*sy*C(Y*24+2.77*X)
    if close:
        detail=fbm(4.4*X+Y*1.94,4.4*Z-1.6*Y,seed+231,4,.48,.57)
        layer=Y+.116*Z+.071*X
        exposure=ramp(Y,.85,.18)
        joint=np.sin(layer*28.+rough*1.39+seed)
        flakes=.0085*np.tanh(joint*2.35)+.056*detail
        extent=(flakes-.02*(1.-np.clip((joint+.93)*5.,0.,1.)))*exposure
        Xp+=sx*X*extent
        Zp+=sz*Z*extent
        Yp+=sy*(.026*detail+.33*extent+.043*ramp(Y,.37,.8))
    pts=broadcast(x+Xp,y+Yp,z+Zp)
    if close:
        pts[-1,:,:]=np.mean(pts[-1,:,:],axis=0)
        # Match the two normals on the 0/2pi meridian.
        s.grid(pts,2,extra=rough,smooth=True)
        normals=s.pieces[-1][:,3:6].reshape(n+1,m+1,3)
        normals[-1,:,:]=[0.,1.,0.]
        normals[:,0]=normals[:,-1]=normalize(normals[:,0]+normals[:,-1])
    else:s.grid(pts,2,extra=rough,smooth=True)
def polar(s):
    # The central snow pass, the three landing points and the impact ridge share a continuous mesh.
    if s.low:
        u=rings(11500,325,3.9)
        v=np.unique(np.r_[np.linspace(-8000,12000,141),np.linspace(-77,761,101),np.linspace(2150,2900,141),np.linspace(2493,2554,51),np.linspace(-10,58,50)])
    else:
        u=np.unique(np.r_[rings(11500,901,4.3),np.linspace(-4,4,69),np.linspace(-.962,.962,84)])
        v=np.unique(np.r_[np.linspace(-10000,13500,355),np.linspace(-502,1427,328),np.linspace(1374,3650,161),np.linspace(-74,80,179),np.linspace(-11,54,231),np.linspace(2234,2875,131),np.linspace(2488,2567,242),np.linspace(2522,2538,129),np.linspace(2527.035,2530.038,143),np.linspace(2524.4,2527.10,67)])
    from v2.foothills import stations,sculpt,fragments
    v=stations(v,s.low)
    X,Z=np.meshgrid(u,v)
    r=np.sqrt(X**2+((Z-2530)*.85)**2)
    def base(X,Z):
        q=fbm(X*.0027,Z*.0021,12,4)
        p=fbm(X*.0021,Z*.0025,23,4)
        A=X+134*p;B=Z+169*q
        f=fbm(A/485,B/520,36,9,.525,.91)
        g=fbm(A/1555,B/1191,32,6,.56,.82)
        h=fbm(X/130,Z/131,49,7,.51,.69)
        mass=125+426*f+621*g+47*h
        mid=32+168*fbm(A/211,B/193,14,7,.54,.84)+20*h
        far=641+996*fbm(A/1347,B/1430,61,8,.54,.93)
        return np.maximum(19+16*h,mass)+np.maximum(mid,0)*.55,far
    M,far=base(X,Z)
    # A notch in the ridge lets the arctic sun rake across both ground positions.
    dist=np.sqrt(X**2+(Z-48)**2)
    out=ramp(np.abs(X)+np.maximum(Z-596,0)*.6+np.maximum(-Z-44,0),45,535)
    out*=ramp(r,72,448)
    high=out*ramp(dist,85,505)*M
    high=np.maximum(high,ramp(np.minimum(dist,r),920,3760)*far)
    passx=np.minimum(abs(X+(Z-25)*.424)+np.maximum(25-Z,0),abs(X+(Z-2530)*.424)+np.maximum(2530-Z,0))
    high*=.36+.57*ramp(passx,56,352)
    # Open the sunward valley. Rock outcrops rise above the hollows on the left and right.
    def viewcut(x,z,off,h):
        r=np.hypot(x,z-off)
        lateral=np.abs(x+.424*(z-off))
        sides=ramp(lateral,25.+.09*r,89.+.54*r)+ramp(off-z,1,190)
        ridge=fbm(x/205,z/230,4,6,.53,.73)
        upper=h+np.maximum(.1,r)*(.046+.054*ridge+(.174+.183*ridge)*np.minimum(sides,1.))
        return upper
    cap0=viewcut(X,Z,27,0)
    cap1=viewcut(X,Z,2529,280)
    high=np.minimum(high*.694,np.minimum(cap0,cap1)*(.95+.17*fbm(X*.022,Z*.022,52,5,.5,.46)))
    high=np.maximum(0.,high)
    # The basin and a broad broken summit.
    peak=280*(1-ramp(r,14,754))
    crest=fbm(X/33,Z/27,8,7,.55,.64)*23+fbm(X/81,Z/67,5,5)*55
    peak+=ramp(r,10,153)*(1-ramp(r,176,480))*crest
    low=fbm(X*.016,Z*.022,44,6,.52,.44)*9+fbm(X*.088,Z*.053,11,6,.55,.4)*2.35
    ground=(high+peak+ramp(r,10,44)*low*ramp(abs(X)+np.maximum(Z-560,0),12,93))
    # The basin is a minimum, not a pedestal underneath another 280 m
    # mountain. Open the foreground to see the actual parallax of the
    # surrounding range and leave the summit notch unobstructed by the DEM.
    aperture=ramp(Z,2457.,2510.)*ramp(r,38.,125.)*ramp(r,3290.,2270.)
    maxground=279.+r*(.043+.012*fbm(X/150.,Z/340.,71,4))+.57*crest-36*ramp(r,33.,164.)
    ground=ground-aperture*np.maximum(.0,ground-maxground)
    smoothlane=(1-ramp(np.abs(X),.92,14))*(1-ramp(Z,600,835))*ramp(Z,-62,-12)
    landing=(1-ramp(r,2,6))
    near=fbm(X*.242,Z*.157,6,6,.55,.44)*.53+fbm(X*.85,Z*.71,14,4,.53)*.103
    ground+=near*(1-.975*np.maximum(smoothlane,landing))
    ground+=.62*ramp(r,1.2,3)*(1-ramp(r,3,6))*(.23+.72*ramp(abs(X),.4,2.5)+.15*fbm(X,Z,32,4))
    ground+=ramp(abs(X),1.,5.)*(1-ramp(np.abs(X),5.,15.))*np.exp(-((Z-24)/21)**2)*(.23+.73*fbm(X*.2,Z*.14,57,5))
    ground+=ramp(-Z,.7,3)*.03
    # A broad natural slope meets the gouge. Preserve the interior profile
    # used by the palms, knees and feet beyond the initial ground strike.
    idx=np.ix_((Z[:,0]>2431.)&(Z[:,0]<2505.),abs(X[0,:])<43.)
    zx,zz=X[idx],Z[idx]
    local=near[idx]
    drift=fbm(zx*.041+zz*.025,zz*.053-zx*.037,433,5,.61,.47)
    bank=abs(zx+.264-.12*(zz-2496.7)+2.23*drift)
    wing=ramp(bank,2.7,17.8)
    fall=ramp(zz,2496.7,2455.)
    taper=ramp(zz,2431.,2465.)*ramp(zz,2504.,2496.77)*ramp(bank,32.5,8.1)
    top=280.+4.79*fall+(.24+.73*wing)*local+(.38+1.71*wing)*drift
    ground[idx]+=taper*(top-ground[idx])
    # F1976.5–2016. Compressed snow with pressure lips, ejecta and
    # asymmetric interrupted ridges. Keep a continuous channel for the head.
    track=ramp(Z,2460.,2491.)*ramp(Z,2530.75,2527.15)
    hit=ramp(Z,2495.5,2497.32)*ramp(Z,2529.82,2527.)
    sX=X-(.34*np.exp(-((Z-2515.)/6.2)**2)-.22*ramp(Z,2503.,2496.5))
    narrow=ramp(abs(sX),6.8,1.42)
    slick=ramp(abs(sX),.63,.21)
    ruffled=fbm(X*.78,Z*.346,22,5,.57,.54)
    cut=abs(sX)+.13*ruffled
    ridge=(.254+.138*np.sin(Z*1.32)+.057*X+.482*ruffled)*np.exp(-((cut-1.12)/.52)**2)
    ridge+=.073*np.exp(-((cut-.658-.22*ruffled)/.196)**2)*(.89+ruffled)
    uneven=.147*near+.055*ruffled
    surface=280.+uneven*(1.-slick*.893)+hit*(ridge-.024*slick)+4.79*ramp(Z,2496.7,2455.)
    ground+=track*narrow*(surface-ground)
    # Banks collect in clumps rather than a straight berm.
    ground+=track*hit*np.exp(-((cut-1.98)/1.13)**2)*(.27+.32*ruffled+.14*np.sin(Z*1.41+X*2.19))
    ground-=track*hit*.058*np.exp(-((Z-2499.)/1.8)**2-(sX/.58)**2)
    from v2.scree import breakage,snowcap
    ground=snowcap(X,Z,ground)
    from v2.basin import earth
    ground=earth(X,Z,ground)
    ground=sculpt(X,Z,ground)
    # Keep the inner landing runway under the metal deck.
    ground-=.06*(1-ramp(Z,0,.84))*(1-ramp(np.abs(X),3.2,4.0))
    from v2.snowpack import plateau, shelf_scale, snowplanes
    plateau(u,v,ground)
    ao=np.clip((gaussian_filter(ground,2.2)-ground)/(.058+np.sqrt(abs(X)+.1)*.18),-.2,.84)
    s.grid(broadcast(X,ground,Z),1,extra=ao)
    if not s.low:
        snowplanes(s.pieces[-1].reshape(len(v),len(u),10))
    from scipy.interpolate import RegularGridInterpolator
    ground_at=RegularGridInterpolator((v,u),ground)
    breakage(s,ground_at)
    fragments(s,ground_at)
    # Snow-covered angular outcrops break up the skyline close to the eye.
    rng=np.random.default_rng(543);rr=rng.uniform
    for i in range(121 if s.low else 515):
        side=random.choice([-1,1])
        if i<32:
            x=side*rr(3.8,10.5);z=rr(-2,7);r0=rr(.26,1.56)
        elif i<75:
            x=side*rr(2.1,14.8);z=rr(9,37);r0=rr(.04,.41)
        elif i<118:
            x=side*rr(1.7,8.8);z=rr(2523,2534);r0=rr(.05,.32)
        elif i<350:
            x=side*rr(17,370);z=rr(-54,736);r0=rr(.45,6.5)
        else:
            x=side*rr(22,428);z=rr(2317,2796);r0=rr(1,7.7)
        y=float(ground_at([[z,x]])[0])
        if z>45 and abs(x+.424*(z-28))<18: continue
        erratic(s,x,y-.16*r0,z,r0*rr(.85,1.76),r0*rr(.65,1.41),r0,i)
        scale=shelf_scale(x,z)
        if scale<1.:
            xyz=s.pieces[-1][:,:3]
            foot=np.array([x,y,z])
            xyz[:]=foot+scale*(xyz-foot)
    for i in range(90 if s.low else 450):
        x=rr(-3.4,3.4);z=rr(2526,2533)
        if abs(x)<.49:continue
        y=float(ground_at([[z,x]])[0]);r0=min(.095,.003+rr(0,1)**5*.096)
        s.blob((x,y,z),(r0*1.03,r0*.8,r0*1.2),3,rr(0,1),10,7,.22,i)
    ship(s)
    curved=np.random.default_rng(3069)
    for i in range(235 if s.low else 2260):
        z=curved.uniform(2495.8,2530.65)
        x=curved.choice([-1.,1.])*curved.uniform(.59,2.18)
        x+=.26*math.exp(-((z-2515.)/5.5)**2)
        if abs(x)<.54:continue
        radius=.0032+.145*curved.random()**6
        if i%11==0: radius*=1.58
        h=float(ground_at([[z,x]])[0])
        s.blob((x,h-.22*radius,z),(radius*1.12,.75*radius,1.44*radius),3,curved.random(),8,5,.397,i)
    from v2.glaciers import range_wall
    range_wall(s)
    from impact import add_impact
    add_impact(s)
    from ledge import lip
    lip(s)
def ship(s):
    from hatch import ship as rebuild
    return rebuild(s)

def baobab(s,x,y,z,sz,seed):
    r=np.random.default_rng(seed);uni=r.uniform
    at=np.array([x,y,z])
    trunk=at+sz*np.array([[0,-.5,0],[-.21,1.1,-.13],[-.18,2.19,-.216],[.11,3.21,-.19],[.23,3.53,.21]])
    s.tube(trunk,sz*np.array([.24,.164,.126,.084,.045]),22,.34,n=7)
    for j in range(5):
        a=TAU*j/5+uni(0,.65);q=uni(1.12,2.375)*sz
        branch=at+np.array([cos(a)*q,sz*uni(3.5,4.7),sin(a)*q])
        t0=trunk[2+j%2]
        s.tube([t0,(t0+branch)*.5+[0,-.13*sz,0],branch],sz*np.array([.096,.065,.016]),22,.46,n=5)
        for n in range(1 if s.low else 4):
            b=branch+sz*np.array([uni(-1.2,1.2),uni(-.3,.45),uni(-1.26,1.26)])
            s.blob(b,sz*np.array([uni(.98,2.23),uni(.34,.98),uni(.97,1.86)]),21,uni(.08,.96),n=7,k=4,warp=.34,spin=uni(0,3.2))
def plains(s):
    x=rings(7000,199 if s.low else 610,3.36)
    z=np.unique(np.r_[np.linspace(-6200,8900,98 if s.low else 264),np.linspace(-38,1766,224 if s.low else 741),np.linspace(1610,5970,94 if s.low else 267)])
    X,Z=np.meshgrid(x,z)
    G=savanna(X,Z)
    W=abs(X-19*np.sin(Z*.0057)-.032*Z)
    from v2.grassland import approach
    M,summit=approach(X,Z)
    H=G+.65*M*(127+203*fbm(X*.0021,Z*.0027,5,8,.56,.72)+124*fbm(X*.0059,Z*.0054,33,6,.53,.81))
    flank=np.hypot(.81*(X+1700),Z+2700)+347*fbm(X*.0019,Z*.0026,54,6,.53)
    H+=ramp(flank,2340,553)*(486+644*fbm(X*.0039,Z*.0031,86,8,.53,.84))
    H+=.2*fbm(X,Z,65,4)+summit
    s.grid(broadcast(X,H,Z),20,extra=M)
    from prairie import populate
    populate(s,x,z,H)
def shore(s):
    from coast import shore as populate
    populate(s)
def canyon(s):
    from ravine import canyon as sculpt
    sculpt(s)
def clouds(s):
    if not s.low:return
    for i in range(69):
        x=random.uniform(-3500,3500);z=random.uniform(-3500,3500)
        if abs(x)<400:continue
        s.blob([x,random.uniform(1100,1900),z],[460,530,353],40,.7,14,8,.18,i)
def orbit(s):
    if s.low:s.blob([0,-6371000,0],[6371000]*3,41,.7,172,102)
if __name__=='__main__':
    for which in map(int,sys.argv[1:] or range(6)):
        for low in (True,False):
            s=Set(which,low)
            [polar,plains,shore,canyon,clouds,orbit][which](s)
            s.save();del s

