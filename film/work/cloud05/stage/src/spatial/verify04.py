"""Verify offline releases against source coordinates, geometry and media.
Run from the staging root. This reads the released HTML, never the renderer.
"""
import os,mmap,base64,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from reflight import path04,terrain,array,cache,R,FPS,root
import embedded_source
os.chdir(root)
out=root/'work/orbits'
payload=(out/'data.js').read_bytes()
assert payload.startswith(b'window.FlightData=') and payload.endswith(b';')
D=json.loads(payload.partition(b'=')[2][:-1])
report={'edition':D['release'],'files':{},'clocks':{},'leaps':[],'origin':{},'impact':{},'globe':{}}
def digest(path):
 with Path(path).open('rb') as f:
  m=hashlib.sha256()
  for part in iter(lambda:f.read(1<<20),b''):m.update(part)
 return m.hexdigest()
def release(name):
 file=out/name
 with file.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rev=m.find(b'<meta name="flight-revision" content="')
  assert rev>=0
  rev=m[rev:rev+90].split(b'"')[3].decode()
  assert m.find(payload)>0 and m.find(b'FirstFlight_Review.html')<0
  assert m.find(b'FirstFlight_05_Review.html')>0
  marker=b'<script type="application/octet-stream" id="embeddedMovie">'
  i=m.find(marker)+len(marker);end=m.find(b'</script>',i)
  assert i>len(marker)-1 and end>=i
  content=m[i:end]
  if name=='embed.html':assert not content
  else:
   movie=base64.b64decode(content,validate=True)
   assert movie==embedded_source.embedded('big.mp4')
   probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,duration,r_frame_rate,nb_frames,channels:stream_tags=language','-of','json','pipe:0'],input=movie,capture_output=True,check=True)
   report['media']=json.loads(probe.stdout)['streams']
   v,a=report['media']
   assert int(v['nb_frames'])==4881 and v['r_frame_rate']=='24000/1001' and a['tags']['language']=='eng'
   del movie,content
 report['files'][name]={'revision':rev,'bytes':file.stat().st_size,'sha256':digest(file)}
 return rev
assert release('embed.html')==release('FirstFlight_05_Trajectory.html')
assert D['score']==json.loads(Path('work/score04.json').read_text())
for p,sha in D['poseSHA'].items():assert digest(p)==sha,(p,sha)
report['sources']=D['poseSHA']|{p:digest(p)for p in ['work/score04.json','work/valley04.npz']}
native=path04()
q=array(D['keys']).reshape(-1,24);extended=array(D['inset']).reshape(-1,24)
assert np.array_equal(q,native[::2])
assert np.array_equal(q[:1952],extended[:1952])
assert np.array_equal(q[2016:],extended[2016+96:])
assert np.all(np.diff(extended[:,3])>0)
assert len(D['stages'])==31 and len(D['score']['groups'])==46
report['clocks']={'nativeFrames':len(q),'expandedFrames':len(extended),'halfFrameSamples':len(native),'stages':len(D['stages']),'shots':len(D['score']['groups']),'nativeSeconds':len(q)/FPS}
S=D['sets'][0]
x,z,H=array(S['x']),array(S['z']),array(S['h'])
H=H.reshape(len(z),len(x))
grid=terrain()
assert np.array_equal(H,grid((z[:,None],x[None,:])).astype('f'))
run=native[1264*2:1470*2+1]
xz=run[:,[2,0]]
clear=run[:,1]-grid(xz)
assert clear.min()>.8
assert np.array_equal(clear[::2].astype('f'),array(D['jumps']['heights']))
# The viewer draws two triangles per cell. Test both the physical height
# field and its actual reduced visual tessellation along all 413 samples.
i,j=np.searchsorted(x,xz[:,1])-1,np.searchsorted(z,xz[:,0])-1
u=(xz[:,1]-x[i])/(x[i+1]-x[i])
v=(xz[:,0]-z[j])/(z[j+1]-z[j])
tri=np.where(u+v<=1,H[j,i]*(1-u-v)+u*H[j,i+1]+v*H[j+1,i],
             H[j+1,i+1]*(u+v-1)+(1-u)*H[j+1,i]+(1-v)*H[j,i+1])
actual=grid(xz)
err=abs(actual-tri)
idx=np.array([1269,1321,1378,1462])*2-1264*2
assert np.min(run[:,1]-tri)>.7 and err[idx].max()<.015
report['ice']={'vertices':int(H.size),'maxErrorAtVerticesM':0.,'minClearanceM':float(clear.min()),
 'minVisualClearanceM':float(np.min(run[:,1]-tri)),'maxVisualErrorAtLaunchPadsM':float(err[idx].max()),
 'maxVisualErrorBelow10mM':float(err[clear<10].max()),'peakVisualTerrainErrorM':float(err.max()),
 'peakErrorFrame':1264+int(err.argmax())/2,'clearanceAtPeakErrorM':float(clear[err.argmax()])}
for j,(a,b) in enumerate([(1269,1321),(1321,1378),(1378,1462)]):
 d=np.linalg.norm((q[b]-q[a])[[0,2]].astype(float)); al=int(q[a:b+1,1].argmax()+a)
 assert round(d,2)==D['jumps']['distances'][j] and al==D['jumps']['apex'][j]
 launch=grid(q[a,[2,0]][None])[0]
 report['leaps'].append({'launch':a,'contact':b,'peak':al,'horizontalM':d,'apexAboveLaunchSurfaceM':float(q[al,1]-launch),'apexAboveLocalSnowM':float(clear[(al-1264)*2]),'contactClearanceM':float(clear[(b-1264)*2])})
report['origin']={'stationsM':{str(n/2):float(native[n,2])for n in [3262,3263,3264,3265]},'speed1632mps':D['speed'][1632]}
report['impact']={'stationsM':{str(n):float(q[n,2]) for n in [1952,1958,1977,2016,3225]},'extensionFrames':len(extended)-len(q)}
path=q[:,:3].astype('d')
angle=path[4590:,2]/R;radius=path[4590:,1]+R
path[4590:,1]=radius*np.cos(angle)-R;path[4590:,2]=radius*np.sin(angle)
assert np.ptp(path[4590:,0])==0
z=path[4590:,2];y=path[4590:,1]
assert np.max(abs(np.hypot(z,y+R)-R-q[4590:,1]))<.0001
assert np.max(abs(np.arctan2(z,y+R)*R-q[4590:,2]))<.0001
assert np.all(np.diff(q[4690:,1])>0) and np.all(np.diff(q[4690:,2])>0)
report['globe']={'radiusM':R,'peakSpeedFrame':int(np.argmax(D['speed'])),'samples':{str(n):{'altitudeM':float(q[n,1]),'arcM':float(q[n,2]),'speedMps':D['speed'][n]}for n in [4690,4718,4719,4777,4852,4880]}}
ds=np.linalg.norm(path[1:]-path[:-1],axis=1)
ds[np.array([3542,3793,4050,4590])-1]=0
assert np.max(abs(np.diff(D['distance'])-ds))<.000002
assert abs(sum(s['length']for s in D['stages'])-ds.sum())<.000001
for a,b in [(0,3542),(3542,3793),(3793,4050),(4050,4590),(4590,4881)]:
 assert np.max(abs(np.linalg.norm(path[a+2:b]-path[a:b-2],axis=1)*.5*FPS-D['speed'][a+1:b-1]))<.000002
report['routeM']=float(ds.sum())
(cache/'verified.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
print('All payload checks passed',report['files'],report['ice'])
