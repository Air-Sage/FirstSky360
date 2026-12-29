"""Periodic volumetric turbulence in RGBA channels for the optical-depth pass.
The RGBA channels store large cumulus cells, small curls, filtered ridges and high noise.
"""
import numpy as np,cv2
from scipy.ndimage import zoom
from pathlib import Path
import sys
def init(n=160):
    rng=np.random.default_rng(512)
    def gen(m):
        a=rng.uniform(-1,1,(m,)*3).astype('f')
        return zoom(a,n/m,mode='grid-wrap',order=2,grid_mode=True)
    a=gen(6);b=gen(12);c=gen(21);d=gen(36);e=gen(75);f=gen(136)
    cloud=a*.485+b*.308+c*.163+d*.097+e*.05+f*.029
    curl=c*.496+d*.278+e*.171+f*.079
    ridge=.81-abs(a*.72+b*.33+c*.15)-abs(d*.19+e*.16+f*.07)
    noise=gen(23)*.484+gen(48)*.295+gen(102)*.157+gen(147)*.088
    out=np.stack([.5+.62*cloud,.5+.57*curl,np.maximum(.005,ridge),.5+.62*noise],axis=3)
    print('volume',out.shape, out.mean((0,1,2)),out.std((0,1,2)),flush=True)
    np.asarray(np.clip(out*255+.5,0,255),dtype='u1').tofile('work/volume.bin')
def skies(output):
    cv2.setNumThreads(1)
    for name in ['wasteland_clouds_puresky','kloofendal_48d_partly_cloudy_puresky','qwantani_sunrise_puresky']:
        a=cv2.imread('assets/'+name+'_hdri_4k.hdr',-1)
        assert a.shape==(2048,4096,3)
        b=cv2.cvtColor(a,cv2.COLOR_BGR2RGBA)
        output.write(memoryview(b.clip(0,64512).astype('f2')).cast('B'))
def submit():
    with open('work/env.bin','wb') as t:skies(t)
    print('env ready')
if __name__=='__main__':
    if sys.argv[1:]==['--pipe']:
        skies(sys.stdout.buffer)
        sys.exit(0)
    if not Path('work/env.bin').exists():submit()
    if not Path('work/volume.bin').exists():init()
