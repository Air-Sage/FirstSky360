"""First Flight 04, 48 Hz (48000/1001) subframe kinematics.
The native movie frame is the clock. Apart from the ice and world changes,
all trajectory edits happen in the same local coordinate systems as v03.
"""
from pathlib import Path
import numpy as np,sys
from scipy.special import erf
from scipy.interpolate import PchipInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter1d as smooth
from scipy.integrate import cumulative_trapezoid
sys.path.insert(0,'src')
R=np.pi/180.
FPS=24000./1001.
q0=np.fromfile('work/base03.bin','<f4').reshape(-1,24).astype(float)
q=q0.copy();f=q[:,3]
def r(l,h):
    x=np.clip((f-l)/(h-l),0.,1.)
    return x*x*(3.-2.*x)
def gate(a,b,c,d):return r(a,b)*(1.-r(c,d))
def k(*pts):
    x,y=np.array(pts,dtype='d').T
    return PchipInterpolator(x,y)(f.clip(x[0],x[-1]))
def write(idx,val,m):q[:,idx]+=(val-q[:,idx])*m
def angle(idx,points,m,blur=0.):
    val=k(*points)
    if blur:val=smooth(val,2*blur,mode='nearest')
    write(idx,val*R,m)
def jumps():
    earth=np.load('work/valley04.npz')
    terrain=RegularGridInterpolator((earth['z'],earth['u']),earth['h'])
    anchors=[(1269.7,35.08),(1321.,235.08),(1378.,595.08),(1462.,1395.67)]
    for n,((a,p),(b,e)) in enumerate(zip(anchors,anchors[1:])):
        # Essentially ballistic flight, with a short pulse through each
        # contact. Match ground speed across both sides of the planted foot.
        av=(e-p)/(b-a)
        s0=(.07,.66,.91)[n];s1=(.66,.91,.18)[n]
        def travel(t):
            u,v=(1.52,1.72) if n<2 else (1.76,2.26)
            return ((t-a)-.5*np.sqrt(np.pi)*(u*(1-s0/av)*erf((t-a)/u)+v*(1-s1/av)*(erf((t-b)/v)-erf((a-b)/v))))
        m=(f>=a)&(f<=b)
        q[m,2]=p+(e-p)*(travel(f[m])/travel(b))
        clearance=q[m,1]-terrain(q[m,2::-2])
        at=np.argmax(q[m,1])
        print('arc',n+1,'length',e-p,'peak',round(q[m,1][at],3),'agl at apex',round(clearance[at],2),'min AGL',round(min(clearance),3),'peak lateral m/s',round(np.diff(q[m,2]).max()*2*FPS,1))
        assert clearance.min()>.83
    # Floating origin reset above the clouds. GPU mesh swaps too.
    q[(f>1462)&(f<1632),2]+=900.
    focus=gate(1255,1269,1496,1521)
    angle(5,[(1255,15),(1269,6.2),(1276,8.6),(1283,2.1),(1297,-13.2),
        (1309,-19.1),(1315,-15),(1321,-5.6),(1331,8.7),(1337,6.9),
        (1350,-14.4),(1363,-21.2),(1371,-16.2),(1378,-5.2),(1391,10.4),
        (1398,8.2),(1410,-1.7),(1425,-18.1),(1442,-25.9),(1450,-23.4),
        (1462,-8.2),(1466,-7.2),(1477,10.4),(1494,24.1),(1521,24.4)],focus,2.35)
    angle(4,[(1255,0),(1286,-1.44),(1302,-.31),(1326,1.46),(1349,2.16),(1366,.41),
        (1386,-1.81),(1420,-1.43),(1454,-.33),(1496,1.2),(1521,3.2)],focus,2.2)
    angle(6,[(1255,-1.2),(1282,1.53),(1313,-1.51),(1327,-2.35),(1358,1.31),
        (1378,1.97),(1404,-2.6),(1439,.94),(1465,-1.57),(1494,2.11),(1521,1.45)],focus,2.1)
    q[:,5]+=.21*R*np.sin(.42*f)*focus
    assert np.array_equal(q[:,1],q0[:,1])
