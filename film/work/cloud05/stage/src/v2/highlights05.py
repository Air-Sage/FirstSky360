"""Patch only the last 390 rendered images in the approved four-scene screener."""
from pathlib import Path as P
from movies05 import twin,merge,sha,validate,rate,stage04
import json
twin.SPF=1001
old=stage04/'work/highlights04'
read=lambda p:json.loads(p.read_text())
r=read(old/'reel.json')
src=old/r['sphere'];assert sha(src)==r['sha256']
assert r['ranges']==[[1248,1472],[3889,4050],[4290,4590],[4638,4881]] and r['frames']==1856
aud=twin.digest(twin.inspect(src,True)[1])
dst=P('work/highlights05');dst.mkdir(exist_ok=True)
out=dst/'FirstFlight_05_Highlights_8K_48fps_360.mp4'
if not out.exists():merge(src,[(1466,P('work/v05/end48.mp4'))],out)
assert read(out.with_suffix('.patch.json'))['unmodified_frames']==1466
assert twin.digest(twin.inspect(out)[1][1466:])==twin.digest(twin.inspect(P('work/v05/end48.mp4'))[1])
with open(out,'r+b')as f:
    head=f.read(200000);new=head.replace(b'First Flight 04',b'First Flight 05').replace('初次飞行 04'.encode(),'初次飞行 05'.encode())
    if new!=head:
        assert len(new)==len(head);f.seek(0);f.write(new)
_,o,m=validate(out,928,50,aud,0,old/'sections.wav')
r['sphere']=out.name;r['sha256']=sha(out)
(dst/'reel.json').write_text(json.dumps(r,indent=2))
print('PASS 1856',r)
