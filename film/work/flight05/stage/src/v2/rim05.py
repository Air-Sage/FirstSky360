from measure05 import read,d,P,cv2,np,json
import math
# Work at source resolution. The largest solid bright component is the Earth in this shot.
# Sample a family of cyan/blue contours, fit each atmospheric limb, aggregate.
def axis(img,thr):
    blue=cv2.GaussianBlur(img[152:-152,:,0],(15,15),4.)
    seg=(blue>=thr).astype('uint8')
    seg=cv2.morphologyEx(seg,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(29,29)))
    contours,_=cv2.findContours(seg,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    if not contours:return None
    c=max(contours,key=cv2.contourArea)[:,0,:].astype('d')
    h,w=blue.shape;c=c[(c[:,0]>22)&(c[:,0]<w-22)&(c[:,1]>18)&(c[:,1]<h-18)]
    if len(c)<180:return None
    center=np.array([w/2,h/2])
    x,y=(c-center).T
    # Orient the best-fit normal toward Earth using the first moment of the bright region.
    ux,uy=np.mgrid[0:h:10,0:w:10]
    norm=np.arctan2(((uy-w/2)*seg[::10,::10]).sum(),((ux-h/2)*seg[::10,::10]).sum())
    for it in range(3):
        s=x*np.cos(norm)-y*np.sin(norm)
        b=x*np.sin(norm)+y*np.cos(norm)
        oe=np.abs(s)<(1100 if it==0 else 470)
        if np.sum(oe)<120:return None
        coef=np.polyfit(s[oe],b[oe],2)
        for _ in range(4):
            res=np.abs(b-np.polyval(coef,s))
            oe=oe & (res<max(3.,3*np.median(res[oe])))
            if np.sum(oe)<90:return None
            coef=np.polyfit(s[oe],b[oe],2)
        norm-=np.arctan(coef[1])
    return np.degrees(norm)%360,float(coef[-1]),float(np.percentile(res[oe],75))
if __name__=='__main__':
  res=[]
  for f,img in read(4719,4852):
      vals=[axis(img,thr) for thr in (63,100,143,177)]
      val=[v for v in vals if v and 0<v[0]<210]
      if len(val):
          angle,y,error=np.median(val,axis=0)
          if f%5==0 or f in [4719,4848,4849,4851]:print(f,round(angle,2),[round(v[0],2) if v else None for v in vals],flush=True)
          res.append([f,angle,y,error])
      else:print(f,'none',flush=True)
  (d/'angles.json').write_text(json.dumps(res,indent=1))
