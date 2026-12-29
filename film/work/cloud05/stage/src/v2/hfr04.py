"""Native 48000/1001 option. The same global 48k clock keeps each original
frame on an even index. The in-betweens are actual traced geometry and light.
Do not feed frame interpolation software or a time-stretched movie to this file.
"""
from pathlib import Path as P
import sys,os,subprocess as sp,hashlib,json,shutil,datetime,math
from fractions import Fraction
sys.path.insert(0,'src')
sys.path.insert(0,'../tools')
from v2.bake04 import output,source
from v2.gop import sha
import twin,spherical
from collections import deque
# twin uses its own per-process video packet ticks.
twin.SPF=1001
cache=P('work/hfr')
cache.mkdir(exist_ok=True)
complete=output/'FirstFlight_04_8K_48fps_360.mp4'
stamp=lambda:datetime.datetime.now().isoformat(timespec='seconds')
names=['ship','sun','leap','peak','stand','rest','fist','climb','grass','sea','gorge','space']
points=[0,576,1248,1632,2070,2358,2934,3264,3542,3793,4050,4590,4881]
intervals=dict(zip(names,zip(points,points[1:])))
def child(name):return cache/(name+'.mp4')
def fingerprint():
    return {k:sha(k)for k in ['work/path.bin','work/flight','src/flight.metal','src/flight.mm','src/body.hpp','work/capidx.bin']}
def rate(pk):
    ring=deque();nb=best=0
    for p in pk:
        while ring and p.pts-ring[0].pts>=48000:nb-=ring.popleft().size
        nb+=p.size;ring.append(p);best=max(nb,best)
    return round(best*8/1000000,4)
def inspect(name):
    a,b=intervals[name];f=child(name)
    info,clips=twin.inspect(f)
    assert len(clips)==2*(b-a) and info['width']==7680 and info['height']==3840
    assert clips[0].pts==0 and clips[-1].pts+1001==(b-a)*2002
    peak=rate(clips)
    assert peak<=50, (name,peak)
    return dict(name=name,a=a,b=b,sha256=sha(f),extradata=info['extradata_hash'],peak=peak,frames=len(clips),source=fingerprint())
def validate(name):
    if not child(name).exists():return False
    side=child(name).with_suffix('.json')
    m=inspect(name)
    assert side.exists() and json.loads(side.read_text())==m
    return True
def pack(chunks,out,reference,native,proof=False):
    """Bitstream copy. FFmpeg concat may change PTS on rounding, so fill the
    exact clock and independently verify all packet contents and presentation times."""
    playlist=out.with_suffix('.ffconcat')
    pk=[];spec=None;text=['ffconcat version 1.0']
    for clip in chunks:
        v,t=twin.inspect(clip)
        if spec is not None:assert v['extradata_hash']==spec
        spec=v['extradata_hash']
        text+=[f"file '{clip.resolve()}'",f'duration {len(t)*1001/48000:.12f}']
        pk+=t
    assert len(pk)==native*2
    playlist.write_text('\n'.join(text)+'\n')
    assert not out.exists()
    title='初次飞行 04 · 远跃与太空 · 8K 高帧率 360°'
    opts=['ffmpeg','-nostdin','-v','error','-hide_banner','-n','-xerror','-f','concat','-safe','0','-i',str(playlist),
          '-i',str(reference),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c','copy',
          '-bsf:v','setts=pts=N*1001:dts=N*1001:duration=1001','-tag:v','hvc1','-metadata:s:a:0','language=eng',
          '-metadata:s:a:0','handler_name=English','-metadata:s:v:0','handler_name=First Flight 04 | 8K 48 VR 360',
          '-metadata','title='+title,'-video_track_timescale','48000','-movie_timescale','48000','-moov_size','1048576',str(out)]
    sp.run(opts,check=True)
    with out.open('rb') as f:
        adjust=b'sv3d' not in f.read(1048576)
    if adjust:spherical.patch(str(out))
    stream,pictures=twin.inspect(out)
    assert len(pictures)==len(pk)
    assert twin.digest(pk)==twin.digest(pictures)
    assert twin.digest(twin.inspect(reference,True)[1])==twin.digest(twin.inspect(out,True)[1])
    print('Combined losslessly',len(pk),'peak',rate(pictures),'original AAC matches',flush=True)
