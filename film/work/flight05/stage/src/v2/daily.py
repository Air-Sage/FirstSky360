"""Side-by-side rushes from the native camera, with exact English program trim."""
import sys,subprocess as sp,os,cv2,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[2]
os.chdir(root);sys.path.insert(0,'src')
from see import view,samples
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
FPS='24000/1001'
@lru_cache(None)
def ft(size,latin=False):
 return ImageFont.truetype('/System/Library/Fonts/'+('Menlo' if latin else 'STHeiti Medium')+'.ttc',size,index=0 if latin else 1)
def refs(s,n):
 p=sp.Popen(['ffmpeg','-v','error','-threads','3','-ss',f'{s*1001/24000-.001:.9f}','-i','delivery/FirstFlight_1080p_EN_ZH.mp4','-an','-frames:v',str(n),'-vf','crop=1920:804:0:138,scale=820:344:in_color_matrix=bt709:flags=lanczos,format=bgr24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
 for i in range(n):yield np.frombuffer(p.stdout.read(820*344*3),'u1').reshape(344,820,3)
 assert p.wait()==0
def finished(file,s,n,W):
 # Sample the assembled HEVC, not a rerender, for the final comparison.
 args=['ffmpeg','-nostdin','-xerror','-v','error','-threads','3','-ss',f'{(s-.1)*1001/24000:.9f}','-i',str(file),
   '-map','0:v:0','-an','-frames:v',str(n),'-filter_threads','2','-vf',
   f'scale={W}:{W//2}:flags=lanczos+accurate_rnd:in_color_matrix=bt709,format=bgr24',
   '-threads:v','1','-fps_mode','passthrough','-f','rawvideo','pipe:1']
 size=W*W*3//2
 with sp.Popen(args,stdout=sp.PIPE) as p:
    try:
        for i in range(n):
            buf=p.stdout.read(size)
            assert len(buf)==size,(s+i,len(buf))
            yield np.frombuffer(buf,np.uint8).reshape(W//2,W,3)
        assert not p.stdout.read(1) and p.wait()==0
    finally:
        if p.poll() is None:p.terminate()
def plates(s,e,title,marks,W=2880,spp=2,master=None):
 n=e-s+1
 area=Path('work/revision')
 target=area/(title+'.mp4')
 out=target.with_suffix('.working.mp4')
 assert not out.exists()
 path=np.fromfile('work/path.bin','f').reshape(-1,24)[::2]
 labels=[(f,title) for f,title in marks]
 size=(1696,528)
 titlePlate=Image.new("RGB",size,'#0c131b');dt=ImageDraw.Draw(titlePlate)
 for x,t,c in [(24,'原片','#f1c899'),(852,'第一视角','#7fe3e5')]:
    dt.rectangle((x,22,x+3,46),fill=c)
    dt.text((x+16,21),t,fill='#f1f4f5',font=ft(23))
 dt.text((834,23),'原速  ·  23.976 fps',fill='#96acb9',font=ft(18),anchor='ra')
 dt.text((1672,22),('俯仰随动作调整　 ·　' if s==1929 else '')+'水平视角  100°',fill='#96acb9',font=ft(18),anchor='ra')
 dt.rectangle((24,502,1672,504),fill='#25323d')
 row=np.asarray(titlePlate)[:,:,::-1].copy()
 line={}
 for a,t in labels:
    band=Image.new('RGB',(1248,59),'#0c131b')
    d=ImageDraw.Draw(band)
    d.text((0,11),t,fill='#f0f4f6',font=ft(25))
    line[a]=np.asarray(band)[:,:,::-1]
 cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','bgr24','-s','1696x528','-framerate',FPS,'-i','pipe:0','-i','work/sound_master.wav','-map','0:v','-map','1:a','-metadata:s:a:0','language=eng','-video_track_timescale','48000','-af',f'atrim=start_sample={s*2002}:end_sample={(e+1)*2002},asetpts=PTS-STARTPTS','-c:v','libx264','-crf','16.5','-preset','veryfast','-threads','3','-vf','scale=out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','256k','-movie_timescale','48000','-movflags','+faststart',str(out)]
 p=sp.Popen(cmd,stdin=sp.PIPE)
 r=refs(s,n)
 frames=finished(master,s,n,W) if master else samples(range(s,e+1),W,spp)
 for f,img in enumerate(frames,s):
    y=row.copy()
    y[71:415,24:844]=next(r)
    # Match the actor's lowered gaze when viewing through a narrow cinema
    # window. The uncropped 360 master retains the original neutral axes.
    def ease(a,b):
        t=min(1.,max(0.,(f-a)/(b-a)))
        return t*t*(3.-2.*t)
    dip=6.9*ease(2134,2156)*(1.-ease(2169,2194))
    dip-=17.5*ease(2186,2216)*(1.-ease(2262,2284))
    dip-=34.*ease(2294,2314)*(1.-ease(2318,2343))
    y[71:415,852:1672]=view(img,820,344,0,round(dip,2),100)
    a=max(a for a,_ in labels if a<=f);y[433:492,24:1272]=line[a]
    cv2.putText(y,f'F {f:04d}',(1508,474),cv2.FONT_HERSHEY_DUPLEX,.93,(218,219,179),1,16)
    y[502:505,24:24+int((f-s+1)*1648/n)]=(221,216,98)
    p.stdin.write(y.tobytes())
 p.stdin.close()
 assert p.wait()==0
 assert int(sp.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-select_streams','v','-of','csv=p=0',str(out)]))==n
 assert f==e
 out.replace(target)
 print(target,'verified',n,flush=True)
options=[
 (1253,1531,'01c_三跃与俯冲',[(1253,'屈膝蓄力'),(1271,'第一跃  ·  视点最高离地约 55 米'),(1321,'落地再蹬  ·  第二跃最高离地约 106 米'),(1378,'再次触雪  ·  第三跃最高离地约 216 米'),(1462,'落入雪幕  ·  屈膝缓冲'),(1470,'再次起飞  ·  进入持续爬升')]),
 (1929,2364,'02e_格挡与贴沿起身',[(1929,'失控坠落'),(1945,'双臂交叉护头'),(1952,'山体遮挡  ·  撞击过程为推演'),(1958,'穿出左坡  ·  双手随惯性散开'),(1977,'触雪  ·  沿沟槽滑向雪沿'),(2016,'贴沿滑停  ·  原地缓气'),(2047,'望向雪沿'),(2058,'原地抬起右手'),(2084,'右手探出'),(2107,'右掌扣沿'),(2169,'屈臂上拉  ·  肩膀先越过坑沿'),(2217,'左手伸向雪沿'),(2232,'双掌受力  ·  左膝跨沿'),(2268,'松手  ·  转为双膝支撑'),(2285,'跪直  ·  抬眼看向远处'),(2297,'右膝前抬'),(2312,'右脚踩实  ·  左膝离地'),(2325,'左臂前摆  ·  左脚跟进'),(2345,'伸展起身'),(2355,'站稳望远')]),
 (3217,3582,'03c_二次起飞穿云',[(3217,'握拳蓄力'),(3226,'指节离地  ·  扬雪'),(3257,'冲过雪雾  ·  进入云层'),(3343,'音爆  ·  超音速穿云'),(3400,'云顶  ·  双臂前伸'),(3476,'俯冲入云'),(3500,'穿出云隙'),(3515,'掠过第二层积云'),(3542,'云层下方  ·  草原')]),
 (4050,4735,'04c_峡谷加速与穿拱',[(4050,'峡谷  ·  俯冲'),(4115,'第一次加速  ·  低掠谷底'),(4147,'贴右壁上升'),(4221,'越过山脊'),(4284,'回到峡谷'),(4312,'贴近左侧石壁'),(4328,'急右转  ·  掠过崖柱'),(4342,'出弯  ·  进入开阔地'),(4358,'俯冲'),(4432,'下降  ·  沿谷底飞行'),(4519,'穿越扬尘'),(4541,'石拱显现'),(4559,'穿越石拱'),(4567,'仰角拉升'),(4580,'冲进云层'),(4596,'云隙  ·  双手张开'),(4628,'悬停'),(4699,'冲入近地轨道')])]
if __name__=='__main__':
 if '--master' in sys.argv:
    cv2.setNumThreads(2)
    master=Path('delivery/FirstFlight_8K_360.mp4')
    for raw in [x for x in sys.argv[1:] if x!='--master'] or ['2']:
        i=int(raw)
        s,e,name,marks=options[i]
        title=['01d','02f','03d','04d'][i]+name[3:]
        plates(s,e,title,marks,4096,2,master)
 else:
    for i in sys.argv[1:]:plates(*options[int(i)],int(os.getenv('SIZE','3264')),int(os.getenv('SPP','2')))