def space():
    # Displacement along the surface and altitude are separate. Continue
    # through the volume into a true, moving 6371 km globe on the same ray.
    mask=f>=4688
    h=k((4688,2332.4),(4691,2334.5),(4693,2404.),(4696,3025.),
        (4700,4812.),(4704,8650.),(4710,19470.),(4719,42340.),(4733,73200.),
        (4759,109800.),(4782,146000.),(4813,190000.),(4836,230000.),
        (4847,258000.),(4855,304000.),(4868,362000.),(4881,412000.))
    speed=k((4688,0.),(4691,2.1),(4694,155.),(4700,478.),(4708,1130.),(4719,3190.),
        (4744,5420.),(4782,6675.),(4817,7335.),(4836,7920.),(4845,11000.),
        (4852,28100.),(4857,24500.),(4868,15960.),(4881,12100.))
    z=cumulative_trapezoid(speed,f,initial=0.)+37.
    write(1,h,mask);write(2,z,mask)
    # The eye remains independent of the flight vector. Tilt up briefly
    # to break through, place the limb close to centre then fly above it.
    w=r(4673,4689)
    angle(5,[(4673,-3),(4683,3.6),(4691,16.3),(4702,24.7),(4707,22.9),
             (4719,9.4),(4732,-2.7),(4748,-8.7),(4776,-10.6),(4797,-9.2),
             (4811,-7.4),(4837,-8.25),(4854,-.7),(4865,1.02),(4881,-3.28)],w,2.8)
    angle(4,[(4673,-3),(4694,-4.2),(4719,-.53),(4765,2.35),(4790,1.25),
             (4823,-2.61),(4843,-.75),(4852,.54),(4881,1.27)],w,2.1)
    angle(6,[(4673,.15),(4695,-1.12),(4726,-6.3),(4759,-4.5),(4794,.9),
             (4833,6.64),(4852,2.5),(4865,-.5),(4881,-3.14)],w,2.9)
    angle(8,[(4673,0.),(4687,0.),(4692,13.),(4700,48.),(4714,70.),(4726,76.),
             (4760,79.),(4810,83.),(4830,79.),(4852,80.),(4881,83.)],w,1.1)
    write(9,k((4673,.05),(4686,.11),(4693,.63),(4702,.96),(4810,1.),(4825,.74),(4846,.18),(4881,.07)),w)
    write(14,k((4675,.25),(4690,.32),(4698,.93),(4708,1.),(4784,.81),(4843,.82),(4852,1),(4881,.89)),w)
    # Keep one distant, inertial sun. Its apparent elevation changes as the
    # local tangent frame rotates around the planet.
    t=z/6.371e6;az=-38*R;el=21*R
    a=np.cos(el)*np.sin(az);b=np.sin(el);c=np.cos(el)*np.cos(az)
    write(16,np.arctan2(a,c*np.cos(t)-b*np.sin(t)),w)
    write(17,np.arcsin(b*np.cos(t)+c*np.sin(t)),w)
    print('orbit',q[-1,1:3]*.001,'km')
def main():
    jumps()
    space()
    if Path('src/v2/flight_middle.py').exists():
        from v2.flight_middle import middle
        middle(q0,q,f,r,gate,k,write,angle)
    if Path('src/v2/flight_coasts.py').exists():
        from v2.flight_coasts import lowflight
        lowflight(q0,q,f,r,gate,k,write,angle)
    assert np.isfinite(q).all()
    q.astype('<f4').tofile('work/path.bin.next')
    Path('work/path.bin.next').replace('work/path.bin')
    for a,b in [(1269,1462),(1632,1951),(2100,2360),(3219,3541),(3542,3792),(3793,4049),(4050,4590),(4590,4680),(4680,4880)]:
        x=q[(f>=a)&(f<=b)]
        print(a,b,'pitch span',np.round([x[:,5].min()/R,x[:,5].max()/R],1),'max °/s (Yaw Pitch Roll)',np.round(np.abs(np.diff(x[:,4:7],axis=0)*2*FPS/R).max(0),1))
if __name__=='__main__':main()
