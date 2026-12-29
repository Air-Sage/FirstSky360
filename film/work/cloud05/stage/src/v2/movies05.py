"""Validated 8K edit on the first independent GOP before the final roll.
The small 48p proof includes the same cloud hold, 180-degree roll and exit.
"""
from pathlib import Path as P
from cloud_target import dest as cloud_release
import sys,json,subprocess as sp,hashlib,os,shutil
sys.path[:0]=['src','../tools']
import twin,spherical
from v2.gop import merge,sha
from collections import deque
dest=cloud_release.resolve()
dest.mkdir(parents=True,exist_ok=True)
stage04=P('../../flight04/stage').resolve()
stable=dest.parent/'04_远跃与太空'
work=P('work/v05')
def rate(packets):
    ring=deque();best=used=0
    for p in packets:
        while ring and p.pts-ring[0].pts>=48000:used-=ring.popleft().size
        ring.append(p);used+=p.size;best=max(best,used)
    return round(8*best/1000000,5)
def validate(p,target,limit,audio,origin=0,ref=None):
    proof=work/(p.stem+'.check.log')
    cmd=[sys.executable,'-Bu','src/verify_vr.py','--threads','5','--frames',str(target),'--start-frame',str(origin)]
    if ref is not None:cmd+=['--reference',str(ref)]
    cmd.append(str(p))
    with proof.open('w')as fd:run=sp.run(cmd,stdout=fd,stderr=sp.STDOUT)
    report=P('work/metaQA')/(p.stem+'.json')
    o=json.loads(report.read_text())
    a,b=o['video'],o['visual']
    v=a['packets'];n=target*2002//twin.SPF
    print('Checked',p,n,'decoded',b['decoded_frames'],'peak',v['peak_1s_mbps'],'issues',o['errors'],o['warnings'],flush=True)
    assert run.returncode==0 and o['ok'] and a['width']==7680 and a['height']==3840
    assert a['codec_name']=='hevc' and a['profile']=='Main' and a['codec_tag_string']=='hvc1'
    fps='48000/1001' if twin.SPF==1001 else '24000/1001'
    assert a['avg_frame_rate']==fps and v['count']==n and v['native_timestamps_matched']==target
    assert v['peak_1s_mbps']<=limit and b['decoded_frames']==n and b['black_count']==0 and not b['freeze_ranges_250ms']
    label=twin.digest(twin.inspect(p,True)[1])
    assert label==audio
    assert o['audio']['language']=='eng'
    metadata=dict(file=p.name,frame_count=n,passed=True,shape=[7680,3840],fps=fps,projection='mono equirectangular',language='eng',
          size=p.stat().st_size,aac_sha256=label,sha256=sha(p),qc=dict(native=target,decode_count=n,black_count=0,warnings=o['warnings'],one_second_peak=v['peak_1s_mbps']))
    return report,o,metadata
def install(tmp,tag,proof):
    report,o,m=proof
    target=dest/tmp.name
    assert not target.exists()
    os.link(tmp,target)
    tmp.unlink()
    o['file']=str(target)
    report.write_text(json.dumps(o,ensure_ascii=False,indent=2))
    (work/(tag+'-audit.json')).write_text(json.dumps(m,ensure_ascii=False,indent=2))
    print('PASS',target,m['frame_count'],m['sha256'],flush=True)
def proof():
    twin.SPF=1001
    from space_source05 import space_source
    base=space_source();turn=work/'end48.mp4'
    label=work/'FirstFlight_05_Roll_12s_8K_48fps_360.mp4'
    v,ref=twin.inspect(base);w,cut=twin.inspect(turn)
    assert len(ref)==582 and ref[192].key and len(cut)==390
    assert v['extradata_hash']==w['extradata_hash']
    audio=twin.digest(twin.inspect(base,True)[1])
    if not label.exists():
        pl=work/'twelve.ffconcat'
        pl.write_text(f"ffconcat version 1.0\nfile '{base}'\noutpoint 4.004\nduration 4.004\nfile '{turn.resolve()}'\n")
        cmd=['ffmpeg','-nostdin','-v','error','-hide_banner','-n','-xerror','-f','concat','-safe','0','-i',str(pl),'-i',str(base),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c','copy',
         '-bsf:v','setts=pts=N*1001:dts=N*1001:duration=1001','-tag:v','hvc1','-metadata:s:a:0','language=eng',
         '-metadata:s:a:0','handler_name=English','-metadata:s:v:0','handler_name=First Flight 05 | 8K 48 VR 360',
         '-metadata','title=初次飞行 05 · 太空半滚转 · 12 秒 8K 全景','-video_track_timescale','48000','-movie_timescale','48000','-moov_size','1048576',str(label)]
        sp.run(cmd,check=True)
        with label.open('rb')as f:missing=b'sv3d' not in f.read(1048576)
        if missing:spherical.patch(str(label))
    pk=twin.inspect(label)[1]
    assert len(pk)==582 and twin.digest(pk)==twin.digest(ref[:192]+cut) and rate(pk)<=50
    install(label,'test',validate(label,291,50,audio,4590))
def publish(mult):
    twin.SPF=2002//mult
    suffix='_8K_'+('48fps_' if mult==2 else '')+'360.mp4'
    name='FirstFlight_05'+suffix;tmp=work/name
    old=stable/('FirstFlight_04'+suffix)
    src=work/f'end{mult*24}.mp4'
    tag='smooth' if mult==2 else 'release'
    audit=json.loads((stage04/'work/v04'/(tag+'-audit.json')).read_text())
    assert audit['passed'] and sha(old)==audit['sha256'] and audit['size']==old.stat().st_size
    assert not (dest/name).exists()
    anchor=4686*mult
    spec,segment=twin.inspect(src)
    assert len(segment)==195*mult and segment[0].key
    assert rate(segment)<=(50 if mult==2 else 100)
    print('Turn',len(segment),'pictures',rate(segment),spec['extradata_hash'],flush=True)
    if not tmp.exists():
        merge(old,[(anchor,src)],tmp)
    rec=json.loads(tmp.with_suffix('.patch.json').read_text())
    assert rec['unmodified_frames']==anchor and rec['ranges']==[[anchor,4881*mult]]
    assert twin.digest(twin.inspect(tmp)[1][anchor:])==twin.digest(segment)
    assert rec['soun']['digest_sha256']==audit['aac_sha256']
    # Keep all MP4 atom sizes intact, including stereo and spherical metadata.
    with tmp.open('r+b')as f:
        first=twin.inspect(tmp)[1][0].start
        header=f.read(first)
        titled=header.replace('原片同步'.encode(),'翻身掠地'.encode()).replace('初次飞行 04'.encode(),'初次飞行 05'.encode()).replace('远跃与太空'.encode(),'太空半滚转'.encode()).replace(b'First Flight 04',b'First Flight 05')
        assert len(titled)==len(header)
        if titled!=header:
            end=next((p for p in range(len(header)-1,0,-1) if header[p]!=titled[p]),0)
            assert end<first and end<2**20
            f.seek(0);f.write(titled[:end+1])
    finished=validate(tmp,4881,50 if mult==2 else 100,audit['aac_sha256'])
    install(tmp,tag,finished)
if __name__=='__main__':
    if '--test' in sys.argv:proof()
    if '--standard' in sys.argv:publish(1)
    if '--smooth' in sys.argv:publish(2)
