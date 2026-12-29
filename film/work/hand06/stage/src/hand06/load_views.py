import numpy as np,cv2,subprocess as sp
from pathlib import Path as P
a=np.memmap('work/studio/load/motion.f32',np.float32,mode='r',shape=(192,24361,3))
d=P('work/studio/load')
def roi(f):
    b=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',f'{(f-.05)*1001/24000:.8f}','-i','../../../delivery/FirstFlight_1080p_EN_ZH.mp4','-frames:v','1','-filter_threads','2','-vf','crop=620:552:878:146','-pix_fmt','bgr24','-f','rawvideo','-'])
    return np.frombuffer(b,np.uint8).reshape(552,620,3)
for f in [3013,3026,3050]:
    arr=roi(f)
    cv2.imwrite(str(d/f'f{f}.jpg'),arr)
def views(f):
    p=a[2*f-5964,:-2].copy()
    arr=[]
    target=np.array([-.036,0.,.079])
    for angle in range(-75,105,15):
        az=np.deg2rad(angle)
        D=np.array([np.sin(az),-np.cos(az),.08]);D/=np.linalg.norm(D)
        X=np.array([np.cos(az),np.sin(az),0])
        Z=np.cross(D,X)
        xy=(p-target)@np.stack([X,-Z,D],axis=-1)
        pix=(xy[:,:2]*1000/(.8-xy[:,2:])+np.array([134,126])).round().astype(int)
        m=np.zeros((252,268,3),np.uint8)+224
        for i,j,c in [(0,13194,(80,90,110)),(13194,len(p),(32,25,18))]:
            b=pix[i:j];sel=b[(b[:,0]>=0)&(b[:,0]<268)&(b[:,1]>=0)&(b[:,1]<252)]
            m[sel[:,1],sel[:,0]]=c
        m=cv2.erode(m,np.ones((4,4),np.uint8))
        cv2.putText(m,str(angle),(8,22),cv2.FONT_HERSHEY_SIMPLEX,.65,(155,45,10),2)
        arr.append(m)
    cv2.imwrite(str(d/f'angles{f}.jpg'),np.vstack([np.hstack(arr[i:i+4])for i in range(0,len(arr),4)]))
views(3026);views(3050)
