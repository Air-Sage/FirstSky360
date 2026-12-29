"""12.137 s 05 inspection panel. Timebase is the original English AAC.
Upper row uses the matching original frame, lower row actual new midpoints.
Independent 04 and 05 initial views extracted from their native spheres.
"""
import json,sys,subprocess as sp,os,math,hashlib
from pathlib import Path as P
from cloud_target import dest as cloud_release
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from fractions import Fraction
dest=cloud_release
root=P('work/v05')
new=dest/'FirstFlight_05_Roll_12s_8K_48fps_360.mp4'
target=dest/'FirstFlight_04_vs_05_Roll.mp4'
tmp=root/(target.stem+'.writing.mp4')
ref=dest.parent/'FirstFlight_1080p_EN_ZH.mp4'
white=P('work/quad04/white.mp4')
fps=48000/1001
@lru_cache(maxsize=12)
def font(l,s):
    fam,n={'c':('STHeiti Medium',1),'m':('Menlo',1),'r':('Menlo',0),'e':('HelveticaNeue',1)}[l]
    return ImageFont.truetype('/System/Library/Fonts/'+fam+'.ttc',s,index=n)
def tag(draw,start,y,code,name,high=False):
    ink='#6ff4d8' if high else '#efefee'
    wide=round(114+font('c',28).getlength(name))
    draw.rounded_rectangle((start,y-27,start+wide,y+27),13,fill=(5,15,26,222))
    draw.text((start+19,y),code,font=font('m',26),fill=ink,anchor='lm')
    draw.line((start+69,y-13,start+69,y+13),fill='#73818a',width=2)
    draw.text((start+91,y-1),name,font=font('c',28),fill=ink,anchor='lm')
def plates():
    s=Image.new('RGBA',(2560,178))
    ink='#6ff4d8';d=ImageDraw.Draw(s)
    tag(d,28,53,'01','电影原片')
    tag(d,1309,53,'02','白模跟拍')
    tag(d,28,141,'04','原视角')
    tag(d,1309,141,'05','随身体翻转',True)
    d.rounded_rectangle((1087,26,1248,80),12,fill=(5,15,26,221))
    d.rounded_rectangle((2112,114,2529,168),12,fill=(5,15,26,221))
    data=json.loads(P('work/roll05/spin.json').read_text())['angle']
    for k in range(582):
        f=4590+k//2
        angle=data[k-192] if k>=192 else 0
        a=s.copy();w=ImageDraw.Draw(a)
        w.text((1169,53),f'F {f}',font=font('m',24),fill=ink,anchor='mm')
        w.line((2144,142,2334,142),fill='#4f6776',width=3)
        for x in [2144,2239,2334]:w.line((x,135,x,149),fill='#8aa2b5',width=2)
        end=2144+round(angle*190/180)
        w.line((2144,142,end,142),fill=ink,width=4);w.ellipse((end-6,136,end+6,148),fill=ink)
        label='云顶悬停' if k<192 else ('背朝地球' if angle>=179.5 else f'翻身 {round(angle)}°')
        w.text((2430,141),label,font=font('c',26),fill=ink,anchor='mm')
        yield a.tobytes()
def encode():
    assert not target.exists() and not tmp.exists()
    from space_source05 import space_source
    old=space_source()
    args=['ffmpeg','-v','error','-nostdin','-xerror','-stats_period','8','-progress','pipe:1']
    for src,seek in [(ref,True),(white,True),(old,False),(new,False)]:
        args+=['-threads','3']+(['-ss',f'{(4590-.02)*1001/24000:.10f}'] if seek else ['-hwaccel','videotoolbox'])+['-i',str(src)]
    args+=['-f','rawvideo','-pix_fmt','rgba','-s','2560x178','-framerate','48000/1001','-i','pipe:0']
    vr='v360=input=equirect:output=flat:w=1280:h=720:h_fov=102:v_fov=69.58:interp=lanczos,format=yuv420p,setsar=1,settb=1/48000,setpts=N*1001'
    film='scale=1280:720:flags=lanczos,format=yuv420p,setsar=1,fps=48000/1001:round=near,settb=1/48000,setpts=N*1001'
    mix=f"""[0:v]{film}[ref];[1:v]{film}[model];[2:v]{vr}[a];[3:v]{vr}[b];
    [4:v]scale=out_color_matrix=bt709,format=yuva420p,setsar=1,settb=1/48000,setpts=N*1001,split=2[u][l];
    [u]crop=2560:90:0:0[ord];[l]crop=2560:88:0:90[labels];
    [ref][model]hstack=inputs=2:shortest=1[upper];
    [upper][ord]overlay=x=0:y=0:shortest=1:repeatlast=0[head];
    [a][b]hstack=inputs=2:shortest=1[lower];
    [lower][labels]overlay=x=0:y=0:shortest=1:repeatlast=0[foot];
    [head][foot]vstack=inputs=2:shortest=1,setsar=1,drawbox=x=1278:y=0:w=4:h=ih:color=0x121a24:t=fill,drawbox=x=0:y=718:w=iw:h=4:color=0x121a24:t=fill[v]"""
    args+=['-filter_complex_threads','4','-filter_complex',mix,'-map','[v]','-map','3:a:0','-map_metadata','-1','-map_chapters','-1',
           '-c:v','libx264','-threads:v','5','-preset','fast','-crf','16.5','-maxrate','27M','-bufsize','39M','-profile:v','high','-g','72',
           '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-c:a','copy','-metadata:s:a:0','language=eng',
           '-metadata','title=初次飞行 05 · 翻身掠地 · 原片与前后两版对照','-fps_mode','passthrough','-video_track_timescale','48000','-movie_timescale','48000','-movflags','+faststart','-n',str(tmp)]
    with sp.Popen(args,stdin=sp.PIPE)as job:
        for data in plates():job.stdin.write(data)
        job.stdin.close()
        assert job.wait()==0
def validate():
    f=tmp if tmp.exists() else target
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-of','json','-show_streams',str(f)]))['streams']
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(2560,1440,'48000/1001',582)
    assert v['codec_name']=='h264' and not v.get('side_data_list',[]) and a['tags']['language']=='eng'
    for track in (v,a):assert int(track['duration_ts'])*Fraction(track['time_base'])==Fraction(582*1001,48000)
    h=sp.check_output(['ffmpeg','-v','error','-i',str(f),'-map','0:a','-c','copy','-f','hash','-hash','sha256','-']).decode().strip().split('=')[-1]
    assert h==json.loads((root/'test-audit.json').read_text())['aac_sha256']
    for i in (150,399,580):
        sp.run(['ffmpeg','-v','error','-threads','4','-nostdin','-y','-ss',f'{(i-.01)/fps:.8f}','-i',str(f),'-frames:v','1','-filter_threads','3','-vf','scale=1280:-2','-q:v','2','-update','1',f'work/roll05/panel{i}.jpg'],check=True)
    m=dict(passed=True,filename=target.name,frames=582,fps='48000/1001',sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size,aac=h)
    (root/'comparison.json').write_text(json.dumps(m,indent=2))
    if f==tmp:
        assert not target.exists()
        os.link(tmp,target);tmp.unlink()
    print('PASS',m)
if __name__=='__main__':
    if not tmp.exists() and not target.exists():encode()
    validate()
