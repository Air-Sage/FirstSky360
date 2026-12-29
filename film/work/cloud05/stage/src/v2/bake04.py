"""Closed GOPs permit a fully tested timing-preserving rebuild. Does not touch v03."""
import sys,os,json,subprocess as sp,hashlib,datetime
from pathlib import Path as P
sys.path.insert(0,'src')
import twin
from v2.gop import sha,merge
source=P('../../../delivery/FirstFlight_8K_360.mp4').resolve()
output=source.parent/'04_远跃与太空'
out=output/'FirstFlight_04_8K_360.mp4'
sets={'jump':(1248,1632,60,69),'orbit':(4638,4881,60,68),'open':(0,1248,53,61),
       'fall':(1728,1952,59,67),'climb':(2070,2358,55,63),'launch':(2934,3542,61,70),
       'plain':(3542,3793,62,71),'water':(3793,4050,62,71),'rock':(4050,4638,64,74)}
folder=P('work/v04')
def cache(key):return folder/(key+'.mp4')
def checked(key,base):
    file=cache(key);meta=json.loads(file.with_suffix('.json').read_text())
    l,r,b,c=sets[key]
    assert meta['range']==[l,r]
    assert sha(file)==meta['video']
    spec,samples=twin.inspect(file)
    assert spec['extradata_hash']==base and len(samples)==r-l
    assert samples[0].key and meta['keys']==[i for i,p in enumerate(samples) if p.key]
    return l,file
def bake(names,assemble=False):
    folder.mkdir(parents=True,exist_ok=True)
    v,frames=twin.inspect(source)
    print('source',source,v['extradata_hash'],len(frames),flush=True)
    for key in names:
        l,r,b,c=sets[key]
        assert frames[l].key and (r==len(frames) or frames[r].key)
        file=cache(key)
        if file.exists():checked(key,v['extradata_hash']);continue
        assert not file.with_suffix('.writing.mp4').exists()
        stamp={x:sha(x) for x in ('work/path.bin','work/flight','src/flight.metal','src/body.hpp','src/flight.mm')}
        poses=P('work/path.bin').read_bytes()[l*192:r*192]
        raw=hashlib.sha256(poses).hexdigest()
        print(key,l,r,'start',datetime.datetime.now().isoformat(timespec='seconds'),flush=True)
        sp.run([sys.executable,'-Bu','src/export.py','--start',str(l),'--count',str(r-l),'--width','7680',
                '--spp','4','--bitrate',str(b),'--peak',str(c),str(file)],check=True)
        spec,pk=twin.inspect(file)
        assert len(pk)==r-l and pk[0].key
        file.with_suffix('.json').write_text(json.dumps(dict(range=[l,r],video=sha(file),source=stamp,
            poses=raw,bitrate=b,peak=c,config=spec['extradata_hash'],keys=[i for i,p in enumerate(pk) if p.key]),indent=2))
        assert spec['extradata_hash']==v['extradata_hash'],(v['extradata_hash'],spec['extradata_hash'])
        print('validated',key,l,r,datetime.datetime.now().isoformat(timespec='seconds'),flush=True)
    if assemble:
        repl=sorted(checked(k,v['extradata_hash']) for k in sets)
        for k,(l,r,_,_) in sets.items():
            assert json.loads(cache(k).with_suffix('.json').read_text())['poses']==hashlib.sha256(P('work/path.bin').read_bytes()[l*192:r*192]).hexdigest()
        output.mkdir(exist_ok=True)
        assert not out.exists()
        merge(source,repl,out)
if __name__=='__main__':bake([k for k in sys.argv[1:] if not k.startswith('--')], '--assemble' in sys.argv)
