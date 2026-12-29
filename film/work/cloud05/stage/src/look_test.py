"""Compare lighting and colour in the equivalent direction to a plate in the same shot."""
import numpy as np, cv2, os, sys, json, csv
from pathlib import Path
from see import samples,view
from score import shots
stills=[0,32,81,142,178,195,235,272,383,487,546,606,780,886,977,1067,1187,1267,1279,1314,1322,1331,1365,1379,1410,1457,1474,1493,1535,1576,1605,1633,1664,1709,1765,1801,1846,1874,1908,1922,1938,1949,1953,1957,1959,1967,1974,2007,2030,2106,2171,2293,2407,2446,2533,2634,2730,2822,2897,2940,3040,3139,3224,3234,3245,3264,3302,3343,3352,3398,3433,3475,3511,3538,3542,3568,3590,3624,3650,3694,3723,3774,3800,3836,3861,3890,3908,3957,4000,4030,4050,4093,4145,4197,4248,4310,4362,4401,4449,4503,4538,4554,4557,4563,4570,4587,4593,4628,4651,4690,4715,4722,4740,4785,4812,4849,4880]
def metrics(im):
    bw=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    return np.array([*cv2.mean(im)[:3],*np.percentile(bw[::2,::2],[4,25,50,75,96])])
def test():
    width=int(os.getenv('WIDTH','2496'));spp=int(os.getenv('AA','2'))
    name=os.getenv('NAME','qa')
    out=Path('work/testlook');out.mkdir(exist_ok=True)
    ref=np.load('work/chroma.npy')
    rows=[]
    w=341;h=175;cols=4;page=24
    grid=np.zeros(((h+19)*6,w*cols,3),'u1')
    ids=list(map(int,sys.argv[1].split(','))) if len(sys.argv)>1 else stills
    for j,(f,im) in enumerate(zip(ids,samples(ids,width,spp))):
        head=view(im,582,290,0.,0.,98.)
        front=metrics(head)
        rows.append([f,*front,*ref[f]])
        u=j%cols*w;v=(j%page)//cols*(h+19)
        grid[v:v+h,u:u+w]=cv2.resize(head,(w,h),interpolation=cv2.INTER_AREA)
        cv2.putText(grid,f'F {f}      Y {front[5]:.0f}     ref {ref[f,5]:.0f}',(u+8,v+h+13),0,.42,(210,214,216),1,16)
        if (j+1)%page==0 or j==len(ids)-1:
            cv2.imwrite(str(out/f'{name}{j//page}.jpg'),grid[:v+h+19],[cv2.IMWRITE_JPEG_QUALITY,94]);grid.fill(0)
    np.savetxt(str(out/f'{name}.csv'),np.array(rows),fmt='%.2f',delimiter=',',header='f,'+','.join(k+m for k in ['eye','ref'] for m in ('b','g','r','04','25','50','75','96')))
if __name__=='__main__':test()

