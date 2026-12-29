"""Build two standalone, progressive HEVC MP4s while sharing common media blocks on APFS.

Inputs are closed GOP HEVC at 24000/1001 with no reordered pictures. The full
AAC from each cut retains its priming edit and final sample duration. We re-index
existing packets, independently verify their bytes, then clone common extents.
Files copied to other devices play independently of one another. No external
data references, alternate tracks, edit-only skips or decoder switching.
"""
from pathlib import Path
import os,shutil,sys,subprocess as sp,json,struct,ctypes,bisect,hashlib
from itertools import groupby
from dataclasses import dataclass
from theater.duet import boxes,atom,table,header,require,u32

SPF=2002
UP=48000
prefix=512*1024
def align(n):return (n+4095)//4096*4096
def repl(data,i,v):
    assert data[0]==0 and 0<=v<2**32
    return data[:i]+struct.pack('>I',v)+data[i+4:]
def inspect(media,audio=False):
    buf=sp.check_output(['ffprobe','-v','error','-select_streams','a:0' if audio else 'v:0',
        '-show_entries','packet=pos,pts,dts,duration,size,flags:stream=codec_name,codec_tag_string,time_base,extradata_hash,nb_frames,duration_ts,width,height',
        '-show_data_hash','sha256','-of','json',str(media)])
    meta=json.loads(buf);s=meta['streams'][0]
    assert s['time_base']=='1/48000' and s['codec_name']==('aac' if audio else 'hevc')
    packets=[P(media,int(k['pos']),int(k['size']),int(k['pts']),int(k['duration']),'K' in k['flags'])
             for k in meta['packets']]
    assert int(s['nb_frames'])==len(packets)
    assert all(int(i['pts'])==int(i['dts']) for i in meta['packets'])
    if audio:
        assert packets[0].pts==-1024 and packets[-1].pts+packets[-1].duration==s['duration_ts']
    else:
        assert s['codec_tag_string']=='hvc1' and packets[0].key
        assert all(i.pts==j*SPF and i.duration==SPF for j,i in enumerate(packets))
        assert 'extradata_hash' in s
    return s,packets
@dataclass
class P:
    file:Path
    start:int
    size:int
    pts:int
    duration:int
    key:bool
@dataclass
class Part:
    packets:list
    pos:int=0
    span:int=0
    @property
    def size(self):return sum(p.size for p in self.packets)

def plan(pic,sound,cut,B,D):
    # Group 24 pictures per interleaved chunk. The insertion alone gets its own slot.
    groups=[]
    for lo,hi in ((0,cut),(B,len(pic))):
        if lo==B:groups.append((cut,B))
        groups.extend((a,min(hi,a+24)) for a in range(lo,hi,24))
    epoch=[p.pts for p in sound]
    parts={b'vide':[],b'soun':[]}
    for i,j in groups:
        a=bisect.bisect_left(epoch,i*SPF) if i else 0
        b=bisect.bisect_left(epoch,j*SPF)
        parts[b'vide'].append(Part(pic[i:j]))
        parts[b'soun'].append(Part(sound[a:b]))
    assert sum(len(c.packets) for c in parts[b'vide'])==len(pic)
    assert sum(len(c.packets) for c in parts[b'soun'])==len(sound)
    return parts

def offsets(u,v):
    n=prefix
    assert all(len(u[k])==len(v[k]) for k in u)
    for i in range(len(u[b'vide'])):
        for key in (b'soun',b'vide'):
            a,b=u[key][i],v[key][i]
            # Padding is inert alignment space, never an unindexed copy of a picture.
            a.pos=b.pos=n
            a.span=b.span=align(max(a.size,b.size))
            n+=a.span
    return n

