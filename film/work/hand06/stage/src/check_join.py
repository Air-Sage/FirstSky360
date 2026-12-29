"""Read-only verification of the native HEVC master across the continuous ridge shot.

Run python3 src/check_join.py from film/ after encoding. The old publication
operation has been removed. --timing-only checks the packet clock without
decoding or writing the full QC report.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess as sp
import numpy as np

from theater.audit_clock import ROOT, NATIVE, RATE, RIDGE, SPF

MASTER = ROOT / 'delivery/FirstFlight_8K_360.mp4'
OUTPUT = ROOT / 'work/export/seam_hashes.json'


def metadata(path):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    video,audio=info['streams']
    assert (video['width'],video['height'],video['codec_name'])==(7680,3840,'hevc')
    assert video.get('codec_tag_string')=='hvc1' and int(video['nb_frames'])==NATIVE
    assert Fraction(video['avg_frame_rate'])==RATE
    assert audio['codec_name']=='aac' and audio['channels']==2 and int(audio['sample_rate'])==48000
    for s in [video,audio]:
        assert int(s['start_pts'])==0 and int(s['duration_ts'])*Fraction(s['time_base'])==NATIVE/RATE
    packets=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','packet=pts,duration','-of','json',str(path)]))['packets']
    unit=Fraction(video['time_base'])*RATE
    assert sorted(row['pts']*unit for row in packets)==list(range(NATIVE))
    assert all(row['duration']*unit==1 for row in packets)
    print('PASS. Native 8K, 4,881 uninterrupted presentation timestamps, exact AAC duration.')
    return dict(master=path.name,bytes=path.stat().st_size,native=NATIVE,rate=str(RATE))


def check(path):
    report=metadata(path)
    # Decode with a one-frame handle either side of the 118-frame shot.
    lo,n=RIDGE.start-1,len(RIDGE)+2
    ff=['ffmpeg','-nostdin','-v','error','-xerror','-threads','4']
    cmd=ff+['-ss',f'{(lo-.1)/float(RATE):.9f}','-i',str(path),'-map','0:v:0',
            '-frames:v',str(n),'-fps_mode','passthrough','-threads:v','2','-pix_fmt','yuv420p',
            '-f','framehash','-hash','sha256','-']
    text=sp.check_output(cmd,text=True)
    rows=[x.split(',') for x in text.splitlines() if x and not x.startswith('#')]
    assert len(rows)==n and '7680x3840' in text
    assert all(int(x[-2])==7680*3840*3//2 for x in rows)
    hashes=[r[-1].strip() for r in rows]
    assert len(set(hashes))==n, 'Frozen picture or duplicated frame at the ridge'
    # Check each channel independently over each 2,002-sample frame.
    pcm=sp.check_output(ff+['-i',str(path),'-map','0:a:0','-af',
        f'atrim=start_sample={lo*SPF}:end_sample={(lo+n)*SPF}','-f','s16le','-'])
    block=np.frombuffer(pcm,'<i2').reshape(n,SPF,2)
    peak=np.abs(block.astype('i4')).max(axis=1)
    assert peak.min()>1, 'Unexpected silent frame in the native ridge take'
    audio=sp.check_output(ff+['-i',str(path),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'],text=True)
    report.update(ridge=[RIDGE.start,RIDGE.stop-1],ridge_distinct_frames=len(set(hashes[1:-1])),
                  hash_first_frame=lo,picture_sha256=hashes,minimum_audio_peak=int(peak.min()),
                  audio_hash=audio.strip(),ok=True)
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--timing-only',action='store_true')
    cli.add_argument('--master',type=Path,default=MASTER)
    cli.add_argument('--report',type=Path,default=OUTPUT)
    args=cli.parse_args()
    if args.timing_only:
        metadata(args.master)
    else:
        result=check(args.master)
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2))
        print('PASS. 118 distinct full-resolution ridge frames with sound, including handles on both sides.')
