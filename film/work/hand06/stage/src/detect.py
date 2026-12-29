from pathlib import Path
import numpy as np,cv2,subprocess,sys,json,math
base=70130
fn=json.load(open("work/media.json"))['format']['filename']
fps=24000/1001
def load():
    x=np.memmap('work/frames.bin',mode='r',dtype='u1')
    return x.reshape((-1,134,320,3))
if __name__=='__main__':
    if not Path('work/frames.bin').exists():
        subprocess.run(['ffmpeg','-v','error','-nostdin','-ss','2925','-threads','8','-i',fn,'-map','0:v:0','-an','-vf','crop=1920:804:0:138,scale=320:134:flags=area','-frames:v','5400','-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','work/frames.bin'],check=True)
    data=load()
    print(data.shape)
    assert len(data)==5400
    hist=[];gray=[];change=[];prev=None;prevs=None
    for i,x in enumerate(data):
        s=cv2.resize(x,(32,14),interpolation=cv2.INTER_AREA)
        if prev is None:prev=x;prevs=s
        hist.append(cv2.calcHist([x],[0,1,2],None,[10]*3,[0,256]*3).ravel()/42880.)
        gray.append(cv2.mean(x)[:3])
        change.append([np.mean(cv2.absdiff(prev,x)),np.mean(cv2.absdiff(prevs,s))])
        prev=x;prevs=s
    hist=np.array(hist);gray=np.array(gray);change=np.array(change)
    hd=np.sum(abs(hist-np.roll(hist,1,axis=0)),axis=1)/2
    hd[0]=0
    score=change[:,1]+65*hd
    rel=[]
    for i in range(len(data)):
        nbr=np.r_[score[max(0,i-4):i],score[i+1:i+5]]
        rel.append(score[i]/(3+np.median(nbr)))
    rel=np.array(rel)
    m=np.column_stack((np.arange(base,base+len(data)),gray,change,hd,score,rel))
    np.save('work/events.npy',m)
    idx=np.where(((score>19)&(rel>2.15))|((score>9)&(rel>2.85))|(score>100))[0]
    print('candidates',len(idx))
    print(' '.join('%d (%.1f) %.0f/%.1f'%(k+base,(k+base)/fps,score[k],rel[k]) for k in idx[:170]))
    for n,ids in [('begin',list(range(20,495,24))),('end',list(range(4990,5381,20)))]:
        def label(i):
            frame=np.pad(data[i],((0,24),(0,0),(0,0)))
            cv2.putText(frame,'%d %.3f'%(base+i,(base+i)/fps),(5,152),0,.51,(110,220,240),1,16);return frame
        cv2.imwrite('work/'+n+'.jpg',np.vstack([np.hstack([label(i) for i in ids[j:j+5]]) for j in range(0,len(ids),5)]))
