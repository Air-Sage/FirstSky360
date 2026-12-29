"""Mountain mass under the second bank of cloud. Units are local metres."""
import numpy as np
from motion import ramp
from sets import fbm
def approach(X,Z):
    # The dry foreland meets folded foothills, then a broad-shouldered
    # summit. Keep the physical flight corridor below the herd untouched.
    lateral=np.abs(X-19*np.sin(Z*.0057)-.032*Z)
    apron=290*fbm(.00203*X,.00104*Z,209,5,.53)+96*fbm(.0091*X,.0076*Z,108,5,.54)
    W=lateral+np.maximum(0,abs(Z-760)-910.+apron)
    M=ramp(W,135,970)
    x=X-2108.
    z=Z-4480.
    theta=np.arctan2(z*.918,x)
    erosion=fbm(x*.0018,z*.0023,117,6,.59,.423)
    r=np.hypot(x*.854,z*1.12)
    limit=1.+.226*np.sin(theta*3-.5)+.077*np.sin(theta*5+1.31)+.127*erosion
    radius=r/(3735.*limit)
    mesa=1412.*ramp(radius,.992,.102)**1.63
    ribs=fbm(.00214*x,.00207*z,314,6,.55,.629)
    radial=np.sin(34.2*theta+2.54*erosion+1.85*radius)
    foot=ramp(Z,1860.,2820.)
    cuts=97.*ribs+(40.*radial+37*np.cos(16*theta+3.58*radius)+37.*np.sin(7*theta)) * ramp(r,160,472)
    H=foot*mesa*(1.+.071*erosion)+foot*ramp(radius,.981,.233)*cuts
    H+=ramp(Z,2080.,3290.)*np.maximum(.0,114.+243.*ribs+379.*erosion)
    return M,np.maximum(H,.0)
