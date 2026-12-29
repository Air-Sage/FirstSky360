"""Frame contact sheet. Align the old and new actions by native frame number."""
from pathlib import Path
import os,sys
from PIL import Image,ImageDraw,ImageOps
root=Path(__file__).resolve().parents[2];os.chdir(root);sys.path.insert(0,str(root/'src'))
from flight_reel import txt,asclock,BG,FG,DIM,LINE,ICE,FIRE,base
from shotcheck import movie,cv2
wd=Path('work/revision/rim')
dst=wd/'SnowRim.jpg'
def make():
    times=[2016,2056,2084,2107]
    now=Path('work/revision/study')
    video=cv2.VideoCapture(str(wd/'before.mp4'))
    pic=Image.new('RGB',(1968,1260),BG)
    pic.paste(base().crop((0,0,316,94)),(0,0))
    g=ImageDraw.Draw(pic)
    txt(g,330,56,'雪沿起身',31)
    txt(g,496,57,'落地至扣沿',21,DIM,'li')
    txt(g,1928,56,'四个时刻，三组同步画面',24,ICE,'zh','rm')
    for name,y,m in [('电影原片',183,FG),('修改前',415,FIRE),('修改后',766,ICE)]:
        g.rectangle((36,y+2,41,y+28),fill=m);txt(g,56,y+15,name,23,m)
    for i,(f,img) in enumerate(movie(times,True)):
        assert f==times[i]
        video.set(cv2.CAP_PROP_POS_FRAMES,f-2016)
        ok,frame=video.read()
        assert ok
        x=174+444*i
        txt(g,x,126,'F '+str(f),25,FG,'b')
        txt(g,x+424,127,asclock(f)[3:],22,DIM,'num','rm')
        pic.paste(ImageOps.fit(Image.fromarray(img[:,:,::-1]),(428,179),method=Image.Resampling.LANCZOS),(x,172))
        for y,im in [(390,Image.fromarray(frame[:,:,::-1])),(743,Image.open(now/f'{f}.jpg'))]:
            pic.paste(ImageOps.fit(im,(428,322),method=Image.Resampling.LANCZOS,centering=(0.0,0.5)),(x,y))
        txt(g,x+214,1114,['贴沿滑停','原地缓气','指尖露出','右手扣稳'][i],27,ICE,'zh','mm')
    g.line((36,1169,1928,1169),fill=LINE,width=2)
    txt(g,38,1213,'雪雾遮住落点。新动作按手臂够得到的距离推演，直到右手按稳，两脚都留在原位。',23,DIM,'li')
    txt(g,1928,1214,'F 2016  –  2107',22,FG,'num','rm')
    pic.save(dst,quality=95,subsampling=0);video.release()
    print(dst)
if __name__=='__main__':make()

