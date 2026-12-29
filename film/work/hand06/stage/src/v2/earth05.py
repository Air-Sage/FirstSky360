"""Measure the disc normal in the actual decoded equirectangular frames.
Search across Earth radii in a broad 2-D strip. Fit the normal from the
observed limb pixels in 3D. No 2-D rotation of any picture is involved.
"""
from pathlib import Path as P
from cloud_target import dest as cloud_release
import numpy as np,cv2,math,sys,json,subprocess as sp
cv2.setNumThreads(1)
q=np.fromfile('work/path.bin','<f4').reshape(-1,24).astype('d')
dest=cloud_release
d=P('work/v05')
W,H=2304,1152
R=6371000.
u=np.linspace(-48,48,201)[None,:]*np.pi/180
off=np.linspace(-11,11,221)[:,None]*np.pi/180
def spherical(u,y,p,r):
    x=np.sin(u)*np.cos(y);z=np.cos(u)*np.cos(y);y=np.sin(y)
    h=y*math.cos(p)-z*math.sin(p)
    z=z*math.cos(p)+y*math.sin(p)
    return np.dstack((x*math.cos(r)+h*math.sin(r),h*math.cos(r)-x*math.sin(r),z))
def fit(frame,row):
    k=row[3];h,p,r=row[1],row[5],row[6]
    loss=math.acos(R/(R+h))
    rays=spherical(u,off-loss,p,r)
    x=(W*.5-.5+np.arctan2(rays[:,:,0],rays[:,:,2])*(W/(2*math.pi))).astype('f')
    y=(H*.5-.5-np.arcsin(rays[:,:,1])*(H/math.pi)).astype('f')
    v=cv2.remap(frame,x,y,cv2.INTER_LINEAR).astype('d')
    central=v[:,np.abs(u[0])<9]
    mid=np.median(central,axis=1)
    g=-np.gradient(cv2.GaussianBlur(mid[:,None],(1,17),sigmaX=2.4)[:,0])
    delta=float(np.degrees(off[np.argmax(g[2:-2])+2,0]))
    contrast=np.median(mid[:70])-np.median(mid[-40:])
    # From dark space inward, where air becomes visible. Robust small circle
    # fit rejects clouds, forearms and fingers crossing the limb.
    obs=[]
    for level in (22,32,44,58):
        mask=(v>level)
        t=(mask[1:-1]&mask[:-2]&~mask[2:])
        i=len(t)-np.argmax(t[::-1],axis=0)
        j=np.arange(len(i))
        valid=np.any(t,axis=0)&(i>=4)&(i<len(v)-5)&(np.median(v[-12:],axis=0)<level)
        pc=rays[i,j,:]
        for _ in range(4):
            if valid.sum()<42:break
            sub=pc[valid]
            point=np.median(sub,axis=0)
            center=sub.mean(axis=0)
            normal=np.linalg.svd(sub-center,full_matrices=False)[2][-1]
            if normal[2]*np.sin(p)+np.cos(p)*(normal[0]*np.sin(r)+normal[1]*np.cos(r))<0:normal=-normal
            res=np.abs((pc-center)@normal)
            valid=valid&(res<max(.006,3.1*np.median(res[valid])))
        if valid.sum()<42:continue
        ang=math.degrees(math.atan2(-normal[0],normal[1]))
        if ang<0:ang+=360
        obs.append([ang,valid.sum(),math.degrees(math.asin(np.clip(-np.dot(normal,center),-1,1)))-math.degrees(loss)])
    if not obs:raise ValueError(('limb not found',k))
    ang,count,diff=np.median(obs,axis=0)
    theta=-math.degrees(r)
    # Coordinates of central meridian on the 102 x 69.58 rectilinear view
    ray=spherical(0.,-loss+math.radians(delta),p,r).reshape(3)
    px=.5+.5*ray[0]/ray[2]/math.tan(math.radians(51))
    py=.5-.5*ray[1]/ray[2]/math.tan(math.radians(34.79))
    return [k,theta,ang,ang-theta,count,math.degrees(loss),delta,contrast,px,py,diff]
def run(mode,path=None):
    test=mode=='test'
    rate=1 if mode=='standard' else 2
    if path is None:
        path=dest/('FirstFlight_05_Roll_12s_8K_48fps_360.mp4' if test else 'FirstFlight_05_8K_'+('48fps_' if rate==2 else '')+'360.mp4')
    start=4719; origin=4590 if test else 0; a=q[start*2::2//rate]
    cmd=['ffmpeg','-nostdin','-v','error','-threads','4','-xerror','-hwaccel','videotoolbox','-ss','%.10f'%((start-origin-.035)*1001/24000),'-i',str(path),'-map','0:v','-an','-frames:v',str(len(a)),'-filter_threads','3','-vf',f'scale={W}:{H}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    items=[]
    with sp.Popen(cmd,stdout=sp.PIPE)as read:
        for row in a:
            raw=read.stdout.read(W*H);assert len(raw)==W*H
            items.append(fit(np.frombuffer(raw,'u1').reshape(H,W),row))
        assert read.wait()==0
    arr=np.array(items)
    labels=['frame','angle','observed','error','rays','dip','glow','contrast','x','y','rimOffset']
    metrics={labels[i]:np.percentile(arr[:,i],[0,5,50,95,100]).tolist()for i in [3,4,6,7,8,9,10]}
    metrics['absError']=np.percentile(np.abs(arr[:,3]),[0,5,50,95,100]).tolist()
    for k,t in metrics.items():print(k,np.round(t,4))
    for f in [4719,4789,4847,4854,4880]:print(f,arr[(f-start)*rate].round(3))
    (d/f'earth-{mode}.json').write_text(json.dumps(dict(file=path.name,frames=len(a),labels=labels,metrics=metrics,observations=items),indent=1))
    assert np.all(np.diff(arr[:,5])>0)
    assert arr[:,7].min()>10 and np.min(arr[:,8:10])>.01 and np.max(arr[:,8:10])<.99
    assert arr[0,9]>.5 and arr[70*rate,8]>.5 and abs(arr[70*rate,9]-.5)<.04 and arr[-1,9]<.5
    assert np.median(np.abs(arr[:,6]))<2.5 and np.percentile(np.abs(arr[:,3]),95)<2 and abs(arr[-1,2]-180)<1.5
    print('PASS',path.name,len(a))
if __name__=='__main__':run(sys.argv[1])