def attest(p,n=4881):
    log=cache/(p.stem+'.check.log')
    with log.open('w')as fd:
        r=sp.run([sys.executable,'-Bu','src/verify_vr.py','--threads','6','--frames',str(n),str(p)],stdout=fd,stderr=sp.STDOUT)
    rep=json.loads((P('work/metaQA')/(p.stem+'.json')).read_text())
    pcm=rep['audio'];v=rep['video'];a=v['packets'];b=rep['visual']
    print('Postflight',a,'visual',b['decoded_frames'],rep['errors'],rep['warnings'],flush=True)
    assert r.returncode==0 and rep['ok']
    assert v['width']==7680 and v['height']==3840 and v['avg_frame_rate']=='48000/1001'
    assert v['codec_name']=='hevc' and v['profile']=='Main' and v['codec_tag_string']=='hvc1'
    assert a['native_timestamps_matched']==n and a['count']==n*2 and a['peak_1s_mbps']<=50
    assert b['decoded_frames']==n*2 and b['black_count']==0 and not b['freeze_ranges_250ms']
    assert twin.digest(twin.inspect(p,True)[1])=='fbb505cfdf124721fa0cc0557b41af347627223f4294bdc9bb48a96fc7f40521'
    frames=twin.inspect(p)[1]
    assert all(frames[2*f].pts==2002*f and frames[2*f+1].pts==2002*f+1001 for f in range(n))
    for file in names:assert validate(file)
    return dict(file=complete.name,frame_count=2*n,passed=True,shape=[7680,3840],fps='48000/1001',projection='mono equirectangular',language='eng',
        aac_sha256=twin.digest(twin.inspect(p,True)[1]),sha256=sha(p),size=p.stat().st_size,
        qc=dict(decode_count=b['decoded_frames'],black_count=b['black_count'],warnings=rep['warnings'],native=a['native_timestamps_matched'],one_second_peak=a['peak_1s_mbps']))
def make(selection):
    def done():return sum(2*(b-a) for k,(a,b) in intervals.items() if child(k).exists())
    for name in selection:
        a,b=intervals[name]
        if validate(name):continue
        assert not child(name).with_suffix('.writing.mp4').exists()
        assert shutil.disk_usage(cache).free>6*1024**3
        start=fingerprint()
        print('HFR',name,a,b,'begin',stamp(),done(),'/ 9762',flush=True)
        sp.run([sys.executable,'-Bu','src/export.py','--start',str(a),'--count',str(b-a),'--double','--width','7680','--spp','4','--bitrate','44','--peak','47',str(child(name))],check=True)
        meta=inspect(name);assert meta['source']==start
        child(name).with_suffix('.json').write_text(json.dumps(meta,indent=2))
        print('HFR validated',name,meta['frames'],'peak',meta['peak'],stamp(),done(),'/ 9762',flush=True)
def assemble():
    assert all(validate(k) for k in names)
    assert not complete.exists() and shutil.disk_usage(cache).free>5500*1024**2
    intermediate=cache/complete.name
    if not intermediate.exists():pack(list(map(child,names)),intermediate,source,4881)
    audit=attest(intermediate)
    intermediate.rename(complete)
    rep=P('work/metaQA')/(complete.stem+'.json')
    o=json.loads(rep.read_text());o['file']=str(complete);rep.write_text(json.dumps(o,indent=2,ensure_ascii=False))
    (P('work/v04')/'smooth-audit.json').write_text(json.dumps(audit,indent=2))
    print('HFR approved',stamp(),audit,flush=True)
if __name__=='__main__':
    if '--proof' in sys.argv:
        p=cache/'rock-set.mp4';pack([p],cache/'muxcheck.mp4',p,48,True)
    else:
        plan=['gorge','sea','leap','space','grass','climb','peak','fist','stand','rest','ship','sun']
        selected=[s for s in sys.argv[1:]if s in names]
        if '--all' in sys.argv:selected=plan
        make(selected)
        if '--assemble' in sys.argv:assemble()
