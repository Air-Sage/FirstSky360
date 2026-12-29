"""Package one unchanged panorama plus an optional synchronised geography study.
At the five geographic cuts, watch the model travel while the last panorama
frame is held. Each MP4 has its own continuous AAC track. The polar sequence is
untouched in both and the full video bitstream is stored just once.
"""
from __future__ import annotations
from dataclasses import dataclass
from contextlib import ExitStack
from itertools import groupby
import json
import mmap
from pathlib import Path
from struct import pack, unpack_from
import subprocess


@dataclass
class Segment:
    data: bytes | Path
    packets: list | None = None

    @property
    def size(self):
        if self.packets is not None:
            return sum(row[2] for row in self.packets)
        return len(self.data) if isinstance(self.data, bytes) else self.data.stat().st_size

    def chunks(self, limit=768*1024):
        if self.packets is None:
            if isinstance(self.data,bytes):
                yield self.data
                return
            with self.data.open('rb') as stream:
                while part := stream.read(limit):
                    yield part
            return
        with ExitStack() as stack:
            if isinstance(self.data,bytes):
                source = self.data
            else:
                stream = stack.enter_context(self.data.open('rb'))
                source = stack.enter_context(mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ))
            block = bytearray()
            for _, pos, size, *_ in self.packets:
                if len(block)+size > limit and block:
                    yield block
                    block = bytearray()
                block.extend(source[pos:pos+size])
            if block:
                yield block


def require(condition, message):
    if not condition:
        raise ValueError(message)


def u32(data, offset):
    return unpack_from('>I', data, offset)[0]


def boxes(data):
    i = 0
    while i < len(data):
        size = u32(data, i)
        require(8 <= size <= len(data)-i, 'unsupported box length')
        yield data[i+4:i+8], i, i+size
        i += size


def atom(kind, body):
    return pack('>I4s', len(body)+8, kind) + body


def table(kind, *values):
    return atom(kind, bytes(4) + pack('>%dI' % len(values), *values))


def header(media):
    with media.open('rb') as stream:
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as source:
            root = {k:source[a+8:b] for k,a,b in boxes(source) if k in (b'ftyp', b'moov')}
    require(len(root)==2, 'expected a single-file MP4')
    return root[b'ftyp'],root[b'moov']


def audio(media):
    result = subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
        '-show_entries','packet=pos,size','-of','json',str(media)])
    return Segment(media, [(None,int(pkt['pos']),int(pkt['size'])) for pkt in json.loads(result)['packets']])


def make_header(media, info, pictures, aud, picture_source=None):
    # Copy all codec descriptions, track and movie timing, original AAC priming
    # and duration. Only chunk offsets, sync indices and sample layout change.
    ft,moov = header(media)
    # The studio reel supplies the exact movie, video and sound clock and
    # AAC edit list. Its 16:9 sample entry is replaced by the panorama's.
    if picture_source:
        _,panorama=header(picture_source)
        def child(buf,name):
            return next(buf[a+8:b] for k,a,b in boxes(buf) if k==name)
        for typ,left,right in boxes(panorama):
            if typ!=b'trak': continue
            mdia=child(panorama[left+8:right],b'mdia')
            if child(mdia,b'hdlr')[8:12]!=b'vide':continue
            stsd=child(child(child(mdia,b'minf'),b'stbl'),b'stsd')
            break
        else:raise ValueError("Could not read panorama sample entry")
    head=atom(b'ftyp', ft)
    duration=info['step']
    count=len(pictures)
    delay=info['delay']
    sizes=[p[2] for p in pictures]
    offsets=[(p[0]-i)*duration+delay for i,p in enumerate(pictures)]
    keys=[i+1 for i,p in enumerate(pictures) if p[3]]
    require(min(offsets)>=0 and sorted(p[0] for p in pictures)==list(range(count)),
            'incompatible composition times')
    compressed=[(len(list(group)),v) for v,group in groupby(offsets)]
    video_bytes=sum(sizes)
    audio_bytes=aud.size
    def rewrite(data,kind=None,offset=0):
        out=[]
        children={k:data[a+8:b] for k,a,b in boxes(data)}
        if b'hdlr' in children:
            kind=children[b'hdlr'][8:12]
        if b'stco' in children or b'co64' in children:
            require(kind in (b'vide', b'soun'), 'unexpected media track')
            if kind==b'vide':
                timing=children[b'stts']
                require(u32(timing,4)==1 and u32(timing,8)==count and u32(timing,12)==duration,
                        'variable video sample duration')
                require(b'ctts' in children or not max(offsets), 'composition table missing')
                require(b'stss' in children or len(keys)==count,'sync table missing')
            require(u32(children[b'stsz'],8)==(count if kind==b'vide' else len(aud.packets)),
                    'unexpected sample count')
        for k,a,b in boxes(data):
            payload=data[a+8:b]
            if k in (b'trak', b'mdia', b'minf', b'stbl'):
                out.append(atom(k, rewrite(payload,kind,offset)))
            elif picture_source and kind==b'vide' and k==b'stsd':
                out.append(atom(k,stsd))
            elif picture_source and kind==b'vide' and k==b'tkhd':
                out.append(atom(k,payload[:-8]+pack('>II',info['width']<<16,info['height']<<16)))
            elif k in (b'stco',b'co64'):
                out.append(table(b'stco',1,offset+(video_bytes if kind==b'soun' else 0)))
            elif k==b'stsc':
                out.append(table(k,1,1,count if kind==b'vide' else len(aud.packets),1))
            elif k==b'stsz' and kind==b'vide':
                out.append(table(k,0,count,*sizes))
            elif k==b'ctts' and kind==b'vide':
                out.append(table(k,len(compressed),*(x for pair in compressed for x in pair)))
            elif k==b'stss' and kind==b'vide':
                out.append(table(k,len(keys),*keys))
            elif k==b'sdtp' and kind==b'vide':
                continue
            else:
                out.append(data[a:b])
        return b''.join(out)
    offset=len(head)+len(rewrite(moov))+16
    data=head+atom(b'moov',rewrite(moov,offset=offset))+pack('>I4s',8+video_bytes+audio_bytes,b'mdat')
    require(len(data)==offset, 'incorrect media offset')
    return Segment(data)


