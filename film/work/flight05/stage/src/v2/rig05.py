import sys,subprocess as s,numpy as np,json
from pathlib import Path as P
sys.path.insert(0,'src')
import blender_capture as bc
q=np.fromfile('work/path.bin','f').reshape(-1,24)[4684*2:]
root=P('work/roll05')
j=bc.sample(q,root/'cap')
a=np.column_stack((q[:,3], -np.degrees(q[:,6]),-np.degrees(q[:,23]),j['Front'][:,1],j['Right'][:,1],j['Up'][:,1],j['CapeMid.C'][:,1]-j['Chest'][:,1]))
print('Frame    eye roll   spin    front.y   right.y   up.y  cape relative to chest')
for k in (4684,4686,4698,4719,4754,4789,4818,4847,4852,4865,4879,4880):
 print(a[2*(k-4684)].round(4))
s.run(['clang++','-std=c++17','-O3','-Isrc','src/v2/body04.cpp','-o',str(root/'shell')],check=True)
out=s.check_output([str(root/'shell')],input=q.tobytes())
(root/'body.csv').write_bytes(out)
b=np.genfromtxt(root/'body.csv',delimiter=',',names=True)
stat={x:float(b[x].min()) for x in ['nearest','minHand','minCape','minBoot']}
print('Clearance',stat)
angle=np.hstack([np.arccos(np.clip((np.float64(j[x][1:])*j[x][:-1]).sum(axis=1),-1,1)) for x in ['Front','Right','Up']])
err=np.max(np.degrees(angle))
print('Largest step across pose bones',err)
report=dict(keys=['frame','eye roll','axial','frontY','rightY','upY','capeY'],samples=a.tolist(),maxstep=err,clearance=stat)
(root/'rigcheck.json').write_text(json.dumps(report,indent=1))
assert np.all(np.isfinite(a)) and a[-1,3]>.94 and a[-1,6]<0 and b['nearest'].min()>.04
assert a[2*(4719-4684),3]<-.82 and abs(a[2*(4789-4684),3])<.08
