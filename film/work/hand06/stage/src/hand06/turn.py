"""Continuous right-hand inspection take on the in-file pose controls.
Native 3D and Cycles, not a crop or a plate animation.
"""
from pathlib import Path as P
import math,bpy,sys,os,subprocess as sp,numpy as np,time,json
from mathutils import Vector,Quaternion
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from rig import sm
from check_bank import cache
from PIL import Image
out=P('work/studio/turn');out.mkdir(exist_ok=True)
film=P('work/studio/FirstFlight_06_Hand.blend')
bpy.ops.wm.open_mainfile(filepath=str(film.resolve()),load_ui=False)
s=bpy.context.scene
n,m,k,t,rest,banks,thumb=cache(P('work/hand')/os.getenv('RIG','close'))
pos=(banks[0,:,:,:3]*.46+banks[1,:,:,:3]*.54)*[1.,-1.,1.]
rnd=s.render
rnd.resolution_x=1920;rnd.resolution_y=1080
rnd.threads_mode='FIXED';rnd.threads=int(os.getenv('NTHREAD','7'))
s.cycles.device='CPU';s.cycles.use_denoising=True
s.cycles.use_animated_seed=False;s.cycles.seed=4
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.025
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=12
s.render.use_persistent_data=True
control=next(o for o in s.objects if 'Grip' in o)
control['Playback']=False
num=288
keys=PchipInterpolator([0.,.083,.176,.28,.347,.425,.562,.671,.80,.916,1.],[.115,.042,.167,.604,.938,1.,1.,.78,.248,.019,.061])
def course(f):
    t=f/(num-1);g=float(keys(t))
    az=math.radians(14.-207.*(.36*t+.64*t*t*(3.-2.*t)))
    el=math.radians(16.+14.*math.sin(5.4*t+.55))
    roll=math.radians(-38.+64.*sm(.12,.915,t))
    eye=np.array([math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)])
    centre=np.array([-.006,.013*g,.063-.032*g])
    w=k*g;i=min(int(w),k-1);r=w-i
    v=pos[i]*(1-r)+pos[i+1]*r
    q=Vector(-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),roll)
    view=np.array(q.to_matrix());cam=centre+.704*eye
    v=(v-cam)@view
    uv=v[:,:2]/(-v[:,2:])
    top,bottom,left,right=uv[:,1].max(),uv[:,1].min(),uv[:,0].min(),uv[:,0].max()
    cx=(left+right)*.5
    cy=(top+bottom)*.5-.012
    height=max(top-cy,cy-bottom)
    wd=max(right-cx,cx-left)
    lens=min(102.,.422*36.*9./16./height,.402*36./wd)
    return g,q,cam,view,np.array([lens,cx,cy]),uv
plan=[course(f) for f in range(num)]
smooth=gaussian_filter1d(np.stack([v[4]for v in plan]),sigma=6.,axis=0,mode='nearest')
report=[]
for f,(g,q,cam,mat,_,uv) in enumerate(plan):
    lens,x,y=smooth[f]
    e=(uv-[x,y])*np.array([lens/36.,lens/20.25])+.5
    lo=e.min(0);hi=e.max(0)
    report.append([float(x) for x in (*lo,*hi,g,lens)])
a=np.array(report)
print('bounds',np.round(a[:,:2].min(0),3),np.round(a[:,2:4].max(0),3),flush=True)
assert a[:,:2].min()>.024 and a[:,2:4].max()<.976
(out/'framing.json').write_text(json.dumps(report))
def pose(f):
    g,rot,eye,_,_,_=plan[f]
    lens,x,y=smooth[f]
    control['Grip']=g;control.update_tag(refresh={'OBJECT'})
    s.camera.location=eye;s.camera.rotation_euler=rot.to_euler()
    s.camera.data.lens=float(lens)
    s.camera.data.shift_x=x*lens/36.
    s.camera.data.shift_y=y*lens/36.
    s.frame_set(f%144+1)
    bpy.context.view_layer.update()
def frame(f):
    pose(f)
    tmp=out/'turn.png'
    s.render.filepath=str(tmp.resolve())
    bpy.ops.render.render(write_still=True)
    return tmp
if sys.argv[1]=='test':
    s.cycles.samples=5;rnd.resolution_percentage=30
    files=[]
    for f in [0,38,57,80,101,129,158,178,200,228,261,287]:
        img=frame(f)
        img.rename(out/f'frame{f}.png')
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-framerate','1','-pattern_type','glob','-i',str(out/'frame*.png'),'-vf','scale=384:216,tile=3x4:padding=1:color=0x142532','-frames:v','1','-q:v','2','-update','1',str(out/'test.jpg')],check=True)
else:
    s.cycles.samples=int(os.getenv('SAMPLES','32'))
    s.cycles.adaptive_min_samples=10
    rnd.resolution_percentage=100
    start,end=map(int,sys.argv[2:4]);part=int(os.getenv('PART','48'))
    for lo in range(start,end,part):
        hi=min(lo+part,end);name=out/f'take_{lo:03}_{hi:03}.mp4'
        if name.exists():continue
        now=time.monotonic();tmp=name.with_suffix('.writing.mp4')
        with sp.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','image2pipe','-vcodec','png','-framerate','24','-i','pipe:0','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p','-filter_threads','2','-an','-c:v','libx264','-preset','slow','-crf','14.5','-pix_fmt','yuv420p','-g','48','-threads','4','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000',str(tmp)],stdin=sp.PIPE)as proc:
            for j in range(lo,hi):
                file=frame(j);proc.stdin.write(file.read_bytes());proc.stdin.flush()
                if (j-lo)%4==0:print('frame',j,round((time.monotonic()-now)/(j-lo+1),3),'s/f',flush=True)
            proc.stdin.close()
            assert proc.wait()==0
        meta=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',tmp]))['streams'][0]
        assert int(meta['nb_frames'])==hi-lo
        tmp.replace(name)
