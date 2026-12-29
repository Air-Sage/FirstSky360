"""Reproject the actual 3D hand into a local viewport. Angle and field of view
are derived from the final mesh and film camera before ray projection."""
from pathlib import Path as P
import numpy as np, subprocess as sp, json
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
from scipy.interpolate import PchipInterpolator
from produce import hero
BASE=P('work/reel')
path=np.fromfile('work/path.bin','<f4').reshape(-1,24)
hd=np.loadtxt('work/mirror04/head.tsv')
gaze=PchipInterpolator(hd[:,0],hd[:,1:],axis=0)
def to_eye(points,frame):
    q=path[frame]
    Y,Pch,R=q[4:7]
    sy,sp0,sr=np.sin([Y,Pch,R]);cy,cp,cr=np.cos([Y,Pch,R])
    x,y,z=(points-q[None,:3]).T
    x,z=cy*x-sy*z,cy*z+sy*x
    y,z=cp*y-sp0*z,cp*z+sp0*y
    x,y=cr*x+sr*y,cr*y-sr*x
    v=np.stack((x,y,z),-1)
    return v/np.linalg.norm(v,axis=1,keepdims=True)
def centre(points):
    p=np.mean(points,axis=1)
    return np.stack([np.unwrap(np.arctan2(p[:,0],p[:,2])),np.arctan2(p[:,1],np.hypot(p[:,0],p[:,2]))],1)
def limits(v,angles):
    Y,Pch=angles.T
    sy,sp0=np.sin([Y[:,None],Pch[:,None]]);cy,cp=np.cos([Y[:,None],Pch[:,None]])
    x,y,z=np.moveaxis(v,-1,0)
    x,z=cy*x-sy*z,cy*z+sy*x
    y,z=cp*y-sp0*z,cp*z+sp0*y
    assert z.min()>0
    e=np.stack([x/z,y/z],-1)
    return e.min(axis=1),e.max(axis=1)
def fit(name,indices,proc):
    p=[]
    for f in indices:
        raw=proc.stdout.read(2*13194*3*8)
        hands=np.frombuffer(raw,'<f8').reshape(2,-1,3)
        p.append(to_eye(hands[1],f))
    v=np.stack(p);ang=centre(v)
    for j in range(4):
        lo,hi=limits(v,ang)
        delta=np.arctan((lo+hi)*.5)
        delta[:,0]/=np.maximum(.3,np.cos(ang[:,1]))
        ang+=.8*delta
    vel=np.abs(np.diff(ang,axis=0))
    blur=4
    ang=gaussian_filter1d(ang,blur,axis=0,mode='nearest')
    lo,hi=limits(v,ang)
    w=np.maximum(abs(lo),abs(hi))*[1.,904/1152]
    tan=np.max(w*[1/.775,1/.478],axis=-1)
    # Recalculate in the 1152 x 904 flat right-hand detail. Keep 12% of each edge clear.
    tan=np.max(np.maximum(abs(lo),abs(hi))*[1.,1152/904],axis=-1)/.769
    env=maximum_filter1d(tan,size=41)
    sm=gaussian_filter1d(env,20,mode='nearest')
    # The camera zoom follows only a sustained change in distance.
    lens=np.maximum(gaussian_filter1d(sm,15,mode='nearest'),tan*.929)
    lens=np.maximum(lens,np.tan(np.deg2rad(27/2)))
    limit=np.maximum(abs(lo),abs(hi))*[1.,1152/904]/lens[:,None]
    assert limit.max()<.88
    field=np.rad2deg(2*np.arctan(lens))
    print(name,'y/p',np.round(np.rad2deg(ang.min(0)),2),np.round(np.rad2deg(ang.max(0)),2),'field',field.min().round(2),field.max().round(2),'delta max °',np.round(np.rad2deg(vel.max(axis=0)),2),'bounds',round(float(limit.max()),3),flush=True)
    return np.column_stack([indices/2,np.rad2deg(ang),lens/576.,gaze(indices/2),field,limit])
if __name__=='__main__':
    ranges={'first':(912,960),'up':(2118,2166),'down':(3078,3126),'roll':(4686,4790),'end':(4790,4881)};frames=[np.arange(a*2,b*2)for a,b in ranges.values()]
    outpath=BASE/'study.tsv'
    with sp.Popen(['work/refs/film_review/actor_hands',*map(str,np.concatenate(frames)/2)],stdout=sp.PIPE)as proc:
        cam=np.vstack([fit(k,f,proc) for k,f in zip(ranges,frames)])
        assert proc.wait()==0
    assert np.isfinite(cam).all() 
    np.savetxt(outpath,cam,delimiter='\t',fmt='%.9f')
