"""06 hand edition. Each take starts and ends at an independent cut, on the
original film clock. Re-evaluate the shutter, all geometry, atmosphere and
lighting at every native time and 48p half time. The previous edition provides
only the English soundtrack, spherical header and reference timestamps.
"""
import os, sys, json, hashlib, subprocess as sp, datetime, shutil
from pathlib import Path as P
from collections import deque
sys.path[:0]=['src','src/v2','../tools']
import twin,pressure
from v2.gop import merge,sha
root=P('work/locked')
dest=P('../../../delivery/06_手部重制').resolve()
cache=P('work/raw')
record=P('work/qa')
script=P('src/hand06/produce.py')
stamp=lambda:datetime.datetime.now().isoformat(timespec='seconds')
log=lambda *s:print(stamp(),*s,flush=True)
# The first five programme takes each span 96 native frames. The short reel
# trims their tails to keep the hands visible, then adds an orbital roll.
hero={'palm':(960,1056),'thrust':(1536,1632),'ice':(2166,2262),'clench':(2982,3078),'release':(4590,4686)}
bd=[0,336,672,960,1056,1200,1440,1536,1632,1920,2166,2262,2598,2982,3078,3222,3542,3793,4050,4338,4590,4686,4767,4881]
groups={**hero,**{f'f{l:04d}':(l,r) for l,r in zip(bd,bd[1:]) if (l,r) not in hero.values()}}
assert sorted(groups.values())==list(zip(bd,bd[1:]))
focus={'palm':(960,1032),'thrust':(1536,1632),'ice':(2166,2262),'clench':(2982,3078),'release':(4590,4638),'f4767':(4767,4839)}
assert sum(b-a for a,b in focus.values())==480
assert all(groups[k][0]==a and b<=groups[k][1]for k,(a,b)in focus.items())
manifest=root/'stage.sha256'
def name(hz,v='06'):
    assert hz in (24,48)
    return f'FirstFlight_{v}_8K_'+('48fps_' if hz==48 else '')+'360.mp4'
def meta(hz):return json.loads((root/name(hz,'05')).with_suffix('.json').read_text())
def history(hz):return P('work/v05')/('smooth-audit.json' if hz==48 else 'release-audit.json')
def weighted(k):return pressure.variant(*groups[k])
def take(k,hz):
    suffix='_pivot' if weighted(k) else ''
    return cache/f'{k}{suffix}_{hz}.mp4'
def freeze():
    assert P('src/flight.metal').read_bytes()==b''.join(p.read_bytes()for p in sorted(P('src').glob('m_*.metal')))
    assert P('src/m_6fog.metal').read_bytes()==P('../../cloud05/stage/src/m_6fog.metal').read_bytes()
    assert P('work/path.bin').resolve()==P('../../flight05/stage/work/path.bin').resolve()
    b=P('work/hand/close');q=json.loads((b/'qa.json').read_text())
    assert q['tests']==726 and not q['self_intersections']
    assert sha(b/'hands.bin')==q['cache']
    for part in ['hands.bin','opposition.bin','skin.bin']:assert sha(b/part)==sha(P('assets/wardrobe')/part)
    poses=json.loads(P('work/refs/film_review/full_close.json').read_text())
    assert poses['frames']==[i*.5 for i in range(9762)] and poses['hands_checked']==19524 and not poses['hits']
    for k,d in poses['sha256'].items():assert sha(P(k))==d,k
    files=[*sorted(P('src').glob('m_*.metal')), *map(P,['src/flight.metal','src/flight.mm','src/body.hpp','work/flight','work/path.bin','work/volume.bin','work/sound_master.wav','work/capidx.bin','work/captions.bin','src/export.py','src/twin.py','src/v2/gop.py','../tools/spherical.py','assets/wardrobe/skin.bin','assets/wardrobe/hands.bin','assets/wardrobe/opposition.bin'])]
    text=''.join([f'{sha(p)}  {p}\n' for p in files])
    if not manifest.exists():manifest.write_text(text)
    assert manifest.read_text()==text
    log('Frozen. Film motion, 4K hand maps, contacts, volume and 8K GPU inputs checked.',sha(manifest))
def check():
    sp.run(['shasum','-a','256','-c',manifest],check=True,stdout=sp.DEVNULL)
    return sha(manifest)
