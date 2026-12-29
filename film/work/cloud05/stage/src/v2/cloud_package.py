"""Validate the two 05 updates and their two shorter edits before publication.

The patched 8K streams stay on the film clock. Short edit and full versions use
their original English AAC packets including priming, final trims and fades.
No HEVC transcoding, retiming, frame interpolation or additional picture layers.
"""
from pathlib import Path as P
import bisect,json,os,shutil,sys,subprocess as sp
from fractions import Fraction as Q
from cloud_render import (release,staging,file,prev,cache,sha,twin,variant,name,
                          stamp,shots,audit,checkpoint,checkclip,source)
from movies05 import dest,work,install,validate,rate,stage04

reel=P('work/highlights05')
read=lambda p:json.loads(p.read_text())
def write(p,data):
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False));tmp.replace(p)
def before(tag):
    return read(prev/'work/v05'/(tag+'-audit.json'))
def orig(tag):
    m=before(tag)
    f=release/('39秒动作试看' if tag=='highlight' else '')/m['file']
    assert m['passed'] and sha(f)==m['sha256']
    return f
def confirm(t,meta):
    assert meta['file']==t.name and t.stat().st_size==meta['size']
    assert meta['passed'] and sha(t)==meta['sha256']
    qc=meta['qc']
    assert qc['black_count']==0 and not qc['warnings'] and qc['decode_count']==meta['frame_count']
def master(hz):
    checkpoint()
    t=cache/name(hz)
    tag=variant(hz)
    proof=work/(tag+'-audit.json')
    if proof.exists():
        confirm(dest/t.name,read(proof));return
    spec=read(t.with_suffix('.patch.json'))
    m=hz//24
    meta=audit(hz)
    assert sha(t)!=meta['sha256']
    assert spec['unmodified_frames']==3332*m
    assert spec['soun']['digest_sha256']==meta['aac_sha256'] and spec['soun']['packets']==9544
    assert spec['ranges']==sorted([[a*m,b*m] for a,b in shots.values()])
    src=source(hz)
    updated,packets=twin.inspect(t)
    assert updated['extradata_hash']==src['extradata_hash'] and len(packets)==4881*m
    for k,(a,b) in shots.items():
        assert twin.digest(packets[a*m:b*m])==checkclip(k,hz,src)['hevc']
    shutil.copyfile(t.with_suffix('.patch.json'),work/t.with_suffix('.patch.json').name)
    tmp=work/t.name
    if not tmp.exists():os.link(t,tmp)
    assert tmp.samefile(t) and not (dest/t.name).exists()
    print(stamp(),'full decode',tag,flush=True)
    result=validate(tmp,4881,50 if hz==48 else 100,meta['aac_sha256'])
    confirm(tmp,result[2])
    install(tmp,tag,result)

def excerpt(source,old,out,intervals):
    """Use the original short's header for sphere metadata, language, edit list
    and gapless audio, the approved full master for each HEVC access unit."""
    twin.SPF=1001
    v,master=twin.inspect(source)
    header,previous=twin.inspect(old)
    a,sound=twin.inspect(old,True)
    assert v['extradata_hash']==header['extradata_hash']
    assert all(master[2*l].key for l,r in intervals)
    pictures=[p for l,r in intervals for p in master[2*l:2*r]]
    assert len(previous)==len(pictures) and len(pictures)*1001==a['duration_ts']
    assert len(master)==9762
    if not out.exists():
        layout={b'vide':[],b'soun':[]}
        twin.prefix=512*1024
        off=twin.prefix
        pts=[p.pts for p in sound]
        for i in range(0,len(pictures),24):
            j=min(i+24,len(pictures))
            lo=bisect.bisect_left(pts,i*1001) if i else 0
            hi=bisect.bisect_left(pts,j*1001)
            for typ,group in [(b'soun',sound[lo:hi]),(b'vide',pictures[i:j])]:
                assert group
                chunk=twin.Part(group,off)
                chunk.span=chunk.size
                off+=chunk.size
                layout[typ].append(chunk)
        assert sum(len(p.packets) for p in layout[b'soun'])==len(sound)
        part=out.with_suffix('.assembly.mp4')
        twin.emit(part,layout,twin.movie_header(old,layout,off),off)
        twin.validate(part,layout)
        part.rename(out)
    now,p=twin.inspect(out)
    assert now['extradata_hash']==v['extradata_hash'] and len(p)==len(pictures)
    assert twin.digest(p)==twin.digest(pictures) and rate(p)<=50
    label=twin.digest(sound)
    assert twin.digest(twin.inspect(out,True)[1])==label
    print('verified',out.name,'packets',len(p),'peak',rate(p),'AAC',label[:12],flush=True)
    return label
