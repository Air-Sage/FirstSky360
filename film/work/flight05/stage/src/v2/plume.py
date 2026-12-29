"""Reproject a short native cloud test in an isolated Metal build. The same
world-space ray is compared either side of the moving eye, on all six faces.
Never overwrite a running renderer's shader, full film or supplied assets.
"""
from pathlib import Path
import tempfile,sys,os,json,subprocess as sp,shutil,hashlib
import cv2,numpy as np
root=Path(__file__).resolve().parents[2]
os.chdir(root);sys.path.insert(0,str(root/'src'))
from see import view
from contextlib import contextmanager
wd=root/'work/revision/plume'
wd.mkdir(exist_ok=True,parents=True)
cv2.setNumThreads(2)
@contextmanager
def build(tag):
    name=wd/(tag+'.txt')
    if not name.is_file():raise FileNotFoundError(name)
    if not Path('work/env.bin').exists():
        assert shutil.disk_usage('.').free>2000*2**20
        sp.run([sys.executable,'src/vol.py'],check=True)
    with tempfile.TemporaryDirectory(prefix='film-study-',dir=wd) as d:
        path=Path(d)
        where=path/'src';where.mkdir()
        (where/'v2').symlink_to(root/'src/v2',target_is_directory=True)
        for k in ['assets']:(path/k).symlink_to(root/k,target_is_directory=True)
        scratch=path/'work';scratch.mkdir()
        for k in ['flight','env.bin','captions.bin','volume.bin','ref','path.bin','capidx.bin','set0.vtx','set0.idx']:
            (scratch/k).symlink_to(root/'work'/k)
        programs=sorted((root/'src').glob('m_*.metal'))
        assert b''.join(p.read_bytes() for p in programs)==(root/'src/flight.metal').read_bytes()
        src=b''.join((name if p.name=='m_5vapour.metal' else p).read_bytes() for p in programs)
        (where/'flight.metal').write_bytes(src)
        print(tag,hashlib.sha256(src).hexdigest(),flush=True)
        cwd=Path.cwd()
        try:
            os.chdir(path)
            yield path
        finally:os.chdir(cwd)
def test(tag,w=1664,aa=1):
    from see import samples
    frames=list(range(3462,3545))
    pixels=[]
    with build(tag):
        for f,img in zip(frames,samples(frames,w,aa)):
            a=[view(img,336,198,x,y,97) for x,y in [(0,0),(-90,0),(90,0),(180,0),(0,90),(0,-90)]]
            pixels.append(a)
    for k in [0,1,3,4]:
        selected=[np.pad(a[k],((0,21),(0,0),(0,0))) for f,a in zip(frames,pixels) if 3470<=f<=3533 and f%2==0]
        for j,im in enumerate(selected):cv2.putText(im,f'F{3470+j*2}     Y {cv2.cvtColor(im[:140],cv2.COLOR_BGR2GRAY).mean():.1f}',(6,214),0,.41,(207,211,198),1,16)
        page=np.vstack([np.hstack(selected[i:i+4]) for i in range(0,len(selected),4)])
        cv2.imwrite(str(wd/(tag+'-'+str(k)+'.jpg')),page,[1,95])
    a=np.asarray(pixels,dtype='uint8')
    gray=np.tensordot(a[:,:,:143].astype('f'),np.array([.0722,.7152,.2126],dtype='f'),axes=([-1],[0]))
    delta=np.abs(np.diff(gray,axis=0))
    eye=gray.mean((2,3))
    matrix=[]
    for i,f in enumerate(frames[1:]):
        matrix.append([f,float(eye[i+1,0]),*delta[i].mean((1,2)).tolist(),float((delta[i,0]>28.).mean())])
    arr=np.array(matrix)
    np.savetxt(wd/(tag+'.csv'),arr,fmt='%.4f',delimiter=',',header='frame,front_Y,front_delta,left,right,rear,up,down,change28')
    sel=arr[(arr[:,0]>=3491)&(arr[:,0]<=3517)]
    print('Max mean changes at exit',sel.max(0).round(2))
    print('Peak frame per hemisphere',sel[sel[:,2:8].argmax(0),0])
    print('F   front Y    mean change     fraction >28')
    print(sel[:,[0,1,2,8]].round(3))
if __name__=='__main__':
    for name in sys.argv[1:]:test(name)

