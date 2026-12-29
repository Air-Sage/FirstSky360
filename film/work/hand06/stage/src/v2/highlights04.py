"""Short native high-rate screener for the three leaps, sea, gorge and
space. Only lossless closed-GOP copies from the fully rendered shots.
No new visual overlay on the sphere and no edits to either complete movie.
"""
from pathlib import Path as P
import json,sys,wave,numpy as np,subprocess as sp
sys.path.insert(0,'src')
from v2.hfr04 import twin,rate,child,sha,validate,intervals,spherical
test='--test' in sys.argv
dest=P('work/highlights04/test' if test else 'work/highlights04')
dest.mkdir(exist_ok=True,parents=True)
plan=[('leap',1248,1472),('sea',3889,4050),('gorge',4290,4590),('space',4638,4881)]
if test:plan=[('sea',3985,4033),('gorge',4290,4338)]
fps=24000/1001
count=sum(b-a for _,a,b in plan)
samples=[];parts=[];clips=['ffconcat version 1.0'];spec=None
wav=dest/'sections.wav'
audiofade=3200
with wave.open('work/sound_master.wav','rb')as src:
    for name,a,b in plan:
        assert validate(name)
        l,r=intervals[name]
        assert l<=a<b<=r
        f=child(name)
        v,p=twin.inspect(f)
        if spec is not None:assert spec==v['extradata_hash']
        spec=v['extradata_hash']
        assert p[2*(a-l)].key
        samples+=p[2*(a-l):2*(b-l)]
        clips+=[f"file '{f.resolve()}'",f"inpoint {(a-l)/fps:.12f}",f"outpoint {(b-l)/fps:.12f}",f"duration {(b-a)/fps:.12f}"]
        src.setpos(a*2002)
        audio=np.frombuffer(src.readframes((b-a)*2002),'<i2').reshape(-1,2).copy()
        w=(1.-np.cos(np.linspace(0,np.pi,audiofade)))*.5
        audio[:audiofade]=(audio[:audiofade]*w[:,None]).round()
        audio[-audiofade:]=(audio[-audiofade:]*w[::-1,None]).round()
        parts.append(audio)
    with wave.open(str(wav),'wb')as out:
        out.setparams(src.getparams());out.writeframes(np.vstack(parts).tobytes())
pl=dest/'movie.ffconcat';pl.write_text('\n'.join(clips)+'\n')
out=dest/('highlightstest.mp4' if test else 'FirstFlight_04_Highlights_8K_48fps_360.mp4')
if not out.exists():
    args=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-n','-f','concat','-safe','0','-i',str(pl),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-bsf:v','setts=pts=N*1001:dts=N*1001:duration=1001','-tag:v','hvc1','-c:a','aac','-ar','48000','-ac','2','-b:a','320k','-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English','-metadata:s:v:0','handler_name=First Flight 04 | 8K 48 VR 360','-metadata','title=初次飞行 04 · 高帧率动作试看 · 8K 360°','-video_track_timescale','48000','-movie_timescale','48000','-moov_size','1048576',str(out)]
    sp.run(args,check=True)
    with out.open('rb')as file:patch=b'sv3d' not in file.read(1048576)
    if patch:spherical.patch(str(out))
info,content=twin.inspect(out)
print('expected',count*2,'encoded',len(content),'peak',rate(content),flush=True)
assert len(content)==2*count and twin.digest(content)==twin.digest(samples)
assert rate(content)<=50
with (dest/'result.log').open('w')as logfile:
    sp.run([sys.executable,'-Bu','src/verify_vr.py','--threads','4','--reference',str(wav),'--frames',str(count),str(out)],stdout=logfile,stderr=sp.STDOUT,check=True)
audit=json.loads((P('work/metaQA')/(out.stem+'.json')).read_text())
assert audit['ok'] and audit['video']['packets']['native_timestamps_matched']==count
assert audit['visual']['decoded_frames']==2*count and audit['visual']['black_count']==0 and not audit['visual']['freeze_ranges_250ms']
reel=dict(approved=True,frames=2*count,sphere=out.name,sha256=sha(out),ranges=[[a,b] for _,a,b in plan],secs=count/fps)
(dest/'reel.json').write_text(json.dumps(reel,indent=2))
print(reel,flush=True)
