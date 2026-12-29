from touch_fit import a,film,root,proj,cv2,ref_mask
from cue import camera_path
import numpy as np,sys
from pathlib import Path as P
b=np.memmap('../pivot/work/studio/load/motion.f32',np.float32,mode='r',shape=(192,24361,3))
att=np.fromfile('work/hand/close/skin.bin','<f4').reshape(-1,4)
def compare(tag):
    path=camera_path();films=film();test=[]
    for f in range(3013,3042):
        i=f-2982;idx=i*2
        frame=films[i].copy()
        act=ref_mask(frame,i);evals=[]
        pics=[frame]
        for name,data in [('load',a),('pivot',b)]:
            q=data[idx,:13194]*1e3
            pix=proj(data[idx,:-2],path[idx])
            lab=np.zeros_like(act)
            for color,pts in [(3,pix[13194:]),(2,pix[:13194][att[:,3]>.5]),(1,pix[:13194][att[:,3]<=.5])]:
                v=pts.astype(int)
                v=v[(v[:,1]>=0)&(v[:,1]<536)&(v[:,0]>=0)&(v[:,0]<560)]
                lab[v[:,1],v[:,0]]=color
            lab=cv2.morphologyEx(cv2.dilate(lab,np.ones((5,5),np.uint8)),cv2.MORPH_CLOSE,np.ones((10,10),np.uint8))
            img=np.full_like(frame,(202,208,198))
            img[lab==1]=(52,53,49);img[lab==2]=(67,67,75);img[lab==3]=(26,18,15)
            cv2.line(img,(0,454),(556,454),(99,107,91),1,cv2.LINE_AA)
            pics.append(img)
            heights=[np.min(q[att[:,2]==j,2]).round(1)for j in [4,0,1,2,3]]
            mask=lab>0
            score=((act!=0)&mask).sum()/((act!=0)|mask).sum()
            evals.append([score,*heights])
        out=cv2.resize(np.hstack(pics),(690,220),interpolation=cv2.INTER_AREA)
        cv2.putText(out,str(f),(10,23),cv2.FONT_HERSHEY_SIMPLEX,.65,(98,124,198),1,cv2.LINE_AA)
        if f in [3013,3019,3023,3026,3030,3035,3040]:test.append(out)
        if f%2==0:print(f,round(evals[0][0],3),round(evals[1][0],3),*evals[1][1:])
    cv2.imwrite(str(root/f'{tag}.jpg'),np.vstack(test))
if __name__=='__main__':compare(sys.argv[1])
