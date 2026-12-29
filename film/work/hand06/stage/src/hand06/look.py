"""Turntable diagnostic rasterizer for the deformed mesh, in actor coordinates."""
import numpy as np,sys,ctypes as ct,subprocess as sp
from rig import Hand,unit,tri,normals,sm,ga
from pathlib import Path as P
root=P('work/measure')
drawlib=ct.CDLL('work/hand/look.dylib')
drawlib.raster.argtypes=[ct.c_int,ct.c_int,ct.c_int,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_float]
drawlib.raster.restype=None
def colors(h,shade='white'):
    if shade=='white':return np.array([.43,.431,.476])*(1-h.nail[:,None]*.165)
    col=(np.array([.512,.253,.157])*(1-h.warm[:,None]*[-.05,.21,.17]))
    col+=h.nail[:,None]*np.array([.065,.11,.10])
    return col
def render(p,t,N,col,eye,up=(0,0,1),dim=460,scale=None):
    v=unit(np.array(eye));r=unit(np.cross(v,up));y=np.cross(r,v)
    frame=np.stack([r,-y,v],1)
    xyz=p@frame
    hi,lo=xyz.max(0),xyz.min(0)
    size=scale or max((hi-lo)[:2])*1.09
    pp=(xyz-(lo+hi)*.5)*(dim/size)+np.array([dim*.5,dim*.5,0.])
    vertices=np.ascontiguousarray(np.hstack((pp,N@frame,col)),dtype='f')
    T=np.ascontiguousarray(t,dtype='i')
    pixels=np.zeros((dim,dim,3),'u1')
    drawlib.raster(dim,dim,len(p),vertices.ctypes.data,len(T),T.ctypes.data,pixels.ctypes.data,dim/size)
    return pixels
def save(buf,path,w=0):
    height,width=buf.shape[:2]
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-i','-']
    if w:cmd+=['-vf',f'scale={w}:-2:flags=lanczos']
    sp.run(cmd+['-q:v','2','-frames:v','1','-update','1',str(path)],input=buf.tobytes(),check=True)
def inspect(h,p,shade='warm',n=430,front=False,col=None):
    if col is None:col=colors(h,shade)
    views=[((.18,1,.06),(0,0,1)),((0,-1,.03),(0,0,1)),((-1.,-.14,-.17),(0,0,1)),((-.08,.15,1),(0,1,0)),((-.53,.84,-1.16),(0,1,0)),((.66,-.64,.85),(0,1,0))]
    t=h.t2;N=normals(p,t)
    row=[render(p,t,N,col,*e,dim=n) for e in views]
    return np.vstack((np.hstack(row[:3]),np.hstack(row[3:])))
if __name__=='__main__':
    h=Hand()
    for c in [0,.5,.8,1]:
        v=h.pose(c,0)
        save(inspect(h,v,n=740),root/f'first{round(c*100)}.jpg',1260)
