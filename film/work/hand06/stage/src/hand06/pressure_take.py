"""Prepare the local soft-tissue corrective for the planted right fist.
Build separately to preserve the approved shot and all other GPU jobs.
"""
import sys,os,json,subprocess as sp,shutil
from pathlib import Path as P
import numpy as np
lab=P('../load').resolve()
src=lab/'src';assets=lab/'assets';work=lab/'work'
base=P.cwd()
def link(a,b):
    if b.is_symlink():
        assert a.resolve()==b.resolve();return
    assert not b.exists()
    b.symlink_to(os.path.relpath(a,b.parent))
for p in (lab,src,work,work/'refs/film_review',work/'qa',work/'studio/load',work/'raw'):
    p.mkdir(exist_ok=True,parents=True)
link(base/'assets',assets)
for directory in ('ref','hand','model'):
    link(base/'work'/directory,work/directory)
for original in (base/'src').iterdir():
    if original.name in ('flight.mm','body.hpp'):continue
    link(original,src/original.name)
for original in (base/'work').iterdir():
    if original.suffix in ('.bin','.idx','.vtx','.wav','.tsv'):link(original,work/original.name)
for k in ('actor_scan.py','actor_hands.cpp'):
    shutil.copyfile(base/'work/refs/film_review'/k,work/'refs/film_review'/k)
shutil.copyfile(base/'src/flight.mm',src/'flight.mm')
data=P('work/studio/load/lab/t6.npy')
if not data.exists()or '--bake'in sys.argv:
    from padsolve import inspect
    inspect(3050,(.08,-.445,.7,6.,1.5),(0.,0.,0.,0.),8,'t6')
corr=np.load(data)
assert np.isfinite(corr).all()and corr.shape==(13194,3)
# The central knuckle and the stationary wrist retain the master transform.
corr[np.linalg.norm(corr,axis=1)<.001]=0.
np.ascontiguousarray(corr*.001,'<f4').tofile(work/'fist.bin')
text=P('src/body.hpp').read_text()
def edit(key,after):
    global text
    assert text.count(key)==1,key
    text=text.replace(key,after)
edit('        const float lag=side>0.f?', '''        // Film-specific opposition. During load the web closes against
        // the curled index, so the distal thumb comes around it instead
        // of pivoting straight into the phalanx.
        const float thumbStart=side>0.f?window(3012.f,3025.f,3026.f,3035.f):0.f;
        const float thumbSeal=side>0.f?window(3034.f,3043.f,3224.f,3233.f):0.f;
        static const std::vector<P> pads=[](){
            std::vector<P> map(13194);
            std::ifstream input("work/fist.bin",std::ios::binary);
            input.read(reinterpret_cast<char*>(map.data()),map.size()*sizeof(P));
            if(!input || input.peek()!=EOF)throw std::runtime_error("Invalid hand pressure sample");
            return map;
        }();
        const float lag=side>0.f?''')
edit('            P p=place(x),skinNormal=place(nor);','''            if(thumbStart>0.f&&attr.thumb>.27f){
                const float w=thumbStart*sm(.27f,.88f,attr.thumb)*sm(13.f,62.f,data.rest[i].z);
                P c={-.047f,-.029f,.036f};
                x=c+rotY(rotX(x-c,-.022f*w),.071f*w)+P{0.f,0.f,.0015f*w};
                nor=norm(rotY(rotX(nor,-.022f*w),.071f*w));
            }
            if(thumbSeal>0.f)x+=pads[i]*thumbSeal;
            P p=place(x),skinNormal=place(nor);''')
edit('if(grip>0.f||catchRight>0.f||plant>0.f||brush>0.f||severe>.001f)', 'if(grip>0.f||catchRight>0.f||plant>0.f||brush>0.f||severe>.001f||thumbSeal>0.f||thumbStart>0.f)')
edit('sat(.872f*grip+.67f*catchRight+.861f*plant+.639f*brush+.955f*severe*sm(74.f,26.f,data.rest[i].z))', 'sat(.872f*grip+.67f*catchRight+.861f*plant+.639f*brush+.955f*severe*sm(74.f,26.f,data.rest[i].z)+max(thumbStart,thumbSeal)*sm(.1f,.8f,data.attributes[i].thumb))')
(src/'body.hpp').write_text(text)
for cmd in (['bash','src/build.sh'],['bash','src/hand06/touch.sh'],['clang++','-Isrc','-O3','-std=c++17','src/hand06/load.cpp','-o','work/studio/load/actor']):
    sp.run(cmd,cwd=lab,check=True)
with (work/'studio/load/motion.f32').open('wb')as fd:sp.run(['work/studio/load/actor'],cwd=lab,check=True,stdout=fd)
print('New isolated take',lab,flush=True)
