"""Losslessly de-duplicate only the generated work/preview.mp4.
The self-contained review holds all compressed audio and video packets. Keep
the original interleave order, container headers and checksums for restoration.
"""
from pathlib import Path
import hashlib,sys,json,os,shutil,subprocess,mmap,zlib,base64
from serve import Archive,ROOT
cache=ROOT/'work/theater/proxy_index.zlib'
proxy=ROOT/'work/preview.mp4'
review=ROOT/'delivery/FirstFlight_Review.html'
def sha(buf):return hashlib.sha256(buf).hexdigest()
def pack():
    assert proxy.is_file() and not proxy.is_symlink() and proxy.stat().st_nlink==1
    table=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','packet=pos,size,stream_index','-of','json',str(proxy)]))['packets']
    order=sorted((int(p['stream_index']),int(p['pos']),int(p['size'])) for p in table)
    assert [sum(s==i for s,_,_ in order) for i in (0,1)]==[4881,9544]
    end=0
    head=bytearray()
    with proxy.open('rb') as input,mmap.mmap(input.fileno(),0,access=mmap.ACCESS_READ) as data:
        for _,pos,n in sorted(order,key=lambda p:p[1]):
            assert pos>=end
            head.extend(data[end:pos])
            end=pos+n
        head.extend(data[end:])
        assert len(head)<1048576
        obj=[len(data),sha(data),[(p,n) for _,p,n in order],base64.b64encode(head).decode()]
    return zlib.compress(json.dumps(obj,separators=(',',':')).encode(),9)
def read(index):
    n,digest,order,gaps=json.loads(zlib.decompress(index))
    a=Archive(review)
    stream=a.media['/original.mp4']
    pos=stream.size-sum(n for _,n in order)
    assert 0<pos<1048576
    image=bytearray(n)
    source=memoryview(b''.join(stream.read(a,pos,stream.size)))
    x=0
    for i,size in order:
        image[i:i+size]=source[x:x+size]
        x+=size
    assert x==len(source)
    gaps=base64.b64decode(gaps)
    x=end=0
    for i,size in sorted(order):
        image[end:i]=gaps[x:x+i-end]
        x+=i-end
        end=i+size
    image[end:]=gaps[x:]
    assert len(image)==n and sha(image)==digest, 'Proxy does not match the review'
    print('Proxy verified',n,digest,flush=True)
    return image
def main():
    if sys.argv[1:]==['dedup']:
        old=proxy.stat()
        code=pack()
        read(code)
        tmp=cache.with_suffix('.testing')
        tmp.write_bytes(code)
        assert tmp.read_bytes()==code
        tmp.replace(cache)
        if (proxy.stat().st_ino,proxy.stat().st_mtime_ns)!=(old.st_ino,old.st_mtime_ns):raise RuntimeError('Newer proxy')
        if subprocess.run(['lsof','-t',str(proxy)],stdout=subprocess.DEVNULL).returncode!=1:raise RuntimeError('Proxy open or inaccessible')
        proxy.unlink()
        print('Released generated duplicate',old.st_size-len(code))
    elif sys.argv[1:]==['restore']:
        data=read(cache.read_bytes())
        if proxy.exists():
            assert not proxy.is_symlink() and sha(proxy.read_bytes())==sha(data)
            return
        if shutil.disk_usage(proxy.parent).free<len(data)+1950*1048576:raise RuntimeError('Insufficient reserve')
        path=proxy.with_suffix('.restoring')
        with path.open('xb') as out:out.write(data)
        assert not proxy.exists()
        path.replace(proxy)
    elif sys.argv[1:]==['check']:read(cache.read_bytes())
    else:raise SystemExit('use dedup, check or restore')
if __name__=='__main__':main()

