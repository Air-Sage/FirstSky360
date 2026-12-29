"""Map from the delivered movie excerpt to active 2.39 composition at the native frame rate."""
from pathlib import Path
import subprocess as sp,cv2,numpy as np,json,os,sys
root=Path(__file__).resolve().parents[2]
os.chdir(root)
out=Path('work/revision')
def movie(frames,full=False):
 frames=sorted(set(frames)); w,h=(1920,804) if full else (720,302)
 st=max(0,min(frames)-8)
 select='+'.join(f'eq(n\\,{i-st})' for i in frames)
 proc=sp.Popen(['ffmpeg','-nostdin','-v','error','-ss',f'{st*1001/24000:.9f}','-t',f'{(max(frames)-st+1.35)*1001/24000:.9f}','-threads','4','-i','delivery/FirstFlight_1080p_EN_ZH.mp4','-vf',f'select={select},crop=1920:804:0:138,scale={w}:{h}:in_color_matrix=bt709:flags=lanczos+accurate_rnd,format=bgr24','-fps_mode','passthrough','-f','rawvideo','-an','pipe:1'],stdout=sp.PIPE)
 for n in frames:
  b=proc.stdout.read(w*h*3)
  assert len(b)==w*h*3,n
  yield n,np.frombuffer(b,dtype='uint8').reshape(h,w,3)
 assert not proc.stdout.read(1) and proc.wait()==0
def sheet(name,frames,cols=4):
 rows=[]
 for f,im in movie(frames):
  part=cv2.resize(im,(300,126),interpolation=cv2.INTER_AREA)
  part=np.pad(part,((0,16),(0,0),(0,0)),constant_values=14)
  cv2.putText(part,'F  '+str(f),(8,len(part)-3),0,.4,(232,221,189),1,16)
  rows.append(part)
 rows+=[rows[0]*0]*(-len(rows)%cols)
 grid=np.vstack([np.hstack(rows[i:i+cols]) for i in range(0,len(rows),cols)])
 cv2.imwrite(str(out/(name+'.jpg')),grid,[cv2.IMWRITE_JPEG_QUALITY,95])
if __name__=='__main__':
 for g in sys.argv[1:]:
  fields=g.split(',');sheet(fields[0],list(range(*map(int,fields[1:]))))

