from touch_fit import proj,cv2,a,film
from pivot_eval import b,att
import numpy as np,sys
def gallery(tag,from_data):
    arr=[];source=film()
    for f in (3008,3013,3019,3024,3026,3031,3035,3040,3050):
        i=f-2982
        h=from_data[i*2,:-2]
        cols=[]
        for az in [-70,-55,-35,-12,2,15,25,35,45,55,65,75]:
            z=proj(h,[az,6,0,1510,0,0])
            z-=((z[:13194].min(0)+z[:13194].max(0))/2.-[139,157])
            pix=np.rint(z).astype(int)
            lab=np.zeros((288,278),np.uint8)
            for color,pts in [(3,pix[13194:]),(2,pix[:13194][att[:,3]>.5]),(1,pix[:13194][att[:,3]<=.5])]:
                v=pts[(pts[:,1]>=0)&(pts[:,1]<288)&(pts[:,0]>=0)&(pts[:,0]<278)]
                lab[v[:,1],v[:,0]]=color
            lab=cv2.morphologyEx(cv2.dilate(lab,np.ones((4,4),np.uint8)),cv2.MORPH_CLOSE,np.ones((6,6),np.uint8))
            img=np.full((*lab.shape,3),(202,208,198),np.uint8)
            img[lab==1]=(58,58,52);img[lab==2]=(70,93,143);img[lab==3]=(26,18,15)
            cv2.putText(img,str(az),(6,34),cv2.FONT_HERSHEY_SIMPLEX,.92,(140,70,34),2,cv2.LINE_AA)
            cols.append(cv2.resize(img,(121,125),interpolation=cv2.INTER_AREA))
        src=cv2.resize(source[i],(130,125),interpolation=cv2.INTER_AREA)
        cv2.putText(src,str(f),(0,15),cv2.FONT_HERSHEY_SIMPLEX,.48,(90,120,152),1,cv2.LINE_AA)
        arr.append(np.hstack([src,*cols[3:]]))
    cv2.imwrite('work/contact/'+tag+'.jpg',np.vstack(arr))
gallery(sys.argv[1],b if 'b'in sys.argv else a)
