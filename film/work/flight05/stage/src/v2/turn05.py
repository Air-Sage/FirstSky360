"""Calibrate roll from the photographed limb, complete the manoeuvre from
within the pilot's frame, and retain the original 48 kHz sample clock."""
import numpy as np,json
from pathlib import Path as P
from scipy.interpolate import CubicHermiteSpline
d=P('work/roll05')
data=json.loads((d/'measured.json').read_text())
base=np.fromfile('work/base04.bin','<f4').reshape(-1,24)
q=base.copy()
f=q[:,3].astype('d')
roll=-np.rad2deg(q[:,6].astype('d'))
spin=roll.copy()
a=data['at4719'];m=data['slope']
j=4686
k=4847
sel=f>=j
assert np.all(q[sel,23]==0.)
deg0=roll[j*2];v0=(roll[j*2+1]-roll[j*2-1])
# Fit the middle 129 original frames. Use a C1 handoff in the cloud exit
# and a velocity-matched final roll as the external camera moves behind.
finish=4879.5
s=CubicHermiteSpline([j,4719.,k,finish],[deg0,a,a+(k-4719)*m,180.],[v0,m,m,0.])
spin[sel]=s(f[sel].clip(j,finish))
assert np.min(np.diff(spin[2*4690:]))>-1.e-4
assert np.max(np.abs(np.diff(spin[2*j:])))*48000/1001<37.
residual=(1.-np.clip((f-4704.)/149.,0.,1.))
residual=residual*residual*(3-2*residual)
q[sel,6]=-np.deg2rad(spin[sel])
# Column 23 carries signed longitudinal rotation. Body-internal small bank
# survives at the beginning and damps to zero throughout this climb.
q[sel,23]=q[sel,6]-base[sel,6]*residual[sel]
assert np.array_equal(q[:2*j],base[:2*j])
assert np.array_equal(np.delete(q,[6,23],axis=1),np.delete(base,[6,23],axis=1))
speeds=np.gradient(spin)*48000/1001
assert abs(spin[-1]-180)<1e-3 and abs(spin[-2]-180)<.05
turnStart=next(i for i in range(j*2,len(q)) if spin[i]>=90)/2
print('native',len(q),'side on',turnStart,'peak degrees/s',np.max(speeds[2*j:]))
print('samples',[(i,round(float(spin[2*i]),3)) for i in [4686,4690,4700,4719,4740,4789,4819,4847,4852,4864,4879,4880]])
q.tofile('work/path.bin')
(d/'spin.json').write_text(json.dumps(dict(start=j,measured=[4719,k],side=turnStart,final=180,slope=m,peak=max(speeds[2*j:]),angle=spin[2*j:].tolist()),indent=1))
