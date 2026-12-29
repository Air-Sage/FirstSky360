from pathlib import Path
import cv2,numpy as np,os,json,sys
root=Path(__file__).resolve().parents[2]
os.chdir(root)
anchors=json.load(open('src/theater/anchors.json'))
def review(fld, out):
 ims=[]
 for i,f in enumerate(anchors,1):
  def read(t):
   a=cv2.imread(str(fld/f'{t}_{i:02}.jpg'))
   return cv2.resize(a,(260,round(260*a.shape[0]/a.shape[1])),interpolation=cv2.INTER_AREA)
  l,r=read('film'),read('pov')
  m=np.zeros((171,528,3),'u1')+13
  for x,b in [(0,l),(265,r)]:
   y=(147-len(b))//2
   m[y:y+len(b),x:x+260]=b
  vals=[round(cv2.cvtColor(v,cv2.COLOR_BGR2GRAY).mean()) for v in (l,r)]
  cv2.putText(m,f'{i:02}  {f:04}      {vals[0]} / {vals[1]}',(5,163),0,.42,(204,222,227),1,16)
  ims.append(m)
 for i in range(0,len(ims),12):
  g=ims[i:i+12];grid=np.zeros_like(g[0]);g+=[grid]*(-len(g)%2)
  page=np.vstack([np.hstack(g[k:k+2]) for k in range(0,len(g),2)])
  cv2.imwrite(f'work/revision/{out}{i//12}.jpg',page,[cv2.IMWRITE_JPEG_QUALITY,94])
if __name__=='__main__':review(Path('work/views'),sys.argv[1] if len(sys.argv)>1 else 'old')

