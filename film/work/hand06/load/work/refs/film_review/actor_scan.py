"""Check self-intersection of the fully posed live hand meshes.

From the stage directory:
    ../.venv/bin/python work/refs/film_review/actor_scan.py --out alpha_scan.json
    ../.venv/bin/python work/refs/film_review/actor_scan.py --frames 3025:3029:0.5 --out seat.json
The output paths are relative to this file. World coordinates in metres stream
in memory. Only --save-world writes full vertex data, one frame at a time.
"""
from pathlib import Path
import sys,os,argparse,hashlib,json,subprocess as sp,collections,types
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
STAGE=HERE.parents[2]
os.chdir(STAGE)
sys.path.insert(0,str(STAGE/'src/hand06'))
import numpy as np
from intersect import Scan

KEYS=[975,976,1003,1018,1055,1520,1560,1582,1650,1715,1727,1798,
      1954,1976,2098,2106,2112,2130,2196,2218,2232,2255,2266,2271,
      2999,3007,3015,3022,3025,3026,3030,3036,3040,3070,3210,3225,3231,
      3410,3440,4260,4588,4617,4634,4688,4808]
NAMES=('index','middle','ring','little','thumb')
ASSETS=Path('assets/wardrobe')
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def frames(raw):
    if not raw:return [f+j for f in KEYS for j in (0.,.5)]
    out=set()
    for item in raw.replace(',',' ').split():
        x=list(map(float,item.split(':')))
        if len(x)==1:out.add(x[0])
        elif 2<=len(x)<=3 and x[0]<=x[1] and (len(x)==2 or x[2]>=.5):
            out.update(map(float,np.arange(x[0],x[1]+.00001,x[2] if len(x)==3 else .5)))
        else:raise ValueError('Use F or START:END:STEP')
    if not out or any(f<0 or 2*f!=round(2*f) for f in out):raise ValueError('Frames must be whole or half')
    return sorted(out)

def rig():
    with (ASSETS/'hands.bin').open('rb') as stream:
        n,m,_,_=map(int,np.fromfile(stream,'<u4',4))
        t=np.fromfile(stream,'<u4',m*3).reshape(m,3).astype(np.int32)
        rest=np.fromfile(stream,'<f4',n*3).reshape(n,3)
    skin=np.fromfile(ASSETS/'skin.bin','<f4').reshape(n,4)
    digits=skin[:,2].astype(np.int32)
    if t.max()>=n or np.any((digits<-1)|(digits>4)):raise ValueError('Invalid binding')
    return types.SimpleNamespace(t2=t,digit2=digits,rest=rest,thumb=skin[:,3])

def area(h,face):
    d=h.digit2[face]
    x,y,z=h.rest[face].mean(0)
    if z<=12:return 'wrist'
    idx=int(np.bincount(d+1,minlength=6).argmax()-1)
    if idx==4 or h.thumb[face].mean()>.61:return 'thumb'
    if idx>=0:return NAMES[idx]
    if z>67 and any(d>=0):return 'web'
    return 'palm' if y<1.5 else 'dorsum'

def kind(pair):
    if 'wrist'in pair:return 'wrist'
    if 'thumb'in pair:return 'thumb'
    if 'web'in pair:return 'web'
    if 'palm'in pair or 'dorsum'in pair:return 'palm'
    return 'same_digit' if pair[0]==pair[1] else 'finger_gap'

