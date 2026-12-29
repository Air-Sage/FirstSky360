"""Pose-space sculpture attached to the undeformed tissue, millimetres."""
import numpy as np
from compliance import contact

def sm(a,b,x):
    k=np.clip((x-a)/(b-a),0.,1.);return k*k*(3.-2.*k)
def ga(x,r):return np.exp(-(x/r)**2)
def prepare(h,centres,lengths):
    n=len(h.rest)
    x,y,z=h.rest.T
    dorsal=sm(.3,11.,y);pad=sm(-.6,-12.,y)
    thumb=h.thumb
    steady=np.zeros(n)
    tight=np.zeros(n)
    flex=np.zeros(n)
    breadth=np.zeros(n)
    vessels=np.zeros(n)
    crease=np.zeros(n)
    inflame=np.zeros(n)
    # Shape the dorsal arch. The heads of the metacarpals project while
    # the lumbricals and extensor mechanism give the space between them depth.
    for j,(centre,lens) in enumerate(zip(centres,lengths)):
        xx,yy,zz=centre
        # Fan trajectories converge at the carpal bones.
        t=sm(5.,zz+10.,z)
        u0=(xx*(.655+.345*t)+1.8*(1.-t))
        u=x-u0
        a=z-zz
        f=sm(yy+1.8,yy+9.1,y)*sm(-35.,-18.,a)
        width=[8.3,8.15,7.9,7.15][j]
        crown=f*ga(u,width)*ga(a+1.35,10.65)
        shaft=f*ga(u,width*1.07)*ga(a-14.,14.)
        tendon=ga(u+.71*np.sin(z*.13+j),3.25)*ga(a+29.,25.)*dorsal
        soft=ga(u,6.65)*ga(a+31.,26.)*dorsal
        # intermetacarpal spaces are much more visible in flexion
        channel=ga(np.abs(u)-11.1,4.5)*ga(a+3,14.)*dorsal
        extra=ga(u,10.2)*ga(a+13.,9.)*dorsal
        steady+=1.03*crown+.29*shaft-.38*channel+.68*tendon+.16*soft
        tight+=[3.45,4.55,3.7,3.14][j]*crown+.88*shaft-.74*channel+.57*tendon-.52*extra
        inflame+=.14*ga(a+3.,11.2)*ga(u,7.8)*dorsal
        # Separate, rounded digital pads and the fine oblique creases on
        # both faces of the mobile joints. No grooves run along the finger.
        u=x-xx
        here=(h.digit2==j).astype(float)
        bed=(1.-h.nail)
        root=sm(-5.,17.,a)*here
        volar=sm(yy-1.,yy-8.,y)*root
        face=sm(yy+1.2,yy+7.,y)*root
        s=a-lens[0]
        t=s-lens[1]
        q=.024*u*u+.035*u
        motion=(.26*ga(s,4.1)+.21*ga(t,3.9))
        breadth+=root*(.88*ga(s+12.,14.)+.32*ga(t+11.,11.)+.36*ga(t-8.,8.)+motion)
        steady+=.55*face*ga(s,6.5)+.32*face*ga(t,5.6)+.30*volar*ga(s+16.,11.0)
        p1=ga(s+q+1.3,1.)+.8*ga(s+q-2.,1.1)+.38*ga(s+q-4.,.89)
        p2=ga(t+q+.9,.85)+.51*ga(t+q+3.,.82)
        fold1=ga(s-q-.2,1.39)+.68*ga(s-q+3.,1.05)
        fold2=ga(t-q-.2,1.24)
        dr=(p1+ p2*.91)*face*ga(u,7.5)
        pr=(fold1+fold2)*volar*ga(u,7.91)
        steady-=.23*dr+.24*pr
        flex+=.155*dr-.25*pr
        crease+=.53*dr+.74*pr
        inflame+=.13*face*(ga(s,8.)+.93*ga(t,6.6))
        # Finger pads are fuller at the tip than at the base of the nail.
        steady+=.41*(
            .74*ga(s+15.,11.)+.82*ga(t+12.,9.)+ga(t-13.,6.9))*volar
        steady+=.49*ga(a+10.,11.2)*ga(x-xx,10.7)*pad
        shaft=ga(a-17.,14.)*ga(u,9.4)*face
        tight+=.69*shaft
    # Thenar pad, hypothenar cushion, radial hollow above the thumb.
    palm=pad*sm(7.,24.,z)*sm(98.,69.,z)
    thenar=ga(x+27.-.189*(z-24.),13.65)*ga(z-32.,25.)*pad
    ulnar=ga(x-27.-.037*z,12.1)*ga(z-37.,25.3)*pad
    centre=ga(x-3.,13.4)*ga(z-47.,25.1)*pad
    web=ga(x+28.+.221*(z-29.),12.4)*ga(z-45.,21.)*dorsal
    radial=ga(x+26.3+.25*(z-16.),6.3)*ga(z-28.,12.)*dorsal
    styloid=ga(x-25.9-.16*z,7.84)*ga(z-13.,11.)*sm(-4,9,y)
    valley=ga(x-14.68,8.1)*ga(z-27.,17.)*dorsal
    steady+=1.49*thenar+1.46*ulnar-1.34*centre+1.32*web-.93*radial+1.16*styloid-.64*valley
    tight+=.62*thenar+.74*ulnar+.31*centre+.92*web-.31*radial
    inflame+=.145*thenar+.1*ulnar
    crease+=palm*(.66*ga(z-67.+.18*x+.004*x*x,1.06)+.75*ga(z-54.6+.32*x-.0013*x*x,1.15)*sm(-25.,-12.,x)*sm(34.,18.,x)
               +.73*ga(x+3.+.013*(z-29.)**2,1.24)*sm(73.,56.,z))
    steady-=.49*crease
    # Carpal ridges are subtle and independent from the metacarpal rays.
    for i in range(3):
        cable=ga(x-(-11.8+i*11.5+.15*z+2.*np.sin(.087*z+i)),1.8)*ga(z-23.,22.)*dorsal
        vessels+=.21*cable
    # Three shallow, irregular subcutaneous bands over the metacarpal
    # surface. They connect through a short bifurcation and taper far
    # before the joint surfaces. Position is shared by all skin shaders.
    ax=-9.2+.186*z+2.35*np.sin(.096*z+.29)+.75*np.sin(.25*z+.17)
    a=ga(x-ax,2.47)*ga(z-39.,29.5)
    b=ga(x-ax+.84*(z-37.)-1.27*np.sin(.18*(z-37.)),2.25)*ga(z-53.,18.)*sm(31.,43.,z)
    c=ga(x-11.6-.163*z+2.28*np.sin(.113*z+.29),2.61)*ga(z-37.,26.)
    field=(a+.93*b+.67*c)*sm(1.8,11.6,y)
    steady+=.47*vessels+.524*field
    tight+=.145*field
    vessels+=.28*field
    # The muscle off the radial side of the index is wider than its shaft.
    # Blend into the back of the first web and hollow under the tendon.
    radial=ga(x+32.-.09*(z-48.),8.7)*ga(z-51.,18.)*dorsal
    dip=ga(x+20.-.09*(z-48.),5.87)*ga(z-57.,16.)*dorsal
    steady+=.79*radial-.41*dip
    tight+=.647*radial-.32*dip
    # Dorsal and volar pads of thumb along the saddle, plus a crease at IP.
    thumbArc=(x+65.)*(-.406)+(z-77.)*.911-(y+18.)*.08
    nailSurface=np.clip(h.edge/3.,0.,1.)
    fold=ga(thumbArc,1.3)+.54*ga(thumbArc+3.1,.9)
    crease+=.64*fold*thumb
    steady+=thumb*(.58*ga(thumbArc,5.8)-.34*fold+.7*ga(thumbArc+13.,7.5))
    # Raised, convex plate. Recess at the eponychium rather than a painted border.
    steady+=.34*sm(-.95,1.25,h.edge)+.11*nailSurface-.24*ga(h.edge+1.18,.61)
    crease+=.39*ga(h.edge+1.16,.83)
    # Preserve the width of the hand where it meets the garment.
    h.static=steady
    h.grip=tight
    h.joint_fold=flex
    h.thickness=breadth
    h.fold=np.clip(crease,0.,1.)
    h.warm=np.clip(h.warm+inflame-.075*vessels,0.,1.)
    h.knuckles=centres
    h.arch=sm(27,53,z)*sm(106,83,z)*dorsal
    h.gap=sm(51,81,z)*sm(119,88,z)
    # Build skin fields with continuous values through the webs.
    for name in ['static','grip','thickness']:
        v=getattr(h,name)
        setattr(h,name,.82*v+.18*(h.avg2@v))
