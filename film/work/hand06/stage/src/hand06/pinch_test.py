from pinch import *
from pathlib import Path as P
import subprocess as sp,os,json
tag=sys.argv[1]
end=tuple(map(float,sys.argv[2:7]));initial=tuple(map(float,sys.argv[7:11]))
pat=d/tag
pat.mkdir(exist_ok=True)
(pat/'params.json').write_text(json.dumps(dict(end=end,initial=initial)))
# Provisional operation on the isolated test take, before applying this pose to the renderer.
data=np.memmap(d.parent/'motion.f32','<f4',mode='r',shape=(192,24361,3)).copy()
for i in range(len(data)):
    f=2982+i*.5
    if f<3012.:continue
    if os.getenv('BAKED') and f>=3035.:
        q=np.load(d/(os.environ['BAKED']+'.npy'))*sm(3035.,3043.,f)
        v=world[i]*1.e3+q@a[i,:3][:,[0,2,1]]
    else:_,v=bend(f,end,initial)
    data[i,:13194]=v*.001
data.tofile(pat/'motion.f32')
s=P('src/hand06/contact_studio.py').read_text().replace("clip=np.memmap(cache/'motion.f32'",f"clip=np.memmap(P('{pat}/motion.f32')").replace("file=root/'FirstFlight_06_Contact.blend'",f"file=P('{pat}/alt.blend')")
(pat/'blend.py').write_text(s)
s=P('src/hand06/load_test.py').read_text().replace("file=root/'FirstFlight_06_Contact.blend'",f"file=P('{pat}/alt.blend')")
(pat/'check.py').write_text(s)
