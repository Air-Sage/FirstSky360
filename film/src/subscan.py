import numpy as np,cv2,json,subprocess,os
from pathlib import Path
fn=json.load(open('work/media.json'))['format']['filename']
sec=70432*1001/24000
proc=subprocess.Popen(['ffmpeg','-v','error','-ss','%.9f'%(sec-.005),'-threads','8','-i',fn,'-map','0:v:0','-an','-vf','crop=1920:140:0:940,scale=960:70:flags=area','-frames:v','4989','-pix_fmt','gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
prev=None;begin=None;records=[];imgs=[]
for i in range(4989):
    b=proc.stdout.read(960*70)
    im=np.frombuffer(b,np.uint8).reshape((70,960));crop=im[3:43,5:-5]>125
    active=crop.sum()>65
    diff=0 if prev is None else (crop^prev).sum()
    if (not active or diff>100) and begin is not None:
        records.append([begin,i]);imgs.append(image)
        begin=None
    if active and begin is None:begin=i;image=im.copy()
    prev=crop
if begin is not None:records.append([begin,i+1]);imgs.append(image)
proc.wait()
print(len(records))
print(records[:30])
for i in range(0,min(len(records),80),20):
 sheet=[]
 for (s,e),img in zip(records[i:i+20],imgs[i:i+20]):
    row=np.pad(img,((0,0),(130,0)))
    cv2.putText(row,'%d-%d'%(s,e),(4,42),0,.62,230,1,16)
    sheet.append(row)
 cv2.imwrite('work/subs%d.png'%i,np.vstack(sheet))
json.dump(records,open('work/subtimes.json','w'))
