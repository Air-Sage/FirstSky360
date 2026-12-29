"""Side-angle composition test. Geometry is read-only, in metres.
The only variables are camera orientation, focal length and framing."""
import numpy as np, json,subprocess as sp
try:import cv2
except ImportError:cv2=None
from pathlib import Path as P
from scipy.ndimage import gaussian_filter1d
root=P('work/contact')
source=P('../../../delivery/FirstFlight_1080p_EN_ZH.mp4')
a=np.memmap('../load/work/studio/load/motion.f32',np.float32,mode='r',shape=(192,24361,3))
def film():
    b=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',f'{(2982-.05)*1001/24000:.8f}','-i',source,'-an','-frames:v','96','-filter_threads','2','-vf','crop=560:536:960:164,scale=in_color_matrix=bt709:out_range=full:flags=lanczos+accurate_rnd','-pix_fmt','bgr24','-f','rawvideo','-'])
    return np.frombuffer(b,np.uint8).reshape(96,536,560,3)
def mask(frame,idx):
    x=np.arange(560)
    Y,X=np.mgrid[:536,:560]
    b,g,r=np.moveaxis(frame,2,0)
    m=(r<132)&(g<128)&(b<128)&(X>107)&(X<440)&(Y<467)
    m[(Y>200)&(X>401)]=False
    n,cc,stats,centroids=cv2.connectedComponentsWithStats(m.astype('uint8'),8)
    k=[i for i in range(1,n)if stats[i,1]==0 and stats[i,4]>800 and 165<centroids[i,0]<386]
    return (cc==max(k,key=lambda i:stats[i,4])).astype('uint8')if k else np.zeros_like(cc,dtype='uint8')
def review(fs,films):
    out=[]
    for f in fs:
        frame=films[f-2982].copy()
        m=mask(frame,f-2982)
        bound=cv2.boundingRect(m)
        c=frame.copy();c[m>0]=[70,90,230];frame=cv2.addWeighted(c,.36,frame,.64,0)
        frame=cv2.resize(frame,(280,268),interpolation=cv2.INTER_AREA)
        print(f,bound)
        cv2.putText(frame,str(f),(9,23),cv2.FONT_HERSHEY_DUPLEX,.65,(210,210,230),1,cv2.LINE_AA)
        out.append(frame)
    cv2.imwrite(str(root/'mask.jpg'),np.vstack([np.hstack(out[i:i+4])for i in range(0,len(fs),4)]))
if __name__=='__main__':review([2982,2986,2992,3001,3008,3013,3018,3023,3026,3030,3035,3040,3043,3050,3068,3077],film())
# Position the physical camera on the same side as the reference. No warping
# or pose optimisation is applied to the hand or to the recorded footage.
target=np.array([-.023,.005,.098])
def basis(azi,elev,roll):
    u,v,w=np.deg2rad([azi,elev,roll])
    right=np.array([np.cos(u),np.sin(u),0.])
    eye=np.array([np.sin(u)*np.cos(v),-np.cos(u)*np.cos(v),np.sin(v)])
    up=np.cross(eye,right)
    return np.column_stack([right*np.cos(w)-up*np.sin(w),up*np.cos(w)+right*np.sin(w),eye])
distance=1.15
def proj(points,args):
    az,elev,roll,scale,cx,cy=args
    xy=(points-target)@basis(az,elev,roll)
    xy=xy[:,:2]*(scale*distance/(distance-xy[:,2:]))*[1,-1]
    xy+=[cx,cy]
    return xy
def ref_mask(img,idx):
    b,g,r=img.astype(np.int16).transpose((2,0,1))
    yy,xx=np.mgrid[:536,:560]
    left=(64 if idx<34 else 95)
    m=(r<139)&(g<125)&(b<132)&(xx>left)&(xx<428)&(yy<470)
    m[(yy>219)&(xx>(376 if idx<41 else 413))]=False
    m[(yy>380)&(g>r+16)&(b>r+20)]=False
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n,cc,stats,c=cv2.connectedComponentsWithStats(m,8)
    keys=[j for j in range(1,n)if stats[j,1]<3 and stats[j,4]>360 and 100<c[j,0]<400]
    return np.isin(cc,keys).astype(np.uint8)
def fit():
    import scipy.optimize as opt
    clip=film()
    choice=[2996,3002,3008,3013,3018,3022,3026,3031,3035,3040,3046,3052,3060,3076]
    answers=[]
    def silhouette(x,pt):
        # quarter-scale projections & conservative filling
        pix=(proj(pt,x)*.25).astype(np.int32)
        active=pix[(pix[:,0]>=0)&(pix[:,0]<140)&(pix[:,1]>=0)&(pix[:,1]<134)]
        m=np.zeros((134,140),np.uint8);m[active[:,1],active[:,0]]=1
        return cv2.morphologyEx(cv2.dilate(m,np.ones((3,3),np.uint8)),cv2.MORPH_CLOSE,np.ones((4,4),np.uint8))
    def err(x,pt,ref):
        img=silhouette(x,pt)
        overlap=cv2.countNonZero(cv2.bitwise_and(img,ref))
        size=cv2.countNonZero(cv2.bitwise_or(img,ref))
        return 1.-overlap/max(1,size)
    for f in choice:
        idx=f-2982
        ref=ref_mask(clip[idx],idx)
        ref=cv2.resize(ref,(140,134),interpolation=cv2.INTER_NEAREST)
        pt=a[idx*2,:-2:4]
        lo=np.array([24,3,-7,1560,190,190])
        hi=np.array([83,23,7,2430,359,380])
        def score(x):
            y=lo+(hi-lo)*x
            return err(y,pt,ref)+.035*(np.square((x-.5)*[1.,1.,1.,1.5,.8,.8]).sum())
        res=opt.differential_evolution(score,[(0,1)]*6,popsize=7,maxiter=12,tol=.008,polish=False,seed=int(f))
        x=lo+(hi-lo)*res.x
        acc=1.-err(x,pt,ref)
        answers.append([f,*np.round(x,4).tolist(),round(acc,4)])
        print(f,np.round(x,2),round(acc,3),flush=True)
    (root/'fit.json').write_text(json.dumps(answers,indent=2))
