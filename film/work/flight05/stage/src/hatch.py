"""Buried scout ship, polar set. The animated two-part door stays in Actor.
Dimensions are metres. The hatch center (0,1.72,0) and the clear deck are fixed.
Materials 10..15 use metalwork(), including the snow in contact with the hull.
"""
import numpy as np
from numpy import sin, cos, pi
from sets import broadcast as xyz, normalize, fbm, ramp

Y = 1.72
FULL = 2*pi
def span(start,stop,n):
    return np.linspace(start,stop,n)

def socket(x,y):
    # Gimbals sunk into the asymmetrical side recesses.
    sx=(np.abs(x)-7.42-.14*y)/3.18
    return np.hypot(sx,(y-.56-.075*np.abs(x-1.4))/2.74)

def plating(x,y):
    r=np.hypot(x,y-Y)
    sweep=.0026*np.abs(x)**2.45+.0126*np.maximum(0.,y-3.)**2
    z=.162-sweep-.07*ramp(r,3.22,4.27)-1.84*np.maximum(y-5.3,0.)**1.12
    z+=.241*np.exp(-((r-3.611)/.311)**2)
    z-=.083*np.exp(-((r-3.993)/.071)**2)
    z+=.31*np.exp(-((socket(x,y)-1.07)/.157)**2)
    z-=1.98*ramp(socket(x,y),1.044,.913)
    z+=.083*cos(3.*np.arctan2(x,y+3.))*ramp(r,4.,9.)
    # The animated leaves retract on the inner side of the skin. Keep the
    # pod cutouts behind their own shallow cover plates throughout the stroke.
    pocket=np.hypot(np.maximum(0.,np.abs(x)-3.466),y-Y)
    hood=.141+.094*cos(.86*y+2.1*x)+.035*sin(x*3.41)-.008*pocket
    hood=np.maximum(.088,hood)
    z+=(np.maximum(hood,z)-z)*ramp(pocket,4.36,3.62)
    return z

def rib(s,x,y,half,depth,offset=0.,m=12,aux=.6):
    """A stepped cross section conformed to the local shell."""
    x,y=np.broadcast_arrays(x,y)
    t=normalize(np.stack([np.gradient(x),np.gradient(y)],-1))
    a=np.array([-1.,-.87,-.67,-.59,.36,.66,.93,1.])
    h=np.array([-.26,.55,.62,.97,1.,.95,.3,-.17])
    w=np.broadcast_to(half,x.shape)[:,None]
    X=x[:,None]+t[:,1,None]*a*w
    Q=y[:,None]-t[:,0,None]*a*w
    Q=np.minimum(5.48,Q)+1.33*np.tanh(np.maximum(0.,Q-5.48)/1.33)
    Z=plating(X,Q)+offset+np.broadcast_to(depth,x.shape)[:,None]*h
    points=xyz(X,Q,Z)
    s.grid(points,m,extra=aux)
    return points

def bearing(s,x,y,z,r,low):
    # A black annular recess with stepped bright bearing land and a locked center.
    a=span(0.,FULL,13 if low else 39)[:,None]
    profile=np.array([(1.08,-.92),(1.06,.09),(.946,.21),(.891,.212),
                      (.87,.04),(.71,.02),(.64,.067),(.63,.322),(.489,.39),
                      (.42,.276),(.28,.241),(.231,.418),(.159,.524),(.0,.548)])
    q=profile[:,0]*r
    s.grid(xyz(x+q*cos(a),y+q*sin(a),z+r*profile[:,1]),12,extra=.086)
    if not low:
        for k,w,off in [(.957,.046,.195),(.58,.031,.34),(.27,.039,.282)]:
            s.torus(z+off*r,y,r*k,r*w,13,.48,ns=31,nt=6,x=x)

