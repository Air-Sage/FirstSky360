"""Isolated full 8K renderer checks. Both calibration crops use the same pose, optics and timestamp."""
from pathlib import Path as P
import subprocess as sp,numpy as np,sys,json,os
assets=P('../../../delivery')
cache=P('work/qa/lenses.json')
def choose():
    # Compute crop directions from the loaded performer mesh, in the
    # camera coordinates of the equirectangular movie.
    idx=[975,1018,1548,1582,2106,2196,2218,2248,3013,3026,3036,3050,3440,4260,4634]
    head=np.loadtxt('work/refs/film_review/lab/work/head.tsv')
    path=np.fromfile('work/path.bin','f').reshape(-1,24)
    out=sp.check_output(['work/refs/film_review/actor_hands',*map(str,idx)])
    rows=np.frombuffer(out,'d').reshape(len(idx),2,-1,3)
    result=[]
    for i,f in enumerate(idx):
        q=path[2*f];Y,Pch,R=q[4:7]
        sy,sp0,sr=np.sin([Y,Pch,R]);cy,cp,cr=np.cos([Y,Pch,R])
        def viewing(points):
            x,y,z=(points-q[None,:3]).T
            x,z=cy*x-sy*z,cy*z+sy*x
            y,z=cp*y-sp0*z,cp*z+sp0*y
            x,y=cr*x+sr*y,cr*y-sr*x
            x,y,z=[np.mean(a)for a in [x,y,z]]
            return [round(np.rad2deg(np.arctan2(x,z)),6),round(np.rad2deg(np.arctan2(y,np.hypot(x,z))),6)]
        h0,h1=viewing(rows[i,0]),viewing(rows[i,1])
        result.append(dict(frame=f,left=h0,right=h1,head=head[f,1:].tolist()))
    cache.write_text(json.dumps(result,indent=2))
    return result
def view(buf,output,angles,big=False):
    yaw,pitch=angles
    w,h,hf,vf=(1600,900,102.,69.58) if big else (830,554,39.2,26.726)
    width=7680
    v=f'v360=input=equirect:output=flat:w={w}:h={h}:h_fov={hf}:v_fov={vf}:yaw={yaw}:pitch={pitch}:interp=lanczos'
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{width}x{width//2}','-i','-','-filter_threads','5','-vf',v,'-q:v','1','-frames:v','1','-update','1',output],input=buf,check=True)
def plate(tag):
    result=choose()
    out=P('work/qa')/tag;out.mkdir(exist_ok=True)
    idx=','.join(str(u['frame']) for u in result)
    width=7680
    with sp.Popen(['work/flight',str(width),'0',str(len(result)),'4','2'],env=dict(os.environ,FRAMES=idx),stdout=sp.PIPE)as job:
        for pose in result:
            data=job.stdout.read(width*width*2)
            assert len(data)==width*width*2
            f=pose['frame']
            for key in ['head','left','right']:
                view(data,out/f'{f}_{key}.jpg',pose[key],key=='head')
            print(f,'done',flush=True)
        assert job.wait()==0
def previous(tag):
    result=json.loads(cache.read_text())
    out=P('work/qa')/tag;out.mkdir(exist_ok=True)
    source=assets/'06_手部重制/FirstFlight_06_8K_360.mp4' if tag=='decoded' else P('work/locked/FirstFlight_05_8K_360.mp4')
    for pose in result:
        f=pose['frame']
        data=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-ss',f'{(f-.05)*1001/24000:.9f}','-i',source,'-an','-filter_threads','5','-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=bicubic+accurate_rnd','-f','rawvideo','-pix_fmt','bgra','-'])
        assert len(data)==7680*7680*2
        for key in ['head','left','right']:view(data,out/f'{f}_{key}.jpg',pose[key],key=='head')
        print(f,'done',flush=True)
if __name__=='__main__':
    (previous if sys.argv[1] in ('before','decoded') else plate)(sys.argv[1])
