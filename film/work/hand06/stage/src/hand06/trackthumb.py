from touch_fit import proj,film,cv2,root
from cue import camera_path
from pivot_eval import b,att
from pinch import sm,mask,take,u,skin
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
import numpy as np
K=camera_path()
a=np.load('../pivot/work/qa/local.npy',mmap_mode='r')
# Terminal thumb cushion centroid, independently from contact surface
ids=mask & (u[:,2]>95.)
vtip=np.flatnonzero(ids)
tip=11832
def observed():
    filmset=film()
    xx=[]
    for f in (3005,3010,3013,3017,3022,3026,3029,3032,3035,3038,3040,3043):
        i=2*f-5964
        p=np.array([b[i,ids.nonzero()[0]].mean(0),b[i,tip]])
        v=proj(p,K[i]).astype(int)
        frame=filmset[i//2].copy()
        for y in range(100,455,50):
            for x in range(50,401,50):
                cv2.circle(frame,(x,y),2,(0,245,255),-1,lineType=cv2.LINE_AA)
        cv2.circle(frame,tuple(v[0]),15,(231,238,81),2,lineType=cv2.LINE_AA)
        cv2.circle(frame,tuple(v[1]),5,(205,43,232),-1,lineType=cv2.LINE_AA)
        cv2.putText(frame,str(f),(31,86),cv2.FONT_HERSHEY_SIMPLEX,1.,(228,116,86),2,cv2.LINE_AA)
        frame=frame[60:475,8:401]
        xx.append(frame)
        print(f,'center and tip',v.ravel(),'tip height',round(b[i,tip,2]*1e3,1))
    cv2.imwrite(str(root/'guide.jpg'),np.vstack([np.hstack(xx[i:i+4])for i in range(0,len(xx),4)]))
if __name__=='__main__':observed()