def package(preview,base):
    picture=base['samples']
    snd=audio(preview)
    return {'baseHeader':make_header(preview,base,picture,snd),
            'after':Segment(preview,picture),'shortSound':snd},[['baseHeader','after','shortSound']]

def studio_layout(parts,layouts,preview,base,reel,reel_meta,edits):
    """Only geographic transitions add held samples. All 118 ridge frames
    remain once each in both layouts. Only splice on closed IDR boundaries."""
    require(len(layouts)==1 and 'after' in parts,'a native picture stream is required')
    require(base['step']==reel_meta['step']==2002 and base['delay']==reel_meta['delay'],
            'incompatible studio audio/video clock')
    parts.pop('after')
    pointer=0
    studypics=[]
    complete=[]
    shared=[]
    require(len(edits)==5 and all(ed['source_hold']>=3541 for ed in edits),'unexpected source pause')
    # Do not split within a run of reordered pictures. Both the outgoing still
    # and the first incoming picture are independently seekable.
    for j,ed in enumerate(edits):
        i=ed['source_hold']
        for f in (i,i+1):
            packet=base['samples'][f]
            require(packet[3] and packet[0]==f,'missing isolated closed picture at '+str(f))
        name,still='travel'+str(j),'held'+str(j)
        rows=base['samples'][pointer:i]
        parts[name]=Segment(preview,rows)
        parts[still]=Segment(preview,[base['samples'][i]])
        shared.extend([name,still])
        complete.append(name)
        complete.extend([still]*(ed['frames']+1))
        offset=len(studypics)-pointer
        studypics.extend([[f+offset,*x] for f,*x in rows])
        require(len(studypics)+1==ed['from_frame'],'wrong departure '+str(j))
        for count in range(1+ed['frames']):
            studypics.append([len(studypics),*base['samples'][i][1:]])
        pointer=i+1
        require(len(studypics)==ed['through_frame']+1,'wrong arrival '+str(j))
    rows=base['samples'][pointer:]
    parts['home']=Segment(preview,rows)
    shared.append('home');complete.append('home')
    offset=len(studypics)-pointer
    studypics.extend([[f+offset,*x] for f,*x in rows])
    require(len(studypics)==len(reel_meta['samples'])==5313,'wrong reel length')
    for layout in layouts:
        i=layout.index('after')
        layout[i:i+1]=shared
    snd=audio(reel)
    parts['studioSound']=snd
    parts['studioHead']=make_header(reel,base,studypics,snd,picture_source=preview)
    layouts.append(['studioHead',*complete,'studioSound'])
    print('Studio cut',len(studypics),'frames. 5 geographic studies, native ridge and continuous sound.',flush=True)

