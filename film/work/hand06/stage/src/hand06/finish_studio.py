"""Publish only fully decoded, correctly ordered Cycles views. Run from the 06 film stage."""
from pathlib import Path as P
import hashlib, json, os, sys, subprocess as sp
from fractions import Fraction
import numpy as np
import cv2
dest=P('../../../delivery/06_手部重制').resolve()
turn=P('work/studio/turn')
poses=[('1.1','01_手背'),('1.39','02_半握'),('3.65','03_拳峰'),('4.65','04_虎口'),('2.13','05_掌心'),('5.65','06_握拳')]
movie='FirstFlight_06_Hand_Studio.mp4'
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def publish(src,d):
    assert not d.is_symlink()
    assert src.is_file()
    if d.exists():assert digest(d)==digest(src),d
    else:os.link(src,d)
def photo():
    root=dest/'手模参考';root.mkdir(exist_ok=True)
    info={}
    for key,label in poses:
        f=P('work/studio')/('hero_'+key+'.png')
        img=cv2.imread(str(f),cv2.IMREAD_COLOR)
        assert img is not None and tuple(img.shape[:2])==(1408,2112)
        assert img.std()>12
        info[label]=dict(camera_and_frame=key,sha256=digest(f))
    for key,label in poses:publish(P('work/studio')/('hero_'+key+'.png'),root/(label+'.png'))
    P('work/qa/photos.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print('6 poses ready, 2112 × 1408',root)
def inspect(p,count):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_entries','packet=pts,dts,duration','-of','json',p]))
    assert len(data['streams'])==1
    v=data['streams'][0];k=data['packets']
    assert len(k)==int(v['nb_frames'])==count
    assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['color_space'])==('h264',1920,1080,'yuv420p','bt709')
    tb=Fraction(v['time_base']);step=int(1/(tb*24))
    assert Fraction(v['avg_frame_rate'])==24 and tb*int(v['duration_ts'])==Fraction(count,24)
    assert sorted(r['pts'] for r in k)==list(range(0,count*step,step)) and all(r['duration']==step for r in k)
    assert all(b['dts']-a['dts']==step for a,b in zip(k,k[1:]))
    return v
def assemble():
    names=[turn/f'take_{i:03}_{i+48:03}.mp4' for i in range(0,288,48)]
    for p in names:inspect(p,48)
    concat=turn/'concat.txt'
    concat.write_text("ffconcat version 1.0\n"+''.join("file '"+n.name+"'\n" for n in names))
    f=P('work/release')/movie
    if not f.exists():
        tmp=f.with_suffix('.writing.mp4')
        sp.run(['ffmpeg','-nostdin','-v','error','-n','-f','concat','-safe','0','-i',concat,'-map','0:v:0','-c','copy','-metadata','title=初次飞行 06 · 右手动作研究','-movflags','+faststart','-video_track_timescale','24000',tmp],check=True)
        inspect(tmp,288)
        tmp.replace(f)
    meta=inspect(f,288)
    data=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',f,'-filter_threads','2','-vf','scale=480:270:flags=area','-pix_fmt','bgr24','-f','rawvideo','-'])
    frames=np.frombuffer(data,dtype=np.uint8).reshape(288,270,480,3)
    assert np.min(frames.std(axis=(1,2,3)))>6
    drift=np.array([cv2.absdiff(x,y).mean() for x,y in zip(frames,frames[1:])])
    assert min(drift)>.02 and max(drift)<11
    clips=[0,47,77,100,121,145,155,169,206,239,267,287]
    sheet=np.vstack([np.hstack([frames[i]for i in clips[r:r+3]])for r in range(0,len(clips),3)])
    cv2.imwrite('work/qa/studio.jpg',sheet,[cv2.IMWRITE_JPEG_QUALITY,97])
    report=dict(file=f.name,sha256=digest(f),resolution=[1920,1080],frames=288,fps=24,seconds=12.,camera='arc 207 degrees',silent=True,mean_interframe=drift.mean(),peak_interframe=drift.max(),min_interframe=drift.min(),joints=drift[47::48].tolist(),frames_shown=clips)
    P('work/qa/studio.json').write_text(json.dumps(report,indent=2))
    print('Verified',report)
    if 'publish'in sys.argv:publish(f,dest/movie)
if __name__=='__main__':
    if 'photo'in sys.argv:photo()
    if 'movie'in sys.argv:assemble()
