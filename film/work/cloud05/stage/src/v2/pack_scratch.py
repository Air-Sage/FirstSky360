"""Keep scratch encoder headers and audio. Identical HEVC data is read
from a verified 8K film. Invoke with "restore 48" to recover those clips."""
import json,os,sys,hashlib,zlib,struct
from pathlib import Path as P
from cloud_render import twin,cache,file,name,variant,shots,sha
op=sys.argv[1]
assert op in ('verify','pack','restore')
def reconstruct(container,src,pk):
    raw=memoryview(zlib.decompress(container.read_bytes()))
    out=bytearray()
    for i in pk:
        n=struct.unpack_from('>I',raw)[0];out+=raw[4:4+n];raw=raw[4+n:]
        src.seek(i.start);out+=src.read(i.size)
    out+=raw
    return out
for h in sys.argv[2:]:
    hz=int(h);m=hz//24;twin.SPF=48048//hz
    full=cache/name(hz)
    proof=json.loads((P('work/v05')/(variant(hz)+'-audit.json')).read_text())
    assert proof['passed'] and proof['sha256']==sha(full) and proof['qc']['decode_count']==4881*m
    info,pk=twin.inspect(full);saved=0
    with full.open('rb')as r:
        for k,(a,b)in shots.items():
            if k=='takeoff':continue
            src=file(k,hz);pack=src.with_suffix('.mp4.zlib')
            q=json.loads(src.with_suffix('.json').read_text())
            sub=pk[a*m:b*m]
            assert q['hevc']==twin.digest(sub) and q['profile']==info['extradata_hash']
            if src.exists():assert sha(src)==q['sha256'] and not src.is_symlink() and src.stat().st_nlink==1
            if op=='pack' and not pack.exists():
                _,ps=twin.inspect(src);assert len(ps)==len(sub)
                data=memoryview(src.read_bytes());at=0;head=bytearray()
                for x,y in zip(ps,sub):
                    assert x.size==y.size and x.start>=at
                    head+=struct.pack('>I',x.start-at)+data[at:x.start];at=x.start+x.size
                head+=data[at:]
                tmp=pack.with_suffix('.packing')
                with tmp.open('xb')as f:f.write(zlib.compress(head,5))
                assert hashlib.sha256(reconstruct(tmp,r,sub)).hexdigest()==q['sha256']
                tmp.rename(pack)
            orig=reconstruct(pack,r,sub)
            assert len(orig)==q['size'] and hashlib.sha256(orig).hexdigest()==q['sha256']
            if op=='pack' and src.exists():
                assert orig==src.read_bytes()
                src.unlink();saved+=len(orig)-pack.stat().st_size
            if op=='restore' and not src.exists():
                with src.open('xb')as f:f.write(orig)
                assert sha(src)==q['sha256']
    print(op,hz,'verified. MiB recovered',round(saved/2**20,1))