def deform(h,p,c,s,normals,opposition):
    x,y,z=h.rest.T
    dorsal=sm(0.,9.,y)
    n=normals(p,h.t2)
    w=(h.static+c*h.joint_fold+(c**.86)*h.grip)
    # Preserve the width on both sides of an elevated knuckle.
    w+=h.thickness*(.7+.48*c-.65*np.abs(n[:,0])**2)
    w*=1.-sm(15.,24.,x)*sm(57.,65.,z)*sm(89.,77.,z)*sm(2.,-9.,y)*sm(.6,.89,c)
    # Fullness displaced by flexion is redistributed to the sides and
    # extensor-facing skin of the proximal phalanges, away from each hinge.
    distal=sm(95.,113.,z)*sm(158.,135.,z)
    flank=np.abs(n[:,0])
    bulge=flank*(.47+.63*ga(z-126.,13.))+.593*sm(2.,8.,y)
    w+=distal*bulge*sm(.67,1.,c)*(1.-h.nail)
    # Paraxial pads close the contact at the proximal phalanges.
    # Widen the facing sides preferentially. The little finger retains
    # a rounded outer profile as the metacarpal arch cups.
    root=sm(84.,98.,z)*sm(131.,113.,z)
    side=sm(-.36,-.84,n[:,0])*sm(17.,27.,x)
    inside=sm(-44.,-31.,x)*sm(33.,22.,x)
    w+=(.91*inside+1.24*side)*flank**2*root*sm(.48,.96,c)
    v=p+n*w[:,None]
    # Slightly fuller digital pads pressed against the adjacent digit.
    idx=h.digit2
    w=sm(-6,-37,z)
    taper=np.sqrt((v[:,0]/31.0)**2+(v[:,1]/20.75)**2)
    ratio=(.993-.035*w)/np.maximum(taper,.04)
    ratio=np.minimum(1.,ratio)
    cuff=sm(21.,-5.,z)
    v[:,:2]*=(1.+cuff*(ratio-1.))[:,None]
    # Compression of the closed finger pads. The smooth cross-section
    # varies along the knuckle arch. Narrow the gap inside the curled
    # phalanges without changing the finger lengths or shifting the nails.
    if c>.43:
        a=sm(.43,.993,c)
        # On delayed opposition the thumb clears the curled index.
        # Its pad does not compress until it reaches the other fingers.
        active=sm(.58,.994,opposition)
        portion=a+(active-a)*sm(.1,.84,h.thumb)*sm(8.,51.,z)
        xx,yy,zz=v.T
        cy=-21.13-2.83*sm(-4.,15.,xx)-5.9*sm(12.,33.,xx)
        cz=70.52+.68*ga(xx+12.,12.)-2.66*sm(-4.,16.,xx)-5.08*sm(11.,34.,xx)
        radial=np.stack([yy-cy,zz-cz],1)
        r2=(radial**2).sum(1)
        # The first web is a thick, mobile wedge. Do not apply
        # the same contraction across it as across the curled finger pads.
        lateral=.45+.55*sm(-53.,-34.,xx)
        dist=portion*lateral*(.775*np.exp(-r2/376.)+.105*np.exp(-r2/814.))
        v[:,1:]-=radial*dist[:,None]
        # The radial contour narrows toward a rounded thenar eminence.
        # Smooth the crest of the web locally and close the gap under the IP.
        t=portion*sm(.12,.7,h.thumb)
        web=ga(yy+19.,17.)*ga(zz-66.,14.)*sm(-25.,-46.,xx)
        v[:,0]+=portion*(.55+.34*web)*4.6*np.logaddexp(0.,(-46.7-xx)/4.6)
        v[:,1]-=portion*(2.6*web)
        v[:,2]+=portion*(-2.2*web)
        mound=ga(x+55.,15.)*ga(z-50.,18.)*ga(y+15.,16.)
        v[:,2]+=t*3.25*mound
        v[:,1]+=t*2.45*mound
        # Two smooth lobes under the thumb. Flow is locked to skin rather
        # than to camera position, so the hand can be inspected in the round.
        band=ga(yy+33.,17.)*ga(zz-47.,17.)*sm(-21.,-45.,xx)
        v[:,1:]-=(portion*.39)[:,None]*band[:,None]*(v[:,1:]-np.array([-33.,47.]))
        k=ga(x+44.,11.)*ga(y-2.5,13.)*ga(z-70.,16.)
        for _ in range(12):
            v+=(portion*.61*k)[:,None]*(h.avg2@v-v)
        # The thenar pad flattens against the distal index segment.
        # Shift compliant tissue into the contact region only when both
        # the saddle and the CMC have reached final opposition.
        pu=sm(.67,.997,opposition)*sm(.69,.997,c)
        bearing=ga(x+53.2,11.)*ga(z-66.3,13.5)*ga(y+15.2,13.)
        heel=ga(x+27.2,14.5)*ga(z-42.3,13.8)*sm(-5.,-19.,y)
        v[:,1]+=pu*(4.21*bearing-4.44*heel)
        v[:,2]+=pu*(6.28*bearing+4.41*heel)
        v[:,0]-=pu*(.75*bearing+2.56*heel)
    # Ease the carpal taper and remove the compression ridge under the cuff.
    radius=np.array([30.5,19.92])
    uv=v[:,:2]
    surface=np.sqrt(((uv/radius)**2).sum(1))
    weight=sm(17.,-16.,z)*sm(-35.,-28.,z)
    v[:,:2]=uv*(1.+weight*(1./np.maximum(surface,.73)-1.))[:,None]
    for _ in range(7):
        v+=(.56*sm(12.,-12.,z))[:,None]*(h.avg2@v-v)
    # Retain soft tissue around the heads of the four metacarpals.
    arch=sm(0.,39.,z)*sm(103.,77.,z)
    v[:,1]+=sm(.48,.99,c)*arch*dorsal*1.85
    if c>.35:
        v=contact(h,v,normals)
    # Soft tissue is close to incompressible. Estimate the signed volume
    # of the sealed surface, then redistribute part of the loss laterally
    # in the folded hand. This bounded shape correction keeps finger length,
    # wrist cross section and knuckle impact location stable.
    g=v[h.t2]
    volume=np.einsum('ij,ij->',np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0]),g[:,0])/6000.
    gain=np.clip(429./volume-1.,-.017,.066)*sm(1.,32.,v[:,2])
    v[:,0]+=.445*gain*v[:,0]
    v[:,1]+=.605*gain*(v[:,1]+12.6*c)
    return v
