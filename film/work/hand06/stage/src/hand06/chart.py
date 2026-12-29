"""Extract a local hand basis from the trial only, before transforming vertices."""
from pathlib import Path as P
import numpy as np,subprocess as sp,sys
def local():
    d=P('../pivot/work/qa').resolve()
    s=P('../pivot/src/body.hpp').read_text().replace('            P p=place(x),skinNormal=place(nor);','''            if(side>0){if(i==0){P mat[4]{L,N,D,wrist};std::fwrite(mat,sizeof(P),4,stdout);}std::fwrite(&x,sizeof(P),1,stdout);}
            P p=place(x),skinNormal=place(nor);''')
    (d/'body.hpp').write_text(s)
    original=P('work/studio/load/lab/probe.cpp').read_text()
    (d/'probe.cpp').write_text(original)
    sp.run(['clang++','-O3','-std=c++17','-Isrc',d/'probe.cpp','-o',d/'probe'],cwd='../pivot',check=True)
    buf=sp.check_output([d/'probe'],cwd='../pivot')
    a=np.frombuffer(buf,'<f4').reshape(192,13198,3)
    np.save(d/'local.npy',a)
if __name__=='__main__':local()
