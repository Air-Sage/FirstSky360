from pinch import *
from intersect import Scan,Hand
h=Hand();s=Scan(h)
def scan(f,ee,ii):
 q,w=bend(f,ee,ii)
 return len(s.check(q)[0])
def rank(params):
 for tag,group in params.items():
    bad=0;best=None
    for ee in group:
        hits=[scan(f,ee,ee)for f in ([3021,3025,3026,3027,3028,3029,3030,3031,3033]if tag=='initial'else [3038,3039,3040,3041,3042,3043,3050])]
        if not sum(hits):
            value=evaluate(3026 if tag=='initial' else 3050,ee,ee)
            print(tag,ee, np.round(value[:4],2),'ok',flush=True)
        else:bad+=1
    print(tag,bad,'/ ',len(group),'rejected',flush=True)
if __name__=='__main__':
 candidates={'initial':[(-.06,.08,0,2),(-.11,.121,1,2),(-.12,.159,1,3),(-.09,.18,0,3),(0,.15,0,3),(0,.11,0,2)],'late':[(ax,ay,Y,Z) for ax,ay in [(-.3,-.55),(-.16,-.52),(-.08,-.68),(-.4,-.4)] for Y in [0,-2,-4,-6,-8,-10] for Z in [5,8]]}
 rank(candidates)
