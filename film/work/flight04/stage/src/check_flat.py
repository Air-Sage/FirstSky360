from detect import *
x=load()[302:302+4881]; clip="delivery/FirstFlight_1080p_EN_ZH.mp4"
p=subprocess.Popen(['ffmpeg','-xerror','-v','error','-nostdin','-threads','6','-i',clip,'-map','0:v:0','-vf','crop=1920:804:0:138,scale=320:134:flags=area','-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','pipe:1','-map','0:a:0','-f','null','-'],stdout=subprocess.PIPE)
mad=[];comp=[]
for i,q in enumerate(x):
    a=np.frombuffer(p.stdout.read(q.size),np.uint8).reshape(q.shape)
    score=np.mean(cv2.absdiff(a[3:-3],q[3:-3]))
    best=min(np.mean(cv2.absdiff(a[3:-3],x[k][3:-3])) for k in [max(i-1,0),min(i+1,len(x)-1)])
    mad.append(score);comp.append(best-score)
assert not p.stdout.read()
assert p.wait()==0
print('Frames:',len(x),'MAD percentiles',np.percentile(mad,[0,50,95,99,100]),'worst',np.argmax(mad),'ambiguous',np.flatnonzero(np.array(comp)<-0.02)[:25])
np.save('work/check_flat.npy',np.c_[mad,comp])
