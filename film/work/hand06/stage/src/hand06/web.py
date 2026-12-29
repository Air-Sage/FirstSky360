import numpy as np,cv2
from rig import *
def study(h,pose,yaw,elev=None):
    t=h.t2;p=pose
    if elev is None:
        a,b,c=map(float,yaw)
        angle=np.pi*(b/180)
        src=np.array([a*np.cos(angle),a*np.sin(angle),c])
    else:
        a,b=np.radians([yaw,elev])
        src=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
    centre=np.array([-5,-16,42]);q=p-centre
    z=unit(src);x=unit(np.cross(z,[0.,0.,1.]));y=unit(np.cross(x,z))
    base=np.stack([x,y,z],axis=1)
    v=q@base
    u=v[:,:2]/(1.-v[:,2:]/(97*3.85))
    W=960
    pix=np.rint(W/2+4*u).astype('i')
    mask=np.zeros((W,W),'uint8')
    for tri in np.ascontiguousarray(pix[t]):cv2.fillConvexPoly(mask,tri,255)
    count,labels,stats,centres=cv2.connectedComponentsWithStats((mask<128).astype('uint8'),connectivity=8)
    holes=np.delete(np.arange(count),[0,labels[0,0]])
    if not len(holes):
        print(yaw,elev,'closed');return
    k=holes[np.argmax(stats[holes,4])];c=(centres[k]-W/2)/4.
    a=centre+base[:,:2]@c
    d=z-(base[:,:2]@c)/(97*3.85)
    r=a+d*(-36.-a[0])/d[0]
    a=np.linalg.norm(u-c,axis=-1)
    print(yaw,elev,stats[k,4],'cross',r.round(1),'nearest mm')
    for j in [0,4,-1]:
        i=np.argmin(np.where(h.digit2==j,a,1.e6))
        print('  ',j,'d=%.1f'%a[i],p[i].round(1),'rest',h.rest[i].round(1))
if __name__=='__main__':
 h=Hand();p=h.pose(1)
 for v in [(-90,20),(-90,0),(-74,12),(-110,20)]:
    study(h,p,*v)
