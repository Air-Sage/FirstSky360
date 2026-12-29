"""Add spatial media v2 tags to a fresh FFmpeg MP4. Move no media data.
Use FFmpeg -moov_size 1048576 for progressive download, or a final moov.
Only one non-fragmented, already equirectangular 2:1 video track is expected.
"""
import os,sys,subprocess,json,struct
from pathlib import Path
u32=lambda x:struct.pack('>I',x)
def box(id,payload): return u32(len(payload)+8)+id+payload
def atoms(b, start=0):
    while start < len(b):
        length, kind=struct.unpack_from('>I4s',b,start)
        if length<8 or start+length>len(b): raise ValueError('bad box in moov')
        yield kind,b[start:start+length]
        start+=length
def find(b,k): return next(v for t,v in atoms(b,8) if t==k)
def spherical():
    hdr=box(b'svhd',bytes(4)+b'FirstSky / Optical Bench 360\x00')
    proj=box(b'proj',box(b'prhd',bytes(16))+box(b'equi',bytes(20)))
    return box(b'st3d',bytes(5))+box(b'sv3d',hdr+proj)
def update(b,route=()):
    k=b[4:8]
    if k==b'trak' and find(find(b,b'mdia'),b'hdlr')[16:20]!=b'vide': return b
    if k in (b'avc1',b'hvc1',b'hev1',b'av01'):
        if b'sv3d' in b or b'st3d' in b: raise ValueError('video already tagged')
        offset=86
        w,h=struct.unpack_from('>HH',b,32)
        assert w==h*2, 'not a 2:1 full sphere'
        children=list(atoms(b,offset))
        n=next((i for i,(t,v) in enumerate(children) if t in [b'pasp',b'clap',b'colr',b'btrt']),len(children))
        children.insert(n,(b'',spherical()))
        return box(k,b[8:offset]+b''.join(v for t,v in children))
    if k not in (b'moov',b'trak',b'mdia',b'minf',b'stbl',b'stsd'): return b
    cut=16 if k==b'stsd' else 8
    return box(k,b[8:cut]+b''.join(update(v,route+(k,)) for t,v in atoms(b,cut)))
def patch(file):
    size=os.path.getsize(file)
    with open(file,'r+b') as f:
        p=0
        while p<size:
            f.seek(p)
            n,k=struct.unpack('>I4s',f.read(8))
            if n==1: n=struct.unpack('>Q',f.read(8))[0]
            if k==b'moov':break
            if n<8:raise ValueError('unexpected box size')
            p+=n
        assert k==b'moov' and n<50000000
        f.seek(p)
        src=f.read(n)
        new=update(src)
        assert len(new)-n==len(spherical())
        if p+n!=size:
            q,typ=struct.unpack('>I4s',f.read(8))
            assert typ==b'free' and 8+len(new)-n<=q<=50000000, 're-export using -moov_size'
            new+=box(b'free',bytes(q-8-(len(new)-n)))
            assert len(new)==n+q
        f.seek(p)
        f.write(new)
    v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',file]))['streams'][0]
    side=v.get('side_data_list',[])
    assert any(x.get('projection')=='equirectangular' for x in side),side
    print(file, v['width'], v['height'],v['codec_name'], v['nb_frames'], side)
if __name__=='__main__': patch(sys.argv[1])
