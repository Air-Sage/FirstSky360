from concurrent.futures import ThreadPoolExecutor
import cv2, subprocess, numpy as np,json,sys,math
fn=json.load(open("work/media.json"))['format']['filename']
def one(t):
 data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-threads','3','-i',fn,'-map','0:v:0','-an','-filter:v','scale=300:168','-frames:v','1','-c:v','rawvideo','-pix_fmt','bgr24','-f','rawvideo','-'])
 img=np.frombuffer(data,dtype=np.uint8).reshape(168,300,3).copy()
 cv2.putText(img, '%02d:%02d   %s'%(t//60,t%60,t),(5,155),0,.51,(0,234,248),1,16)
 return img
times=list(range(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])))
num=5
with ThreadPoolExecutor(max_workers=4) as pool:imgs=list(pool.map(one,times))
while len(imgs)%num:imgs.append(np.zeros_like(imgs[0]))
cv2.imwrite('work/find.jpg',np.vstack([np.hstack(imgs[i:i+num]) for i in range(0,len(imgs),num)]))
