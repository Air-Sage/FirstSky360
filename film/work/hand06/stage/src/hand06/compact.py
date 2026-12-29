"""Lossless progressive assembly with at most one extra render take on disk.

HEVC samples are copied in display order. All original AAC bytes and their
edit lists are retained. Each temporary take is recyclable only after its
stored file can be reconstructed byte for byte from the new master.
"""
from produce import *
import bisect,zlib,struct,tempfile
M=1<<20
def write(p,b):
    tmp=p.with_name(p.name+'.new')
    with tmp.open('wb')as w:w.write(b);w.flush();os.fsync(w.fileno())
    tmp.replace(p)
def save(p,x):write(p,json.dumps(x,separators=(',',':')).encode())
def read(p):return json.loads(p.read_text())
def pack(path,seq):
    data=memoryview(path.read_bytes());end=0;raw=bytearray()
    for p in seq:
        assert p.start>=end
        raw+=struct.pack('>I',p.start-end)+data[end:p.start]
        end=p.start+p.size
    raw+=data[end:]
    return zlib.compress(raw,4)
def unpack(blob,seq,movie):
    d=memoryview(zlib.decompress(blob));target=bytearray()
    with movie.open('rb')as f:
        for p in seq:
            n=struct.unpack_from('>I',d)[0]
            target+=d[4:n+4];d=d[n+4:]
            f.seek(p.start);target+=f.read(p.size)
    target+=d
    return target
def prove(blob,seq,movie,original):
    data=unpack(blob.read_bytes(),seq,movie)
    assert hashlib.sha256(data).hexdigest()==original
