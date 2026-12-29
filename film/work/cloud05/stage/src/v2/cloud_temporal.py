"""A short 47.952 Hz moving-camera control, independent of video compression.
Measure changes in render error, not just changes in the moving cloud itself.
Use the same camera timing and exactly the same temporal shutter in all runs.
"""
import cv2,numpy as np,subprocess as sp,sys,json,tempfile
from pathlib import Path as P
from cloud_render import prev,checkpoint
from sky_probe import view
cv2.setNumThreads(1)
width=4096
core=P('work/cloud/time')
core.mkdir(exist_ok=True)
codes={'before':(prev/'src/flight.metal').read_text(),'after':P('src/flight.metal').read_text()}
codes['reference']=codes['after'].replace('B=8.0f, A=.046f','B=1.8f, A=.002f').replace('i<1600;i++','i<7700;i++').replace('phase+cell*.38196601125f','phase+cell*.75487767f')
assert len(set(codes.values()))==3
def sample(gray,frame):
    cmd=['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pixel_format','bgra','-video_size',f'{width}x{width//2}',
            '-i','-','-filter_threads','3','-vf',view(frame)+',format=gray','-frames:v','1','-f','rawvideo','-']
    return np.frombuffer(sp.check_output(cmd,input=gray),np.uint8).reshape(810,1440)
def trace(key,start,n):
    label=core/f'{key}-{start}-{n}.npz'
    if not label.is_file():
        print('Traces',key,start,n,flush=True)
        with tempfile.TemporaryDirectory(dir=P('..').resolve()) as folder:
            r=P(folder)
            for i in ['assets','work']:(r/i).symlink_to(P(i).resolve())
            (r/'src').mkdir()
            (r/'src/flight.metal').write_text(codes[key])
            cmd=['work/flight',str(width),str(start),str(n),'4','1']
            with sp.Popen(cmd,stdout=sp.PIPE,cwd=r) as proc:
                frames=[]
                for j in range(start,start+n):
                    data=proc.stdout.read(width*width*2)
                    assert len(data)==width*width*2
                    frames.append(sample(data,j))
                assert proc.wait()==0
        np.savez_compressed(label,frames=np.stack(frames))
    a=np.load(label)['frames']
    assert a.shape==(n,810,1440)
    return a.astype('f')
def audit(start,n,roi):
    x0,y0,x1,y1=roi
    def grab(k):return trace(k,start,n)[:,y0:y1,x0:x1]
    before=grab('before');after=grab('after');ref=grab('reference')
    results={}
    for key,model in [('before',before),('after',after)]:
        delta=model-ref
        temporal=np.diff(delta,axis=0)
        results[key]=dict(temporal_rms=float(np.mean(temporal**2)**.5),spatial_rms=float(np.mean(delta**2)**.5),
            temporal_mean_abs_by_pair=np.mean(abs(temporal),axis=(1,2)).round(4).tolist())
        print(start,key,results[key],flush=True)
    assert results['after']['temporal_rms']<results['before']['temporal_rms']
    assert results['after']['spatial_rms']<results['before']['spatial_rms']
    return dict(first=start,count=n,roi=roi,measure=results)
if __name__=='__main__':
    r=dict(inputs=checkpoint(),trace_width=width,results=[audit(3160,9,[396,310,846,500]),audit(9266,5,[40,36,1400,770])])
    (core/'qa.json').write_text(json.dumps(r,indent=2))
