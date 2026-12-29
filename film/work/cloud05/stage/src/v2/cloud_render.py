"""Render only the closed 8K segments in which the volume is active.

All times here are 24000/1001 film positions, with exclusive right endpoints.
Each is also an IDR boundary of both 05 versions. Same paths and shutter as 05.
"""
from pathlib import Path as P
import datetime,os,subprocess as sp,sys,hashlib,json,shutil
sys.path[:0]=['src','../tools']
from v2.gop import merge,sha
import twin
from collections import deque
d=P('../../../delivery').resolve()
release=P('work/previous').resolve() if (P('work/previous')/'FirstFlight_05_8K_360.mp4').exists() else d/'05_翻身掠地'
staging=d/'.cloud05'
cache=P('work/raw')
prev=P('../../flight05/stage')
last=prev/'work/v05'
shots={
 'takeoff':(1536,1632),
 'ascent':(1632,1728),
 'near':(1440,1536),
 'ceiling':(1728,1872),
 'fall':(1872,1952),
 'hop':(1248,1440),
 'edge':(1200,1248),
 'climb':(3222,3542),
 'load':(3078,3222),
 'plain':(3542,3590),
 'top':(4590,4686),
 'roll':(4686,4719),
 'canyon':(4434,4590)}
def stamp():return str(datetime.datetime.now().isoformat(timespec='seconds'))
def variant(hz):return 'smooth' if hz==48 else 'release'
def audit(hz):return json.loads((last/(variant(hz)+'-audit.json')).read_text())
def name(hz):return audit(hz)['file']
def media(hz):return release/name(hz)
def file(k,hz):return cache/(k+str(hz)+'.mp4')
def tally(pk):
    ring=deque();current=peak=0
    for p in pk:
        while ring and p.pts-ring[0].pts>=48000:current-=ring.popleft().size
        current+=p.size;ring.append(p);peak=max(current,peak)
    return peak*8/1000000.
def checkpoint():
    sp.run(['shasum','-a','256','-c','work/cloud/production.sha256'],check=True,stdout=sp.DEVNULL)
    assert P('src/flight.metal').read_bytes()==b''.join(p.read_bytes()for p in sorted(P('src').glob('m_*.metal')))
    assert P('work/path.bin').resolve()==(prev/'work/path.bin').resolve()
    return sha(P('work/cloud/production.sha256'))
def source(hz):
    m=audit(hz);path=media(hz)
    assert m['passed'] and path.stat().st_size==m['size'] and sha(path)==m['sha256']
    twin.SPF=48048//hz
    assert twin.SPF in (1001,2002)
    info,pk=twin.inspect(path)
    mask=hz//24
    assert len(pk)==4881*mask
    for a,b in shots.values():assert pk[a*mask].key and pk[b*mask].key,(a,b,hz)
    return info
def checkclip(k,hz,src,record=False):
    a,b=shots[k];p=file(k,hz)
    info,pk=twin.inspect(p)
    assert info['extradata_hash']==src['extradata_hash']
    assert len(pk)==(b-a)*(hz//24) and pk[0].key and info['width']==7680 and info['height']==3840
    peak=tally(pk)
    assert peak<=(50 if hz==48 else 100),peak
    tag=p.with_suffix('.json')
    obj=dict(name=k,native=[a,b],hz=hz,frames=len(pk),size=p.stat().st_size,peak=peak,
             sha256=sha(p),hevc=twin.digest(pk),profile=info['extradata_hash'],source=checkpoint())
    if record and not tag.exists():
        with tag.open('x')as out:json.dump(obj,out,indent=2)
    assert obj==json.loads(tag.read_text()),tag
    return obj
def build(hz,keys):
    src=source(hz)
    for k in keys:
        a,b=shots[k];f=file(k,hz)
        if not f.exists():
            checkpoint()
            assert not f.with_suffix('.writing.mp4').exists()
            # This stage produces one closed take at a time. Reserve enough
            # room for that take, a native assembly and a separate safety
            # margin. The live renderer still enforces its own reserve.
            projected=(b-a)*1001/24000*(48 if hz==48 else 70)*125000
            room=shutil.disk_usage(cache).free
            if room<2530*1024**2+projected:
                raise OSError('Short on local scratch space before '+k+' at '+str(room//2**20)+' MiB. Saved takes remain resumable.')
            print(stamp(),k,'start',a,b,hz,flush=True)
            args=['--double','--bitrate','44','--peak','47'] if hz==48 else ['--bitrate','60','--peak','69']
            cmd=[sys.executable,'-Bu','src/export.py','--start',str(a),'--count',str(b-a),'--spp','4','--width','7680',*args,str(f)]
            sp.run(cmd,check=True)
        stats=checkclip(k,hz,src,True)
        print(stamp(),k,'checked',stats['frames'],'peak',stats['peak'],'Mbit/s',flush=True)
    print(stamp(),'verified',hz,keys)
def bundle(hz):
    src=source(hz)
    t=cache/name(hz)
    repl=[]
    for k in sorted(shots,key=shots.get):
        checkclip(k,hz,src)
        repl.append((shots[k][0]*(hz//24),file(k,hz)))
    if not t.is_file():merge(media(hz),repl,t)
    spec=json.loads(t.with_suffix('.patch.json').read_text())
    assert spec['unmodified_frames']==(4881-sum(b-a for a,b in shots.values()))*(hz//24)
    assert spec['soun']['digest_sha256']==audit(hz)['aac_sha256']
    assert spec['soun']['packets']==9544
    v,p=twin.inspect(t)
    assert len(p)==4881*(hz//24) and tally(p)<=(50 if hz==48 else 100)
    print(stamp(),'validated assembly',t,'unchanged frames',spec['unmodified_frames'], 'peak',tally(p))
if __name__=='__main__':
    checkpoint()
    cmd=sys.argv[1]
    if cmd=='plan':
        for hz in (48,24):
            print('8K',hz,source(hz)['extradata_hash'],sum(b-a for a,b in shots.values())*hz//24)
        print('Groups',shots)
    elif cmd=='assemble':
        bundle(int(sys.argv[2]))
    elif cmd=='render':
        for r in sys.argv[2].split(','):
            build(int(r),sys.argv[3:] or list(shots))
