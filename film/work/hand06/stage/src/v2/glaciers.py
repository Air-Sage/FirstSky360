"""A layered glacial cirque derived from the horizon lines in shots 23, 25 and 27.
Each outcrop is rooted in the same polar basin and self-shadows at sunrise.
"""
import numpy as np
from sets import fbm, broadcast
from motion import ramp
def range_wall(s):
    # Width occupies each side of the low, bright saddle seen after the slide.
    # The passage behind is always unobstructed.
    for i,(angle,offset,rise,extent,depth,asym) in enumerate([
        (-60.,653,178,412,169,-.41),
        (11.,568,179,293,212,.27),
        (44.,1049,318,418,274,-.32),
        (88.,872,212,503,391,.12),
        (-114.,574,128,236,183,-.28),
        (32.,281,53,162,81,.48),
        (-77.,301,57,175,85,-.17),
        (-44.,1177,245,376,287,.28),
    ]):
        # Chisel the exposed headwalls with oblique snow chutes. Taper both
        # ends below the valley floor. Avoid radial symmetry in plan view.
        n,m=(66,40) if s.low else (285,164)
        v,u=np.meshgrid(np.linspace(-1.,1.,m),np.linspace(-1.,1.,n),indexing='ij')
        k=82*i
        slope=fbm(v*1.8+.37*u,u*2.14,i+121,6,.56,.54)
        scratch=fbm(u*6.21,v*1.2+k,301+i,6,.51,.88)
        r=v+.245*slope+.263*asym*u+.15*scratch+.109*np.sin(5.7*u+i)
        streak=fbm(u*6.73+2.1*slope+asym*r,r*1.42+u*.82,64+k,6,.49,.72)
        gully=fbm(u*17.2+.42*r+3.62*asym*slope,r*2.31,99+k,5,.6,.88)
        high=fbm(u*4.2+r*.78,r*3.19,260+k,7,.49,.36)
        face=fbm(u*18.4-r*4.4,r*19.7,31+k,5,.57,.65)
        # Talus deposits near the foot and cold blue rock high on the flank.
        bell=(1.-np.abs(u)**1.21)*(1.-np.minimum(1.,np.sqrt(r*r+.001))**.86)
        p=np.maximum(0.,bell)*ramp(abs(u),.989,.67)*ramp(abs(v),.972,.69)
        p=np.maximum(.0,p+.167*high+.088*streak+.065*gully+.042*face)
        L=(u+.094*v+.024*face+.071*slope)*extent
        Z=offset+depth*(v+.093*high+.06*streak)
        t=np.deg2rad(angle)
        X=L*np.cos(t)+Z*np.sin(t)
        D=2528.75-L*np.sin(t)+Z*np.cos(t)
        Y=231.+(rise+58.)*p
        Y-=128*(ramp(abs(u),.79,.998)+ramp(abs(v),.67,1.))
        # Leave the sun, camera path and the three first jumps fully clear.
        gap=np.abs(np.arctan2(X,D-2528.75)-np.deg2rad(-23))
        Y-=np.maximum(0.,Y-294.)*ramp(gap,.306,.092)*.78
        Y=np.minimum(Y,280+np.hypot(X,D-2528.75)*(.149+.35*ramp(gap,.079,.30)))
        s.grid(broadcast(X,Y,D),5,extra=np.clip(.46+.441*high+.58*streak+.49*face,.011,.991))

