"""Cheap CPU silhouette views for review of rise, deceleration and opening arms."""
import numpy as np,sys,json,ctypes as C,cv2
from posture import stage,shot,compile_as
sys.path.insert(0,'work/wardrobe/fittings')
from side import lib,P,ptr
def check_pose(name,frames):
    out=[]
    with compile_as(name,False) as c:
        j,s=c.sample(shot[frames])
        r=j['Head']
        for k,f in enumerate(frames):
            p,tri=c.mesh(shot[f]); idx=tri[:,0]; l,rface=p[:,0].min(),p[:,0].max()
            views=[]
            for side in [0,1]:
                nums=[2,1,0] if not side else [0,1,2]
                z=p[:,nums].astype('d',order='C')
                norm=p[:,np.add(nums,3)].astype('d',order='C')
                w=430;h=422;scale=164.
                x0=w/2+40*(not side);y0=136.
                z[:,0]=z[:,0]*scale+x0;z[:,1]=y0-z[:,1]*scale
                pic=np.full((h,w,3),[236,235,227],'u1')
                depth=np.full((h,w),-4e8)
                for low,high,rgb in [(0,10044,(83,58,42)),(10044,39041,(40,69,166)),(39041,45405,(87,61,44)),
                                   (45405,57802,(88,59,48)),(57802,73292,(143,170,215)),(73292,85689,(87,58,45)),
                                   (85689,101179,(143,170,215)),(101179,122293,(49,33,153))]:
                    a=tri[(idx>=low)&(idx<high)]
                    lib.draw(ptr(z),ptr(norm),ptr(a),len(a),ptr(depth),ptr(pic),w,h,P(*rgb),C.c_double(.45))
                def project(v):
                    return (int(x0+scale*v[nums[0]]),int(y0-scale*v[1]))
                cx,cy=project(r[k])
                cv2.ellipse(pic,(cx,cy),(16,19),-shot[f,5]*57.3,0,360,(131,173,210),-1,cv2.LINE_AA)
                cv2.circle(pic,(int(x0),int(y0)),3,(195,94,12),-1)
                if side==0:
                    y=shot[f,5]
                    cv2.line(pic,(int(x0),int(y0)),project([0,.66*np.sin(y),.66*np.cos(y)]),(198,125,48),1,cv2.LINE_AA)
                pic=cv2.resize(pic,(215,211),interpolation=cv2.INTER_AREA)
                if not side:cv2.putText(pic,'F%d'%f,(8,18),0,.42,(124,76,45),1,16)
                views.append(pic)
            out.append(np.hstack(views))
        out+= [out[0]*0]*(-len(out)%3)
        cv2.imwrite(str(stage/(name+'views.jpg')),np.vstack([np.hstack(out[n:n+3]) for n in range(0,len(out),3)]),[1,93])
        a=np.arange(min(frames),max(frames)+.01,.5)
        q=np.fromfile('work/path.bin','f').reshape(-1,24)
        j,s=c.sample(q[(a*2).astype(int)])
        for k in ['Hip','Chest','Elbow.L','Wrist.L','Middle3.L','Elbow.R','Wrist.R','Middle3.R','Ankle.R']:
            v=np.linalg.norm(np.diff(j[k],axis=0),axis=1)*1000
            acc=np.linalg.norm(np.diff(j[k],n=2,axis=0),axis=1)*1000
            print(name,k,round(float(np.max(v)),2),a[v.argmax()],round(float(acc.max()),2),a[acc.argmax()])
        print(name,'elbow excursion mm',np.max(np.abs(j['Elbow.R']-j['Elbow.L']),axis=0)*1e3)
if __name__=='__main__':
    for mark in sys.argv[1:]:
        check_pose(mark,[4561,4570,4576,4580,4587,4590,4596,4602,4606,4611,4617,4624,4634,4641,4651])

