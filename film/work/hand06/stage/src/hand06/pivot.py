"""Try an off-axis landing with a rolling contact, using the film's own
surface heights. Free groups and the original press rig remain read-only."""
from pathlib import Path as P
import os,sys,subprocess as sp,shutil,json,numpy as np
base=P.cwd()
parent=P('../load').resolve()
lab=P('../pivot').resolve()
work=lab/'work';src=lab/'src';original=(parent/'src/body.hpp').read_text()
def link(a,b):
    if b.is_symlink():
        assert a.resolve()==b.resolve();return
    assert not b.exists()
    b.symlink_to(os.path.relpath(a,b.parent))
def init():
    assert not (lab/'FROZEN').exists()
    for p in [lab,src,work,work/'refs/film_review',work/'qa',work/'studio/load',work/'raw'] :p.mkdir(exist_ok=True,parents=True)
    link(base/'assets',lab/'assets')
    for name in ('ref','hand','model'):link(base/'work'/name,work/name)
    link(base/'work/studio/FirstFlight_06_Hand.blend',work/'studio/FirstFlight_06_Hand.blend')
    for p in (base/'src').iterdir():
        if p.name not in ('flight.mm','body.hpp'):link(p,src/p.name)
    for p in (parent/'work').iterdir():
        if p.suffix in ('.bin','.idx','.vtx','.wav','.tsv'):link(p,work/p.name)
    for f in ('actor_scan.py','actor_hands.cpp'):
        shutil.copyfile(parent/'work/refs/film_review'/f,work/'refs/film_review'/f)
    shutil.copyfile(base/'src/flight.mm',src/'flight.mm')
def replace(s,k,w):
    assert s.count(k)==1,k
    return s.replace(k,w)
def compile(srcfile,dest,opt='-O3'):
    sp.run(['clang++','-std=c++17',opt,'-Isrc',srcfile,'-o',dest],cwd=lab,check=True)
def measure(srcdata,outname):
    srcdata=replace(srcdata,'        if(plant>0.f){','        if(false){')
    (src/'body.hpp').write_text(srcdata)
    compile('src/hand06/contact.cpp','work/qa/unloaded')
    dat=sp.check_output(['work/qa/unloaded','3012','3044','1'],cwd=lab)
    (work/'qa'/outname).write_bytes(dat)
    return np.loadtxt(work/'qa'/outname)
def design(angle,axis):
    # The camera looks at the side of the descending fist. Pivot the right
    # wrist and its entire local frame around the two central metacarpals.
    insert="""                // The knuckles roll into the support from the outer edge.
                float banking=window(3012.f,3024.f,3026.f,3042.f);
                const P across=localAxis({cosf(PIVAX),0.f,sinf(PIVAX)});
                auto rock=[&](P vec){
                    const float a=PIVANGLE*banking;
                    float u=dot(vec,across),v=vec.y;
                    return vec+across*(u*(cosf(a)-1.f)-v*sinf(a))
                              +axisY*(u*sinf(a)+v*(cosf(a)-1.f));
                };
                if(banking>0.f){
                    const P fulcrum=across*(-.037f)-axisY*.089f;
                    wrist+=fulcrum-rock(fulcrum);
                    //PIVHEIGHT
                    descent=norm(rock(descent));palmN=norm(rock(palmN));
                }
"""
    insert=insert.replace('PIVAX',f'{axis:.8f}f').replace('PIVANGLE',f'{angle:.8f}f')
    tag='                handD=lerp(handD,descent,kneel);'
    return replace(original,tag,insert+tag)
def profile(new,adjust):
    mid=adjust[1:60]
    pts=','.join(f'{x*.001:.9f}f' for x in [0.,*mid,0.])
    curve='''// Match the compliant surface before compression at 48 Hz.
                    static constexpr float height[] = {PTS};
                    float k=std::clamp((f-3012.f)*2.f,0.f,60.f);
                    int i=min(59,int(k));
                    wrist.y+=lerp(height[i],height[i+1],k-i);'''.replace('PTS',pts)
    return replace(new,'//PIVHEIGHT',curve)
def trial(angle=.355,axis=.638):
    init()
    if not (work/'qa/base.tsv').exists():old=measure(original,'base.tsv')
    else:old=np.loadtxt(work/'qa/base.tsv')
    s=design(angle,axis);t=measure(s,'test.tsv')
    k=old[:,0]
    adjust=(old[:,1]-t[:,1])*np.clip((k-3015)/8.,0,1)
    measured=s
    for num in range(2):
        measured=profile(s,adjust);current=measure(measured,'fixed.tsv')
        adjust+=np.where(k>=3023.,old[:,1]-current[:,1],0.)
    print('frame, base, trial, matched, offset')
    print(np.round(np.c_[k,old[:,1],t[:,1],current[:,1],adjust][::4],3))
    (src/'body.hpp').write_text(profile(s,adjust))
    compile('src/hand06/load.cpp','work/studio/load/actor')
    with (work/'studio/load/motion.f32').open('wb')as f:sp.run(['work/studio/load/actor'],stdout=f,cwd=lab,check=True)
    sp.run(['bash','src/hand06/touch.sh'],cwd=lab,check=True)
if __name__=='__main__':trial(*map(float,sys.argv[1:]))
