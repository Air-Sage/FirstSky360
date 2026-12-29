"""The reference is a single exterior take. Timing stays in the 24000/1001 clock.
This is a kinematic reconstruction. A single panning shot does not determine depth.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicHermiteSpline
from pathlib import Path
import csv,json
FPS=24000/1001
HOLD=1952
EXTRA=96   # legacy time-map only; never used by the current video or playback.
EXIT=1958
LOCK=2016
N=4881
A=np.array([-21.,371.,2316.])
B=A+np.array([44.*14./122.,-22.,44.])
def gate(f,a,b):
    t=np.clip((f-a)/(b-a),0,1)
    return t*t*(3-2*t)
def curve(q):
    u=q[:,3].astype(float)
    w=gate(u,1824,1861)*(1-gate(u,2010,2016))
    def k(pts):
        t,x=np.asarray(pts).T
        return PchipInterpolator(t,x)(u.clip(t[0],t[-1]))
    def h(pts):
        t,x,d=np.asarray(pts).T
        return CubicHermiteSpline(t,x,d)(u.clip(t[0],t[-1]))
    # F1929..2046 is one long shot. The measured direction is diagonal down
    # and to camera-left both before and after the obscuring rock. A six-
    # frame crossing and eighteen more frames in air give a 44 m thick crest.
    z=h([(1824,1497,2.3),(1849,1574.29,3.7),(1884,1778,7.5),(1929,2127.8,8.15),
         (1952.15,2316,8.08),(1957.75,2360,7.53),(1976.5,2496.7,7.14),
         (1977.5,2502.53,4.2),(1980,2510.8,2.47),(1982.33,2515.67,1.45),
         (1988,2521.06,.62),(1997,2525.02,.295),(2007,2527.14,.102),(2016,2527.5,0)])
    r=z-2316.
    axis_x,axis_y=-21.+14.*r/122.,371.-.5*r
    xin=k([(1824,37),(1849,-11.86),(1884,-55),(1911,-51),(1929,-42.59),(1949,-23.92)])
    yin=h([(1824,3289.9,-.53),(1849,3239.43,-4.05),(1888,1967,-52.6),(1915,674,-29.8),(1929,465.1,-4.075)])
    xout=k([(1976.5,-.264),(1978,.11),(1981,.36),(1985,.19),(1995,.062),(2005,.013),(2016,0)])
    yout=h([(1976.5,280.65,-1.28),(1977.2,280.343,0),(1979.3,280.515,0),
            (1982.3,280.27,0),(1985,280.339,0),(1994,280.295,-.00075),
            (2002,280.281,0),(2010,280.28,0),(2016,280.271,-.00032)])
    x=xin+(axis_x-xin)*gate(u,1903,1929)
    x=np.where(u<=1976.5,x,xout)
    y=np.where(u<1929,yin,np.where(u<=1976.5,axis_y,yout))
    # The snow compresses along the last half-frame of the descent.
    y=np.where((u>=1975.5)&(u<1976.5),h([(1975.5,284.222,-3.577),(1976.5,280.65,-1.28)]),y)
    for i,p in enumerate([x,y,z]):q[:,i]=q[:,i]*(1-w)+p*w
    g=gate(u,1901,1931)*(1-gate(u,1989,2012))
    wobble=.26*np.sin(.71*(u-1952))+.51*np.sin(1.81*(u-1952))*gate(u,1948,1953)*(1.-gate(u,1957,1965))
    j=gate(u,1974,1977)*(1.-gate(u,1978,1989))
    shake=j*np.sin(.94*(u-1976))
    pitch=k([(1915,-35),(1934,-26.6),(1952,-26.37),(1958,-26.16),(1969,-24.22),(1976,-19.4),(1979,-16.4),(1992,-20.4)])
    yaw=k([(1911,4.5),(1930,6.54),(1958,6.54),(1975,4.5),(1983,-3.32),(1998,-5.4)])
    q[:,4]=q[:,4]*(1-g)+g*np.deg2rad(yaw+wobble+.58*shake)
    q[:,5]=q[:,5]*(1-g)+g*np.deg2rad(pitch+wobble*.83-2.04*shake)
    q[:,6]=q[:,6]*(1-g)+g*np.deg2rad(-5.2+7.7*gate(u,1950,1959)+1.65*wobble+3.4*j+1.32*shake)
    q[:,8]=q[:,8]*(1-g)+g*np.deg2rad(73.5+1.4*wobble+7.6*gate(u,1963,1976)-5.04*gate(u,1983,1998))
    q[:,9]=q[:,9]*(1-g)+g*(.53+.26*gate(u,1951.,1956.)-.18*gate(u,1957.,1960.)+.12*gate(u,1970,1975)-.26*gate(u,1978,1988))
    q[:,11]=q[:,11]*(1-g)+g*(.17+.81*gate(u,1974,1989))
    q[:,14]=q[:,14]*(1-g)+g*(.94-.21*gate(u,1952,1963)-.68*gate(u,1977,1992))
    q[:,19]+=1.11*j
    from v2.basin import climb
    return climb(q)

def physical_frame(v):
    v=np.array(v,dtype=float)
    return np.where(v<=HOLD,v,np.where(v<=HOLD+EXTRA,HOLD+(v-HOLD)*(EXIT-HOLD)/EXTRA,
                    np.where(v<LOCK+EXTRA,EXIT+(v-HOLD-EXTRA)*(LOCK-EXIT)/(LOCK-HOLD),v-EXTRA)))
def source_frame(v):
    v=np.asarray(v,dtype=float)
    return np.where(v<=HOLD,v,np.maximum(HOLD,v-EXTRA))
def display_speed(native,expanded):
    vel=np.empty(N)
    cuts=np.flatnonzero(np.diff(native[:,7]))+1
    for l,h in zip([0,*cuts],[*cuts,N]):
        vel[l:h]=np.linalg.norm(np.gradient(native[l:h,:3].astype(float),1/FPS,axis=0),axis=1)
    return np.interp(expanded[:,3].astype(float),np.arange(N),np.round(vel,6))
def export():
    import motion
    v=np.arange((N+EXTRA)*2)/2
    u=physical_frame(v)
    a=motion.path(u)
    r=motion.path(np.arange(N*2)/2)
    assert np.array_equal(r[:HOLD*2+1],a[:HOLD*2+1])
    assert np.array_equal(r[LOCK*2:],a[(LOCK+EXTRA)*2:])
    assert np.all(np.diff(u)>0)
    a.tofile('work/path_insert.bin')
    # Compatibility poses above are not a picture or audio timeline. The
    # delivery tables always refer to the uncut, existing native trajectory.
    from continuity import write
    write()
if __name__=='__main__':export()

