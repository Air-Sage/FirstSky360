"""04 option: breath loss, dive, snow recovery and second thrust.
In place on 03-standard q[2*f,:]. A rigid z offset after the third leap is
supported. Keep original local terrain for snow contact and cloud rendering.
Designed for original clock/poses, no timing edits or new source material.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator,CubicHermiteSpline

def middle(q,stall=True,recovery=False,boost=True,charge=False):
    assert len(q)==9762 and np.array_equal(q[:,3],np.arange(len(q))*.5)
    f=q[:,3].astype(float)
    def gate(a,b):
        x=np.clip((f-a)/(b-a),0.,1.)
        return x*x*(3.-2.*x)
    def win(a,b,c,d):
        return gate(a,b)*(1.-gate(c,d))
    def aim(i,points,weight):
        t,v=np.transpose(points)
        ref=np.deg2rad(PchipInterpolator(t,v)(np.clip(f,t[0],t[-1])))
        m=weight>0.
        q[m,i]+=(ref[m]-q[m,i])*weight[m]
    def curve(i,keys):
        # Match original position and tangent at both boundaries. Control
        # stations are local to the scene, even if the world z is rebased.
        a,b=keys[0][0],keys[-1][0]
        m=(f>=a)&(f<=b)
        zone=q[m,i].astype(float)
        origin=zone[0]-keys[0][1] if i==2 else 0.
        t,y,v=np.array(keys,dtype=float).T
        y+=origin
        y[0]=zone[0];y[-1]=zone[-1]
        v[0]=float(q[2*a+1,i])-float(q[2*a-1,i])
        v[-1]=float(q[2*b+1,i])-float(q[2*b-1,i])
        q[m,i]=CubicHermiteSpline(t,y,v)(f[m])
    if stall:
        # Keep exact height keys; carry inertia for a beat, stall above the
        # cloud break and fall left. Preserve the dive axis and impact frame.
        curve(2,[(1774,1375.38,2.89),(1800,1455,2.85),(1815,1489.8,1.36),
                 (1823,1496.9,.38),(1833,1509.,2.23),(1849,1565.,4.55),
                 (1862,1631.,5.64),(1874,1706.9,6.68)])
        curve(0,[(1774,45.27,-.34),(1800,31.5,-.67),(1815,23.84,-.31),
                 (1823,22.4,-.04),(1833,16.7,-1.24),(1849,-9.,-1.78),
                 (1862,-32.9,-1.67),(1874,-49.57,-1.01)])
        focus=win(1737,1775,1913,1931)
        aim(5,[(1737,28.),(1762,23.1),(1792,15.1),(1812,8.5),(1825,5.5),
                 (1836,-1.),(1849,-14.5),(1866,-34.),(1881,-45.),(1896,-49.),
                 (1906,-46.5),(1916,-39.5),(1926,-29.),(1931,-26.6)],focus)
        aim(4,[(1737,-.2),(1772,1.9),(1814,5.),(1828,4.3),(1847,-.3),
               (1864,-7.),(1880,-6.2),(1898,-2.),(1916,1.7),(1931,6.54)],focus)
        q[:,6]*=1.-.42*win(1772,1822,1898,1928)
    if recovery:
        # No change to arm anchors, boot tracks, body pose or world XYZ.
        # Present the right wrist higher in the field and ease repeated nods.
        aim(5,[(2072,23),(2086,28),(2107,29.),(2132,22.),(2145,5.),(2156,-18.),
               (2169,-35.),(2184,-48.)],win(2075,2090,2173,2185))
        aim(5,[(2210,-66.),(2237,-70.),(2249,-77.),(2257,-71.),
               (2269,-42.),(2286,-10.),(2293,-8.),(2301,-12.),
               (2316,-23.),(2331,-13.),(2352,3.)],win(2208,2227,2335,2352))
    if charge:
        # q.head compensates for the new gaze, retaining the braced torso.
        factor=win(2972,3039,3172,3210)
        q[:,5]-=np.deg2rad(9.2)*factor
        q[:,4]+=np.deg2rad(7.5)*factor
        q[:,20]+=np.deg2rad(7.5)*factor
    if boost:
        # Start the second thrust in the original pressure-front window. Keep
        # the same summit, cloud traversals and last 16 frames into the cut.
        curve(1,[(3280,946,19.),(3294,1219.4,19.1),(3316,1625.,17.),
                 (3331,1864.,14.3),(3339,1979.,15.),(3343,2052.,23.),
                 (3351,2332.,44.5),(3362,2807.,41.),(3378,3422.,35.),
                 (3394,3989.,33.65),(3402,4249.64,31.58)])
        curve(2,[(3280,2695.60,6.),(3294,2789.,7.2),(3326,3012.,6.52),
                 (3339,3094.,6.4),(3343,3123.,8.5),(3351,3223.,15.8),
                 (3378,3638.,14.56),(3402,3995.,15.9),(3428,4456.,19.5),
                 (3450,4890.,20.8),(3461,5126.83,21.8)])
        aim(5,[(3238,-11.),(3260,20.),(3289,33.),(3317,31.),
                (3335,30.),(3345,33.5),(3358,31.),(3385,21.),
                (3415,13.),(3440,4.),(3462,-2.),(3489,-13.),
                (3513,-24.),(3521,-23.),(3533,-16.),(3538,-14.)],
                 win(3258,3286,3525,3538))
    return q

if __name__=='__main__':
    import os
    from pathlib import Path
    q=np.fromfile(Path(__file__).resolve().parents[2]/'path.bin','<f4').reshape(-1,24)
    old=q.copy()
    middle(q,recovery=True,charge=True)
    for i in [1823,1896,1931,1952,1976,2016,2252,3234,3339,3343,3351,3378,3402,3461,3538]:
        print('F',i)
        for a in (old,q):
            v=(a[2*i+1,:3]-a[2*i-1,:3])*24000/1001
            print('v=%.1f m/s, vz=%.1f m/s, y=%.1fm, pitch=%+.1f'%(
                 np.linalg.norm(v),v[2],a[i*2,1],np.rad2deg(a[i*2,5])))
    assert np.array_equal(old[:2*1737],q[:2*1737])
    assert np.array_equal(old[2*1931:2*2075],q[2*1931:2*2075])
    assert np.array_equal(old[2*1931:2*3280,:3],q[2*1931:2*3280,:3])
    assert np.array_equal(old[2*3538:],q[2*3538:])
    for a,b in [(1737,1931),(2075,2352),(2972,3210),(3258,3538)]:
        for r in (old,q):
            h=np.rad2deg(r[2*a:2*b,4:7]);dh=np.gradient(h,axis=0)*(48000/1001)
            w=np.linalg.norm(dh,axis=1)
            print(a,b,'max |omega|',round(np.max(w),2),'frame',a+np.argmax(w)*.5)