def pod(s,side):
    # The starboard pressure canister has rolled in its cradle. The other
    # retains the three circumferential compression seals visible in frame 0.
    low=s.low
    cx=side*(7.33 if side<0 else 7.69)
    cy=1.161 if side<0 else .884
    reach=-1.067 if side<0 else -1.281
    t=.055 if side<0 else -1.171
    def loc(u,v):
        x=2.33*cos(v)*cos(u)
        y=2.054*sin(v)
        z=2.10*cos(v)*sin(u)
        return xyz(cx+x*cos(t)-y*sin(t),cy+x*sin(t)+y*cos(t),reach+z)
    u=span(0.,FULL,37 if low else 101)[:,None]
    v=span(-pi*.5,pi*.5,17 if low else 44)[None,:]
    s.grid(loc(u,v),10,extra=2.)
    for v0,width,m in [(.212,.047,12),(.282,.026,13),(.318,.031,12),(.954,.018,13)]:
        line=loc(u[:,0],np.full(len(u),v0))
        s.tube(line,width,m,.84,7,[0,1,0])
    if low:return
    x=cx-side*1.72
    for j in range(3 if side>0 else 1):
        bearing(s,x+j*.15,1.78-j*.42,.38,.206,False)
    # Recessed pump tubes disappear behind the canopy.
    for j in range(4):
        p=span(0.,1.,48)
        x=side*(8.58+4.26*p+.41*j)
        y=1.024+2.16*sin(p*2.74)+.209*j
        z=-1.27+.883*sin(p*2.98)-.118*j
        s.tube(xyz(x,y,z),.177 if j==0 else .087,12,.17,9,[0,0,1])

