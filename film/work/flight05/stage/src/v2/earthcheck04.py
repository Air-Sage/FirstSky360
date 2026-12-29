"""Check the rendered Earth edge in the initial forward view. Distances
are scene distances. The optical edge is expected slightly above the geometric
limb because the air is luminous. The head is allowed to turn independently.
"""
from pathlib import Path as P
import math,sys,json,subprocess as sp,numpy as np,cv2
q=np.fromfile('work/path.bin','<f4').reshape(-1,24).astype('d')
root=P('../../../delivery/04_远跃与太空')
R=6371000
d=P('work/v04')
def inspect(rate,source,origin):
    start=4719
    views=q[start*2::2//rate]
    assert len(views)==162*rate
    W,H=2304,1152
    args=['ffmpeg','-v','error','-nostdin','-xerror','-threads','3','-hwaccel','videotoolbox','-ss','%.9f'%((start-origin-.035)*1001/24000),'-i',str(source),'-an','-map','0:v','-frames:v',str(len(views)),'-filter_threads','3','-vf',f'scale={W}:{H}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    result=[]
    # Vertical strip, plus/minus 8 degrees around centre azimuth. At each
    # row use the azimuthal median to avoid narrow foreground silhouettes.
    bearings=np.deg2rad(np.linspace(-8,8,79))
    offsets=np.linspace(-9,9,181)
    with sp.Popen(args,stdout=sp.PIPE)as reader:
        for v in views:
            h,p,r=v[1],v[5],v[6]
            assert h>40000
            a=math.cos(p)*math.cos(r);b=math.sin(p)
            loss=math.acos(R/(R+h))
            theta=math.asin(-math.sin(loss)/math.hypot(a,b))-math.atan2(b,a)
            mid=.5-math.tan(theta)/2/math.tan(math.radians(34.79))
            t=theta+np.deg2rad(offsets)
            raw=reader.stdout.read(W*H);assert len(raw)==W*H
            img=np.frombuffer(raw,'u1').reshape(H,W)
            x=(W*.5+bearings*(W/(2*math.pi))-.5).astype('f')
            y=(H*.5-t*(H/math.pi)-.5).astype('f')
            u,w=np.meshgrid(x,y)
            profile=np.median(cv2.remap(img,u,w,cv2.INTER_LINEAR),axis=1).astype('d')
            sky=np.median(profile[offsets>6]);surface=np.median(profile[offsets<-4])
            # Visible airglow may precede the geometric edge. Locate the
            # brightest drop in luma in the full 18-degree search interval.
            gradient=-np.gradient(cv2.GaussianBlur(profile.reshape(-1,1),(1,17),sigmaX=2.4)[:,0])
            j=int(np.argmax(gradient[2:-2]))+2
            edge=theta+np.deg2rad(offsets[j])
            optical=.5-math.tan(edge)/2/math.tan(math.radians(34.79))
            result.append([v[3],h*.001,math.degrees(loss),math.degrees(theta),mid,float(offsets[j]),float(surface-sky),optical])
        assert reader.wait()==0
    arr=np.asarray(result)
    for i,name in [(2,'horizon dip'),(4,'predicted y'),(5,'optical minus geometric (degrees)'),(6,'contrast (8bit)'),(7,'observed y')]:
        print(name,np.round(np.percentile(arr[:,i],[0,5,50,95,100]),4),flush=True)
    for f in [4719,4759,4818,4854,4880]:print(f,np.round(arr[(f-4719)*rate],3),flush=True)
    head=['frame','height_km','dip_deg','view_angle_deg','geometric_y','offset_to_gradient_deg','sea_minus_space','measured_y']
    meta=dict(rate=rate,source=source.name,fields=head,views=result)
    (d/f'earth-{rate}.json').write_text(json.dumps(meta,indent=1))
    assert np.all(np.diff(arr[:,1])>0) and np.all(np.diff(arr[:,2])>0)
    assert np.max(np.abs(np.diff(arr[:,3])))<2/rate
    assert arr[:,6].min()>10 and arr[:,4].min()>.20 and arr[:,4].max()<.89
    assert np.median(np.abs(arr[:,5]))<2.5
if __name__=='__main__':
    if '--section' in sys.argv:inspect(2,P('work/hfr/space.mp4'),4590)
    elif '--smooth' in sys.argv:inspect(2,root/'FirstFlight_04_8K_48fps_360.mp4',0)
    else:inspect(1,root/'FirstFlight_04_8K_360.mp4',0)
