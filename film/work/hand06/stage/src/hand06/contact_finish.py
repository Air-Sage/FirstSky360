"""Replace only the previously approved contact study with the verified
off-axis variant. Preserve the standing-hand project and the prior study."""
import json,os
from pathlib import Path as P
from finish_studio import dest,digest
import pressure
import numpy as np
p=pressure.load/'work'
a=json.loads((p/'qa/contact_blend.json').read_text())
assert a['samples']==192 and a['max_mesh_error_mm']<.001
assert max(abs(c)for rec in a['bounds'].values()for c in rec)<.90
for name,num in [('tested',1042),('full_pivot',19524)]:
    pose=json.loads((p/'refs/film_review'/(name+'.json')).read_text())
    assert not pose['hits'] and pose['hands_checked']==num
    for k,v in pose['sha256'].items():assert digest(p.parent/k)==v,k
motion=np.loadtxt(p/'qa/contact_live.tsv')
assert motion[motion[:,2]>0,0].min()==3026 and motion[motion[:,0]==3026,1][0]==.087
track=motion[(motion[:,0]>=3026)&(motion[:,0]<=3225),1]
assert track.min()>-.88 and track.max()<.09
asset=p/'studio'/a['name']
assert digest(asset)==a['sha256']
prev=P('../load/work')
old=json.loads((prev/'qa/contact_blend.json').read_text())
oldasset=prev/'studio'/a['name']
prior=dest/a['name']
assert prior.is_file() and not prior.is_symlink()
assert digest(oldasset)==old['sha256'] and digest(prior) in (old['sha256'],a['sha256'])
if not prior.samefile(asset):
    assert prior.samefile(oldasset)
    tmp=dest/('.'+a['name']+'.pending')
    os.link(asset,tmp);tmp.replace(prior)
v=pressure.freeze(True);assert pressure.check()==v
file=p.parent/'FROZEN'
if not file.exists():file.write_text(v+'\n')
assert file.read_text().strip()==v
print('Approved',v,prior,'contacts',motion[12:47:4,2],flush=True)
