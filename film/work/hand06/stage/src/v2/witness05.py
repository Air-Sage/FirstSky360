"""Verify short samples against released 8K timelines, with no render-cache input except the clay pass."""
import subprocess as sp,sys,json,hashlib
from pathlib import Path as P
from cloud_target import dest as cloud_release
import numpy as np
sys.path[:0]=['src','../tools']
import twin
twin.SPF=1001
dest=cloud_release
v5=dest/'FirstFlight_05_8K_48fps_360.mp4'
v4=dest.parent/'04_远跃与太空/FirstFlight_04_8K_48fps_360.mp4'
proof=dest/'FirstFlight_05_Roll_12s_8K_48fps_360.mp4'
quadrants=dest/'FirstFlight_04_vs_05_Roll.mp4'
def packets():
    reel=json.loads(P('work/highlights05/reel.json').read_text())
    master=twin.inspect(v5)[1]
    assert len(master)==9762 and len(twin.inspect(v5,True)[1])==9544
    record={}
    for m,intervals in [(proof,[[4590,4881]]),(dest/'39秒动作试看'/reel['sphere'],reel['ranges'])]:
        part=twin.inspect(m)[1]
        expected=[pkt for l,r in intervals for pkt in master[l*2:r*2]]
        h=twin.digest(part)
        assert len(expected)==len(part) and h==twin.digest(expected),m
        print(m.name,len(part),'matches',h)
        record[m.name]=dict(frames=len(part),ranges=intervals,digest=h)
    return record
def decode(path,mode=None):
    args=['ffmpeg','-v','error','-xerror','-nostdin','-threads','3']
    if mode=='vr':args+=['-hwaccel','videotoolbox']
    if mode:args+=['-ss','%.10f'%((4590-.02)*1001/24000)]
    if mode=='vr':vf='v360=input=equirect:output=flat:w=1280:h=720:h_fov=102:v_fov=69.58:interp=lanczos,format=yuv420p,'
    elif mode=='upper':vf='scale=1280:720:flags=lanczos,format=yuv420p,'
    else:vf=''
    n=291 if mode=='upper' else 582
    w,h=(320,180) if mode else (640,360)
    vf+=f'scale={w}:{h}:flags=area,format=yuv420p,extractplanes=y'
    args+=['-i',str(path),'-an','-sn','-map','0:v:0','-fps_mode','passthrough','-filter_threads','3','-vf',vf,'-frames:v',str(n),'-f','rawvideo','-']
    return np.frombuffer(sp.check_output(args),'u1').reshape((n,h,w))
def sample():
    ticks=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-of','json','-show_entries','packet=pts,duration:stream=time_base',str(quadrants)])
    ticks=json.loads(ticks)
    assert ticks['streams'][0]['time_base']=='1/48000'
    assert sorted((x['pts'],x['duration'])for x in ticks['packets'])==[(i*1001,1001)for i in range(582)]
    q=decode(quadrants)
    record=[]
    for i,path in enumerate((dest.parent/'FirstFlight_1080p_EN_ZH.mp4',P('work/quad04/white.mp4'),v4,v5)):
        raw=decode(path,'upper' if i<2 else 'vr')
        row,col=divmod(i,2)
        a=q[:,row*180+26:row*180+178,col*320+2:col*320+318]
        b=raw[:,26:178,2:318]
        errors=[]
        for batch in range(0,582,48):
            frame=np.arange(batch,min(batch+48,582))
            idx=frame//2 if i<2 else frame
            errors.extend(abs(a[frame].astype('i2')-b[idx]).mean(axis=(1,2)))
        z=dict(path=path.name,checks=len(errors),luma_MAE=float(np.mean(errors)),worst=float(np.max(errors)),index=int(np.argmax(errors)))
        print('pane',i+1,z)
        record.append(z)
        assert z['luma_MAE']<2 and z['worst']<5
    return record
if __name__=='__main__':
    data=dict(hevc=packets(),panes=sample(),passed=True)
    P('work/v05/witness.json').write_text(json.dumps(data,indent=2))
