"""F1747–2364, one uninterrupted 4K sphere from the native HEVC pictures.

Optional --section refers to a completed independent sequence before final
assembly. Compare the source picture hashes against the full master with
--verify-source at release time. No 8K scratch image sequence is written.
"""
import hashlib,subprocess as sp,sys,json,os,shutil,argparse
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT);sys.path[:0]=[str(ROOT/'src'),str(ROOT.parent/'tools')]
from spherical import patch
from v2.space import STOP
import twin
LO,HI=1747,2365
R=Fraction(24000,1001)
WD=Path('work/revision')
OUT=Path('delivery/FirstFlight_IcePass_Sample_4K_360.mp4')
MASTER=Path('delivery/FirstFlight_8K_360.mp4')
PROOF=WD/'sample-source.json'
def portions(section=None):
    if not section:return [(MASTER,LO,HI)]
    meta=json.loads(section.with_suffix('.json').read_text())
    assert meta['digest']==hashlib.sha256(section.read_bytes()).hexdigest()
    left,right=meta['bounds']
    assert LO<left<right<HI
    return [(MASTER,LO,left),(section,0,right-left),(MASTER,right,HI)]
def signatures(files):
    info={};sig=[]
    for p,l,h in files:
        if p not in info:info[p]=twin.inspect(p)[1]
        with p.open('rb') as f:
            for sample in info[p][l:h]:
                f.seek(sample.start)
                sig.append(hashlib.sha256(f.read(sample.size)).hexdigest())
    assert len(sig)==HI-LO
    return sig
def run(section=None):
    files=portions(section)
    sig=signatures(files)
    draft=WD/'sample-building.mp4'
    assert not draft.exists() and shutil.disk_usage('.').free>(STOP+230)*2**20
    v=sp.Popen(['ffmpeg','-nostdin','-v','error','-n','-threads','1','-f','rawvideo','-pix_fmt','yuv420p',
        '-video_size','3840x1920','-framerate',str(R),'-i','pipe:0','-i','work/sound_master.wav',
        '-map','0:v:0','-map','1:a:0','-map_metadata','-1',
        '-c:v','libx264','-threads:v','5','-preset','fast','-profile:v','high','-level:v','5.1','-g','48',
        '-crf','16.5','-maxrate','25M','-bufsize','28M','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
        '-af',f'atrim=start_sample={LO*2002}:end_sample={HI*2002},asetpts=PTS-STARTPTS',
        '-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-metadata:s:a:0','language=eng',
        '-metadata','title=初次飞行 · 穿过冰脊 · 360°','-movflags','+write_colr','-moov_size','1048576',
        '-movie_timescale','48000','-video_track_timescale','48000',str(draft)],stdin=sp.PIPE)
    count=0
    try:
        for p,l,h in files:
            sec=float(max(0,l-.09)/R)
            args=['ffmpeg','-nostdin','-xerror','-v','error','-threads','3','-ss',f'{sec:.9f}','-i',str(p),
                 '-map','0:v:0','-an','-filter_threads','2','-frames:v',str(h-l),'-vf',
                 'scale=3840:1920:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p',
                 '-fps_mode','passthrough','-threads:v','1','-f','rawvideo','-']
            with sp.Popen(args,stdout=sp.PIPE) as reader:
                try:
                    for k in range(l,h):
                        im=reader.stdout.read(3840*1920*3//2)
                        assert len(im)==3840*1920*3//2,(k,l,h)
                        v.stdin.write(im)
                        if count%48==0:
                            free=shutil.disk_usage('.').free//2**20
                            print('F',LO+count,p.name,k,'free',free,flush=True)
                            assert free>=STOP
                        count+=1
                    assert not reader.stdout.read(1) and reader.wait()==0
                finally:
                    if reader.poll() is None:reader.terminate()
        v.stdin.close()
        assert v.wait()==0 and count==HI-LO
    finally:
        if v.poll() is None:v.terminate();v.wait()
    patch(str(draft))
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(draft)]))['streams']
    assert len(streams)==2 and int(streams[0]['nb_frames'])==HI-LO
    assert all(t['start_pts']==0 and int(t['duration_ts'])*Fraction(t['time_base'])==(HI-LO)/R for t in streams)
    PROOF.write_text(json.dumps(dict(start=LO,frames=count,sha256=sig)))
    draft.replace(OUT)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--section',type=Path)
    ap.add_argument('--verify-source',action='store_true')
    args=ap.parse_args()
    if args.verify_source:
        assert json.loads(PROOF.read_text())==dict(start=LO,frames=HI-LO,sha256=signatures(portions()))
        print(f'PASS. All {HI-LO} source packets match the delivered 8K master.')
    else:run(args.section)

