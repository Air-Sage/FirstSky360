"""Synchronised 0.5x study from the supplied English master and the
reconstructed 06 contact take. Half times on the left hold the original
exposure. Every exposure on the right is a different physical render."""
from pathlib import Path as P
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
import os,sys,subprocess as sp,json,hashlib,time
from fractions import Fraction
import numpy as np
out=P('work/contact')
dest=P('../../../delivery/06_手部重制')
source=P('../../../delivery/FirstFlight_1080p_EN_ZH.mp4')
movie=out/'FirstFlight_06_Contact_Slow_1080p.mp4'
W,H=1920,1080
mint='#abeee2';gray='#b3c6d3';white='#f2f7fa';bg='#091118';low='#718796'
slots=24
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as r:
        for seg in iter(lambda:r.read(1<<22),b''):h.update(seg)
    return h.hexdigest()
@lru_cache(maxsize=None)
def font(style,pt):
    if style=='mono':return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',pt)
    return ImageFont.truetype('/System/Library/Fonts/STHeiti '+('Medium' if style=='bold' else 'Light')+'.ttc',pt,index=1)
@lru_cache(maxsize=1)
def frames():
    import touch_fit
    return touch_fit.film()
def grade(im,i):
    from scipy.interpolate import PchipInterpolator
    # A single fixed display curve across all 192 rendered exposures.
    # Preserve the source exposure on the left. The right receives the
    # cold blacks and warm, rolled-off ice highlights of the reference.
    x=[0,15,28,42,65,92,130,163,193,226,255]
    v=[[2,4,11,23,44,76,130,179,199,224,246],
       [3,7,16,35,58,88,133,181,200,224,244],
       [5,9,18,39,66,96,137,172,187,213,236]]
    colors=np.stack([PchipInterpolator(x,y)(np.arange(256))for y in v],axis=1)
    q=colors[np.asarray(im),np.arange(3)].astype(np.float32)
    grain=np.random.default_rng(712986+i).normal(size=(*q.shape[:2],1))
    q+=grain*(.74+.94*np.sin(np.pi*q[:,:,1:2]/255.))
    return Image.fromarray(np.clip(q+.5,0,255).astype('uint8'))
