"""Check the actual compressed frames on both sides of 04 joins.
Angles in head space. Direction changes and authored cuts are reported separately.
"""
import numpy as np,subprocess as sp,sys,json,math,os
from fractions import Fraction
from pathlib import Path as P
fps=Fraction(24000,1001)
W,H=1536,768
def read(video,frame):
    cmd=['ffmpeg','-v','error','-nostdin','-xerror','-threads','3','-hwaccel','videotoolbox','-ss','%.9f'%float((frame-4.05)/fps),'-i',str(video),'-map','0:v:0','-an','-frames:v','8','-filter_threads','2','-vf',f'scale={W}:{H}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    b=sp.check_output(cmd)
    return np.frombuffer(b,dtype=np.uint8).reshape(8,H,W).astype('float32')
def audit(video,joins,out):
    out.mkdir(parents=True,exist_ok=True)
    weights=np.sin((.5+np.arange(H))*np.pi/H);weights=weights/weights.sum()
    summary=[]
    for f in joins:
        m=read(video,f)
        delta=np.abs(m[:-1]-m[1:])
        d=np.dot(delta.mean(axis=-1),weights)
        trend=np.mean(np.r_[d[:3],d[4:]])
        front=delta[:,H//4:3*H//4,3*W//8:5*W//8].mean(axis=(1,2))
        lf=delta[:,:,:W//16].mean(axis=(1,2))
        tail=delta[:,:,15*W//16:].mean(axis=(1,2))
        polar=delta[:,6*H//8:,:].mean(axis=(1,2))
        rec=dict(frame=f,geoCut=f in (3542,3793,4050,4590),mae=d.round(3).tolist(),relative=round(d[3]/max(.1,trend),3),front=round(float(front[3]),3),back=round(float(lf[3]+tail[3])/2,3),nadir=round(float(polar[3]),3))
        print(f,'geo cut' if rec['geoCut'] else 'continuous',rec['mae'],'relative',rec['relative'],'front',rec['front'],'back',rec['back'],'nadir',rec['nadir'],flush=True)
        summary.append(rec)
    (out/'joins04.json').write_text(json.dumps(summary,indent=1))
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='preflight':audit(P('work/theater/mock04.mp4'),[1632,1728,1952,4638,4719],P('work/theater'))
    else:audit(P('../../../delivery/04_远跃与太空/FirstFlight_04_8K_360.mp4'),[1248,1321,1378,1462,1632,1728,1952,1958,1977,2070,2358,2934,3225,3343,3542,3793,4050,4590,4638,4688,4719,4852],P('work/v04'))
