"""Inspect additional macro viewing angles without changing actor geometry."""
from pivot_eval import b,att
from touch_fit import film,proj,ref_mask,cv2,root
from cue import camera_path
import numpy as np,sys
def silhouettes():
    seq=camera_path()
    reference=film()
    grid=[]
    for f in (3005,3013,3018,3026,3035,3050):
        i=(f-2982)*2
        pts=b[i,:-2]
        src=reference[i//2].copy()
        col=[src]
        for k,(da,de,dr) in enumerate([(0,0,0),(-6,-4,0),(7,0,-3),(7,6,-3),(3,-6,1),(0,10,-2),(12,6,-5),(8,-7,-4)]):
            v=seq[i].copy();v[:3]+=[da,de,dr]
            py=proj(pts,v)
            key=py[:13194][att[:,2]==2]
            lower=key[key[:,1]>np.percentile(key[:,1],97)].mean(0)
            if k==0:contact=lower
            py+=contact-lower
            lab=np.zeros_like(src[:,:,0])
            for ids,n in ((py[13194:],2),(py[:13194][att[:,2]!=4],1),(py[:13194][att[:,2]==4],3)):
                pix=ids.astype(int)
                x,y=pix[(pix[:,0]>=0)&(pix[:,1]>=0)&(pix[:,0]<560)&(pix[:,1]<536)].T
                lab[y,x]=n
            lab=cv2.morphologyEx(cv2.dilate(lab,np.ones((5,5),np.uint8)),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
            view=np.full_like(src,(188,190,181))
            view[lab==1]=(56,52,56);view[lab==2]=(20,14,11);view[lab==3]=(44,49,68)
            cv2.putText(view,str(k),(38,114),cv2.FONT_HERSHEY_DUPLEX,2.0,(145,85,53),4)
            col.append(view)
        grid.append(cv2.resize(np.hstack(col),(9*178,171),interpolation=cv2.INTER_AREA))
    cv2.imwrite(str(root/'variants.jpg'),np.vstack(grid))
if __name__=='__main__':silhouettes()
