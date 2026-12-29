"""Compare full-fist apertures in small binary silhouettes. No colour rendering."""
from build import read,sample,HERE
from pathlib import Path
import ctypes, numpy as np, cv2, subprocess as sp, tempfile, json, os, argparse
# Presets, the seven angles used for shape review, and the thumb-side arc.
VIEWS=[[-23,44],[-180,0],[0,0],[-58,-12],[-74,12],[-67,32],[-59,38],[-27,51],[-74,38],[-85,15],[-90,-10],[-90,0],[-90,10],[-90,20],[-90,30],[-95,20],[-100,20],[-108,20]]
def gaps(lib,file):
    tri,_,bank=read(file)
    xyz=sample(bank,.54,True)[-1,:,:3]
    pts=xyz.astype(np.float64)-[-5,-16,42]
    areas=[];total=[]
    W=960
    mask=np.zeros((W,W),'f')
    for yaw,elev in VIEWS:
        a,b=np.radians([yaw,elev])
        x=np.array([np.cos(a),-np.sin(a),0.]);d=np.array([np.sin(a),np.cos(a),0.])
        f=d*np.cos(b)+[0.,0.,np.sin(b)];u=-d*np.sin(b)+[0.,0.,np.cos(b)]
        q=pts @ np.stack((x,u,f)).T
        q[:,:2]=W*.5+(q[:,:2]*4.)/(1.-q[:,2:]/(97*3.85))
        q[:,2]=1.
        pix=np.ascontiguousarray(q,'f')
        lib.mark(len(tri),W,pix.ctypes.data,tri.ctypes.data,mask.ctypes.data)
        assert np.max(mask[0,:])==np.max(mask[-1,:])==np.max(mask[:,0])==np.max(mask[:,-1])==0
        count,labels,stats,_=cv2.connectedComponentsWithStats((mask<.5).astype('uint8'),connectivity=8)
        holes=np.delete(stats[:,4],[0,labels[0,0]])
        holes=holes[holes>=8]
        areas.append(int(np.max(holes)) if len(holes) else 0)
        total.append(int(np.sum(holes)))
    return {'largest':areas,'sum':total}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('files',type=Path,nargs='+')
    args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='.gap-test-',dir=HERE) as short:
        tmp=Path(short)
        (tmp/'main.cpp').write_text('''#include "ambient.cpp"
extern "C" void mark(int M,int W,const Vec* p,const Face* f,float* out){
    std::fill(out,out+W*W,0.f);
    for(int j=0;j<M;j++)triangle(p[f[j].a],p[f[j].b],p[f[j].c],out,W);
}''')
        sp.run(['clang++','-O3','-std=c++17','-dynamiclib','-I',str(HERE),'main.cpp','-o','a.so'],cwd=tmp,check=True,env=dict(os.environ,TMPDIR=str(tmp),CLANG_MODULE_CACHE_PATH=str(tmp/'modules')))
        lib=ctypes.CDLL(str(tmp/'a.so'));lib.mark.restype=None;lib.mark.argtypes=[ctypes.c_int]*2+[ctypes.c_void_p]*3
        series={str(path):gaps(lib,path) for path in args.files}
        print('camera, largest and total enclosed background pixels, 960x960 perspective sample')
        for i,view in enumerate(VIEWS):
            print('%4d %3d  '%tuple(view),'  '.join('%5d %5d'%(v['largest'][i],v['sum'][i]) for v in series.values()))
        print('sum   ', '  '.join('%5d %5d'%(sum(v['largest']),sum(v['sum'])) for v in series.values()))
        (HERE/'gaps.json').write_text(json.dumps({'views':VIEWS,'series':series},indent=2))
if __name__=='__main__':main()
