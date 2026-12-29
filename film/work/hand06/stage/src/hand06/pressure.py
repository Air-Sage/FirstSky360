"""Manifest and bindings for the standing and kneeling versions of the same rig."""
from pathlib import Path as P
import json,hashlib,subprocess as sp
load=P('../pivot').resolve()
manifest=P('work/locked/pivot.sha256')
def variant(a,b):return bool(a<3233 and b>2984)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def freeze(full=False):
    qa=load/'work/refs/film_review'
    t=json.loads((qa/('full_pivot.json' if full else 'tested.json')).read_text())
    assert not t['hits'] and t['hands_checked']==(19524 if full else 1042)
    assert t['frames']==[i*.5 for i in (range(9762) if full else range(5960,6481))]
    for k,v in t['sha256'].items():assert digest(load/k)==v,k
    import numpy as np
    motion=np.loadtxt(load/'work/qa/contact_live.tsv')
    assert motion[motion[:,2]>0,0].min()==3026
    assert motion[motion[:,0]==3026,1][0]==.087
    track=motion[(motion[:,0]>=3026)&(motion[:,0]<=3225),1]
    assert len(track)==399 and track.min()>-.88 and track.max()<.09
    for name in ('src/flight.mm','src/flight.metal','work/path.bin','work/volume.bin','work/captions.bin','work/capidx.bin','work/sound_master.wav'):
        assert (load/name).samefile(name) or digest(load/name)==digest(P(name)),name
    contact=json.loads((load/'work/qa/contact_blend.json').read_text())
    assert contact['max_mesh_error_mm']<.001 and contact['samples']==192
    assert contact['sha256']==digest(P('../../../delivery/06_手部重制')/contact['name'])
    keys=['src/body.hpp','src/flight.mm','work/flight','work/fist.bin','work/studio/load/motion.f32','work/qa/contact_blend.json','work/qa/contact_live.tsv']
    assert (load/'work/fist.bin').stat().st_size==13194*12
    lines=''.join(f'{digest(load/k)}  ../pivot/{k}\n' for k in keys)
    if not manifest.exists():manifest.write_text(lines)
    assert lines==manifest.read_text()
    return digest(manifest)
def check():
    for key in ('ref/0.jpg','ref/1070.jpg','hand','model'):
        assert (load/'work'/key).samefile(P('work')/key),key
    sp.run(['shasum','-a','256','-c',manifest],check=True,stdout=sp.DEVNULL)
    return digest(manifest)
def tag(parent):
    v=check()
    return hashlib.sha256((parent+v).encode()).hexdigest()
