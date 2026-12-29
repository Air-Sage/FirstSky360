"""Validate the brief screener's projection times against the long release."""
from pathlib import Path as P
from cloud_target import dest as cloud_release
import json,subprocess as sp, cv2,numpy as np
d=P('work/highlights05')
dst=cloud_release
starts=[1248,1269,1296,1321,1349,1378,1424,1462,1471,3889,3928,3997,4049,4290,4333,4373,4434,4481,4559,4589,4638,4690,4719,4759,4818,4854,4880]
info=json.loads((d/'reel.json').read_text())
table=[i for l,r in info['ranges']for i in range(l,r)]
assert len(table)==928
idx=[table.index(i)*2 for i in starts]
def frames(p,which):
    expr='+'.join('eq(n,%d)'%f for f in which)
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','5','-i',str(p),'-map','0:v','-an','-filter_threads','3','-vf',f"select='{expr}',scale=448:252:flags=area:in_color_matrix=bt709,format=bgr24",'-fps_mode','passthrough','-f','rawvideo','pipe:1']
    m=sp.check_output(cmd)
    return np.frombuffer(m,np.uint8).reshape(len(starts),252,448,3)
p=dst/'39秒动作试看/FirstFlight_05_Highlights_48fps_1080p.mp4'
v=frames(p,idx)
u=frames(dst/'FirstFlight_05_PICO_Preview_1080p.mp4',starts)
diff=np.abs(u[:,31:].astype('f')-v[:,31:])
err=diff.mean(axis=(1,2,3))
print('27 headset views, difference percentiles',np.percentile(err,[0,50,95,100]),'at worst',starts[np.argmax(err)],flush=True)
assert np.max(err)<10 and np.median(err)<3
view=v[[starts.index(f)for f in [1296,1349,1424,3889,3997,4333,4481,4559,4690,4719,4759,4880]]]
sheet=np.vstack([np.hstack(view[0:3]),np.hstack(view[3:6]),np.hstack(view[6:9]),np.hstack(view[9:12])])
assert cv2.imwrite(str(d/'sheet.jpg'),cv2.resize(sheet,(1008,756),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,93])
(d/'paired.json').write_text(json.dumps(dict(source=starts,selected=idx,mean_error=err.round(4).tolist()),indent=1))
