"""One frame, the original insert and the before/after three-quarter views."""
from pathlib import Path
import sys,subprocess as sp,os
from PIL import Image,ImageDraw,ImageOps
import numpy as np
from hashlib import sha256
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'));os.chdir(root)
from flight_reel import txt,asclock,BG,FG,DIM,LINE,ICE,FIRE,base
from shotcheck import movie
wd=Path('work/revision/right')
dst=wd/'RightFist_F3040.jpg'
def frame(path,frame,w,h):
    data=sp.check_output(['ffmpeg','-v','error','-nostdin','-threads','2','-ss',str(((frame-.1)*1001/24000)),'-i',str(path),
        '-an','-frames:v','1','-filter_threads','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','-f','rawvideo','-'])
    assert len(data)==w*h*3
    return Image.frombytes('RGB',(w,h),data)
def view(tag):
    for f in np.loadtxt(wd/(tag+'.csv')):
        if f[0]==3040:return float(f[1]),float(f[3])
    raise ValueError(tag)
def current_arm():
    """Validate the actual forearm and articulated hand, not unrelated recovery poses."""
    import blender_capture as bc
    import json
    raw=np.fromfile('work/path.bin','<f4').reshape(-1,24)
    frames=np.arange(2975.,3233.25,.5)
    rows=raw[(frames*2).astype(int)]
    assert np.array_equal(rows[:,3],frames)
    with bc.Capture(wd) as c:
        active,_=c.sample(rows)
    names=['Shoulder','Elbow','Wrist','PalmForward','PalmNormal','PalmLateral']
    names+=[digit+str(j) for digit in bc.DIGITS for j in range(4)]
    with np.load(wd/'v15_axes.npz') as reference:
        idx=np.searchsorted(reference['frames'],frames)
        assert np.array_equal(reference['frames'][idx],frames)
        error={k:float(np.max(np.linalg.norm(active[k]-reference[k][idx],axis=1))) for k in (x+'.R' for x in names)}
    print('Arm regression:',len(frames),'samples',max(error.values()),flush=True)
    assert max(error.values())<.0002,error
    forearm=active['Wrist.R']-active['Elbow.R']
    unit=lambda a:a/np.linalg.norm(a,axis=1,keepdims=True)
    dot=lambda a,b:np.sum(unit(a)*unit(b),axis=1)
    angle=np.rad2deg(np.arccos(np.clip(dot(forearm,active['PalmForward.R']),-1,1)))
    i=np.searchsorted(frames,3040.)
    measured=float(angle[i])
    assert abs(measured-view('v15')[0])<.01
    support=(frames>=3035)&(frames<=3224)
    record={'samples':len(frames),'frame_3040_degrees':measured,'maximum_support_angle':float(angle[support].max()),
            'named_arm_deviation':error,'actor_sha256':sha256(Path('src/body.hpp').read_bytes()).hexdigest()}
    (wd/'current_arm.json').write_text(json.dumps(record,indent=2))
    return measured
if __name__=='__main__':
    pic=Image.new('RGB',(1656,1147),BG)
    pic.paste(base().crop((0,0,316,94)),(0,0))
    g=ImageDraw.Draw(pic)
    txt(g,330,56,'右拳抵雪',31)
    txt(g,503,57,'二 次 起 飞',21,DIM,'li')
    txt(g,1284,56,'F 3040',24,ICE,'b')
    g.line((1422,41,1422,72),fill=LINE,width=2)
    txt(g,1616,56,asclock(3040)[3:],25,FG,'num','rm')
    old,_=view('v0');new=current_arm()
    film=Image.fromarray(next(movie([3040],True))[1][:,:,::-1])
    studio=frame(wd/'study/figure.mp4',3040-2975,1204,734)
    for i,(name,note,img,c) in enumerate([
        ('电影原片','局部放大',film.crop((989,116,1537,584)),FG),
        ('修正前',f'腕部偏折  {old:.1f}°',Image.open(wd/'v0/3040_rear.jpg'),FIRE),
        ('修正后',f'腕部偏折  {new:.1f}°',studio.crop((0,146,580,640)),ICE)
        ]):
        x=36+534*i
        g.rectangle((x,120,x+4,145),fill=c)
        txt(g,x+19,132,name,25,c)
        txt(g,x+508,134,note,21,DIM,'li','rm')
        pic.paste(ImageOps.fit(img,(516,440),method=Image.Resampling.LANCZOS),(x,169))
    g.line((36,644,1618,644),fill=LINE)
    txt(g,39,695,'肩、肘和拳头一起调整',29)
    txt(g,39,754,'四指握紧，拇指留在食指外侧。',22,DIM,'li')
    txt(g,39,795,'拳锋一角先碰雪，再随重心压稳。',22,DIM,'li')
    txt(g,39,836,'起飞时肩膀带动手腕离开雪面。',22,DIM,'li')
    txt(g,39,956,'角度取自模型的小臂轴和手掌纵轴。',20,DIM,'li')
    txt(g,39,995,'右侧用相同机位比较两版支撑姿势。',20,DIM,'li')
    for i,(tag,label,c) in enumerate([('v0','修正前',FIRE),('study','修正后',ICE)]):
        x=570+534*i
        image=Image.open(wd/tag/'3040_all.jpg')
        pic.paste(ImageOps.fit(image,(516,438),method=Image.Resampling.LANCZOS,centering=(.5,.4)),(x,674))
        g.rounded_rectangle((x+14,689,x+113,725),7,fill=BG)
        txt(g,x+63,707,label,18,c,'zh','mm')
    pic.save(dst,quality=96,subsampling=0)
    print(dst,dst.stat().st_size)