def short(tag,test=False):
    original=orig(tag)
    target=reel if tag=='highlight' else work
    if test:target=P('work/cloud/package-test')
    target.mkdir(exist_ok=True)
    out=target/original.name
    base=orig('smooth') if test else dest/name(48)
    if not test:
        confirm(base,read(work/'smooth-audit.json'))
        if tag=='test' and (work/'test-audit.json').exists():
            confirm(dest/out.name,read(work/'test-audit.json'));return
    reelprev=read(prev/'work/highlights05/reel.json')
    intervals=[[4590,4881]] if tag=='test' else reelprev['ranges']
    label=excerpt(base,original,out,intervals)
    if test:
        assert twin.digest(twin.inspect(out)[1])==twin.digest(twin.inspect(original)[1])
        return
    if tag=='test':
        assert label==before(tag)['aac_sha256']
        result=validate(out,291,50,label,4590)
        confirm(out,result[2]);install(out,tag,result)
    else:
        assert label==read(prev/'work/highlights05/approved.json')['audio']
        result=validate(out,928,50,label,0,stage04/'work/highlights04/sections.wav')
        confirm(out,result[2])
        reelprev['sha256']=sha(out)
        write(reel/'reel.json',reelprev)
def flat(test=False):
    target=P('work/cloud/package-test') if test else dest
    snap=read(prev/'work/v05/flat12.json')
    out=target/snap['name'];tmp=out.with_suffix('.writing.mp4')
    vr=target/before('test')['file']
    if not out.exists():
        args=['ffmpeg','-v','error','-xerror','-nostdin','-n','-hwaccel','videotoolbox','-i',str(vr),'-map','0:v','-map','0:a','-map_metadata','-1','-map_chapters','-1',
            '-vf','v360=input=equirect:output=flat:w=1920:h=1080:h_fov=102:v_fov=69.58:interp=lanczos,format=yuv420p,setsar=1','-filter_threads','4',
            '-c:v','libx264','-profile:v','high','-level:v','4.2','-crf','16.5','-maxrate','18M','-bufsize','26M','-preset','fast','-threads:v','7','-g','72',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-fps_mode','passthrough',
            '-video_track_timescale','48000','-movie_timescale','48000','-c:a','copy','-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English','-metadata','title=初次飞行 05 · 翻身掠地 · 12 秒','-movflags','+faststart',str(tmp)]
        sp.run(args,check=True)
        tmp.rename(out)
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(out)]))['streams']
    assert all(Q(s['time_base'])*s['duration_ts']==Q(582*1001,48000) and s['start_pts']==0 for s in (v,a))
    assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_frames'])==('h264',1920,1080,'48000/1001','582')
    assert not any('Spherical' in x['side_data_type']for x in v.get('side_data_list',[]))
    assert twin.digest(twin.inspect(out,True)[1])==snap['aac']
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
    snap['sha']=sha(out)
    if not test:write(work/'flat12.json',snap)
    print('verified flat',snap['name'],snap['sha'][:12])
if __name__=='__main__':
    assert dest==staging
    for arg in sys.argv[1:]:
        if arg=='rehearse':
            short('test',True);short('highlight',True);flat(True)
        elif arg in ('48','24'):master(int(arg))
        elif arg in ('test','highlight'):short(arg)
        elif arg=='flat':flat()
        else:raise ValueError(arg)