def facade(s):
    low=s.low
    a=span(0.,FULL,143 if low else 453)[:,None]
    count=51 if low else 153
    r=np.unique(np.r_[span(3.317,4.28,count//3),span(4.28,10.2,count)])[None,:]
    x=r*sin(a)*(1.+1.07*ramp(r,3.92,9.81))
    y=Y+r*cos(a)
    y=np.minimum(5.48,y)+1.39*np.tanh(np.maximum(0.,y-5.48)/1.39)
    z=plating(x,y)
    s.grid(xyz(x,y,z),10,extra=1.)
    # Return the sides and pressure wall into the ice. No exposed back face.
    back=span(0.,1.,9)[None,:]
    s.grid(xyz(x[:,-1:]*(1.-.41*back),y[:,-1:]*(1.-.052*back),
               z[:,-1:]-(24.+z[:,-1:])*back),10,extra=.1)
    # Rounded land of the port and the undercut shoulder.
    for r,z,w,m,aux in [(3.383,.224,.121,12,.88),(3.528,.328,.064,13,.48),
                        (3.763,.248,.109,12,.51),(3.918,.144,.032,13,.62)]:
        s.torus(z,Y,r,w,m,aux,ns=166,nt=9,stretch=1.46)
    for side in [-1,1]:
        pod(s,side)
        u=span(0.,1.,44 if low else 118)
        # The cheek supports spring up from the sill, then slide over the pods.
        x=side*(4.048+.426*u+7.41*u**2.75)
        y=-.45+4.39*sin(u*1.709)
        w=.14+.263*sin(u*pi)**2+.16*u
        lip=rib(s,x,y,w,.21+.08*u,-.012,12,.86)
        if not low:
            rng=np.random.default_rng(422+side)
            j=rng.choice(np.flatnonzero((abs(x)>4.37)&(abs(x)<9.72)),55,False)
            edge=6 if side>0 else 1
            rime(s,*lip[j,edge].T,.072+.28*rng.random(len(j))**2,133+side)
        rib(s,x+.162*side,y-.236,w*.32,.099,.041,13,.48)
        rib(s,x-.093*side,y+.279,w*.25,.081,.012,12,.72)
        x=side*(4.04-.06*sin(2.74*u)+2.32*u**2.17)
        y=.014+6.89*u
        rib(s,x,y,.043+.098*sin(pi*u),.061,.012,12,.54)
        if low:continue
        # Deep service channels carved in the two wings of the glacis.
        for j in range(4):
            x=side*(6.12+1.11*j-.80*sin(4.*u+.84)+.28*u)
            y=3.684+4.91*u+.72*j
            rib(s,x,y,.086+.071*sin(pi*u),.081,.003,12,.29)
            rib(s,x+.11*side,y,.023,.058,.008,13,.49)
        t=span(0.,1.,49)
        if side>0:
            rail=side*(4.695+1.80*t+1.21*t*t)
            yy=2.63+3.57*t
            rib(s,rail+.28,yy,.110,.156,.04,12,.46)
            for j,(bx,by,rad) in enumerate([(4.91,3.19,.343),(4.44,3.93,.307),(3.81,4.51,.288)]):
                bearing(s,bx,by,plating(bx,by)+.119,rad,False)
        else:
            for j in range(4):
                bx=side*(4.86+.277*j);by=3.57+.295*j
                bearing(s,bx,by,plating(bx,by)+.042,.095,False)
        for j in range(5):
            r=3.867+.15*j+.25*t
            a=side*(.18+j*.064+.621*t)
            rib(s,r*sin(a),Y+r*cos(a),.02+.027*sin(pi*t),.046,.006,12,.42)

def liner_radius(a,z):
    r=3.32+.933*ramp(z,-.54,-7.9)-.89*ramp(z,-10.5,-17.2)
    return r+.133*cos(4.*a+.17*z)*ramp(z,-1.05,-7.)+.091*sin(3*a)*ramp(z,-1.15,-3.83)

def cabin(s):
    low=s.low
    a=span(0.,FULL,75 if low else 173)[:,None]
    z=span(-18.18,.214,19 if low else 94)[None,:]
    r=liner_radius(a,z)
    s.grid(xyz(r*sin(a),Y+r*cos(a),z),11,extra=.12)
    # The door pockets clear the animated leaves. All inward ribs stop short.
    for j,(z0,h,w) in enumerate([(-.33,.106,.089),(-1.03,.35,.32),(-3.67,.27,.237),
                                (-5.16,.19,.11),(-8.66,.54,.367),(-12.07,.28,.187),(-16.7,.27,.32)]):
        cross=np.array([(-1.,-.06),(-.96,.47),(-.78,.73),(-.71,.996),
                        (-.32,1.0),(-.28,.92),(.55,.88),(.81,.7),(1.,-.04)])
        z=z0+w*cross[:,0]+.48*w*cos(2.*a+.12*j)
        rr=liner_radius(a,z)-h*cross[:,1]
        s.grid(xyz(rr*sin(a),Y+rr*cos(a),z),12,extra=.63)
        if low:continue
        for u,k,rad,m in [(-.46,1.00,.024,13),(.18,.904,.018,14),(.628,.88,.014,13)]:
            z=z0+w*u+.48*w*cos(2.*a[:,0]+.12*j)
            rr=liner_radius(a[:,0],z)-h*k
            s.tube(xyz(rr*sin(a[:,0]),Y+rr*cos(a[:,0]),z),rad,m,.136,6,[0,0,1])
    if not low:
        # Long sinuous vaulted panels pinched between the transverse frames.
        for side in [-1,1]:
            for j in range(16):
                h=span(0.,1.,68)[:,None]
                t=side*(.087+.126*j+.054*sin(h*5.3+j*.24))
                z=-.12-17.94*h
                v=np.array([-1.,-.86,-.69,-.54,.49,.72,.89,1.])
                width=.045*(.47+.53*sin(h*pi))
                u=t+v*width
                lift=np.array([-.011,.037,.066,.092,.092,.067,.04,-.011])*ramp(h,.0,.04)
                rr=liner_radius(u,z)-lift*(1.26+.29*cos(9.4*h+j))
                s.grid(xyz(rr*sin(u),Y+rr*cos(u),z),12,extra=.36 if j%3 else .61)
                if j in (3,9,13):
                    line=xyz(rr[:,4]*sin(u[:,4]),Y+rr[:,4]*cos(u[:,4]),z[:,0])
                    s.tube(line,.016,14,.271 if j==13 else .141,6,[0,1,0])
        for side in [-1,1]:
            for j in range(7):
                t=span(0.,1.,47)
                z=-.43-(3.1+.171*j)*t
                u=side*(1.86-.013*j-1.33*t+.112*j*sin(t*pi))
                rr=liner_radius(u,z)-.36*sin(pi*t)+.102*(1.-ramp(t,.0,.095))
                s.tube(xyz(rr*sin(u),Y+rr*cos(u),z),.096 if j==0 else .054,
                       13 if j in (2,6) else 12,.71,8,[0,0,1])
    # Sealed aft bulkhead. Concentric gaskets and ribs are dimensioned
    # in metres, independent of the front door's changing light.
    q=span(0.,3.71,26 if low else 57)[None,:]
    wall=-18.3+.34*ramp(q,1.53,3.45)+.089*cos(11*a+2*q)*ramp(q,.0,1.64)
    s.grid(xyz(q*sin(a),Y+q*cos(a),wall),14,extra=2.4)
    if not low:
        for side in [-1,1]:
            for j in range(7):
                t=span(.0,1.,38)
                h=-1.64+4.92*t
                x=side*(2.67-.16*j-.63*t+.1*j*sin(t*pi)-1.19*t**3)
                z=-17.881+.009*j+.18*sin(t*2.9)
                s.tube(xyz(x,Y+h,z),.084*(.13+sin(t*pi)),12,.49,7,[0,0,1])
        for rr,rad,kind,reflect in [(.338,.047,12,.63),(.44,.016,13,.67),(.54,.041,12,.62),
                (1.327,.023,13,.63),(1.382,.03,12,.4),(2.287,.073,12,.41),(2.54,.011,14,.164)]:
            s.torus(-17.921,Y,rr,rad,kind,reflect,ns=132,nt=8)
        for i in range(33):
            t=span(0.,1.,47)
            r=.53+2.185*t
            u=(i+.163)*2.*pi/33+.3*sin(t*pi)+.047*sin(5.7*t)
            z=-17.941+.024*cos(3.31*t)
            s.tube(xyz(r*sin(u),Y+r*cos(u),z),(.009+.029*sin(pi*t)**2),12,.51,7,[0,0,1])
        for rad in [2.96,3.144]:
            s.torus(-17.71,Y,rad,.091,12,.627,ns=101,nt=11)
    # The exterior sill sits just proud of the snow and preserves the foot path.
    z=span(-19.,.955,27)[:,None]
    x=span(-4.18,4.18,41)[None,:]
    s.grid(xyz(x,.021+.018*ramp(abs(x),1.52,2.32),z),15,extra=.54)
    for sign in (-1,1):
        for pos,w,m,h in [(1.64,.015,14,.21),(1.678,.041,12,.56),(2.33,.009,14,.49),
                          (2.4,.124,12,.42),(2.701,.173,13,.29)]:
            z=span(-18.,.44,37)
            x=sign*pos*(1.+.097*(1.-cos(.671*z)))
            s.tube(xyz(x,.036,z),w,m,h,n=8,axis=[0,1,0])
        if not low:
            for z in np.arange(-17.,0.,1.453):
                x=sign*span(0.,2.23,33)
                s.tube(xyz(x,.021,z+.182*x*x),.008,13,.51,6,[0,1,0])

def shelf(x,u):
    # The drift continues behind the vessel and joins the polar ground.
    # Its undercut leaves a real recess above the pressure-lock, not a card.
    hi=fbm(x/6.1,u*14.,21,4,.49,.57)
    g=fbm(x/1.53,u*47.,29,4,.54,.71)
    ledge=fbm(x/18.7,u*4.8,91,5,.49,.76)
    carve=ramp(abs(x-.63),7.5,16.5)
    front=2.03+4.41*carve+.54*hi+1.63*ledge
    z=np.interp(u,[0.,.11,.21,.28,.46,.67,.84,1.],[-6.,-1.03,.03,-.83,-7.,-19.,-44.,-69.])
    z=z+front+.71*hi+.27*g
    shoulder=5.69+.73*hi+.51*g+.47*ledge
    base=(shoulder+.72*ramp(u,.133,0.))*(1.-carve)-1.74*carve
    base*=1.-ramp(u,.19,.37)
    uplift=np.interp(u,[0.,.11,.21,.28,.37,.49,.67,.84,1.],
                     [-.36,.0,.48,5.28,11.47,13.94,14.44,7.16,-6.41])
    broken=(4.13*ledge+2.46*hi+1.06*g+2.49*sin(.113*x+u*7.1))*ramp(u,.14,.55)
    ridge=fbm((x-.56*u)/5.,u*17.,193,5,.54,.77)
    spine=fbm(x/17.,u*7.4,121,4,.46,.69)
    z+=(1.81*ridge+3.75*spine)*ramp(u,.193,.315)
    y=base+uplift+broken+(2.71*spine+1.62*ridge)*ramp(u,.21,.358)
    y-=(5.8+2.95*sin(x*.154+.7))*ramp(abs(x),13.,38.)*ramp(u,.269,.54)
    y+=ramp(-x,5.,37.)*2.91*ramp(u,.22,.5)

    y=y-(y+4.)*ramp(abs(x),32.,62.)
    return xyz(x,y,z)

def rime(s,x,y,z,extent,seed=992):
    rng=np.random.default_rng(seed)
    n=len(x)
    if not n:return
    theta=np.linspace(0.,FULL,7)[None,None,:]
    t=np.array([0.,.17,.42,.66,1.])[None,:,None]
    extent=extent[:,None,None]
    radius=(.013+.097*extent)*np.array([1.6,.94,.67,.39,.017])[None,:,None]
    radius=radius*rng.uniform(.82,1.12,(n,5,6+1))
    radius[:,:,-1]=radius[:,:,0]
    bend=t*extent*rng.uniform(-.087,.076,(n,1,1))
    X=x[:,None,None]+radius*cos(theta)+bend
    Z=z[:,None,None]+radius*sin(theta)-.064*t*extent
    Y=y[:,None,None]+.088*extent-extent*t
    pts=xyz(X,Y,Z)
    idx=np.arange(n*35).reshape(n,5,7)[:,:-1,:-1].ravel()
    tr=np.stack([np.stack([idx,idx+1,idx+7],1),np.stack([idx+1,idx+8,idx+7],1)],1)
    s.add(pts,tr,10,extra=12.)

def snowpack(s):
    low=s.low
    rng=np.random.default_rng(94842)
    x=np.unique(np.r_[span(-62.,62.,89 if low else 253),
                      span(-17.,17.,75 if low else 253)])
    u=np.unique(np.r_[span(.0,.37,24 if low else 79),span(.37,1.,35 if low else 85)])
    roof=shelf(x[None,:],u[:,None])
    s.grid(roof,10,extra=10.)
    if not low:
        # Every fringe starts on a vertex of the actual overhang.
        j=np.flatnonzero((abs(x)<12.7)&(abs(x)>.73))
        j=rng.choice(j,123,False)
        i=rng.integers(20,37,len(j))
        start=roof[i,j]
        rime(s,*start.T,.056+rng.random(len(j))**2*.544)
    for side in [-1,1]:
        x=side*span(2.56,22.,28 if low else 179)[None,:]
        z=span(-4.,10.2,24 if low else 130)[:,None]
        ridge=fbm(x/2.12,z/1.45,53,5,.53,.67)
        wind=fbm(x/5.1,z/3.17,44,4,.52,.56)
        rise=np.exp(-((z-.72)/3.7)**2)
        belly=1.24+.64*wind+1.17*ridge+.44*sin(.79*x+.27*z)
        fall=ramp(abs(x),2.63,5.31)*ramp(abs(x),22.,14.)
        y=-.42+fall*rise*(belly+1.12*ramp(abs(x),8.7,13.3))
        y+=fall*(.568+.34*wind+.39*ridge)*ramp(z,9.,3.)*ramp(z,-3.,1.2)
        if side<0:
            y-=.643*np.exp(-((x+7.)/3.5)**2)*rise
        s.grid(xyz(x,y,z),10,extra=10.)
        # Talus and wind-deposited skirts anchor the overhang to the basin.
        x=side*span(9.42,62.,34 if low else 139)[None,:]
        z=span(-9.,19.,17 if low else 57)[:,None]
        erode=fbm(x/3.83,z/2.7,204,5,.58,.68)
        ridge=fbm(x/13.1,z/4.83,97,4,.52,.64)
        runout=np.exp(-((z-1.46-.36*ridge)/6.91)**2)
        shoulder=ramp(abs(x),9.43,17.8)*ramp(abs(x),56.8,31.)
        y=-.59+runout*shoulder*(4.07+2.23*ridge+1.86*erode)
        s.grid(xyz(x,y,z),10,extra=10.7)


    # A wind-loaded bank laps over the angular blocks at the far side of
    # the step. The drift fades below the original ice at its perimeter.
    x=span(1.79,7.68,21 if low else 129)[None,:]
    z=span(3.79,10.92,25 if low else 141)[:,None]
    band=fbm(x/.562,z/.448,305,5,.51,.71)
    frost=fbm(x/.221,z/.184,99,3,.51,.63)
    r=np.hypot((x-4.03+.16*(z-6.71))/1.98,(z-6.71)/1.74)
    snow=1.135*np.exp(-.369*r*r)
    y=snow+.134*band+.067*frost-.143-.63*ramp(r,1.21,2.17)
    y-=.81*ramp(x,2.66,1.861)
    s.grid(xyz(x,y,z),10,extra=10.34)


def ship(s):
    facade(s)
    cabin(s)
    snowpack(s)
