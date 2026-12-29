"""Exercise the monotone edit layout against an exhaustive small-packet search."""
from pathlib import Path
from types import SimpleNamespace
from itertools import combinations
import random,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v2.gop import positions
def check():
    rng=random.Random(5356)
    for case in range(2048):
        base=rng.randint(4,21)
        cursor=base
        flow=[]
        for i in range(rng.randint(1,11)):
            n=rng.randint(1,16)
            old=SimpleNamespace(size=n,file=0)
            new=old if rng.random()<.65 else SimpleNamespace(size=rng.randint(1,22),file=1)
            flow.append((cursor,old,new,None))
            cursor+=n+rng.choice((0,0,1,2,8,12))
        starts=list(positions(flow,0,base))
        assert len(starts)==len(flow)
        best=0;size=0;end=base
        for start,(address,_,new,_) in zip(starts,flow):
            assert start>=end
            if start==address and new.file==0:size+=new.size
            end=start+new.size
        indices=[i for i,(_,_,new,_) in enumerate(flow) if new.file==0]
        for count in range(len(indices)+1):
            for fixed in combinations(indices,count):
                cursor=base;saved=0
                for i,(pos,_,new,_) in enumerate(flow):
                    if i in fixed:
                        if cursor>pos:break
                        cursor=pos;saved+=new.size
                    cursor+=new.size
                else:best=max(best,saved)
        assert size==best,(case,size,best,flow)
    print('PASS 2048 packet layouts, exhaustive optimum and monotone offsets')
if __name__=='__main__':check()
