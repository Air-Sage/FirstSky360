"""Run on the master half-frame samples before any orbital pass. q is modified in place."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
def low04(q):
    f=q[:,3].astype(float)
    def ramp(a,b):
        t=np.clip((f-a)/(b-a),0.,1.)
        return t*t*(3-2*t)
    def win(a,b,c,d):
        return ramp(a,b)*(1-ramp(c,d))
    def pose(col,points,a,b,c,d):
        t,deg=np.array(points,dtype=float).T
        p=PchipInterpolator(t,deg)(np.clip(f,t[0],t[-1]))
        w=win(a,b,c,d)
        q[:,col]+=(np.deg2rad(p)-q[:,col])*w
    # Let the plains rushed towards the pilot pass low in the image on entry.
    pose(5,[(3542,-12.5),(3564,-21.),(3580,-18.3),(3606,-6.7),(3626,-5.1)],
         3542,3558,3590,3626)
    # Keep all three herd reactions synchronous, then accelerate after last animal.
    # Exit before last small tree (z=1410), hold a small terrain-following clearance.
    m=(f>3762)&(f<3793)
    u=f[m]-3762
    x,y,z=q[m,0].astype(float),q[m,1].astype(float),q[m,2].astype(float)
    def sav(x,z):
        return 1.3*np.sin(.018*z+.014*x)+2.8*np.sin(.011*z-.023*x)+.5*np.cos(.036*z+.037*x)+.3*np.sin(.053*z-.007*x)
    height=y-sav(x,z)
    z+=.052*u*u
    x=19*np.sin(.0057*z)+.032*z
    q[m,0]=x
    q[m,1]=height+sav(x,z)
    q[m,2]=z
    # Preserve in-world camera aim into the existing intercut F3792/3
    theta=np.arctan(.1083*np.cos(.0057*z)+.032)
    q[m,4]+=(theta-q[m,4])*win(3762,3773,3779,3791)[m]
    # Leave all coastal lip navigation points intact. Keep a band of sky in view.
    pose(5,[(3808,-11),(3834,-16),(3850,-21.3),(3869,-29.),(3878,-27.),(3893,-16.2),(3909,-7.)],
         3808,3834,3882,3909)
    # Rejoin wave geometry in world coordinates. Key speed, not frame time.
    # At the burst the wakes in surf.hpp and m_5water already crest at F3996.
    m=(f>=3908)&(f<4050)
    t,v=np.array([(3908,6.5),(3934,5.8),(3950,5.85),(3969,6.7),(3988,9.35),(3997,10.25),
                  (4008,9.),(4028,7.45),(4050,7.8)],float).T
    S=PchipInterpolator(t,v)
    I=S.antiderivative()
    z=(3908-3793)*6.5+I(f[m])-I(3908.)
    q[m,2]=z;q[m,0]=26*np.sin(.005*z)
    q[m,23]=S(f[m])*24000./1001. # Optional trailing particle emitter velocity in body.hpp
    q[m,4]+=(np.arctan(.13*np.cos(z*.005))-q[m,4])*(1-ramp(4004,4044)[m])
    # Gently unwind into the next cut, avoiding an overcorrection as the pilot climbs.
    pose(4,[(4002,4.9),(4013,1.1),(4028,-2.1),(4038,-1.6),(4050,2.09)],4002,4015,4030,4050)
    # Keep all canyon xyz samples for the stone arch, steel ribs, passing pillar and exit.
    q[:,6]*=1.-.34*win(4054,4080,4517,4558)
    for a,b,c,d,sigma in [(4294,4310,4350,4375,13.5),(4500,4516,4546,4559,7.)]:
        q[:,4]+=(gaussian_filter1d(q[:,4],sigma)-q[:,4])*win(a,b,c,d)
    # Retain the vertical surge by the cloud bank, and keep the last mesa in peripheral vision.
    pose(5,[(4545,2.7),(4553,4.),(4561,10.),(4571,25.5),(4584,39.),(4590,35.),
            (4605,16.3),(4619,1.),(4632,-8.)],4545,4556,4602,4628)
    return q
if __name__=='__main__':
    old=np.fromfile('work/path.bin',np.float32).reshape(-1,24)
    new=low04(old.copy())
    zero=np.max(np.abs(new-old),axis=1)
    print('changed indices',np.where(zero>0)[0][[0,-1]]/2)
    for q in (old,new):
        for a,b in [(3542,3610),(3762,3792),(3809,3906),(3908,3989),(3990,4049),(4050,4260),(4290,4380),(4490,4557),(4557,4629)]:
            s=q[2*a:2*b+1].astype(float)
            dv=np.diff(s,axis=0)*2*24000./1001.
            w=np.max(abs(np.rad2deg(dv[:,4:7])),axis=0)
            v=np.linalg.norm(dv[:,[0,2]],axis=1)
            z=s[:,2]
            ag=np.max(abs(np.rad2deg(s[:,4:7])),axis=0)
            hd=np.rad2deg(np.arctan2(dv[:,0],dv[:,2])-s[:-1,4])
            print(f'{a:4d}-{b:4d} z_end {z[-1]:7.1f} speed {v.min():5.1f}-{v.max():5.1f} peak/s {np.round(w,1)} angle {np.round(ag,1)} err {np.max(abs(hd)):5.1f}')
    for i in [3908,3935,3987,3997,4008,4020,4030,4049]:
        print(i,'xyz yaw',new[i*2,:3],np.rad2deg(new[i*2,4]),new[i*2,23])