def reference(hz):
    twin.SPF=48048//hz
    orig=root/name(hz,'05')
    d=meta(hz); m=d['meta']
    assert m['passed'] and m['sha256']==sha(orig)
    v,p=twin.inspect(orig)
    assert len(p)==4881*(hz//24) and [i//(hz//24)for i,t in enumerate(p)if t.key]==d['keys']
    assert all(p[i*(hz//24)].key for i in bd[:-1])
    assert twin.digest(twin.inspect(orig,True)[1])==m['aac_sha256']
    return v
def rate(pk):
    ring=deque();total=peak=0
    for p in pk:
        while ring and p.pts-ring[0].pts>=48000:total-=ring.popleft().size
        ring.append(p);total+=p.size;peak=max(peak,total)
    return peak*8/1e6
def inspect_take(hz,k,src,tag,save=False):
    a,b=groups[k]
    p=take(k,hz)
    v,packets=twin.inspect(p)
    assert v['extradata_hash']==src['extradata_hash'] and v['width']==7680 and v['height']==3840
    assert len(packets)==(b-a)*(hz//24) and packets[0].key
    peak=rate(packets)
    assert peak<=(50 if hz==48 else 100),peak
    if weighted(k):tag=pressure.tag(tag)
    o=dict(group=k,hz=hz,frames=len(packets),range=[a,b],size=p.stat().st_size,peak=peak,sha256=sha(p),hevc=twin.digest(packets),stage=tag)
    path=p.with_suffix('.json')
    if save and not path.exists():
        with path.open('x')as w:json.dump(o,w,indent=2)
    assert o==json.loads(path.read_text()),p
    return o
def build(hz,seq):
    src=reference(hz)
    for k in seq:
        tag=check()
        a,b=groups[k]; p=take(k,hz)
        if not p.exists():
            assert not p.with_suffix('.writing.mp4').exists()
            # Check one independently decodable segment at a time. The encoder
            # also monitors disk space continuously as it receives frames.
            forecast=(b-a)*1001/24000*(48 if hz==48 else 70)*125000
            if shutil.disk_usage(cache).free<1850*1024**2+forecast:
                raise OSError(f'Insufficient space before {k}. Finished takes are resumable.')
            log('start',k,a,b,hz,'fps')
            args=['--double','--bitrate','44','--peak','47'] if hz==48 else ['--bitrate','60','--peak','69']
            folder=pressure.load if weighted(k) else P.cwd()
            if weighted(k):pressure.check()
            sp.run([sys.executable,'-Bu','src/export.py','--start',str(a),'--count',str(b-a),'--spp','4','--width','7680',*args,str(p.resolve())],cwd=folder,check=True)
        assert check()==tag
        o=inspect_take(hz,k,src,tag,True)
        log('checked',k,'frames',o['frames'],'peak',o['peak'],'Mbit/s')
    log('verified',hz,seq)
def assemble(hz):
    v=reference(hz);tag=check()
    t=cache/name(hz);src=root/name(hz,'05')
    repl=[]
    for k in sorted(groups,key=groups.get):
        inspect_take(hz,k,v,tag)
        repl.append((groups[k][0]*(hz//24),take(k,hz)))
    if not t.exists():merge(src,repl,t)
    o=json.loads(t.with_suffix('.patch.json').read_text())
    assert o['unmodified_frames']==0 and o['soun']['packets']==9544
    assert o['soun']['digest_sha256']==meta(hz)['meta']['aac_sha256']
    _,p=twin.inspect(t)
    assert len(p)==4881*(hz//24) and rate(p)<=(50 if hz==48 else 100)
    for k,(a,b)in groups.items():
        assert twin.digest(p[a*(hz//24):b*(hz//24)])==json.loads(take(k,hz).with_suffix('.json').read_text())['hevc']
    log('Complete assembly',t.name,'new frames',len(p),'peak',rate(p))
def validate(hz):
    from v2 import movies05 as m
    twin.SPF=48048//hz
    tag=check()
    t=cache/name(hz)
    m.work=record
    proof,details,approved=m.validate(t,4881,50 if hz==48 else 100,meta(hz)['meta']['aac_sha256'])
    pk=twin.inspect(t)[1]
    assert all(twin.digest(pk[a*(hz//24):b*(hz//24)])==json.loads(take(k,hz).with_suffix('.json').read_text())['hevc'] for k,(a,b)in groups.items())
    assert approved['passed'] and not approved['qc']['warnings']
    approved['stage_sha256']=tag
    approved['contact_sha256']=pressure.freeze(True)
    approved['hevc_sha256']=twin.digest(pk)
    history(hz).write_text(json.dumps(approved,ensure_ascii=False,indent=2))
    log('Validated 06',t.name,approved['frame_count'],approved['sha256'])
def publish(hz):
    m=json.loads(history(hz).read_text())
    assert m['contact_sha256']==pressure.check()
    assert m['passed'] and m['stage_sha256']==check() and m['file']==name(hz)
    t=cache/name(hz);output=dest/name(hz)
    assert m['sha256']==sha(t)
    if not output.exists():os.link(t,output)
    assert not output.is_symlink() and sha(output)==m['sha256']
    log('Published',output)
def trim(hz):
    m=json.loads(history(hz).read_text())
    assert m['contact_sha256']==pressure.check()
    assert m['passed'] and m['stage_sha256']==check() and m['sha256']==sha(dest/name(hz))
    twin.SPF=48048//hz
    pk=twin.inspect(dest/name(hz))[1]
    released=0
    for k,(a,b)in groups.items():
        p=take(k,hz)
        if not p.exists():continue
        o=json.loads(p.with_suffix('.json').read_text())
        assert o['stage']==(pressure.tag(m['stage_sha256'])if weighted(k)else m['stage_sha256']) and o['sha256']==sha(p) and not p.is_symlink()
        assert twin.digest(pk[a*(hz//24):b*(hz//24)])==o['hevc']
        released+=p.stat().st_size;p.unlink()
    log('Verified, released redundant source clips',released//2**20,'MiB')
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='plan':
        freeze()
        log('contact edition',pressure.freeze(),[k for k in groups if weighted(k)])
        for hz in [48,24]:
            v=reference(hz)
            log('Verified',hz,v['extradata_hash'],len(groups),'groups',sum(b-a for a,b in groups.values())*hz//24,'frames')
    elif cmd in ('takes','movie','highlights'):
        hz=int(sys.argv[2])
        seq=sys.argv[3:] or list(focus if cmd=='highlights' else groups)
        build(hz,seq)
        if cmd=='movie':
            assemble(hz);validate(hz);publish(hz)
    elif cmd in ('assemble','validate','publish','trim'):globals()[cmd](int(sys.argv[2]))
    else:raise ValueError(cmd)
