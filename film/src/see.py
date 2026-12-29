"""Diagnostic monitor. Re-project the output of the spherical camera into a headset viewport."""
from pathlib import Path
import cv2,numpy as np, math,sys,os,subprocess
from math import sin,cos,pi,radians
from functools import lru_cache
@lru_cache(maxsize=150)
def raymap(full,w,h,yaw,pitch,hfov):
    a=radians(yaw);b=radians(pitch);t=math.tan(radians(hfov/2))
    x,y=np.meshgrid((np.arange(w)+.5)/w*2-1,1-(np.arange(h)+.5)/h*2)
    x*=t;y*=t*h/w
    z=-sin(b)*y+cos(b)
    Y=cos(b)*y+sin(b)
    X=cos(a)*x+sin(a)*z;Z=cos(a)*z-sin(a)*x
    u=np.arctan2(X,Z)*(full/(2*pi))+.5*full-.5
    v=-np.arctan2(Y,np.hypot(X,Z))*(full/(2*pi))+.25*full-.5
    return u.astype('f'),v.astype('f')
def view(im,w,h,yaw=0,pitch=0,hfov=102):
    return cv2.remap(im,*raymap(im.shape[1],w,h,yaw,pitch,hfov),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
def samples(ids,W,aa=1):
    env=os.environ.copy()
    env['FRAMES']=','.join(str(i) for i in ids)
    p=subprocess.Popen(['work/flight',str(W),'0','1',str(aa),'2'],env=env,stdout=subprocess.PIPE)
    for i in ids:
        size=W*W*2
        data=p.stdout.read(size)
        if len(data)!=size:raise IOError(str(p.wait()))
        yield np.frombuffer(data,dtype=np.uint8).reshape(W//2,W,4)[:,:,:3].copy()
    if p.wait()!=0:raise IOError
def sheet(requests,path,W=2048,aa=1,w=410,h=266,ncols=3,save=False):
    ids=sorted(set(x[0] for x in requests))
    sheet=np.zeros((math.ceil(len(requests)/ncols)*(h+22),w*ncols,3),'u1')
    for f,im in zip(ids,samples(ids,W,aa)):
        if save:cv2.imwrite('work/f%s.jpg'%f,im,[cv2.IMWRITE_JPEG_QUALITY,98])
        for i,(fr,yaw,pitch,hfov) in enumerate(requests):
            if fr!=f:continue
            sx=i%ncols*w;sy=i//ncols*(h+22)
            sheet[sy:sy+h,sx:sx+w]=view(im,w,h,yaw,pitch,hfov)
            cv2.putText(sheet,'F %s      %.3f s      %d / %d'%(f,f*1001/24000,yaw,pitch),(sx+5,sy+h+16),0,.47,(207,213,217),1,16)
    cv2.imwrite('work/'+path+'.jpg',sheet,[cv2.IMWRITE_JPEG_QUALITY,95])
if __name__=='__main__':
    tasks=[list(map(float,k.split(':'))) for k in sys.argv[1].split(',')]
    req=[(int(row[0]) if row[0]%1==0 else row[0],row[1] if len(row)>1 else 0,row[2] if len(row)>2 else int(os.getenv('PITCH','0')),row[3] if len(row)>3 else float(os.getenv('HFOV','104'))) for row in tasks]
    sheet(req,os.getenv('NAME','see'),int(os.getenv('WIDTH',2048)),int(os.getenv('AA',1)),int(os.getenv('VW',402)),int(os.getenv('VH',254)),int(os.getenv('COL',3)),bool(os.getenv('SAVE')))