def movie_header(path,layout,end,ice=False):
    ftyp,moov=header(path)
    total=sum(len(t.packets) for t in layout[b'vide'])*SPF
    def rewrite(data,kind=None):
        parsed=[(k,data[a+8:b]) for k,a,b in boxes(data)]
        h=dict(parsed)
        if b'hdlr' in h:kind=h[b'hdlr'][8:12]
        if b'stco' in h or b'co64' in h:
            assert kind in layout
            chunks=layout[kind];packets=[e for c in chunks for e in c.packets]
            sizes=[e.size for e in packets];count=len(packets)
            keys=[i+1 for i,p in enumerate(packets) if p.key]
            delta=[(len(list(group)),v) for v,group in groupby(p.duration for p in packets)]
            sc=[]
            for i,c in enumerate(chunks,1):
                count_chunk=len(c.packets)
                assert count_chunk
                if not sc or sc[-1][1]!=count_chunk:sc.append((i,count_chunk,1))
            assert b'ctts' not in h and b'sdtp' not in h
        out=[]
        for k,v in parsed:
            if k in (b'trak',b'mdia',b'minf',b'stbl',b'edts'):
                out.append(atom(k,rewrite(v,kind)))
            elif k==b'mvhd':
                assert u32(v,12)==UP
                out.append(atom(k,repl(v,16,total)))
            elif k==b'tkhd':out.append(atom(k,repl(v,20,total)))
            elif k==b'elst':
                assert u32(v,4)==1
                out.append(atom(k,repl(v,8,total)))
            elif k==b'mdhd':
                assert u32(v,12)==UP
                out.append(atom(k,repl(v,16,total+(1024 if kind==b'soun' else 0))))
            elif k==b'stts':out.append(table(k,len(delta),*(j for pair in delta for j in pair)))
            elif k==b'stss':out.append(table(k,len(keys),*keys))
            elif k==b'stsc':out.append(table(k,len(sc),*(j for triplet in sc for j in triplet)))
            elif k==b'stsz':out.append(table(k,0,count,*sizes))
            elif k in (b'stco',b'co64'):out.append(table(b'stco',len(chunks),*(c.pos for c in chunks)))
            elif k==b'sbgp' and kind==b'soun':
                assert v[4:8]==b'roll' and u32(v,8)==1
                out.append(atom(k,repl(v,12,count)))
            elif k==b'udta' and ice:
                v=v.replace('原片同步'.encode(),'穿山补演'.encode())
                out.append(atom(k,v))
            else:out.append(atom(k,v))
        return b''.join(out)
    m=atom(b'ftyp',ftyp)+atom(b'moov',rewrite(moov))
    assert len(m)+16<prefix and end<2**32
    m+=atom(b'free',bytes(prefix-len(m)-16))+struct.pack('>I4s',end-prefix+8,b'mdat')
    assert len(m)==prefix
    return m

def clonefile(source,dest):
    lib=ctypes.CDLL(None,use_errno=True)
    clone=lib.clonefile
    clone.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint32]
    clone.restype=ctypes.c_int
    r=clone(os.fsencode(source),os.fsencode(dest),0)
    if r:
        e=ctypes.get_errno()
        raise OSError(e,os.strerror(e))

def emit(path,layout,m,end,base=None):
    handles={}
    try:
        with path.open('r+b' if base else 'xb') as f:
            f.write(m)
            for j in range(len(layout[b'vide'])):
                for k in (b'soun',b'vide'):
                    chunk=layout[k][j]
                    if base and base[k][j].packets==chunk.packets:continue
                    f.seek(chunk.pos)
                    for spec in chunk.packets:
                        if spec.file not in handles:handles[spec.file]=spec.file.open('rb')
                        src=handles[spec.file]
                        src.seek(spec.start);dat=src.read(spec.size)
                        assert len(dat)==spec.size
                        f.write(dat)
                    remaining=chunk.span-chunk.size
                    if remaining>0 and base:
                        while remaining>0:
                            sz=min(1048576,remaining);f.write(bytes(sz));remaining-=sz
            f.truncate(end);f.flush();os.fsync(f.fileno())
    finally:
        for h in handles.values():h.close()
    assert path.stat().st_size==end

