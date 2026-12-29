import subprocess, os, sys, json, csv, hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
src=next(Path('deliver').glob("PICO4U*.mp4"))
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',src]))
v=probe['streams'][0]
assert v['width']==5760 and v['height']==2880 and v['r_frame_rate']=='60/1' and v['nb_frames']=='1320'
assert any(d.get('projection')=='equirectangular' for d in v['side_data_list'])
assert any(d.get('type')=='2D' for d in v['side_data_list'])
p=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-xerror','-hwaccel','videotoolbox','-i',src,'-vf','scale=1440:720,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
result=[]
while True:
    b=p.stdout.read(1440*720)
    if not b: break
    frame=np.frombuffer(b,np.uint8).reshape((720,1440)).astype('i2')
    e=np.abs(frame[:,0]-frame[:,-1])
    dif=np.abs(np.diff(frame,axis=1))
    result.append([float(frame.mean()),float(frame.std()),float(e.mean()),float(dif.mean()),float(dif.mean(axis=0).max())])
assert p.wait()==0
a=np.array(result)
assert len(a)==1320 and a[:,1].min()>5
print(a.shape,a.min(axis=0),a.max(axis=0),a.mean(axis=0))
path=np.fromfile('work/path.bin',np.float32).reshape(-1,3)
assert len(path)==1320
speed=np.linalg.norm(np.diff(path,axis=0)*60,axis=1)
print('Speed m/s',speed.min(),speed.max())
pts=np.fromfile('work/geo.bin',np.float32).reshape(-1,3,9)[:,:,:3]
lo=pts.min(axis=1);hi=pts.max(axis=1)
def dist(u):
    ind=(hi[:,2]>=u[2]-8)&(lo[:,2]<=u[2]+8)
    return float(np.min(np.linalg.norm(np.maximum(0,np.maximum(lo[ind]-u,u-hi[ind])),axis=1)))
dists=[dist(q) for q in path]
print('Min distance to triangle AABBs',min(dists), 'at frame',np.argmin(dists))
assert min(dists)>1.5
data={'file':src.name,'bytes':src.stat().st_size,'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'decoded_frames':len(a),'fps':60,'duration_s':float(v['duration']),'projection':'equirectangular','stereo':'mono','average_mbps':float(v['bit_rate'])/1e6,'luma_seam_MAE':float(a[:,2].mean()),'luma_neighbor_MAE':float(a[:,3].mean()),'sample_width':1440,'min_luma_std':float(a[:,1].min()),'max_speed_mps':float(speed.max()),'min_camera_distance_to_triangle_boxes_m':min(dists),'device_test':False}
Path('work/qa.json').write_text(json.dumps(data,indent=2))
