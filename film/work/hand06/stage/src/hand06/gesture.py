import sys,os
from pathlib import Path as P
import subprocess as sp,numpy as np
from rig import unit,normals
import look,struct,itertools
def build():
    s=P('src/body.hpp').read_text().replace('palmN=lerp(palmN,axisY*.938f+R*roll','roll+=rollDelta*drive;\n            palmN=lerp(palmN,axisY*.938f+R*roll').replace('axisY*(-.143f+side*bank','axisY*(-.143f+handDelta*drive+side*bank').replace('.596f*drive+.53f*settle','(.596f+shaftDelta)*drive+.53f*settle').replace('R*(.12f+.041f*throttle)','R*(.12f+diveDelta*drive+.041f*throttle)')
    P('work/probe/candidate.hpp').write_text(s)
    sp.run(['clang++','-std=c++17','-O3','-Iwork/probe','-Isrc','src/hand06/candidate.cpp','-o','work/probe/gesture'],check=True)
def study(frame,args,side=0,dim=480):
    res=sp.check_output(['work/probe/gesture',str(frame),str(side)],input=''.join('%f %f %f %f\n'%tuple(x) for x in args).encode())
    q=np.frombuffer(res,'f',24)
    off=24*4
    yaw,pitch,roll=q[4:7];sy,sp0,sr=np.sin([yaw,pitch,roll]);cy,cp,cr=np.cos([yaw,pitch,roll])
    up=np.array([-sr*cy-cr*sp0*sy,cr*cp,sr*sy-cr*sp0*cy])
    images=[]
    for param in args:
        n,m=struct.unpack_from('ii',res,off);off+=8
        a=np.frombuffer(res,'f',10*n,off).reshape(n,10);off+=n*40
        t=np.frombuffer(res,'i',m*3,off).reshape(m,3);off+=12*m
        skin=a[:,8]==55
        p=a[:,:3]
        z=unit(p[skin].mean(0));x=unit(np.cross(up,z));y=unit(np.cross(z,x))
        frame=np.array([x,-y,-z]).T
        cam=p@frame
        d=cam[skin,2].mean()
        cam[:,:2]*=d/np.minimum(-.09,cam[:,2:])
        nor=a[:,3:6]@frame
        col=np.where(skin[:,None],np.array([.52,.31,.21]),np.array([.03,.057,.072]))
        pp=cam*(dim/.179)+np.array([dim*.5,dim*.5,-d*(dim/.179)])
        V=np.ascontiguousarray(np.hstack((pp,nor,col)),dtype='f')
        T=np.ascontiguousarray(t,dtype='i')
        img=np.zeros((dim,dim,3),'u1')
        look.drawlib.raster(dim,dim,len(V),V.ctypes.data,len(T),T.ctypes.data,img.ctypes.data,dim/.179)
        images.append(img)
    return images
if __name__=='__main__':
 if 'build' in sys.argv:build()
 args=list(itertools.product([0.,-.36,-.72,-1.17],[0.,.48,.9],[0.],[0.]))
 for f in [1582,4260]:
    imgs=study(f,args)
    look.save(np.vstack([np.hstack(imgs[i:i+3])for i in range(0,len(imgs),3)]),P(f'work/probe/pose{f}.jpg'),1020)
