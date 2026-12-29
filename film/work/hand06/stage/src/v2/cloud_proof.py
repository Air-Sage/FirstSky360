"""Create a single synchronized video from the two 8K masters and a draggable offline wipe."""
from pathlib import Path as P
import base64,os,json,sys,subprocess as sp
from cloud_render import release,staging,file,prev,cache,sha,twin,source,checkclip
import numpy as np
from fractions import Fraction as Q
pair=P('work/pair')
before=release/'FirstFlight_05_PICO_Preview_48fps_1080p.mp4'
after=pair/'after.mp4'
comparison=pair/'both.mp4'
short=file('takeoff',48)
def prepare():
    # Use the very same AVFoundation projector and gaze, including the angular HUD.
    gaze=np.loadtxt(prev/'work/mirror48/head.tsv')
    assert gaze.shape==(9762,3) and abs(gaze[3164,1]-12.432)<.001
    gaze[:192,1:]=gaze[3072:3264,1:]
    np.savetxt(pair/'head.tsv',gaze,fmt=['%d','%.5f','%.5f'],delimiter='\t')
    assert not (pair/'mirror').exists() or (pair/'mirror').samefile(prev/'work/mirror48/mirror')
    if not (pair/'mirror').exists():(pair/'mirror').symlink_to((prev/'work/mirror48/mirror').resolve())
def flat():
    prepare()
    if after.exists():return
    enc=['ffmpeg','-v','error','-nostdin','-xerror','-n','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-framerate','48000/1001','-i','-','-i',str(short),'-map','0:v','-map','1:a','-map_metadata','-1',
        '-filter_threads','5','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd,format=yuv420p,setsar=1','-c:v','libx264','-profile:v','high','-preset','fast','-crf','16.5','-threads:v','6','-g','72','-maxrate','18M','-bufsize','26M',
        '-color_trc','bt709','-color_primaries','bt709','-colorspace','bt709','-color_range','tv','-fps_mode','passthrough','-video_track_timescale','48000','-movie_timescale','48000','-c:a','copy','-metadata:s:a:0','language=eng','-metadata','title=初次飞行 05 · 云底 · 修复后','-movflags','+faststart',str(after)]
    with sp.Popen(['./mirror',str(short.resolve()),'192'],stdout=sp.PIPE,cwd=pair) as reader:
        with sp.Popen(enc,stdin=reader.stdout)as writer:
            reader.stdout.close()
            assert writer.wait()==0
        assert reader.wait()==0
def combined():
    if comparison.exists():return
    fc='[0:v]trim=end_frame=192,settb=1/48000,setpts=N*1001[a];[1:v]settb=1/48000,setpts=N*1001[b];[a][b]hstack=inputs=2:shortest=1,setsar=1[v]'
    sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-n','-ss',str((3072-.05)*1001/48000),'-i',str(before),'-i',str(after),'-filter_complex',fc,'-map','[v]','-map','1:a:0','-map_metadata','-1','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-threads:v','7','-crf','14','-g','32','-profile:v','high','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv','-c:a','copy','-metadata:s:a:0','language=eng','-fps_mode','passthrough','-video_track_timescale','48000','-movie_timescale','48000','-movflags','+faststart',str(comparison)],check=True)
def qa():
    sig=[]
    for media,width in [(short,7680),(after,1920),(comparison,3840)]:
        v,a=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(media)]))['streams']
        assert v['width']==width and v['nb_frames']=='192' and v['avg_frame_rate']=='48000/1001'
        assert all(s['start_pts']==0 and s['duration_ts']*Q(s['time_base'])==Q(192*1001,48000)for s in (v,a))
        sig.append(sp.check_output(['ffmpeg','-v','error','-i',str(media),'-map','0:a:0','-c','copy','-f','hash','-']))
    assert len(set(sig))==1
    def proxy(p,w,start):
        args=['ffmpeg','-hide_banner','-v','error','-xerror','-nostdin','-threads','3']
        if start:args+=['-ss',str((start-.05)*1001/48000)]
        args+=['-i',str(p),'-frames:v','192','-an','-vf',f'scale={w}:270:flags=area,format=gray','-f','rawvideo','-']
        return np.frombuffer(sp.check_output(args),np.uint8).reshape(192,270,w)
    duo=proxy(comparison,960,0)
    for i,(path,start) in enumerate([(before,3072),(after,0)]):
        raw=proxy(path,480,start);part=duo[:,:,i*480:(i+1)*480]
        diff=np.mean(abs(raw.astype('i2')-part),axis=(1,2))
        print(path,'mean',diff.mean(),'max',diff.max())
        assert diff.max()<1.
        assert np.mean(abs(raw[:-1].astype('i2')-part[1:]))>3*diff.mean()
    for p,tag,k in [(before,'before',3164),(after,'after',92)]:
        sp.run(['ffmpeg','-v','error','-y','-nostdin','-ss',str((k-.08)*1001/48000),'-i',str(p),'-frames:v','1','-update','1',str(pair/(tag+'.png'))],check=True)
    return dict(verified=True,count=192,source=sha(short),flat=sha(after),pair=sha(comparison),audio=sig[0].decode().strip(),frame=1582,time=3164*1001/48000)
def html():
    content=base64.b64encode(comparison.read_bytes()).decode('ascii')
    out=staging/'05_云层修复对照.html'
    tpl=P('src/v2/cloud_wipe.html').read_text()
    assert tpl.count('%%clip%%')==1
    tmp=pair/'building.html'
    tmp.write_text(tpl.replace('%%clip%%',content))
    tmp.replace(out)
    print('Published',out,out.stat().st_size)
if __name__=='__main__':
    if '--html' in sys.argv:
        assert sha(comparison)==json.loads((pair/'qa.json').read_text())['pair']
        html()
    else:
        checkclip('takeoff',48,source(48),True)
        flat();combined()
        (pair/'qa.json').write_text(json.dumps(qa(),indent=2))
        html()
