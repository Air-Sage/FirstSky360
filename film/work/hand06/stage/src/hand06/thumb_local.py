"""Isolated thumb-ray calibration on the submitted film cut."""
from pathlib import Path as P
import numpy as np,sys,subprocess as sp
d=P('work/studio/load/lab')
def xframe():
    s=P('src/body.hpp').read_text()
    s=s.replace('            P p=place(x),skinNormal=place(nor);','''            if(side>0){if(i==0){P a[4]{L,N,D,wrist};std::fwrite(a,sizeof(P),4,stdout);}std::fwrite(&x,sizeof(P),1,stdout);}
            P p=place(x),skinNormal=place(nor);''')
    (d/'body.hpp').write_text(s)
    (d/'probe.cpp').write_text('''#include "body.hpp"
int main(){std::ifstream in("work/path.bin",std::ios::binary);Actor a;
for(int j=2982*2;j<3078*2;j++){in.seekg(j*sizeof(Frame));Frame q;in.read((char*)&q,sizeof q);a.build(q);}
}
''')
    sp.run(['clang++','-O3','-std=c++17','-Isrc',d/'probe.cpp','-o',d/'probe'],check=True)
    data=sp.check_output([d/'probe'])
    shadow=np.frombuffer(data,'<f4').reshape(192,13198,3)
    np.save(d/'local.npy',shadow)
def get():
    x=np.load(d/'local.npy')
    world=np.memmap(d.parent/'motion.f32','<f4',mode='r',shape=(192,24361,3))[:,:13194]
    att=np.fromfile('assets/wardrobe/skin.bin','<f4').reshape(-1,4)
    rest=np.fromfile('assets/wardrobe/hands.bin','<f4',count=3*13194,offset=16+26384*3*4).reshape(-1,3)
    return x,world,att,rest
if __name__=='__main__':
    xframe()
    x,w,a,u=get()
    for f in [3026,3036,3050]:
        at=2*f-5964;p=x[at,4:]*1e3
        grab=a[:,2]==4
        print('f',f,'tip',p[grab& (a[:,0]>.7)].mean(0).round(1), 'zlow',p[grab].max(0).round(1),'basis',x[at,:3,1].round(2))
        for z in [45,60,78,90,100,110]:
            ids=grab&(u[:,2]>z-6)&(u[:,2]<z+6)
            if ids.any():print(z,p[ids].mean(0).round(1), (w[at,ids].mean(0)*1e3).round(1))
