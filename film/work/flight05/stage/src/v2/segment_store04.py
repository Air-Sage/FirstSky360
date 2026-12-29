"""Deduplicate the 04 renderer's disposable segment caches. Original and
final masters are always read-only. Preserve all per-shot bitstreams exactly.

From the 04 stage root run /usr/bin/python3 -B src/v2/segment_store04.py
  standard|smooth  pack|check|compact|restore  [specific segment keys]
"""
from pathlib import Path as P
import os,sys,json,hashlib,mmap,zlib,struct,subprocess as sp,shutil
HERE=P(__file__).resolve().parents[2]
assert HERE==P.cwd() and HERE.name=='stage' and HERE.parent.name=='flight04'
sys.path.insert(0,'src')
import twin
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(p):
    with open(p,'rb')as file,mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ)as data:return sha(data)
def plain(p):
    return p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.resolve().parent==p.parent.resolve() and p.resolve().is_relative_to(HERE/'work')
def pack(f,master,pictures,index,expected):
    assert plain(f) and digest(f)==expected
    info,pk=twin.inspect(f)
    assert len(pk)==len(pictures)>0
    tail=0;offset=[];payload=bytearray()
    with f.open('rb')as src,mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ)as d:
        for rec,main in zip(pk,pictures):
            start,n=rec.start,rec.size
            assert n==main.size and start>=tail
            assert d[start:start+n]==master[main.start:main.start+n]
            offset.append(start)
            payload.extend(d[tail:start]);tail=start+n
        payload.extend(d[tail:])
    head=json.dumps(dict(sha256=expected,offset=offset,size=f.stat().st_size),separators=(',',':')).encode()
    code=zlib.compress(struct.pack('>I',len(head))+head+payload,6)
    if index.is_file():assert index.read_bytes()==code
    else:
        with index.open('xb')as dst:dst.write(code)
    assert index.read_bytes()==code
def fetch(index,master,pictures,expected,out=None):
    blob=zlib.decompress(index.read_bytes())
    n=struct.unpack('>I',blob[:4])[0];hdr=json.loads(blob[4:n+4])
    assert len(pictures)==len(hdr['offset']) and hdr['sha256']==expected
    h=hashlib.sha256();off=n+4;tail=0
    def put(b):
        h.update(b)
        if out is not None:out.write(b)
    for pos,main in zip(hdr['offset'],pictures):
        end=off+pos-tail
        assert end>=off
        put(blob[off:end]);off=end;tail=pos+main.size
        put(master[main.start:main.start+main.size])
    put(blob[off:])
    assert tail+len(blob)-off==hdr['size'] and h.hexdigest()==expected
    return hdr['size']
def operate(variant,action,names):
    assert variant in ('standard','smooth') and action in ('pack','check','compact','restore')
    twice=variant=='smooth'
    from v2.bake04 import sets,output
    if twice:
        from v2.hfr04 import intervals
    else:intervals={k:r[:2] for k,r in sets.items()}
    h=2 if twice else 1;twin.SPF=2002//h
    base=HERE/'work'/('hfr' if twice else 'v04')
    audit=HERE/'work/v04'/('smooth-audit.json' if twice else 'release-audit.json')
    proof=json.loads(audit.read_text())
    final=output/proof['file']
    assert proof['passed'] and proof['frame_count']==h*4881 and digest(final)==proof['sha256']
    main,pk=twin.inspect(final)
    assert len(pk)==h*4881
    total=0;to_release=[]
    with final.open('rb') as src,mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ)as master:
        for key in names or intervals:
            a,b=intervals[key];p=base/(key+'.mp4')
            info=json.loads(p.with_suffix('.json').read_text())
            expected=info['sha256'] if twice else info['video']
            group=pk[h*a:h*b]
            index=base/(key+'.segment.zlib')
            if action in ('pack','compact') and p.exists():pack(p,master,group,index,expected)
            assert plain(index)
            size=fetch(index,master,group,expected)
            if action=='restore' and not p.exists():
                assert not p.is_symlink() and shutil.disk_usage(base).free>size+4096*1024**2
                tmp=p.with_suffix('.restoring')
                with tmp.open('xb')as out:fetch(index,master,group,expected,out)
                assert digest(tmp)==expected and not p.exists()
                os.link(tmp,p);tmp.unlink()
            if p.is_file():
                assert plain(p) and p.stat().st_size==size and digest(p)==expected
                if action=='compact':to_release.append((p,expected,p.stat()))
            total+=size-index.stat().st_size
            print(key,len(group),'verified',size,flush=True)
    for p,expected,stat in to_release:
        assert plain(p) and p.stat().st_ino==stat.st_ino and p.stat().st_mtime_ns==stat.st_mtime_ns and digest(p)==expected
        if sp.run(['lsof','-t',str(p)],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=1:raise RuntimeError(f'In use: {p}')
        p.unlink()
    print(variant,action,'validated, net duplicate bytes',total,flush=True)
if __name__=='__main__':operate(sys.argv[1],sys.argv[2],sys.argv[3:])
