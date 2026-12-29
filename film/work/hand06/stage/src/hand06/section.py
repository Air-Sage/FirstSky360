from rig import *
import cv2
h=Hand()
q=h.t2
d=h.digit2
def cross(p,x):
    n=8;w=110*n;H=128*n
    rgb=np.full((H,w,3),18,np.uint8)
    for k in range(-70,31,10):cv2.line(rgb,((k+73)*n,0),((k+73)*n,H),(42,42,42))
    for k in range(0,120,10):cv2.line(rgb,(0,(117-k)*n),(w,(117-k)*n),(42,42,42))
    pts=p[q]
    idx=(pts[:,:,0].min(1)<x)&(pts[:,:,0].max(1)>x)
    aparts=pts[idx]
    t=d[q[idx][:,0]]
    tp=aparts[:,:,0]-x
    a,b=np.where((tp*np.roll(tp,-1,1))<=0)
    s,r=aparts[a,b],aparts[a,(b+1)%3]
    U=(x-s[:,0])/(r[:,0]-s[:,0])
    coords=s[:,1:]+U[:,None]*(r[:,1:]-s[:,1:])
    pts=np.rint((coords*[1,-1]+[73.,117.])*n).astype('i').reshape(-1,2,2)
    for (l,r),j in zip(pts,t):cv2.line(rgb,l,r,[(213,160,10),(200,217,4),(141,205,51),(24,200,190),(138,99,225),(220,210,198)][j],4,cv2.LINE_AA)
    return rgb
if __name__=='__main__':
 p=h.pose(1.);img=np.hstack([cross(p,x+.003) for x in [-35,-14,10,31]])
 cv2.imwrite('work/measure/cross.png',img)
