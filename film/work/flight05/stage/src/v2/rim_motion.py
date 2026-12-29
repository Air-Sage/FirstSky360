"""Give the uncut, full-size side view the same audio clock as the master."""
from pathlib import Path
from fractions import Fraction
import os,sys,shutil,subprocess as sp,json
root=Path(__file__).resolve().parents[2]
os.chdir(root)
sys.path.insert(0,str(root/'src'))
from flight_reel import RATE,SPF,duration,streams
src=Path('work/revision/study/slide.mp4')
out=Path('delivery/FirstFlight_RimMotion.mp4')
first,last=1977,2365
n=last-first
def video(path):
    v=streams(path)[0]
    assert v['codec_name']=='h264' and (v['width'],v['height'])==(1152,800)
    assert int(v['nb_frames'])==n and Fraction(v['avg_frame_rate'])==RATE and v['start_pts']==0
    assert duration(v)==n/RATE
    data=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets',
        '-show_entries','packet=pts,duration,data_hash','-show_data_hash','sha256','-of','json',str(path)]))
    packets=data['packets']
    assert len(packets)==n and sorted(p['pts'] for p in packets)==list(range(0,n*SPF,SPF))
    return packets
def verify(path):
    assert video(path)==video(src)
    a=streams(path)[1]
    assert a['codec_name']=='aac' and a.get('tags',{}).get('language')=='eng'
    assert a['channels']==2 and int(a['sample_rate'])==48000 and a['start_pts']==0
    assert abs(duration(a)-n/RATE)<.001
    assert not any(Path('work/capidx.bin').read_bytes()[first:last])
    print('PASS',n,'unchanged pictures, original mix from sample',first*SPF,'to',last*SPF,'exclusive')
def make():
    assert shutil.disk_usage(out.parent).free>1900*1048576
    tmp=out.with_suffix('.staging.mp4')
    assert not tmp.exists() and not tmp.is_symlink()
    video(src)
    try:
        sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(src),'-i','work/sound_master.wav',
            '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-c:v','copy',
            '-af',f'atrim=start_sample={first*SPF}:end_sample={last*SPF},asetpts=PTS-STARTPTS',
            '-c:a','aac','-b:a','320k','-metadata:s:a:0','language=eng','-metadata',
            'title=初次飞行 · 触雪到站稳 · 白模侧视','-video_track_timescale','48000',
            '-movie_timescale','48000','-movflags','+faststart',str(tmp)],check=True)
        verify(tmp)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
if __name__=='__main__':
    if '--check' in sys.argv:verify(out)
    else:make()
