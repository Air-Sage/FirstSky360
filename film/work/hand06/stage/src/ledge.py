"""Weathered stone around the two ice breaches. Preserve a free corridor around the entire dive."""
import numpy as np
from impact import IN,OUT,AXIS,escarpment
from sets import fbm,broadcast
def lip(s):
    if s.low:return
    rng=np.random.default_rng(4094)
    st=[]
    for reverse,ctr in enumerate([IN,OUT]):
        d=1. if reverse else -1.
        records=[]
        for j in range(209):
            side=rng.random()*2*np.pi
            sn,cs=np.sin(side),np.cos(side)
            r=5.54+max(0.1,.83*np.sin(side*4.3)+1.24*np.sin(side*2.7)+.45*rng.random())+(rng.random()**2)*10.6
            if j<15:
                side=(.52+.13*rng.standard_normal()) if j%2 else 3.67+.24*rng.standard_normal()
                sn,cs=np.sin(side),np.cos(side)
                r=5.02+2.2*rng.random()
            r1=min((r-2.79)*.86,.34+2.33*(rng.random()**1.42)+.44*(j<20))
            r2=r1*(.28+.565*rng.random())
            r3=r1*(.84+.93*rng.random())
            x=cs*r;y=sn*r*1.068
            records.append((x,y,r1,r2,r3,side))
        X,Y,A,B,C,rot=np.array(records).T
        heights,tone=escarpment(X+ctr[0],Y+ctr[1],ctr,d)
        for i,(x,y,u,v,w,tilt) in enumerate(records):
            if i%9==0:v*=1.43
            h=heights[i]+d*(.41-.57*rng.random())*w
            grid=np.linspace(.004,np.pi-.005,10)[:,None]
            az=np.linspace(0.,2*np.pi,17)[None,:]
            cp,sp=np.cos(az)*np.sin(grid),np.sin(az)*np.sin(grid)
            kn=np.cos(grid)
            warp=fbm(cp*.75+kn,sp*1.37+.23*kn,22+i,4,.64,.47)
            p=.88+.7*warp+.091*np.sin(4*az+kn*6.7+i)+.087*np.cos(5.81*kn+3*i)
            dip=.46*np.cos(tilt)+.58*(rng.random()-.5)-.218
            xr=u*(np.sign(cp)*np.abs(cp)**.61*p+.473*kn)
            yr=v*(kn*p+.089*cp+.287*sp)
            zr=w*(sp*p+.393*kn+.49*cp)
            pts=broadcast(x+xr+dip*yr,y+yr-dip*xr,h-ctr[2]+zr)
            free=pts-((pts*AXIS).sum(axis=2))[...,None]*AXIS
            margin=np.linalg.norm(free,axis=2).min()
            if margin<3.46:continue
            st.append(margin)
            s.grid(pts+ctr,6,extra=np.clip(.28+.37*tone[i]+warp*.43,.12,.89),smooth=i%3==0)
    print('Breach rim:',len(st),'outcrops, minimum sampled clearance %.2f m'%min(st),flush=True)
