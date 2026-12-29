"""Extract the six tagged takes from 06 high-rate production. Copy every HEVC
access unit and join the supplied English mix on the original sample clock."""
from pathlib import Path as P
import json,sys,wave,numpy as np,subprocess as sp,os
from produce import focus,groups,check,reference,take,inspect_take,twin,rate,sha
import spherical
dest=P('work/reel')
plan=[(k,a,b)for k,(a,b)in focus.items()]
ref=reference(48);tag=check()
fps=24000/1001
count=sum(b-a for _,a,b in plan)
samples=[];parts=[];clips=['ffconcat version 1.0'];spec=None
wav=dest/'sections.wav'
audiofade=2100
with wave.open('work/sound_master.wav','rb')as src:
    for name,a,b in plan:
        inspect_take(48,name,ref,tag)
        l,r=groups[name]
        f=take(name,48)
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
out=dest/'FirstFlight_06_Hand_20s_8K_48fps_360.mp4'
if not out.exists():
    building=out.with_suffix('.writing.mp4')
    args=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-n','-f','concat','-safe','0','-i',str(pl),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-bsf:v','setts=pts=N*1001:dts=N*1001:duration=1001','-tag:v','hvc1','-c:a','aac','-ar','48000','-ac','2','-b:a','320k','-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English','-metadata:s:v:0','handler_name=First Flight 06 | 8K 48 VR 360','-metadata','title=初次飞行 06 · 手部动作选段 · 8K 360°','-video_track_timescale','48000','-movie_timescale','48000','-moov_size','1048576',str(building)]
    sp.run(args,check=True)
    with building.open('rb')as file:patch=b'sv3d' not in file.read(1048576)
    if patch:spherical.patch(str(building))
    building.rename(out)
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
assert audit['audio']['language']=='eng'
assert not audit['errors'] and audit['video']['packets']['count']==960
print(reel,flush=True)
if '--publish' in sys.argv:
    live=P('../../../delivery/06_手部重制')/out.name
    if not live.exists():os.link(out,live)
    assert sha(live)==reel['sha256']
    print('Verified extract',live)
