"""Independent visual audit of delivered samples, including the sphere's seam,
cuts, and timing. Compare every 23.976 frame to its 47.952 counterpart.
Reads 2:1 monochrome proxies straight from the two compressed VR files.
"""
import subprocess as sp, json,sys,cv2,numpy as np
from pathlib import Path as P
from cloud_target import dest as cloud_release
cv2.setNumThreads(1)
dest=cloud_release
save=P('work/hfr')
W,H=768,384
band=np.sin(np.pi*(np.arange(H)+.5)/H);band/=band.sum()
cuts=[3542,3793,4050,4590]
def read(f,n):
    cmd=['ffmpeg','-v','error','-hide_banner','-xerror','-nostdin','-hwaccel','videotoolbox','-threads','2','-i',str(f),'-map','0:v:0','-an','-frames:v',str(n),'-filter_threads','3','-vf',f'scale={W}:{H}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    return sp.Popen(cmd,stdout=sp.PIPE)
def advance(rd):
    data=rd.stdout.read(W*H)
    assert len(data)==W*H,(rd.poll(),len(data))
    return np.frombuffer(data,'u1').reshape(H,W)
def d(a,b):return float(np.dot(cv2.absdiff(a,b).mean(axis=1),band))
def stat(v):return np.round(np.percentile(v,[0,50,95,99,100]),4).tolist()
def main(a,b,t,n,tag):
    dif=[];steps=[];motion=[];closer=[];ratio=[];seam=[];angles=[];prior=None;s0=None
    with read(a,n)as rd,read(b,n*2)as hi:
        for i in range(n):
            x=advance(rd);u,v=advance(hi),advance(hi)
            dif.append(d(x,u))
            if prior is not None:
                l=d(prior,u);steps.append(l);motion.append(d(s0,x))
                if i+t not in cuts:
                    better=d(x,prior)-dif[-1]
                    if better<-.1:closer.append([i+t,'early',round(better,4)])
                    if l>=.1 and steps[-2]>=.1:ratio.append([i+t,steps[-2]/l])
            r=d(u,v);steps.append(r)
            if d(x,v)-dif[-1]<-.1:closer.append([i+t,'late',round(d(x,v)-dif[-1],4)])
            for j in (u,v):
                edge=d(j[:,0:1],j[:,-1:])
                base=np.mean([d(j[:,k:k+1],j[:,k+1:k+2])for k in [0,1,2,W-2,W-3,W-4]])
                seam.append(edge/(.1+base))
            s0=x;prior=v
            if (i+1)%400==0:print('decoded',i+1,'/',n,flush=True)
        assert rd.wait()==0 and hi.wait()==0
    steps=np.array(steps);dif=np.array(dif);motion=np.array(motion)
    jump=[]
    for f in [576,1248,1321,1378,1462,1632,1728,1952,1958,1977,2070,2358,2934,3225,3264,3343,3542,3793,4050,4590,4638,4688,4719,4852]:
        j=(f-t)*2-1
        if 4<=j<len(steps)-4:
            base=np.median(np.r_[steps[j-3:j],steps[j+1:j+4]])
            jump.append([f,round(steps[j],4),round(steps[j]/max(.01,base),3),f in cuts])
    out={'start':t,'samples':n,'luma_matches':stat(dif),'step_luma':stat(steps),'frame_delta':stat(motion),'seam_ratio':stat(seam),'nonzero':int(np.count_nonzero(steps>0)),'timing_exceptions':len(closer),'top':[[t+int(j),round(float(dif[j]),4)]for j in np.argsort(dif)[-12:][::-1]],'timing_outliers':sorted(closer,key=lambda x:x[2])[:12],'half_step_ratio':stat(np.array(ratio)[:,1]),'edits':jump}
    # The 48p shutter covers 58.6% as much travel. At high speed that
    # legitimately changes contours at the same camera pose. Compare the
    # mismatch to a half-frame of real movement in those scenes as well.
    moving=steps[::2]>=4
    relative=dif[moving]/steps[::2][moving]
    out['active_samples']=int(sum(moving))
    out['same_pose_to_half_frame']=stat(relative) if len(relative) else None
    np.savez_compressed(save/(tag+'-diff.npz'),diff=dif,steps=steps,motion=motion,seam_ratio=seam)
    (save/(tag+'-comparison.json')).write_text(json.dumps(out,indent=2))
    for k in ['samples','luma_matches','step_luma','nonzero','half_step_ratio','timing_exceptions','seam_ratio','top','timing_outliers']:print(k,out[k],flush=True)
    print('image joins by frame, delta, ratio and scene cut',jump,flush=True)
    print('moving frames, pose difference relative to one half step',len(relative),out['same_pose_to_half_frame'])
    assert np.percentile(dif,95)<5
    if n==4881:assert np.median(dif)<1
    if np.any(~moving):assert np.median(dif[~moving])<1
    if len(relative):assert np.percentile(relative,95)<.45
    assert len(closer)<.04*n
    assert len(steps)==2*n-1 and np.count_nonzero(steps>0)>=.999*len(steps)
if __name__=='__main__':
    if '--corner' in sys.argv:main(P('work/v05/rock.mp4'),save/'gorge.mp4',4050,540,'bend')
    else:main(dest/'FirstFlight_05_8K_360.mp4',dest/'FirstFlight_05_8K_48fps_360.mp4',0,4881,'entire')
