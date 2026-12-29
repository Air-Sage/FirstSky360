"""Three fresh independent ray traces of the screenshot position at identical resolution."""
from pathlib import Path as P
from sky_probe import put
import numpy as np,cv2,subprocess as sp,sys,json,os
root=P('work/cloud/exact')
root.mkdir(exist_ok=True)
frame=3164
prod=P('src/flight.metal').read_text()
old=P('../../flight05/stage/src/flight.metal').read_text()
ref=prod.replace('B=8.0f, A=.046f','B=1.8f, A=.002f').replace('i<1600;i++','i<7700;i++').replace('phase+cell*.38196601125f','phase+cell*.75487767f')
assert prod!=old and ref!=prod
width=4096
for k,code in [('old',old),('new',prod),('fine',ref)]:
    folder=root/k
    (folder/'src').mkdir(exist_ok=True,parents=True)
    (folder/'src/flight.metal').write_text(code)
    if not (folder/f'{frame}.png').exists():
        links=[]
        try:
            for name in ('assets','work'):
                link=folder/name
                if not link.exists():
                    link.symlink_to(P(name).resolve())
                    links.append(link)
            data=sp.check_output(['work/flight',str(width),str(frame),'1','4','1'],cwd=folder)
        finally:
            for link in links:link.unlink()
        put(frame,data,folder,width,width//2,[('',0,0)])
def light(k):
    pic=cv2.imread(str(root/k/f'{frame}.png'),0)
    return pic[310:500,396:846].astype('f')
out=dict(frame=1582,time=3164*1001/48000,roi=[396,310,846,500])
for tag in ('old','new'):
    error=light(tag)-light('fine')
    out[tag]=dict(mae=float(np.mean(abs(error))),p99=float(np.percentile(abs(error),99)))
out['ratio']=out['new']['mae']/out['old']['mae']
print(out)
assert out['ratio']<.25
(root/'match.json').write_text(json.dumps(out,indent=2))
