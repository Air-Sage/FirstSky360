"""Measure apparent travel from the encoded snow surfaces, excluding automatic
head motion. Sample both masters with identical world rays. Only compare the
vicinity of the arc peaks, far from the snow plumes. No visual asset is changed.
"""
from pathlib import Path as P
import cv2,subprocess as sp,numpy as np,json,math
cv2.setNumThreads(2)
A,B=1269,1463
ACT=(1296,1349,1424)
W,H=864,486
MW,MH=3072,1536
V=P('../../../delivery')
OUT=P('work/v04')
U,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'))
f=.5*W/np.tan(np.deg2rad(51))
px,py=(U+.5-W/2)/f,-(Y+.5-H/2)/f
tilt=np.deg2rad(15)
wx=px
wy=np.cos(tilt)*py-np.sin(tilt)
wz=np.cos(tilt)+np.sin(tilt)*py
elevation=np.degrees(np.arctan2(wy,np.hypot(wx,wz)))
bearing=np.degrees(np.arctan2(wx,wz))
mask=(abs(bearing)>18)&(abs(bearing)<43)&(elevation<=-13)&(elevation>=-32)
def project(img,pose):
    yaw,pitch,roll=pose[4:7]
    x=wx*np.cos(yaw)-wz*np.sin(yaw)
    v=wz*np.cos(yaw)+wx*np.sin(yaw)
    y=wy*np.cos(pitch)-v*np.sin(pitch)
    z=wy*np.sin(pitch)+v*np.cos(pitch)
    s=x*np.cos(roll)+y*np.sin(roll)
    t=y*np.cos(roll)-x*np.sin(roll)
    i=(.5+np.arctan2(s,z)/(2*np.pi))*MW-.5
    j=(.5-np.arctan2(t,np.hypot(s,z))/np.pi)*MH-.5
    return cv2.remap(img,i.astype('f'),j.astype('f'),cv2.INTER_CUBIC)
def frames(src,path):
    q=np.fromfile(path,'<f4').reshape(-1,24)[::2]
    cmd=['ffmpeg','-v','error','-xerror','-nostdin','-threads','3','-hwaccel','videotoolbox','-ss','%.9f'%((A-.05)*1001/24000),'-i',str(src),'-map','0:v:0','-frames:v',str(B-A),'-an','-filter_threads','3','-vf',f'scale={MW}:{MH}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-']
    out={}
    with sp.Popen(cmd,stdout=sp.PIPE) as pr:
        for i in range(A,B):
            raw=pr.stdout.read(MW*MH)
            assert len(raw)==MW*MH
            if min(abs(i-j)for j in ACT)>10:continue
            img=project(np.frombuffer(raw,'u1').reshape(MH,MW),q[i])
            out[i]=img
        assert pr.wait()==0
    return out
def metrics(old,new):
    pts=cv2.goodFeaturesToTrack(old,maxCorners=550,qualityLevel=.0025,minDistance=7,mask=mask.astype('u1'),blockSize=5)
    opts=dict(winSize=(21,21),maxLevel=3)
    if pts is None:return None
    end,keep,err=cv2.calcOpticalFlowPyrLK(old,new,pts,None,**opts)
    back,check,_=cv2.calcOpticalFlowPyrLK(new,old,end,None,**opts)
    ok=(keep&check).ravel().astype(bool)&(np.linalg.norm(pts-back,axis=-1).ravel()<1.15)
    if np.sum(ok)<10:return None
    u,v=pts[ok,0].T;r,s=end[ok,0].T
    theta=lambda x,y:np.degrees(np.arctan2((x+.5-W/2)/f,np.cos(tilt)-np.sin(tilt)*(y+.5-H/2)/f))
    angular=(theta(r,s)-theta(u,v))*np.sign(u-W/2)*24000/1001
    return [round(float(np.median(angular)),3),int(ok.sum()),round(float(np.median((r-u)*np.sign(u-W/2))),3)]
def score(fr):
    stats={}
    for j in ACT:
        sam=[metrics(fr[i],fr[i+1])for i in range(j-10,j+10)]
        stats[j]=[]
        for ticks in [4,6,10]:
            pts=[row for row in sam[10-ticks:10+ticks] if row is not None]
            assert len(pts)>=1.7*ticks
            a=np.asarray(pts)
            stats[j].append(dict(half_window=ticks,frames=len(pts),pairs=int(a[:,1].sum()),degrees_per_second=round(float(np.median(a[:,0])),3),pixels_per_frame=round(float(np.median(a[:,2])),3)))
    return stats
a=frames(V/'FirstFlight_8K_360.mp4','work/base03.bin')
b=frames(V/'04_远跃与太空/FirstFlight_04_8K_360.mp4','work/path.bin')
data={'before':score(a),'after':score(b)}
for j in ACT:
 print(j,[(s['degrees_per_second'],t['degrees_per_second']) for s,t in zip(data['before'][j],data['after'][j])],data['before'][j][1]['pairs'],data['after'][j][1]['pairs'])
(OUT/'depth-cues.json').write_text(json.dumps(data,indent=2))
def strip(seq):
    parts=[]
    for j in ACT:
        block=cv2.cvtColor(seq[j],cv2.COLOR_GRAY2BGR)
        block[mask,1]=np.minimum(255.,block[mask,1].astype('f')*.95+27)
        block[mask,0]=np.minimum(255.,block[mask,0].astype('f')*.95+16)
        parts.append(cv2.resize(block,(448,252),interpolation=cv2.INTER_AREA))
    return np.vstack(parts)
cv2.imwrite(str(OUT/'depth-mask.jpg'),np.hstack((strip(a),strip(b))),[cv2.IMWRITE_JPEG_QUALITY,90])
