"""Compare angular sampling at identical times from the two encoded H.265 spheres."""
import cv2,numpy as np,subprocess as sp,sys,json
from pathlib import Path as P
from cloud_target import dest as cloud_release
cv2.setNumThreads(2)
d=P('work/hfr')
def get(path,a,n,w=864,h=486):
    args=['ffmpeg','-nostdin','-hide_banner','-v','error','-threads','4','-hwaccel','videotoolbox']
    if a>0:args+=['-ss',f'{(a-.01)*1001/24000:.9f}']
    args+=['-i',str(path),'-map','0:v','-an','-frames:v',str(n),'-filter_threads','4','-vf',f'v360=input=equirect:output=flat:w={w}:h={h}:h_fov=102:v_fov=69.58:interp=lanczos,format=gray','-fps_mode','passthrough','-f','rawvideo','-']
    data=sp.check_output(args);return np.frombuffer(data,np.uint8).reshape(n,h,w)
def flow(arr):
    av=[]
    for a,b in zip(arr,arr[1:]):
        f=cv2.goodFeaturesToTrack(a,maxCorners=240,qualityLevel=.005,minDistance=10,blockSize=5)
        if f is None:continue
        nxt,ok,err=cv2.calcOpticalFlowPyrLK(a,b,f,None,winSize=(27,27),maxLevel=3)
        rev,ok2,_=cv2.calcOpticalFlowPyrLK(b,a,nxt,None,winSize=(27,27),maxLevel=3)
        valid=(ok&ok2).ravel().astype(bool)&(np.linalg.norm(f-rev,axis=-1).ravel()<1.25)
        if np.sum(valid)>=9:
            delta=np.linalg.norm(nxt-f,axis=-1).ravel()
            av.append([float(np.median(delta[valid])),float(np.percentile(delta[valid],85)),float(np.sum(valid))])
    mad=np.mean(np.abs(arr[1:].astype('f')-arr[:-1]),axis=(1,2))
    return dict(frame_median_px_p50_p85_n=np.round(np.median(av,axis=0),3).tolist(),kept=len(av),delta_luma=round(float(np.mean(mad)),4),mean_lap=round(float(np.mean([cv2.Laplacian(a,cv2.CV_32F).var()for a in arr])),3))
def compare_common(old,high):
    """Measure both displays on the same patches with bidirectional consistency.
    Independent feature pools are biased by the number of fast edges they lose.
    Reject matches where the tracks actually refer to different features.
    """
    rows=[]
    def track(a,b,f):
        opts=dict(winSize=(27,27),maxLevel=4)
        nxt,ok,err=cv2.calcOpticalFlowPyrLK(a,b,f,None,**opts)
        rev,ok2,_=cv2.calcOpticalFlowPyrLK(b,a,nxt,None,**opts)
        valid=(ok&ok2).ravel().astype(bool)&(np.linalg.norm(f-rev,axis=-1).ravel()<1.15)
        return nxt,valid
    for i,(a,b) in enumerate(zip(old,old[1:])):
        # Restrict to static surroundings, keeping out the lower first-person arms.
        mask=np.ones_like(a); mask[round(.65*a.shape[0]):]=0
        f=cv2.goodFeaturesToTrack(a,maxCorners=440,qualityLevel=.0025,minDistance=6,blockSize=5,mask=mask)
        if f is None:continue
        q,ok=track(a,b,f)
        mid,v1=track(high[2*i],high[2*i+1],f)
        multi,v2=track(high[2*i+1],high[2*i+2],mid)
        norm=lambda v:np.linalg.norm(v,axis=-1).ravel()
        diff=norm(multi-q)
        same=ok&v1&v2&(diff<1.5)&(norm(q-f)>=2)
        if not np.any(same):continue
        rows.append(np.stack((norm(q-f),norm(mid-f),norm(multi-mid),diff),axis=1)[same])
    if not rows:return {}
    obs=np.vstack(rows)
    return dict(starts=len(rows),matched=len(obs),median_px_standard=round(float(np.median(obs[:,0])),3),
        median_px_hfr=round(float(np.median(obs[:,1:3])),3),ratio_median=round(float(np.median(obs[:,1:3].mean(axis=1)/obs[:,0])),3),
        end_error_median_px=round(float(np.median(obs[:,3])),3))
def test(p1,l1,p2,l2,n,name):
    v=get(p1,l1,n)
    u=get(p2,l2,n*2)
    absolute=round(float(np.mean(np.abs(u[::2].astype('f')-v))),4)
    half=np.mean(np.abs(u[1::2].astype('f')-u[::2]),axis=(1,2))
    summary=dict(same_features=compare_common(v,u),standard=flow(v),hfr=flow(u),halfsampled=flow(u[::2]),mean_even_difference=absolute,nonduplicated=int(np.sum(half>0)),n=n)
    assert int(np.sum(half>0))>=n*.95
    print(name,summary,flush=True)
    (d/(name+'.flow.json')).write_text(json.dumps(summary,indent=2))
if __name__=='__main__':
 if 'probe' in sys.argv:test(P('work/v05/rock.mp4'),50,d/'rock-set.mp4',0,48,'entry')
 else:
    folder=cloud_release
    for t,key in [(1272,'leap'),(1392,'long'),(1878,'fall'),(3318,'launch'),(3965,'spray'),(4120,'walls'),(4310,'turn'),(4540,'arch'),(4700,'orbit'),(4768,'bank'),(4828,'thrust')]:
        test(folder/'FirstFlight_05_8K_360.mp4',t,folder/'FirstFlight_05_8K_48fps_360.mp4',t,48,key)