def summarize(h,overlap,world):
    groups={}
    for a,b in overlap:
        x,y=area(h,a),area(h,b)
        if x>y:a,b,x,y=b,a,y,x
        key=x+' / '+y
        if key not in groups:
            groups[key]=dict(category=kind((x,y)),pairs=0,example=[a.tolist(),b.tolist()],
                             rest_mm=[np.round(h.rest[z].mean(0).astype(float),2).tolist()for z in (a,b)],
                             world_m=np.round(world[np.r_[a,b]].mean(0),6).tolist())
        groups[key]['pairs']+=1
    return groups

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',default='actor_scan.json')
    ap.add_argument('--frames',help='Frames or inclusive ranges, comma-separated. Includes .5 only if requested.')
    ap.add_argument('--critical',action='store_true',help='Also inspect every half-frame around the observed contact defects')
    ap.add_argument('--save-world',action='store_true',help='Optional NPZ dump in metres for each requested frame')
    ap.add_argument('--fail-on-hit',action='store_true')
    args=ap.parse_args()
    seq=frames(args.frames);out=HERE/args.out
    if args.critical:
        seq=sorted(set(seq+frames('2080:2089:.5 2166:2224:.5 2261:2274:.5 3018:3043:.5')))
    if out.parent!=HERE or out.suffix!='.json':ap.error('--out must be a JSON filename')
    files=[ASSETS/name for name in ('hands.bin','opposition.bin','skin.bin')]+[Path('work/path.bin'),Path('src/body.hpp'),Path('src/hand06/intersect.py')]
    digest={str(f):sha(f) for f in files}
    exe=HERE/'actor_hands'
    sources=[HERE/'actor_hands.cpp',*Path('src').rglob('*.hpp')]
    if not exe.exists() or any(f.stat().st_mtime_ns>exe.stat().st_mtime_ns for f in sources):
        sp.run(['clang++','-O2','-std=c++17','-I','src',str(sources[0]),'-o',str(exe)],check=True)
    h=rig(); scan=Scan(h);n=len(h.rest)
    print(f'{len(seq)} frames, both hands, {n} vertices and {len(h.t2)} triangles per hand, cache {digest[str(files[0])][:12]}',flush=True)
    hits=[];counts=collections.Counter();by_side=collections.Counter()
    with sp.Popen([str(exe),*map(str,seq)],stdout=sp.PIPE)as proc:
        for f in seq:
            raw=proc.stdout.read(2*n*3*8)
            if len(raw)!=2*n*3*8:raise RuntimeError(f'Vertex stream truncated at frame {f:g}')
            world=np.frombuffer(raw,'<f8').reshape(2,n,3)
            if not np.all(np.isfinite(world)):raise ValueError(f'Invalid vertex at frame {f:g}')
            if args.save_world:
                np.savez_compressed(HERE/f'{out.stem}_F{f:g}.npz',left_m=world[0],right_m=world[1],triangles=h.t2)
            for i,side in enumerate(('L','R')):
                # Centre the BVH on the hand. Far from world origin, feeding
                # full-scale flight positions to Blender loses finger detail.
                pos=(world[i]-world[i].mean(0))*1000.
                tri,_=scan.check(pos)
                if not len(tri):continue
                groups=summarize(h,tri,world[i])
                for item in groups.values():counts[item['category']]+=item['pairs']
                by_side[side]+=len(tri)
                hits.append(dict(frame=f,side=side,total=len(tri),groups=groups))
                print(f'F{f:g} {side}  {len(tri)}  '+', '.join(f"{k} {v['pairs']}"for k,v in groups.items()),flush=True)
        if proc.wait()!=0:raise RuntimeError('Vertex export failed')
    if any(sha(f)!=digest[str(f)] for f in files):raise RuntimeError('Bindings or source changed during scan. Re-run on a stable snapshot.')
    intervals=[]
    for side in ('L','R'):
        for hit in (v for v in hits if v['side']==side):
            if not intervals or intervals[-1]['side']!=side or intervals[-1]['last']+.5!=hit['frame']:
                intervals.append(dict(side=side,first=hit['frame'],last=hit['frame'],samples=0,total=0,peak_frame=hit['frame'],peak_pairs=0))
            iv=intervals[-1];iv['last']=hit['frame'];iv['samples']+=1;iv['total']+=hit['total']
            if hit['total']>iv['peak_pairs']:iv.update(peak_frame=hit['frame'],peak_pairs=hit['total'])
    report=dict(sha256=digest,frames=seq,hands_checked=len(seq)*2,vertices_per_hand=n,triangles_per_hand=len(h.t2),
                hand_poses_with_hits=len(hits),nonadjacent_triangle_pairs=sum(by_side.values()),
                pairs_by_side=dict(by_side),pairs_by_category=dict(counts),half_frame_intervals=intervals,hits=hits)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(f'{len(hits)} / {len(seq)*2} hand poses with overlap, {sum(by_side.values())} triangle pairs, {dict(counts)}. {out.name}',flush=True)
    return 1 if args.fail_on_hit and hits else 0
if __name__=='__main__':sys.exit(main())
