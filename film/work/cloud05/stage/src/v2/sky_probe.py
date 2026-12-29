"""Compare sample integration at the same position and 102-degree gaze as the headset movie."""
from pathlib import Path as P
import os,sys,subprocess as sp,numpy as np,cv2
cv2.setNumThreads(1)
base=P('work/cloud')
old=P('../../flight05/stage')
gaze=np.loadtxt(old/'work/mirror48/head.tsv')
def view(frame,yaw=0,pitch=0,ww=1440):
    a,b=gaze[frame,1:]
    yaw=(yaw+a+180)%360-180-a
    h=ww*9//16
    return f'v360=input=equirect:output=flat:w={ww}:h={h}:h_fov=102:v_fov=69.58:yaw={a+yaw:.6f}:pitch={b+pitch:.6f}:interp=lanczos'
def put(frame,data,folder,w,h,extra):
    for name,yaw,pitch in extra:
        path=folder/f'{frame}{name}.png'
        args=['ffmpeg','-nostdin','-v','error','-xerror','-y','-f','rawvideo','-pixel_format','bgra','-video_size',f'{w}x{h}','-i','-','-filter_threads','5','-vf',view(frame,yaw,pitch),'-frames:v','1','-update','1',str(path)]
        sp.run(args,check=True,input=data)
def render(tag,frames,w=4096,extra=[('',0,0)]):
    h=w//2
    folder=base/tag;folder.mkdir(exist_ok=True)
    with sp.Popen(['work/flight',str(w),'0',str(len(frames)),'4','1'],env=dict(os.environ,FRAMES=','.join(str(i/2)for i in frames)),stdout=sp.PIPE) as ph:
        for f in frames:
            data=ph.stdout.read(w*h*4)
            assert len(data)==w*h*4
            put(f,data,folder,w,h,extra)
        assert ph.wait()==0
if __name__=='__main__':
    tag=sys.argv[1]
    frames=[round(float(x)*2)for x in sys.argv[3:] if x!='all']
    extra=[('',0,0),('_back',174,7),('_side',78,0),('_down',0,-47)] if 'all'in sys.argv else [('',0,0)]
    render(tag,frames,int(sys.argv[2]),extra)
