"""Replace only whole independent HEVC sequences. No picture or sound is transcoded.

Usage from film/
 python3 src/v2/gop.py delivery/FirstFlight_8K_360.mp4 --plan 1040:1518,2103:2274,2596:3291,3460:3544,4560:4718
 python3 src/v2/gop.py delivery/FirstFlight_8K_360.mp4 --plan 1040:1518,... --render
 python3 src/v2/gop.py delivery/FirstFlight_8K_360.mp4 --plan 1040:1518,... --assemble
All ranges are native frame indices, last exclusive. Source file is always read-only.
"""
import argparse,os,json,subprocess as sp,sys,hashlib,shutil,bisect
from contextlib import ExitStack
from pathlib import Path
root=Path(__file__).resolve().parents[2];os.chdir(root)
sys.path.insert(0,str(root/'src'))
import twin
from v2.space import STOP
M=1024**2
def ranges(pictures,spec):
    starts=[i for i,p in enumerate(pictures) if p.key]+[len(pictures)]
    spans=[]
    for src in spec.split(','):
        l,r=map(int,src.split(':'))
        assert 0<=l<r<=len(pictures),src
        left=starts[bisect.bisect_right(starts,l)-1]
        right=starts[bisect.bisect_left(starts,r)]
        if spans and left<=spans[-1][1]:
            assert left>=spans[-1][0],'Ranges must be in order'
            spans[-1]=(spans[-1][0],max(spans[-1][1],right))
        else:spans.append((left,right))
    return spans
def positions(flow,source,prefix):
    """Move as few unchanged bytes as possible, retaining interleaved packet order.

    Subtract the packed offset from each original address. A packet can stay
    in its current extent when its remaining gap is nonnegative and at least
    the gap of the previous retained packet. Find the heaviest such subsequence
    using prefix maxima. A local increase can then use padding on either side
    of the edit instead of rewriting the rest of a nearly full disk.
    """
    packed=[];spare=[]
    cursor=prefix
    for start,_,new,_ in flow:
        packed.append(cursor);spare.append(start-cursor)
        cursor+=new.size
    levels=sorted({x for x in spare if x>=0})
    best=[(0,-1)]*(len(levels)+1)
    parent=[-1]*len(flow)
    def query(i):
        result=(0,-1)
        while i>0:
            result=max(result,best[i]);i-=i&-i
        return result
    for i,(_,_,new,_) in enumerate(flow):
        if new.file!=source or spare[i]<0:continue
        k=bisect.bisect_left(levels,spare[i])+1
        weight,parent[i]=query(k)
        value=(weight+new.size,i)
        while k<len(best):
            best[k]=max(best[k],value);k+=k&-k
    weight,end=query(len(levels))
    keep=set()
    while end>=0:
        keep.add(end)
        end=parent[end]
    gap=0
    for i,start in enumerate(packed):
        if i in keep:
            assert spare[i]>=gap
            gap=spare[i]
        yield start+gap
def merge(source,repl,out,proof=False):
    v,pictures=twin.inspect(source)
    a,sound=twin.inspect(source,True)
    material=pictures.copy()
    spans=[]
    for idx,clip in repl:
        info,new=twin.inspect(clip)
        stop=idx+len(new)
        assert not spans or spans[-1][1]<=idx
        assert new and new[0].key and pictures[idx].key and (stop==len(pictures) or pictures[stop].key)
        for k in ('width','height','time_base','codec_tag_string','extradata_hash'):
            assert v[k]==info[k],(clip,k,v[k],info[k])
        material[idx:stop]=new
        spans.append([idx,stop])
    assert len(pictures)==len(material)
    # Retain the largest set of unchanged bytes in place. The MP4 has
    # a single mdat with a monotonically interleaved audio and picture stream.
    # A shorter sequence may leave zero-filled alignment gaps, never stale media.
    flow=sorted([(orig.start,orig,p,b'vide') for orig,p in zip(pictures,material)]+[(s.start,s,s,b'soun') for s in sound])
    twin.prefix=flow[0][0]
    assert 220000<=twin.prefix<=4*M
    current=twin.prefix
    layout={b'vide':[],b'soun':[]}
    work=[]
    shared=0
    zeroed=0
    previous=-1
    for pos,(original,ref,new,stream) in zip(positions(flow,source,twin.prefix),flow):
        assert original>=previous
        previous=original+ref.size
        assert pos>=current
        layout[stream].append(twin.Part([new],pos,new.size))
        if pos>current:
            # There is no old copy of the replaced image behind empty gaps.
            work.append((current,pos-current,None))
            zeroed+=pos-current
        if new.file!=source or pos!=original:
            work.append((pos,new.size,new))
        else:shared+=new.size
        current=pos+new.size
    end=current
    head=twin.movie_header(source,layout,end)
    need=end-shared
    print('Edit plan.',spans,'Size %.1f MiB, new extents ≤ %.1f MiB + filesystem overhead, zero gaps %.2f MiB'%(end/M,need/M,zeroed/M),flush=True)
    if proof:return
    assert not out.exists() and not out.is_symlink()
    out.parent.mkdir(exist_ok=True,parents=True)
    temp=out.with_suffix('.assembling.mp4')
    assert not temp.exists() and not temp.is_symlink()
    free=lambda:shutil.disk_usage(out.parent).free//M
    if free()<STOP+need/M+135:raise OSError(f'Need {STOP+need/M+135:.0f} MiB; available {free()} MiB')
    try:
        twin.clonefile(source,temp)
        with ExitStack() as stack:
            handles={}
            with temp.open('r+b') as dst:
                dst.write(head)
                for i,(start,count,p) in enumerate(work):
                    if i%128==0 and free()<STOP+30:raise OSError('Low workspace reserve, leaving input untouched')
                    dst.seek(start)
                    if p is None:
                        while count:
                            n=min(count,M);dst.write(bytes(n));count-=n
                    else:
                        if p.file not in handles:handles[p.file]=stack.enter_context(p.file.open('rb'))
                        inp=handles[p.file];inp.seek(p.start);data=inp.read(p.size)
                        assert len(data)==count
                        dst.write(data)
                dst.truncate(end);dst.flush();os.fsync(dst.fileno())
        assert temp.stat().st_size==end
        result=twin.validate(temp,layout)
        v2,p2=twin.inspect(temp);a2,s2=twin.inspect(temp,True)
        assert v2['extradata_hash']==v['extradata_hash'] and a2['extradata_hash']==a['extradata_hash']
        assert [(p.pts,p.duration,p.size) for p in s2]==[(p.pts,p.duration,p.size) for p in sound]
        assert [(p.pts,p.duration) for p in p2]==[(p.pts,p.duration) for p in pictures]
        assert all(p.start==s.pos for p,s in zip(p2,layout[b'vide']))
        assert all(p.start==s.pos for p,s in zip(s2,layout[b'soun']))
        patches=set(i for l,r in spans for i in range(l,r))
        other=lambda packets:[p for i,p in enumerate(packets) if i not in patches]
        steady=twin.digest(other(pictures))
        assert twin.digest(other(p2))==steady
        result.update(file=out.name,ranges=spans,unmodified_frames=len(pictures)-len(patches),
            unchanged_hevc=steady,skipped_bytes=shared,zeroed_bytes=zeroed)
        out.with_suffix('.patch.json').write_text(json.dumps(result,indent=2))
        temp.replace(out)
        print('PASS. Unmodified pictures:',result['unmodified_frames'],'AAC packets:',len(s2),'free:',free(),'MiB',flush=True)
    except BaseException:
        if temp.is_file() and not temp.is_symlink():temp.unlink()
        raise