def prepare(hz,head,sound,entries,folder):
    # No B frames. Keep one video and one audio chunk per half second
    # or less. Chunks never span closed take boundaries.
    layout={b'vide':[],b'soun':[]}
    pts=[p.pts for p in sound];n=twin.prefix;count=0;blocks=[]
    for key,path,info in entries:
        records=folder/(key+'.packets.json')
        if records.exists():
            meta=read(records);assert meta['sha']==info['sha256']
            src=[twin.P(path,start,size,j*twin.SPF,twin.SPF,k)for j,(start,size,k)in enumerate(meta['samples'])]
        else:
            src=twin.inspect(path)[1]
            assert sha(path)==info['sha256']and twin.digest(src)==info['hevc']
            save(records,dict(sha=info['sha256'],samples=[[p.start,p.size,p.key] for p in src]))
        assert src[0].key and len(src)==info['frames']
        offset=n;routes=[];exposures=[]
        for i in range(0,len(src),hz//2):
            chunk=src[i:i+hz//2]
            a=bisect.bisect_left(pts,count*twin.SPF)if count else 0
            b=bisect.bisect_left(pts,(count+len(chunk))*twin.SPF)
            assert b>a
            for stream,packets in [(b'soun',sound[a:b]),(b'vide',chunk)]:
                written=[]
                for p in packets:
                    routes.append(p)
                    seen=twin.P(None,n,p.size,count*twin.SPF if stream==b'vide'else p.pts,p.duration,p.key)
                    written.append(seen);n+=p.size
                    if stream==b'vide':
                        exposures.append(seen);count+=1
                layout[stream].append(twin.Part(written,written[0].start,n-written[0].start))
        blocks.append((key,path,info,offset,n,routes,src,exposures))
    assert sum(len(c.packets)for c in layout[b'soun'])==len(sound)
    binheader=twin.movie_header(head,layout,n)
    assert len(binheader)==twin.prefix
    return binheader,layout,blocks
def interleave(hz,master,sound,entries,folder,output,recycle=False,halt=-1):
    folder.mkdir(parents=True,exist_ok=True)
    header,layout,blocks=prepare(hz,master,sound,entries,folder)
    final=output.exists()
    tmp=output if final else output.with_suffix('.compacting')
    if not tmp.exists():
        write(tmp,header)
    with tmp.open('rb')as pf:assert pf.read(len(header))==header
    for chunks in layout.values():
        for c in chunks:
            for p in c.packets:p.file=tmp
    for idx,(key,src,info,start,end,order,source_pk,written)in enumerate(blocks):
        if idx==halt:return
        side=folder/(key+'.layout.zlib')
        if tmp.stat().st_size<end:
            assert not final and tmp.stat().st_size>=start
            assert sha(src)==info['sha256'] and twin.digest(source_pk)==info['hevc']
            assert shutil.disk_usage(tmp.parent).free>1690*M+(end-start)
            with tmp.open('r+b')as w,src.open('rb')as vid,sound[0].file.open('rb')as aud:
                w.seek(start)
                for p in order:
                    rd=vid if p.file==src else aud
                    assert p.file in [src,sound[0].file]
                    rd.seek(p.start);raw=rd.read(p.size);assert len(raw)==p.size
                    w.write(raw)
                assert w.tell()==end
                w.flush();os.fsync(w.fileno())
        assert twin.digest(written)==info['hevc'],key
        if not side.exists():write(side,pack(src,source_pk))
        prove(side,written,tmp,info['sha256'])
        if recycle and src.exists():
            assert src.parent==cache and not src.is_symlink() and src.stat().st_nlink==1
            assert src.suffix=='.mp4'and sha(src)==info['sha256']
            src.unlink()
        log('Reversible take',key,len(written),'pictures')
    assert tmp.stat().st_size==blocks[-1][4]
    result=twin.validate(tmp,layout)
    assert result['soun']['digest_sha256']==twin.digest(sound)
    pk=twin.inspect(tmp)[1]
    assert [p.pts for p in pk]==[j*twin.SPF for j in range(len(pk))]
    assert [p.start for p in pk]==[p.start for c in layout[b'vide']for p in c.packets]
    start=0;spans=[]
    for key,_,info,*_ in blocks:
        n=info['frames'];end=start+n
        assert twin.digest(pk[start:end])==info['hevc']
        spans.append([start,end]);start=end
    assert start==len(pk) and rate(pk)<=(50 if hz==48 else 100)
    result.update(file=output.name,unmodified_frames=0,ranges=spans)
    save(output.with_suffix('.patch.json'),result)
    if not final:tmp.rename(output)
    log('Verified all HEVC and AAC packets',len(pk),len(sound),tmp.name)
def feature(hz):
    assert hz in (24,48)
    tag=check();source=reference(hz)
    base=root/name(hz,'05');sound=twin.inspect(base,True)[1]
    pieces=[]
    for key,(a,b)in sorted(groups.items(),key=lambda z:z[1]):
        path=take(key,hz);info=read(path.with_suffix('.json'))
        assert info['stage']==(pressure.tag(tag)if weighted(key)else tag)
        assert info['range']==[a,b] and info['frames']==(b-a)*(hz//24)
        if path.is_file():inspect_take(hz,key,source,tag)
        pieces.append((key,path,info))
    t=cache/name(hz)
    interleave(hz,base,sound,pieces,cache/('repack'+str(hz)),t,recycle=True)
    assert len(twin.inspect(t)[1])==4881*hz//24
    validate(hz);publish(hz)
def test():
    hz=48;twin.SPF=1001
    src=P('work/reel/FirstFlight_06_Hand_20s_8K_48fps_360.mp4')
    sound=twin.inspect(src,True)[1];pk=twin.inspect(src)[1]
    assert len(pk)==960
    meta=dict(sha256=sha(src),hevc=twin.digest(pk),frames=len(pk))
    # Two independent chunks, deliberate stop, then continue from disk.
    # Use a working copy of the source and its own English audio packet list.
    with tempfile.TemporaryDirectory(dir=cache)as td:
        f=P(td);target=f/'proof.mp4'
        segs=[('reel',src,meta)];head=root/name(hz,'05')
        interleave(hz,head,sound,segs,f,target,halt=0)
        interleave(hz,head,sound,segs,f,target)
        interleave(hz,head,sound,segs,f,target)
        assert twin.digest(twin.inspect(target)[1])==meta['hevc']
        v=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',target]))['streams'][0]
        assert any(q.get('projection')=='equirectangular'for q in v['side_data_list'])
        sp.run(['ffmpeg','-v','error','-xerror','-threads','2','-hwaccel','videotoolbox','-i',target,'-vf','scale=384:192','-f','null','-'],check=True)
        log('Progressive assembly can resume and reproduce all source bytes.')
if __name__=='__main__':
    if sys.argv[1]=='test':test()
    else:feature(int(sys.argv[1]))
