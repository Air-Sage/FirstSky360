from touch_fit import *
import scipy.optimize as opt
from pivot_eval import b
import sys
def guide_fit(pt,ref,initial,bounds):
    pts=pt[:-2:4]
    def mask(x):
        pix=(proj(pts,x)*.25).astype(np.int32)
        active=pix[(pix[:,0]>=0)&(pix[:,0]<140)&(pix[:,1]>=0)&(pix[:,1]<134)]
        z=np.zeros((134,140),np.uint8);z[active[:,1],active[:,0]]=1
        return cv2.morphologyEx(cv2.dilate(z,np.ones((3,3),np.uint8)),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    r=cv2.resize(ref,(140,134),interpolation=cv2.INTER_NEAREST)
    def acc(x):
        img=mask(x)
        a=cv2.countNonZero(cv2.bitwise_and(r,img))
        c=cv2.countNonZero(cv2.bitwise_or(r,img))
        low=((r&img)[42:]).sum()/max(1,((r|img)[42:]).sum())
        return .61*a/c+.39*low
    lo,hi=bounds
    prior=np.array([16,10,13,242,70,60])
    def loss(x):return 1.-acc(x)+.008*np.square((x-initial)/prior).sum()
    v=opt.differential_evolution(loss,list(zip(lo,hi)),popsize=7,maxiter=22,polish=False,seed=31,tol=.007)
    return v.x,acc(v.x)
def run(which='pivot'):
    d=b if which=='pivot'else a
    x0=np.array([11,6,12,2130,214,278])
    rec=[]
    frames=film()
    for f in (2996,3001,3006,3011,3015,3018,3021,3023,3026,3029,3032,3035,3038,3040,3043,3050,3061,3076):
        idx=f-2982
        ref=ref_mask(frames[idx],idx)
        v=np.clip((f-3010)/34,0,1)
        x0[:3]=[9+27*v,7,14-9*v]
        u=np.array([[-6,2,-4,1760,65,132],[51,18,23,2610,438,397]])
        result,score=guide_fit(d[2*idx],ref,x0,u)
        x0=result.copy()
        rec.append(np.r_[f,result,score].tolist())
        print(f,*np.round(result,1),round(score,3),flush=True)
    (root/('fit_'+which+'.json')).write_text(json.dumps(rec,indent=2))
if __name__=='__main__':run(sys.argv[1])
