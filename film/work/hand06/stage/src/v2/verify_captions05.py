"""Validate the actual encoded text, including camera projection, component
contrast and visibility at all captioned instants of the desktop head demo.
The native sphere captions are locked relative to the starting view.
"""
from pathlib import Path as P
from cloud_target import dest as cloud_release
import csv,json,subprocess as sp,numpy as np,cv2,sys,math
fps=24000./1001.
folder=cloud_release
labels=np.fromfile('work/captions.bin','u1').reshape(16,176,2048)
times=json.loads(P('work/subtimes.json').read_text())[:15]
titles=json.loads(P('work/score04.json').read_text())['captions']
head=np.loadtxt('work/mirror04/head.tsv')[:,1:]*np.pi/180.
render=np.fromfile('work/capidx.bin','u1')
assert len(times)==len(titles)==15 and render.shape==(4881,)
assert times==[x[:2]for x in titles]
srt=(folder.parent/'FirstFlight.zh-Hans.srt').read_text(encoding='utf-8-sig').splitlines()
def project(y,x):
    px=(x+.5-1024)*1.072/2048
    py=(88-y-.5)*1.072/2048
    return px,py*np.cos(.324)-np.sin(.324),py*np.sin(.324)+np.cos(.324)
def viewport(rays,angle):
    xx,yy,zz=rays
    ay,ap=angle
    x=xx*np.cos(ay)-zz*np.sin(ay)
    d=xx*np.sin(ay)+zz*np.cos(ay)
    y=yy*np.cos(ap)-d*np.sin(ap)
    z=yy*np.sin(ap)+d*np.cos(ap)
    return 960+x/z/.00128635121-.5,540-y/z/.00128635121-.5
def sphere(rays):
    x,y,z=rays
    return 3840+np.arctan2(x,z)/np.pi*3840-.5,1920-np.arctan2(y,np.hypot(x,z))/np.pi*3840-.5
def sample(path,start,smooth=False,flat=False):
    multiplier=2 if smooth else 1
    stamp=(start*multiplier-.075)/(multiplier*fps)
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-hwaccel','videotoolbox','-ss','%.10f'%stamp,'-i',str(path),'-frames:v','1','-map','0:v','-an','-filter_threads','3','-vf','format=gray','-f','rawvideo','pipe:1']
    res=sp.check_output(cmd)
    return np.frombuffer(res,'u1').reshape((1080,1920)if flat else(3840,7680))
def test(style, path=None):
    if path is None:
        path=folder/{'standard':'FirstFlight_05_8K_360.mp4','smooth':'FirstFlight_05_8K_48fps_360.mp4','flat':'FirstFlight_05_PICO_Preview_1080p.mp4','flat48':'FirstFlight_05_PICO_Preview_48fps_1080p.mp4'}[style] if style!='old' else folder.parent/'FirstFlight_8K_360.mp4'
    flat=style.startswith('flat')
    twice=style in ('smooth','flat48')
    gaze=head if not twice else np.loadtxt('work/mirror48/head.tsv')[:,1:]*np.pi/180
    if twice:assert np.allclose(gaze[::2],head)
    actual=np.zeros(4881,dtype='u1')
    checks=[]
    cols=np.arange(2048);rows=np.arange(176)
    v,u=np.meshgrid(rows,cols,indexing='ij')
    rays=project(v,u)
    for i,(start,end) in enumerate(times,1):
        actual[start:end]=i
        assert titles[i-1][2] in srt
        mid=(start+end)//2
        template=labels[i]
        y,x=np.where(template>90)
        p,q=np.meshgrid([min(x)-4,max(x)+4],[min(y)-4,max(y)+4])
        corners=project(q,p)
        margins=[]
        rate=2 if twice else 1
        for f in range(start*rate,end*rate):
            dx,dy=viewport(corners,gaze[f])
            margins.append(min(dx.min(),dy.min(),1920-dx.max(),1080-dy.max()))
        assert min(margins)>35
        white=template>=228
        shadow=(template<40)&(cv2.dilate(template,np.ones((7,7),dtype=np.uint8))>180)
        contrasts=[]
        for step in range(rate):
            a,b=viewport(rays,gaze[rate*mid+step]) if flat else sphere(rays)
            img=sample(path,mid+step/rate,smooth=twice,flat=flat)
            rect=cv2.remap(img,a.astype('f'),b.astype('f'),cv2.INTER_LINEAR)
            contrasts.append(float(rect[white].mean()-rect[shadow].mean()))
        contrast=min(contrasts)
        checks.append(dict(index=i,mid=mid,from_frame=start,until=end,contrast=round(contrast,2),minimum_edge_px=round(float(min(margins)),1)))
    assert np.array_equal(actual,render)
    o=dict(source=path.name,cues=checks,total_frames=len(np.where(actual>0)[0]),worst_contrast=min(x['contrast']for x in checks),minimum_demo_margin=min(x['minimum_edge_px']for x in checks))
    (P('work/v05')/('captions_'+style+'.json')).write_text(json.dumps(o,ensure_ascii=False,indent=2))
    print(style,len(checks),'cues',o['total_frames'],'frames',o['worst_contrast'],'contrast, margin',o['minimum_demo_margin'],'px',flush=True)
    assert o['worst_contrast']>(53 if flat else 85)
if __name__=='__main__':
    for style in sys.argv[1:]:test(style)
