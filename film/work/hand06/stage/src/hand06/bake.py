"""Store matching 05-format hand animation and pose-space controls for the 06 renderer."""
import sys,json,struct,hashlib,time,shutil
from rig import *
def baked(p,t):
    q=np.c_[p*.001,normals(p,t)].astype('<f4')
    assert np.isfinite(q).all() and np.min(np.linalg.norm(q[:,3:],axis=1))>.98
    return q
def studio(tag,hand,steps=24,deploy=False):
    h=hand
    home=P('work/hand')/tag
    home.mkdir(exist_ok=True)
    data=home/'hands.bin'
    t=h.t2
    a=h.rest
    with data.open('wb')as f:
        f.write(struct.pack('<4I',len(a),len(t),steps,1));t.astype('<u4').tofile(f);a.astype('<f4').tofile(f)
        for s in (0.,1.):
            for c in np.linspace(0,1,steps+1):baked(h.pose(c,s),t).tofile(f)
    np.savez(home/'skin.npz',nail=h.nail.astype('f'),blush=h.warm.astype('f'),crease=h.fold.astype('f'),digit=h.digit2.astype('i'),quads=h.q2.astype('i'))
    np.stack([h.nail,h.warm,h.digit2,h.thumb],axis=1).astype('<f4').tofile(home/'skin.bin')
    with (home/'opposition.bin').open('wb') as f:
        for c in np.linspace(0,1,steps+1):
            q=h.pose(1.,0.,thumb=c)
            baked(q,t).tofile(f)
    for src in [data,home/'skin.bin',home/'opposition.bin']:
        if deploy:
            to=P('assets/wardrobe')/src.name
            assert not to.is_symlink()
            part=to.with_suffix('.draft')
            shutil.copyfile(src,part);part.replace(to)
    print(data,len(a),len(t),steps,hashlib.sha256(data.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':studio(sys.argv[1],Hand(),steps=24,deploy='--install' in sys.argv)
