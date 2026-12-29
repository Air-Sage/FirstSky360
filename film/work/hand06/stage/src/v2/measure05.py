"""Recover the direction in which the disc of Earth moves in the local source shot.
Decode native source pixels and use a trimmed silhouette fit, rejecting titles,
flares and the passing figure. Frame index starts at 70432 of the supplied file.
"""
from pathlib import Path as P
import numpy as np,subprocess as sp,cv2,math,json
import os
file=P(os.environ.get("FIRSTFLIGHT_FILM",P.home()/"Downloads"/"2013.BD1080p.国英双语.中英双字.mp4"))
base=70432
d=P('work/roll05')
def read(f,t,native=True):
   w,h=(1920,1080) if native else (960,540)
   at=f+base if native else f
   opt=['ffmpeg','-v','error','-nostdin','-xerror','-threads','4','-ss',f'{(at-.1)*1001/24000:.10f}','-i',str(file if native else 'work/reference.mp4'),'-an','-map','0:v:0','-frames:v',str(t-f),'-filter_threads','3','-vf','format=bgr24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
   with sp.Popen(opt,stdout=sp.PIPE) as proc:
       for i in range(f,t):
           data=proc.stdout.read(w*h*3);assert len(data)==w*h*3
           yield i,np.frombuffer(data,dtype=np.uint8).reshape(h,w,3)
       assert proc.wait()==0
def direction(img):
    # Linear average brightness of blue channel at opposing edges gives
    # a first estimate. Fit the blue rim locally at the shot's midpoint.
    z=img[151:929,8:1912,0].copy()
    z=cv2.GaussianBlur(z,(11,11),3.4)
    avgx=z[:,-36:].mean()-z[:,:36].mean();avgy=z[-36:,:].mean()-z[:36,:].mean()
    init=np.arctan2(avgx,avgy)
    y,x=np.indices(z.shape);yy=(y-389);xx=x-952
    g1=cv2.Sobel(z,cv2.CV_32F,1,0,ksize=3);g2=cv2.Sobel(z,cv2.CV_32F,0,1,ksize=3)
    mag=g1*np.sin(init)+g2*np.cos(init)
    selected=(mag>4.) & (z>18)&(z<87)
    s=(xx*np.cos(init)-yy*np.sin(init))[selected]
    b=(xx*np.sin(init)+yy*np.cos(init))[selected]
    keep=(s>-560)&(s<560)
    if sum(keep)<50:return np.nan,0,0
    s,b=s[keep],b[keep]
    mids=[]
    for v in np.arange(-545,545,15):
       part=b[(s>=v)&(s<v+15)]
       if len(part)>5:mids.append([v+7.5,np.percentile(part,7.5)])
    if len(mids)<10:return np.nan,0,0
    s,b=np.array(mids).T
    for _ in range(4):
        if len(b)<7:break
        c=np.polyfit(s,b,2)
        delta=np.abs(np.polyval(c,s)-b)
        keep=delta<max(np.median(delta)*4,2.8)
        s,b=s[keep],b[keep]
    return float(np.rad2deg(init-np.arctan(c[1]))),len(b),float(c[2])
if __name__=='__main__':
  tab=[];tiles=[];prev=None
  thumb=[4814,4828,4838,4842,*range(4844,4864),4866,4870,4874,4880]
  for i,frame in read(4715,4881):
    view=cv2.resize(frame,(320,180),interpolation=cv2.INTER_AREA)
    change=0 if prev is None else float(np.abs(view.astype('f')-prev).mean())
    prev=view
    theta,n,drift=direction(frame)
    tab.append(dict(frame=i,theta=round(theta,3) if n else None,samples=n,y=round(drift,2),change=round(change,4)))
    if i%8==0 or i in [4718,4719,*range(4846,4861)]:
        print(i,round(theta,1) if n else 'na',n,round(change,2),flush=True)
    if i in thumb:
        ppm=cv2.resize(frame[160:920,200:1720],(307,154),interpolation=cv2.INTER_AREA)
        cv2.putText(ppm,str(i),(6,18),cv2.FONT_HERSHEY_SIMPLEX,.51,(255,255,255),1,cv2.LINE_AA)
        tiles.append(ppm)
    if 4844<=i<=4859:cv2.imwrite(str(d/f'film{i}.jpg'),frame[138:942,320:1600],[cv2.IMWRITE_JPEG_QUALITY,96])
  (d/'film.json').write_text(json.dumps(tab,indent=1))
  cv2.imwrite(str(d/'pass.jpg'),np.vstack([np.hstack(tiles[i:i+4])for i in range(0,len(tiles),4)]),[cv2.IMWRITE_JPEG_QUALITY,95])
