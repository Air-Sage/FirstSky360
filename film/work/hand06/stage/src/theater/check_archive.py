"""Decode both local panorama streams and check every picture and soundtrack.

From film/, run python3 src/theater/serve.py 8680 in another shell, then
python3 src/theater/check_archive.py 8680. With a low-resolution test archive,
specify --width and a separate --report to keep the production report intact.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess as sp
import numpy as np

from audit_clock import ROOT, NATIVE, STUDY, RIDGE, RATE, SPF, timeline

FF = ['ffmpeg','-v','error','-nostdin','-xerror','-threads','4']
REPORT = ROOT / 'work/theater/archive_check.json'


def audio_hash(path):
    return sp.check_output(FF+['-i',str(path),'-map','0:a:0','-c:a','copy','-vn',
        '-f','hash','-hash','sha256','-'],text=True).strip()


def sound(url, frames):
    data = sp.check_output(FF + ['-i',url,'-map','0:a:0','-ar','48000','-ac','2','-f','s16le','-'])
    pcm = np.frombuffer(data,'<i2').reshape(-1,2)
    assert frames*SPF <= len(pcm) < frames*SPF + 1024
    return pcm[:frames*SPF]


def activity(pcm, first, end):
    window = pcm[first*SPF:end*SPF]
    # Catch digital silence and playout gaps down to one film frame.
    level = np.abs(window.astype('i4')).reshape(end-first, SPF, 2).max(axis=1)
    assert level.min() > 1, ('silence in range',first,end)
    return int(level.min())


def check(resource, frames, width, golden):
    cmd = ['ffprobe','-v','error','-show_entries',
           'stream=codec_name,start_pts,width,height,nb_frames,duration_ts,time_base,avg_frame_rate,channels,sample_rate',
           '-of','json',resource]
    v,a = json.loads(sp.check_output(cmd))['streams']
    assert (v['width'],v['height']) == (width,width//2)
    assert int(v['nb_frames']) == frames and Fraction(v['avg_frame_rate']) == RATE
    assert v['codec_name']=='h264' and a['codec_name']=='aac'
    assert int(a['sample_rate']) == 48000 and a['channels'] == 2
    assert all(int(s['start_pts'])==0 and int(s['duration_ts'])*Fraction(s['time_base'])==frames/RATE for s in (v,a))
    h = audio_hash(resource)
    assert h == audio_hash(golden), (resource,golden,'AAC differs')
    pcm = sound(resource, frames)
    print('Verified stream timing and AAC',resource,h,flush=True)
    command = FF + ['-filter_threads','2','-i',resource,'-map','0:v:0','-an',
             '-vf','scale=128:64:flags=area,format=gray','-fps_mode','passthrough',
             '-threads:v','2','-f','rawvideo','-']
    hashes = []
    with sp.Popen(command,stdout=sp.PIPE) as p:
        for t in range(frames):
            frame = p.stdout.read(128*64)
            assert len(frame) == 128*64 and max(frame)>10, ('missing or black',resource,t)
            hashes.append(hashlib.sha256(frame).digest())
        assert not p.stdout.read(1) and p.wait()==0
    print('Decoded all pictures',frames,flush=True)
    info = dict(frames=frames,audio=h,resource=resource.rsplit('/',1)[1],video=v)
    return hashes, pcm, info


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('port',type=int,nargs='?',default=8680)
    cli.add_argument('--width',type=int,default=3840)
    cli.add_argument('--report',type=Path,default=REPORT)
    cli.add_argument('--master',type=Path,default=ROOT/'delivery/FirstFlight_8K_360.mp4')
    cli.add_argument('--geographic-audio',type=Path,default=ROOT/'work/reel/route-sound.mp4')
    args = cli.parse_args()
    if args.width!=3840 and args.report.resolve()==REPORT:
        cli.error('Use a separate --report for a low-resolution test')
    table, holds = timeline()
    addr = 'http://127.0.0.1:'+str(args.port)
    p,x,a = check(addr+'/original.mp4',NATIVE,args.width,args.master)
    q,y,b = check(addr+'/studio.mp4',STUDY,args.width,args.geographic_audio)
    for i,src in enumerate(table):
        assert q[i] == p[src], ('different pictures',i,src)
    assert len(set(p[RIDGE.start:RIDGE.stop])) == len(RIDGE)
    assert all(p[k] != p[k-1] for k in [RIDGE.start,RIDGE.stop,*[h['source_resume'] for h in holds]])
    ice = slice(RIDGE.start*SPF,RIDGE.stop*SPF)
    assert np.array_equal(x[ice],y[ice]), 'ridge audio PCM changed between modes'
    native_peak = activity(x,RIDGE.start,RIDGE.stop)
    transitions = []
    for h in holds:
        lo,hi = h['from_frame'],h['through_frame']+1
        assert len(set(q[lo-1:hi])) == 1 and q[hi] != q[lo-1]
        transitions.append(dict(hold=h['source_hold'],start=lo,end=hi,minimum_audio_peak=activity(y,lo,hi)))
    proof = dict(passed=True,views=[a,b],shared_frames=NATIVE,ridge_motion_frames=len(RIDGE),
                 ridge_pcm_equal=True,ridge_minimum_peak=native_peak,geographic_holds=len(holds),
                 held_pano_frames=STUDY-NATIVE,transitions=transitions)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(proof,indent=2))
    print('PASS. All 4,881 original images, 118 moving ridge frames with identical sound, '
          '432 held pictures and active audio in five geographic studies.')


if __name__=='__main__':
    main()
