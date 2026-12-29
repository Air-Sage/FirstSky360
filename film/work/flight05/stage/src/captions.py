import json,subprocess,os,sys
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import numpy as np
fps=24000/1001; count=4881; origin=70432
zh=['为什么我和他们这么不同？','地球的太阳比氪星的更年轻、更明亮。','你的细胞吸收了它的辐射，','强化了你的肌肉、皮肤和感官。','地球的引力较弱，','大气却更能滋养你。','你在这里变得比我想象中还要强大。','想知道自己究竟有多强，','就得不断挑战你的极限。','你将给地球人一个值得奋斗的理想。','他们会追随你，会失足，','会跌倒。但总有一天，','他们会与你一同沐浴在阳光下，卡尔。','总有一天，','你会帮助他们创造奇迹。']
intervals=json.load(open('work/subtimes.json'))[:15]
def tc(n):
    ms=round(n*1001/24)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def render(i,vr):
    W,H=(2048,176) if vr else (1920,140)
    font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',84 if vr else 51,index=1)
    raw=Image.new('L',(W,H),0)
    dr=ImageDraw.Draw(raw)
    if i:
        line=zh[i-1];box=dr.textbbox((0,0),line,font)
        dr.text(((W-box[0]-box[2])//2,(H-box[1]-box[3])//2),line,fill=250,font=font)
    return np.asarray(raw)
if __name__=='__main__':
    labels=np.zeros(count,dtype='uint8')
    with open('delivery/FirstFlight.zh-Hans.srt','w',encoding='utf-8-sig') as f:
        for i,((s,e),line) in enumerate(zip(intervals,zh),1):
            labels[s:e]=i
            f.write(f'{i}\n{tc(s)} --> {tc(e)}\n{line}\n\n')
    labels.tofile('work/capidx.bin')
    np.stack([render(i,True) for i in range(16)]).tofile('work/captions.bin')
    imgs=[render(i,False).tobytes() for i in range(16)]
    fn=json.load(open("work/media.json"))['format']['filename']
    vflt='[0:v:0]trim=start_frame=302:end_frame=5183,setpts=PTS-STARTPTS,crop=1920:940:0:0[film];[1:v]scale=in_range=full:out_range=tv,format=yuv420p,setsar=1[sub];[film][sub]vstack=inputs=2:shortest=1,setsar=1[v];[0:a:0]atrim=start_sample=604864:end_sample=10376626,asetpts=PTS-STARTPTS,afade=t=out:st=203.518375:d=0.06[a]'
    assert 10376626-604864==4881*2002
    cmd=['ffmpeg','-hide_banner','-nostdin','-v','warning','-ss','2925','-threads','6','-i',fn,'-f','rawvideo','-pix_fmt','gray','-s','1920x140','-framerate','24000/1001','-i','pipe:0','-filter_complex',vflt,'-map','[v]','-map','[a]','-map_metadata','-1','-c:v','libx264','-preset','fast','-threads:v','8','-crf','14','-pix_fmt','yuv420p','-video_track_timescale','24000','-fps_mode','passthrough','-c:a','aac','-b:a','512k','-ar','48000','-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English 7.1','-metadata','title=钢铁之躯 · 首次飞行 | 英语原声 · 中文字幕','-movflags','+faststart','-y','delivery/FirstFlight_1080p_EN_ZH.mp4']
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in labels:p.stdin.write(imgs[i])
    p.stdin.close()
    sys.exit(p.wait())
