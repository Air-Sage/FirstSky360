"""Compare both video panels and check exact AAC passthrough for F1747–2364."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess as sp
import numpy as np
from comparison import FR, COUNT, END, RIDGE, main, movie, orig, big, small, projection, validate
from flight_reel import streams, duration, packet_hash, RATE
from check_reel import packets


def clock(file, pano):
    correlations = validate(pano)
    v,a = streams(file)
    assert (v['width'],v['height'],v['codec_name']) == (1920,1080,'h264')
    assert Fraction(v['avg_frame_rate']) == RATE and int(v['nb_frames']) == COUNT
    assert a['codec_name']=='aac' and a['channels']==2 and int(a['sample_rate'])==48000
    assert a['tags']['language']=='eng'
    assert duration(a)==duration(v)==COUNT/RATE and a['start_pts']==v['start_pts']==0
    frames=packets(file)
    unit=Fraction(v['time_base'])*RATE
    assert sorted(p['pts']*unit for p in frames) == list(range(COUNT))
    assert all(p['duration']*unit==1 for p in frames)
    assert packets(pano,True)==packets(file,True)
    checksum=packet_hash(pano)
    assert packet_hash(file)==checksum
    return dict(first=FR,last=END-1,total_frames=COUNT,rate=str(RATE),
                duration=float(COUNT/RATE),aac_payload=checksum,master_correlations=correlations)


def picture(file,pano,start=FR,n=COUNT):
    jobs=[]
    def launch(path,graph,seek=0,complex=False):
        vf=['-filter_complex',graph,'-map','[out]'] if complex else ['-vf',graph,'-map','0:v:0']
        ss=['-ss',f'{(seek-.05)/float(RATE):.9f}'] if seek else []
        p=sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','2',*ss,'-i',str(path),
                   '-filter_threads','2','-filter_complex_threads','2',*vf,
                   '-frames:v',str(n),'-fps_mode','passthrough','-threads:v','1',
                   '-f','rawvideo','-'],stdout=sp.PIPE)
        jobs.append(p)
        return p
    def crop(zone):
        x,y,w,h=zone
        return f'crop={w}:{h}:{x}:{y}'
    def read(p,count):
        raw=p.stdout.read(count*208*104)
        if len(raw)!=count*208*104:
            raise EOFError(p.args)
        return np.frombuffer(raw,'u1').reshape(count,-1)
    scale='format=yuv420p,extractplanes=y,scale=208:104:flags=area,format=gray'
    errors=np.empty((n,2))
    hashes=[set(),set()]
    motion=[]
    try:
        graph=('[0:v:0]split=2[vr][clip];[vr]'+crop(big)+','+scale+'[main];'+
               '[clip]'+crop(small)+','+scale+'[ref];[main][ref]vstack=inputs=2[out]')
        rendered=launch(file,graph,complex=True)
        # Reproduce the pre-encode colour conversion, including 601-tagged
        # low-resolution proof footage. Then measure only compression error.
        y='format=rgb24,scale=out_color_matrix=bt709:out_range=tv,'+scale
        eye=launch(pano,projection()+','+y,start-FR)
        flat=launch(orig,'crop=1920:800:0:140,scale=624:260:flags=lanczos,'+y,start)
        prev=None
        for i in range(n):
            pair=read(rendered,2)
            expected=np.vstack([read(eye,1),read(flat,1)])
            errors[i]=np.abs(pair.astype('f')-expected).mean(axis=1)
            if start+i in RIDGE:
                for channel in range(2):
                    hashes[channel].add(hashlib.sha256(pair[channel]).hexdigest())
                if prev is not None:motion.append(np.abs(pair.astype('f')-prev).mean(axis=1))
                prev=pair
        for p in jobs:
            if p.stdout.read(1) or p.wait():
                raise RuntimeError(p.args)
    finally:
        for p in jobs:
            if p.poll() is None:p.terminate()
            p.stdout.close()
        for p in jobs:p.wait()
    results={}
    for j,title in enumerate(('panorama','film')):
        worst=int(errors[:,j].argmax())
        results[title]=dict(luma_MAD_p95=float(np.percentile(errors[:,j],95)),
            luma_MAD_max=float(errors[worst,j]),worst_frame=start+worst,
            unique_ridge_frames=len(hashes[j]),mean_ridge_motion=float(np.mean(np.array(motion)[:,j])))
        assert results[title]['luma_MAD_p95']<4 and results[title]['luma_MAD_max']<12,results
        assert len(hashes[j])==len(set(RIDGE).intersection(range(start,start+n))),results
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--movie',type=Path,default=movie)
    parser.add_argument('--pano',type=Path,default=main)
    parser.add_argument('--report',type=Path,default=Path('work/metaQA/comparison.json'))
    args=parser.parse_args()
    result=clock(args.movie,args.pano)
    result.update(picture(args.movie,args.pano),ok=True)
    text=json.dumps(result,ensure_ascii=False,indent=2)
    print(text)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(text+'\n',encoding='utf-8')
