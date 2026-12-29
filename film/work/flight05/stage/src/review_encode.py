"""Create an independently decodable H.264 preview from the HEVC master.

Source AAC remains untouched. Closed GOPs allow frame-accurate seeking.
The historic insert options require a separate archived master.
"""
from pathlib import Path
from fractions import Fraction
import subprocess as sp, os,sys,json,shutil,hashlib,time,argparse

ROOT=Path(__file__).resolve().parents[1]
FPS=Fraction(24000,1001)
def audio_digest(p):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-map','0:a:0',
        '-c','copy','-f','hash','-hash','sha256','-'],text=True).strip()

def encode(source,target,extended,threads=6,width=3840,limit=15,crf=18.0,cpu=False,proof=None):
    n=(4977 if extended else 4881) if proof is None else proof
    force=[1952,2070 if extended else 1974]
    # Complete the five conceptual joins on isolated closed GOPs. The offline
    # studio cut can then reuse the exact last picture while the model moves.
    for at in (3542,3793,4050,4590,4719):
        jump=at+(96 if extended else 0)
        force.extend([jump-1,jump])
    if proof is not None:force=[min(n-3,n//3),min(n-1,n*2//3)]
    tmp=target.with_suffix('.working.mp4')
    coeff=width/7680
    assert source.is_file() and not target.exists() and width%4==0
    assert shutil.disk_usage(target.parent).free>400*1024**2+(n/float(FPS)+2.)*(limit+.35)*125000
    args=['ffmpeg','-y','-nostdin','-v','error','-xerror','-stats_period','10','-progress','pipe:1',
          '-threads','4']
    if not cpu:args+=['-hwaccel','videotoolbox']
    args+=['-i',str(source),'-map','0:v:0','-map','0:a:0','-map_metadata','-1','-filter_threads','4',
           '-vf',f'scale={width}:{width//2}:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv,setsar=1,format=yuv420p',
           '-vcodec','libx264','-threads:v',str(threads),'-preset','fast','-crf',str(crf),'-maxrate',f'{limit}M',
           '-bufsize',f'{round(limit*1.2)}M','-g','48','-bf','2','-flags','+cgop','-sc_threshold','0',
           '-force_key_frames','expr:'+'+'.join(f'eq(n,{x})' for x in force),'-profile:v','high',
           '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
           '-c:a','copy','-metadata:s:a:0','language=eng','-fps_mode','passthrough',
           '-video_track_timescale','48000','-movie_timescale','48000','-movflags','+faststart',str(tmp)]
    print('Creating',target.name,'from',source.name,'CPU' if cpu else 'VideoToolbox',flush=True)
    start=time.monotonic()
    with sp.Popen(args,stdout=sp.PIPE,text=True) as ff:
        for line in ff.stdout:
            if line.startswith('frame='):
                print(line.strip(),'of',n,'after',round(time.monotonic()-start,1),'s', flush=True)
        ret=ff.wait()
    if ret and not cpu:
        print('Hardware decode unavailable, using CPU',flush=True)
        return encode(source,target,extended,threads,width,limit,crf,True,proof)
    if ret:raise RuntimeError('Review encoder failed')
    out=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,nb_frames,width,height,avg_frame_rate,start_pts,duration_ts,time_base','-of','json',str(tmp)]))['streams']
    v,a=out
    assert v['width']==width and v['height']==width//2 and int(v['nb_frames'])==n
    assert Fraction(v['avg_frame_rate'])==FPS and v['codec_name']=='h264' and a['codec_name']=='aac'
    for s in out:assert int(s['start_pts'])==0 and int(s['duration_ts'])*Fraction(s['time_base'])==n/FPS
    assert audio_digest(source)==audio_digest(tmp)
    samples=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts,flags','-of','json',str(tmp)]))['packets']
    for i in [0,*force]:
        assert 'K' in samples[i]['flags'] and samples[i]['pts']==i*2002,(i,samples[i])
    tmp.replace(target)
    print('Verified',target.name,n,'frames',target.stat().st_size,'bytes; AAC matches',flush=True)
if __name__=='__main__':
    os.chdir(ROOT)
    p=argparse.ArgumentParser()
    p.add_argument('--cpu',action='store_true');p.add_argument('--proof',action='store_true')
    p.add_argument('--width',type=int,default=3840);p.add_argument('--limit',type=int,default=15)
    p.add_argument('--only',choices=['native','insert','both'],default='native')
    a=p.parse_args()
    if a.proof:
        encode(Path('work/export/edit-test.mp4'),Path('work/export/web-test.mp4'),False,width=a.width,limit=a.limit,cpu=a.cpu,proof=67)
    else:
        for expanded in (False,True):
            if a.only!=('insert' if expanded else 'native') and a.only!='both': continue
            media=Path('delivery')/('FirstFlight_'+('IcePass_' if expanded else '')+'8K_360.mp4')
            if expanded and media.resolve()==Path('delivery/FirstFlight_8K_360.mp4').resolve():
                raise SystemExit('The 4881-frame master already includes the ridge passage. Use --only native.')
            target=Path('work')/('preview'+('_insert' if expanded else '')+'.mp4')
            encode(media,target,expanded,width=a.width,limit=a.limit,cpu=a.cpu)

