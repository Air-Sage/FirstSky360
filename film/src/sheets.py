from detect import *
D=load()
def draw(ids,cols=5,name='inspect',w=226,relative=False):
    h=round(w*134/320);wid=w*cols;heig=(h+21)*math.ceil(len(ids)/cols)
    dst=np.zeros((heig,wid,3),np.uint8)
    for j,i in enumerate(ids):
        if relative:i=i+70432
        lx=j%cols*w;ly=j//cols*(h+21)
        dst[ly:ly+h,lx:lx+w]=cv2.resize(D[i-base],(w,h),interpolation=cv2.INTER_AREA)
        cv2.putText(dst,'%d  +%d  %.2fs'%(i,i-70432,(i-70432)/fps),(lx+4,ly+h+15),0,.43,(195,218,230),1,16)
    cv2.imwrite('work/'+name+'.jpg',dst,[cv2.IMWRITE_JPEG_QUALITY,90])
if __name__=='__main__':
    if len(sys.argv)>1:
        a,b,c=map(int,sys.argv[1:4]);draw(list(range(a,b,c)),int(sys.argv[4]) if len(sys.argv)>4 else 5,w=int(sys.argv[5]) if len(sys.argv)>5 else 226,relative=(a<6000))
    else:
        for i in range(4):
            draw(list(range(i*1250,min((i+1)*1250,4881),25)),5,'sheet%d'%i,230,True)
