"""Authorize the short review pair only after source validation and decode."""
import sys,os,json,hashlib,subprocess as sp
from pathlib import Path as P
src=P('work/highlights05')
from cloud_target import dest
dst=dest/'39秒动作试看'
read=lambda p:json.loads(p.read_text())
reel=read(src/'reel.json')
flat=read(src/'approved.json')
full=src/reel['sphere']
proof=read(P('work/metaQA')/(full.stem+'.json'))
v=proof['video'];m=v['packets'];k=proof['audio']
assert reel['ranges']==[[1248,1472],[3889,4050],[4290,4590],[4638,4881]]
assert reel['approved'] and flat['passed'] and proof['ok']
assert flat['frames']==reel['frames']==m['count']==1856 and m['native_timestamps_matched']==928 and m['peak_1s_mbps']<=50
assert k['language']=='eng' and proof['visual']['black_count']==0 and proof['visual']['decoded_frames']==1856
assert v['width']==7680 and v['height']==3840 and v['avg_frame_rate']=='48000/1001'
assert flat['rate']=='48000/1001' and flat['sha256']==hashlib.sha256((src/flat['file']).read_bytes()).hexdigest()
assert hashlib.sha256(full.read_bytes()).hexdigest()==reel['sha256']
dst.mkdir(exist_ok=True)
for p in [full,src/flat['file']]:
    target=dst/p.name
    if not target.exists():os.link(p,target)
    assert p.samefile(target)
meta=dict(file=full.name,frame_count=1856,passed=True,shape=[7680,3840],fps='48000/1001',projection='mono equirectangular',language='eng',
          sha256=reel['sha256'],size=full.stat().st_size,qc=dict(decode_count=1856,black_count=0,warnings=proof['warnings'],native=928,one_second_peak=m['peak_1s_mbps']))
P('work/v05/highlight-audit.json').write_text(json.dumps(meta,indent=2))
wrapper=(dst.parent/'复制05原帧率版到PICO.command').read_text()
wrapper=wrapper.replace('/../../work/','/../../../work/').replace('8K 原帧率完整版','39 秒高帧率动作试看').replace('transfer05.py ', 'transfer05.py --highlights ')
assert '--highlights' in wrapper
path=dst/'复制39秒高帧率试看到PICO.command'
if not path.exists():
    with path.open('x')as file:file.write(wrapper)
    path.chmod(0o755)
assert path.read_text()==wrapper
sp.run(['/bin/zsh','-n',str(path)],check=True)
sp.run([str(path.resolve()),'--check'],stdin=sp.DEVNULL,check=True)
print(dst,'review pair ready',m['count'],m['peak_1s_mbps'],k['duration_s'])
