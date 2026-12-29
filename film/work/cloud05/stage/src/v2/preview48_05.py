"""Project a real 102° window out of each of the 9,762 native 8K images.
The gaze curves pass through the same samples as the existing 24p demo.
No blending or frame generation. Keep annotations out of the VR master.
"""
from pathlib import Path as P
from cloud_target import dest as cloud_release
import os,sys,subprocess as sp,json,hashlib,shutil
from fractions import Fraction
import numpy as np
from scipy.interpolate import PchipInterpolator
root=P('work/mirror48').resolve()
root.mkdir(exist_ok=True)
baseline=root.parent/'mirror04'
project=cloud_release.resolve()
proof='--test' in sys.argv
source=(P('work/hfr/rock-set.mp4').resolve() if proof else project/'FirstFlight_05_8K_48fps_360.mp4')
out=root/'demo.mp4' if proof else project/'FirstFlight_05_PICO_Preview_48fps_1080p.mp4'
part=root/(out.stem+'.writing.mp4')
count=96 if proof else 9762
begin=4100*2 if proof else 0
montage='--highlights' in sys.argv
if montage:
    root=P('work/highlights05/test' if proof else 'work/highlights05').resolve()
    plan=json.loads((root/'reel.json').read_text())
    source=root/plan['sphere']
    out=root/'FirstFlight_05_Highlights_48fps_1080p.mp4'
    part=out.with_suffix('.writing.mp4')
    begin=0
    count=plan['frames']
    assert plan['approved'] and 0<count<=9762
def digest(f):
    h=hashlib.sha256()
    with open(f,'rb')as fd:
        for block in iter(lambda:fd.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()
def setup():
    code=(baseline/'mirror.mm').read_text()
    for a,b in [('4881','9762'),('24000/1001-i','48000/1001-i'),('43,36,371','43,36,402'),('模拟 05','模拟 48 fps'),('head[i]','head[i+'+str(begin)+']')]:
        assert a in code
        code=code.replace(a,b)
    (root/'mirror.mm').write_text(code)
    a=np.loadtxt(baseline/'head.tsv')
    assert a.shape==(4881,3)
    v=PchipInterpolator(a[:,0],a[:,1:],axis=0)(np.minimum(4880,np.arange(9762)/2))
    assert np.max(np.abs(v[::2]-a[:,1:]))<1.e-6
    if montage:
        sequence=np.vstack([v[i*2:j*2] for i,j in plan['ranges']])
        assert len(sequence)==count
        v[:count]=sequence
    assert np.isfinite(v).all()
    np.savetxt(root/'head.tsv',np.column_stack((np.arange(9762),v)),fmt=('%d','%.5f','%.5f'),delimiter='\t')
    sp.run(['/bin/bash',str(baseline/'build.sh')],cwd=root,check=True)
def probe(src):
    a=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(src)]))['streams']
    v,s=a
    assert (v['avg_frame_rate'],int(v['nb_frames']))==('48000/1001',count)
    assert s['codec_name']=='aac' and s['tags']['language']=='eng'
    for opt in a:assert opt['start_pts']==0 and int(opt['duration_ts'])*Fraction(opt['time_base'])==Fraction(count*1001,48000)
    return v
def aud(src):
    return sp.check_output(['ffmpeg','-v','error','-i',str(src),'-map','0:a','-c','copy','-f','hash','-hash','sha256','-']).decode().strip().split('=')[-1]
def encode():
    assert (probe(source)['width'],probe(source)['height'])==(7680,3840)
    assert not out.exists() and not part.exists()
    if montage:
        assert digest(source)==plan['sha256']
    elif not proof:
        m=json.loads(P('work/v05/smooth-audit.json').read_text())
        assert m['passed'] and digest(source)==m['sha256']
    assert shutil.disk_usage(root).free>4000*1024**2
    setup()
    args=['ffmpeg','-nostdin','-v','warning','-hide_banner','-xerror','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-framerate','48000/1001','-i','pipe:0','-i',str(source),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1',
          '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd,format=yuv420p,setsar=1','-filter_threads','4','-c:v','libx264','-profile:v','high','-level:v','4.2','-preset','fast','-crf','16.5','-threads:v','8','-g','72','-maxrate','18M','-bufsize','26M','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-fps_mode','passthrough','-video_track_timescale','48000','-movie_timescale','48000','-c:a','copy','-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English','-metadata','title=初次飞行 05 · PICO 4 Ultra 模拟视角 · 48 帧','-movflags','+faststart','-n',str(part)]
    with sp.Popen([str(root/'mirror'),str(source),str(count)],cwd=root,stdout=sp.PIPE) as reader:
        with sp.Popen(args,stdin=reader.stdout)as writer:
            reader.stdout.close()
            err=writer.wait()
        assert reader.wait()==0 and err==0
def check():
    f=out if out.is_file() else part
    v=probe(f)
    assert (v['codec_name'],v['width'],v['height'],v['level'])==('h264',1920,1080,42)
    pts=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-of','json','-show_entries','packet=pts',str(f)]))['packets']
    assert sorted(x['pts'] for x in pts)==[i*1001 for i in range(count)]
    audio=aud(f);assert audio==aud(source)
    if not proof and not montage:assert audio=='fbb505cfdf124721fa0cc0557b41af347627223f4294bdc9bb48a96fc7f40521'
    sp.run(['ffmpeg','-v','error','-xerror','-threads','5','-i',str(f),'-f','null','-'],check=True)
    meta=dict(passed=True,file=out.name,frames=count,sha256=digest(f),size=f.stat().st_size,audio=audio,rate=v['avg_frame_rate'],seconds=v['duration'])
    if f==part:assert not out.exists();f.rename(out)
    (root/('test.json' if proof else 'approved.json')).write_text(json.dumps(meta,indent=2))
    print('PASS',meta,flush=True)
if __name__=='__main__':
    if '--check' not in sys.argv:encode()
    check()
