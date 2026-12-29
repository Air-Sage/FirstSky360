from trackthumb import *
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from pathlib import Path as P
import sys
ts=np.arange(2982,3078,.5)
goal=np.array([
[2994,126,81],[2998,123,115],[3002,124,154],[3005,128,184],[3010,138,254],[3013,146,289],[3017,146,327],
[3020,150,346],[3022,164,363],[3026,178,383],[3029,181,386],[3032,185,389],[3035,198,392],
[3038,210,397],[3040,220,398],[3043,241,393]])
centre=np.array([-35.,-14.,22.])
weights=sm(.22,.92,att[:,3])*sm(8.,60.,u[:,2])
def pose(i,w,which):
    p=a[i,4:][which].astype('d')*1.e3
    return p,Rotation.from_rotvec(w).apply(p-centre)+centre
def aim(i,w):
    p,q=pose(i,w,ids)
    v=(q-p).mean(0)
    M=a[i,:3][:,[0,2,1]]
    new=v@M+b[i,vtip].mean(0)*1.e3
    return proj(new[None,:]*1.e-3,K[i])[0],new[2]
def optimum():
    keys=[];prior=np.zeros(3)
    for f,x,y in goal:
        i=2*int(f)-5964
        def err(w):
            xy,z=aim(i,w);return np.r_[xy-[x,y],w*24,(w-prior)*18,min(z-13.,0)*4]
        sol=least_squares(err,prior,bounds=(-.61,.61))
        prior=sol.x;keys.append([f,*prior])
        print(f,np.round(prior,3),np.round(aim(i,prior)[0],1),np.round(aim(i,prior)[1],1))
    np.savetxt(root/'thumb.txt',keys)
def bank(rate=1):
    data=np.loadtxt(root/'thumb.txt')
    curve=PchipInterpolator(data[:,0],data[:,1:],axis=0)(ts.clip(goal[0,0],goal[-1,0]))
    q=gaussian_filter1d(curve,2.5,axis=0)*sm(2984,3002,ts[:,None])*sm(3043,3037,ts[:,None])
    q=q/(1+(np.linalg.norm(q,axis=1,keepdims=True)/.144)**3)**(1./3)
    return q*rate
def apply(i,w):
    p,q=pose(i,w,slice(None))
    corrected=(q-p)*weights[:,None]
    return p+corrected,corrected
def test(rate):
    from padsolve import s,stats,h,normals
    best=bank(rate)
    for f in (2990,2994,2998,3001,3005,3008,3010,3013,3016,3018,3020,3022,3025,3026,3029,3032,3034,3035,3037,3039,3041):
        i=2*f-5964
        p,d=apply(i,best[i]);over=s.check(p)
        ds=cKDTree(p[att[:,2]==0]).query(p[att[:,2]==4])[0]
        print(f,'over',len(over[0]),'gap',round(ds.min(),2),'delta',round(np.linalg.norm(d,axis=1).max(),1),stats(p-d,p),flush=True)
if __name__=='__main__':
    if 'fit'in sys.argv:optimum()
    else:test(float(sys.argv[1]))
