"""Measurements of the actual dressed mesh, using the same units as the flight."""
import numpy as np,sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[2];os.chdir(root)
sys.path.insert(0,str(root/'src'))
from blender_capture import Capture
def measure(row):
    with Capture('work/hero') as c:
        v,tri=c.mesh(row)
        j,_=c.sample([row],[])
    # Measure in the performer's local axial frame.
    p=(v[:,:3]-j['Chest'][0])@np.c_[j['Right'][0],j['Up'][0],j['Front'][0]]
    print(row[3],j['Chest'][0].round(3),np.round(p[:,0].ptp() if hasattr(p[:,0],'ptp') else np.ptp(p[:,0]),3))
    for i,x in enumerate(np.flatnonzero(np.r_[True,np.diff(v[:,8])!=0])):
        y=np.flatnonzero(np.r_[np.diff(v[x:,8])!=0,True])[0]+x
        if y-x>17:
            pts=p[x:y+1]*1000
            print(x,y,int(v[x,8]),v[x,9].round(3),np.round(pts.min(0)).astype(int),np.round(pts.max(0)).astype(int))
    keep=(v[:,8]!=55)&(v[:,8]!=56)
    for level in [0,-.058,-.105,-.155,-.21,-.346,-.454,-.48,-.61]:
        q=p[keep&(np.abs(p[:,1]-level)<.011)]
        chest=q[np.abs(q[:,0])<.2]
        print('section',level, *(round(d,4) for d in [np.ptp(q[:,0]),np.ptp(chest[:,2])]))
    np.savez('work/hero/measure.npz',v=v,tri=tri,p=p,**j)
if __name__=='__main__':
    measure(np.fromfile('work/path.bin','<f4').reshape(-1,24)[int((float(sys.argv[1]) if len(sys.argv)>1 else 900)*2)])