def digest(items):
    h=hashlib.sha256()
    files={}
    try:
        for p in items:
            if p.file not in files:files[p.file]=p.file.open('rb')
            f=files[p.file];f.seek(p.start)
            block=f.read(p.size);assert len(block)==p.size
            h.update(block)
        return h.hexdigest()
    finally:
        for file in files.values():file.close()

def validate(path,layout):
    result={'file':path.name}
    for typ in [b'vide',b'soun']:
        s,read=inspect(path,typ==b'soun')
        source=[p for c in layout[typ] for p in c.packets]
        assert len(read)==len(source)
        assert all((a.size,a.duration,a.key)==(b.size,b.duration,b.key) for a,b in zip(read,source))
        assert all(p.start+p.size<=n.start for p,n in zip(read,read[1:]))
        a,b=digest(source),digest(read)
        assert a==b, (path.name,a,b)
        result[typ.decode()]={'packets':len(source),'digest_sha256':a}
    return result

def aac(sound,tmp,samples,skip=0):
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(sound),'-map','0:a:0',
            '-af',f'atrim=start_sample={skip}:end_sample={skip+samples},asetpts=PTS-STARTPTS',
            '-map_metadata','-1','-c:a','aac','-b:a','320k','-ar','48000','-ac','2',
            '-metadata:s:a:0','language=eng','-movie_timescale','48000',str(tmp)],check=True)

def create(base,bridge,aac_file,cut,lock,dest1,dest2,minimum_free=0):
    v,native=inspect(base);w,slow=inspect(bridge)
    assert v['extradata_hash']==w['extradata_hash'],(v,w)
    assert native[cut].key and native[lock].key and slow[0].key
    expanded=native[:cut]+slow+native[lock:]
    meta1,short=inspect(base,True);meta2,long=inspect(aac_file,True)
    assert meta1['duration_ts']==len(native)*SPF and meta2['duration_ts']==len(expanded)*SPF
    native_layout=plan(native,short,cut,lock,0)
    alt_layout=plan(expanded,long,cut,cut+len(slow),0)
    end=offsets(native_layout,alt_layout)
    base_header=movie_header(base,native_layout,end)
    alt_header=movie_header(base,alt_layout,end,ice=True)
    assert not dest1.exists() and not dest2.exists()
    print(f'{len(native)} / {len(expanded)} frames, {len(slow)} new samples, {(end/1024**2):.2f} MiB each, shared common video',flush=True)
    if shutil.disk_usage(dest2.parent).free < end+minimum_free:
        raise RuntimeError('Not enough free space to verify an independent copy')
    emit(dest2,alt_layout,alt_header,end)
    r2=validate(dest2,alt_layout)
    clonefile(dest2,dest1)
    emit(dest1,native_layout,base_header,end,base=alt_layout)
    r1=validate(dest1,native_layout)
    # Confirm that editing cloned blocks did not alter the first copy.
    assert r2==validate(dest2,alt_layout)
    return [r1,r2]

if __name__=='__main__':
    out=Path('work/export')
    if '--test' in sys.argv:
        base=out/'edit-test.mp4'
        bridge=base
        cut,lock=23,45
        samples=SPF*(67-22+67)
        wav=Path('work/sound_insert.wav');skip=SPF*1929
        name='test_pair'
    else:
        base=Path('delivery/FirstFlight_8K_360.mp4')
        bridge=out/'bridge_8K.mp4'
        cut,lock=1952,1974
        samples=SPF*4977;wav=Path('work/sound_insert.wav');skip=0
        name='pair'
    aac_file=out/f'{name}.m4a'
    aac(wav,aac_file,samples,skip)
    pair=create(base,bridge,aac_file,cut,lock,out/f'{name}_native.mp4',out/f'{name}_insert.mp4',32*1024**2 if '--test' in sys.argv else 565*1024**2)
    (out/f'{name}_proof.json').write_text(json.dumps(pair,indent=2))
    print(pair)