def sha(f):
    m=hashlib.sha256()
    with Path(f).open('rb') as file:
        for buf in iter(lambda:file.read(2*M),b''):m.update(buf)
    return m.hexdigest()
def main(args):
    source=args.source
    v,packets=twin.inspect(source)
    assert v['width']==7680 and len(packets)==4881
    directory=args.root
    spans=ranges(packets,args.plan)
    fixes=[]
    print(spans,'total:',sum(r-l for l,r in spans),'frames',flush=True)
    if args.render or args.assemble:
        edition={p:sha(p) for p in ['work/flight','work/path.bin','src/flight.metal','src/body.hpp','src/v2/climb.hpp']}
        directory.mkdir(parents=True,exist_ok=True)
        for l,r in spans:
            target=directory/f'section_{l:04d}-{r:04d}.mp4'
            meta=target.with_suffix('.json')
            if args.render and not target.exists():
                assert not target.with_suffix('.writing.mp4').exists()
                # The renderer accepts a full cached sky or a directly
                # streamed HDR stack. A partial cache is never a valid input.
                sky=Path('work/env.bin')
                if sky.exists() and sky.stat().st_size!=3*4096*2048*4*2:
                    raise ValueError('Incomplete sky cache. Rebuild with src/vol.py.')
                if not Path('work/volume.bin').exists():
                    sp.run([sys.executable,'-B','-c','import sys;sys.path.insert(0,"src");import vol;vol.init()'],check=True)
                sp.run([sys.executable,'-B','src/export.py','--start',str(l),'--count',str(r-l),'--width','7680',
                        '--spp','4','--bitrate','52','--peak','59',str(target)],check=True)
                meta.write_text(json.dumps(dict(bounds=[l,r],inputs=edition,digest=sha(target)),indent=2))
            assert json.loads(meta.read_text())==dict(bounds=[l,r],inputs=edition,digest=sha(target))
            info,rows=twin.inspect(target)
            assert len(rows)==r-l and info['extradata_hash']==v['extradata_hash']
            fixes.append((l,target))
    if args.assemble:merge(source,fixes,directory/'FirstFlight_8K_360.mp4')
    if args.test:
        # A true APFS clone with an unchanged picture stream. Exercise the
        # complete sample-table rebuild on a production file without editing it.
        directory.mkdir(parents=True,exist_ok=True)
        temp=directory/'assembly_test.mp4'
        merge(source,[],temp)
        if temp.stat().st_size>0:
            cmds=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-ss','81.20','-i',str(temp),
                 '-map','0:v:0','-frames:v','11','-an','-f','null','-']
            sp.run(cmds,check=True)
            temp.unlink()
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path)
    ap.add_argument('--root',type=Path,default=Path('work/revision/v4'))
    ap.add_argument('--plan',default='1040:1518,2103:2274,2596:3291,3460:3544,4560:4718')
    for opt in ('test','assemble','render'):ap.add_argument('--'+opt,action='store_true')
    main(ap.parse_args())

