"""Fresh surface on the polar slope. World dimensions are metres. No camera-facing quads."""
import numpy as np
from scipy.interpolate import RegularGridInterpolator

def breakage(scene,sample):
    if scene.low:return
    gen=np.random.default_rng(719126)
    # Distribution is glacial flour with dark granules collected in small veins.
    gr=gen.uniform(-1,1,(680,2))
    centers=gr*np.array([1.49,1.92])+[.18,2528.65]
    k=gen.integers(0,len(gr),12500)
    near=centers[k]+gen.standard_normal((len(k),2))*gen.uniform(.011,.098,(len(k),1))
    contact=gen.uniform([-.51,2527.57],[.68,2529.59],(4500,2))
    perimeter=gen.uniform([-2.97,2525.1],[2.94,2534.55],(2600,2))
    track=gen.uniform([-.9,2496.1],[1.3,2527.47],(3200,2))
    start=gen.uniform([-2.48,29.3],[2.37,37.38],(3300,2))
    runway=gen.uniform([-2.18,1.4],[2.18,32.45],(4650,2))
    location=np.vstack([near,contact,perimeter,track,start,runway])
    n=len(location)
    x,z=location.T
    y=sample(location[:,::-1])
    angle=gen.uniform(0,np.pi*2,n)
    u=np.sin(angle);v=np.cos(angle)
    little=gen.random(n)**2.7
    t=np.hypot((x-.21),.47*(z-2528.48))
    vein=np.clip(.17+.53*np.sin(x*6.71+z*3.31)+.32*np.cos(x*12.37-.89*z),0.,1.)
    hard=gen.random(n)<.068+.292*vein
    size=(.00112+.00655*little)*(1.+np.minimum(3.8,t*1.24))
    size=np.minimum(size,np.where(abs(x)<.53,.0061,.052))
    size*=1.+gen.uniform(.1,.88,n)*(np.abs(x)>.65)
    size*=np.where(hard,.864,.696)*(.67+.47*vein+.24*gen.random(n))
    # Avoid the contact footprints. Only a very thin granular surface under the hand.
    nearPalm=np.minimum(np.hypot(x-.17,z-2529.196),np.hypot(x-.18,z-2527.98))
    size*=np.clip((nearPalm-.056)*6.1,.23,1.)
    size*=np.where(z<45,np.clip(np.abs(x)*2.19,.34,1),1.)
    # Chipped two-layer rind; the lower ring embeds below the exact terrain grid.
    a=np.arange(6)*np.pi/3.
    a=a[None,:]+gen.uniform(-.29,.29,(n,6))
    radius=gen.uniform(.78,1.18,(n,6))
    h=gen.uniform(.49,1.13,(n,1))
    yl=gen.uniform(-.46,.04,(n,6))
    xz=np.stack((radius*np.cos(a),radius*np.sin(a)),axis=2)
    upper=xz*gen.uniform(.48,.88,(n,6,1))+gen.uniform(-.19,.19,(n,1,2))
    dirs=np.concatenate((xz,upper,np.zeros((n,1,2))),1)
    top=h*gen.uniform(.54,1.13,(n,6))+.14*upper[:,:,0]
    Y=np.concatenate((yl,top,h*gen.uniform(.97,1.4,(n,1))),1)
    m=dirs[:,:,0]*size[:,None]
    r=dirs[:,:,1]*size[:,None]*gen.uniform(.47,.96,(n,1))
    pos=np.stack((x[:,None]+m*u[:,None]+r*v[:,None],
                  y[:,None]+(Y-.244)*size[:,None],
                  z[:,None]-r*u[:,None]+m*v[:,None]),axis=2)
    faces=[]
    for i in range(6):
        j=(i+1)%6
        faces.extend([(i,j,i+6),(i+6,j,j+6),(i+6,j+6,12)])
    tris=13*np.arange(n,dtype='i')[:,None,None]+np.array(faces,dtype='i')[None,:,:]
    kind=np.broadcast_to(np.where(hard,3,9)[:,None],(n,13)).ravel()
    aux=np.broadcast_to(gen.random((n,1)),(n,13)).ravel()
    normal=pos-np.stack((x,y-size*.37,z),1)[:,None,:]
    normal/=np.maximum(1e-11,np.linalg.norm(normal,axis=2,keepdims=True))
    scene.add(pos.reshape(-1,3),tris.reshape(-1,3),kind,normal=normal,extra=aux)

def snowcap(x,z,slope):
    # Wind deposit flutes, shell ice and rock ribs. Keep the centre of the
    # channel under the hand even, with broken lips on each side.
    from sets import fbm
    from motion import ramp
    part=(z[:,0]>0.)&((z[:,0]<55.)|((z[:,0]>2524.)&(z[:,0]<2535.)))
    if not np.any(part):return slope
    idx=np.ix_(part,abs(x[0,:])<5.)
    x,z=x[idx],z[idx]
    d=abs(x)
    b=fbm(x*1.62+z*.66,z*1.91-x*.28,141,5,.51,.36)
    scab=fbm(x*4.31,z*5.18,67,4,.54,.64)
    u=x+.26*b+.08*np.sin(5.73*z)
    veins=np.maximum(0.,np.sin(.74*x+2.75*z+b*2.)*.5+.22+.68*b)
    soil=1-ramp(d,2.7,4.7)
    rough=.8+.71*scab+.61*b
    shell=np.exp(-((u-.692)/.247)**2)*(.38+np.maximum(0.,.746*b+.5*scab))
    shell+=np.exp(-((u+.469)/.176)**2)*(.31+np.maximum(0.,.71*scab+.61*b))
    mound=np.exp(-((z-2528.3+.34*x)/.26)**2)*(.83+.14*b)
    rim=np.exp(-((z-2529.51+.17*x)/.17)**2)*(.43+.44*scab)
    lip=.079*shell+rough*(.052*mound+.061*rim)+.037*veins
    # Damp the altered relief inside both palm pads.
    protect=ramp(d,.35,.65)
    lip=lip*(.026+.97*protect)+.009*b+.006*scab
    strength=ramp(z,2524.4,2526.64)*ramp(z,2534.55,2531.03)*soil
    landing=slope[idx]+strength*lip
    pad=ramp(abs(u),.19,1.)
    # Shallow churn persists in the early footsteps as well.
    bank=ramp(z,1.04,5.67)*ramp(z,53.,36.47)*soil
    landing+=bank*(.004*scab+.011*b+.064*veins*pad+.027*rough*shell)
    slope[idx]=landing
    return slope