def split(i,path):
    dst=Image.new('RGB',(W,H),bg)
    frame=2982+i//2
    for dx,img in [(36,Image.fromarray(frames()[i//2][:,:,::-1])),(972,Image.open(path).convert('RGB'))]:
        im=img.resize((912,873),Image.Resampling.LANCZOS)
        dst.paste(grade(im,i) if dx==972 else im,(dx,99))
    d=ImageDraw.Draw(dst)
    def text(x,y,value,kind='regular',size=30,colour=white,anchor='lm'):
        d.text((x,y),value,font=font(kind,size),fill=colour,anchor=anchor)
    def label(x,num,title):
        d.rounded_rectangle((x,30,x+57,72),radius=9,fill='#18363c')
        text(x+29,51,num,'mono',24,mint,'mm')
        text(x+76,51,title,'bold',35)
    d.polygon([(36,72),(63,35),(93,29),(74,59),(58,64),(78,40),(47,68)],fill='#fa524e')
    text(112,51,'电影原片','bold',35)
    label(972,'06','手部重制')
    text(948,53,'右拳触雪   /   原片局部','regular',25,gray,'rm')
    text(1883,53,'侧面机位   /   半速回放','regular',25,gray,'rm')
    text(36,1023,f'F{frame:04}','mono',34,mint)
    x0,x1=185,1445
    t=round(x0+(x1-x0)*i/191.)
    d.rounded_rectangle((x0,1022,x1,1026),radius=2,fill='#364856')
    if t>x0+4:d.rounded_rectangle((x0,1022,t,1026),radius=2,fill=mint)
    for mark in [3013,3026,3043]:
        xx=round(x0+(x1-x0)*(mark-2982)*2/191)
        d.ellipse((xx-6,1018,xx+6,1030),fill=mint if xx<=t else '#91a7b4')
    d.ellipse((t-10,1014,t+10,1034),fill=white)
    action='右手下落' if frame<3013 else '四指收拢' if frame<3026 else '拳峰触雪' if frame<3032 else '拇指内收' if frame<3043 else '握紧蓄力'
    text(1498,1025,action,'bold',31,white)
    text(1884,1024,'0.50 ×','mono',32,gray,'rm')
    return dst
def take(lo):
    return out/f'motion_{lo:03}_{lo+slots:03}.mp4'
def validate(p,n):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_entries','packet=pts,duration','-of','json',p]))
    assert len(meta['streams'])==1
    v=meta['streams'][0]
    assert v['codec_name']=='h264'and int(v['nb_frames'])==n and v['avg_frame_rate']=='24000/1001'
    assert v['width']==W and v['height']==H and v['color_space']=='bt709'
    assert sorted(e['pts']for e in meta['packets'])==[1001*j for j in range(n)]
    assert int(v['duration_ts'])*Fraction(v['time_base'])==Fraction(n*1001,24000)
    sp.run(['ffmpeg','-nostdin','-v','error','-threads','2','-xerror','-i',p,'-an','-f','null','-'],check=True)
def build(render,lo=0,hi=192):
    assert lo%slots==hi%slots==0
    for first in range(lo,hi,slots):
        path=take(first);tmp=path.with_suffix('.writing.mp4')
        if path.exists():validate(path,slots);continue
        assert not tmp.exists()
        seed=time.monotonic()
        args=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-n','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24000/1001','-i','pipe:0','-filter_threads','2','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+bicubic,setsar=1,format=yuv420p','-an','-c:v','libx264','-crf','13.75','-preset','slow','-threads','3','-g',str(slots),'-profile:v','high','-level:v','4.2','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000','-movie_timescale','24000',tmp]
        with sp.Popen(args,stdin=sp.PIPE)as encoder:
            for i in range(first,first+slots):
                path_im=render(i,'current')
                img=split(i,path_im)
                encoder.stdin.write(img.tobytes())
                if i in (0,26,62,88,104,136,191):img.save(out/f'proof{i:03}.jpg',quality=96)
                print('Macro',i+1,'/192',round((time.monotonic()-seed)/(i+1-first),2),'s/f',flush=True)
            encoder.stdin.close();assert encoder.wait()==0
        validate(tmp,slots);tmp.replace(path)
def finish(publish=False):
    parts=[take(j)for j in range(0,192,slots)]
    for p in parts:validate(p,slots)
    plan=out/'press.ffconcat'
    plan.write_text('ffconcat version 1.0\n'+''.join(f"file '{p.name}'\nduration 1.001\n" for p in parts))
    if not movie.exists():
        tmp=movie.with_suffix('.writing.mp4')
        sp.run(['ffmpeg','-nostdin','-n','-v','error','-xerror','-f','concat','-safe','0','-i',plan,'-map_metadata','-1','-map_chapters','-1','-an','-c:v','copy','-metadata','title=初次飞行 06 · 右拳触雪 · 原片与侧视慢放','-video_track_timescale','24000','-movie_timescale','24000','-movflags','+faststart',tmp],check=True)
        validate(tmp,192);tmp.rename(movie)
    validate(movie,192)
    f=dict(file=movie.name,sha256=sha(movie),source=sha(source),scene=sha(P('../pivot/work/studio/FirstFlight_06_Contact.blend')),frames=192,start=2982,speed=.5,duration=8.008,approved=True)
    (out/'motion.json').write_text(json.dumps(f,indent=2))
    if publish:
        assert f['scene']==sha(dest/'FirstFlight_06_Contact.blend')
        dst=dest/movie.name
        if not dst.exists():os.link(movie,dst)
        assert sha(dst)==f['sha256']
    print('Side study validated',f)
if __name__=='__main__':
    if 'test'in sys.argv:
        for j in (3013,3026,3050):
            p=out/f'camD{j}.png'
            split((j-2982)*2,p if p.exists()else out/f'camB{j}.png').save(out/f'pref{j}.jpg',quality=95)
    else:finish('--publish'in sys.argv)
