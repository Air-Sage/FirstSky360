"""Native 388-frame acting study, recorded via record_climb.cjs --slide.
Only the cinema panel is the flat reference. Its black bars contain no text in this span.
"""
from pathlib import Path
import os,sys,ast,argparse,subprocess as sp,math,shutil
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
from flight_reel import (asclock, BASE,N,SPF,RATE, FLAT,Image, ImageDraw,base,badge,
                         streams,duration,txt,reader,read_image,BG,FG,DIM,LINE,FIRE,ICE)
START,END=1977,2365
LENGTH=END-START
WD=Path('work/revision/study')
SOURCE=WD/'slide.mp4'
OUT=Path('delivery/FirstFlight_Climb_1080p.mp4')
RIG=(48,110,1152,800);REF=(1224,172,648,270);HEAD=(1224,546,648,364)
NOTES=ast.literal_eval(Path('src/v2/stage.js').read_text().split('const notes=')[1].split('function showNote')[0].strip())
MARKS=[(1977,'触雪'),(2016,'滑停'),(2058,'伸手'),(2107,'扣沿'),(2158,'上拉'),(2208,'搭手'),(2232,'双掌'),(2268,'跪起'),(2312,'落脚'),(2345,'伸展'),(2355,'站稳')]
assert all(START<=t[0]<END for t in NOTES)
def x(f):return 48+round(1824*(f-START)/(LENGTH-1))
def num(s):return str(s).zfill(2)
@lru_cache(maxsize=1)
def master():
    canvas=Image.new('RGB',(1920,1080),BG)
    canvas.paste(base().crop((0,0,320,100)),(0,0))
    g=ImageDraw.Draw(canvas)
    txt(g,336,56,'雪沿起身',30)
    txt(g,504,57,'动 作 分 解',20,DIM,'li')
    g.rounded_rectangle((832,34,1088,78),22,fill='#11212b',outline='#293e48')
    for u in (861,872,883):
        g.rounded_rectangle((u-3,49,u+3,63),2,fill=ICE)
    txt(g,903,56,'同步',20,'#ddf2f5')
    g.line((966,46,966,66),fill=LINE,width=2)
    txt(g,1872,56,'/ '+asclock(END-1)[3:],23,DIM,'num','rm')
    txt(g,1460,56,'片段时间',19,DIM,'li','rm')
    for tag,title,cap,y in (('film','电影原片','原始画幅',134),('eye','第一视角','全景正前方',508)):
        plate=badge(tag,title,cap);canvas.paste(plate,(1221,y-20),plate)
        g.line((1224+plate.width+18,y,1872,y),fill=LINE)
    for u,v,w,h in [RIG,REF,HEAD]:g.rectangle((u-1,v-1,u+w,v+h),outline=LINE)
    g.line((284,935,284,975),fill=LINE,width=2)
    txt(g,1872,952,'遮挡处的动作与地形为推演',20,DIM,'li','rm')
    return canvas,badge('cube','三维动作','侧面剖视')
@lru_cache(maxsize=2)
def note(i):
    n,_,title,copy=NOTES[i]
    sheet=master()[0].copy()
    g=ImageDraw.Draw(sheet)
    txt(g,48,954,num(i+1),26,ICE,'b')
    txt(g,109,954,title,29)
    txt(g,313,954,copy.split('。')[0]+'。',26,'#dce6ee','li')
    return sheet
def draw(f,imgs):
    i=max(k for k,t in enumerate(NOTES) if t[0]<=f)
    frame=note(i).copy()
    g=ImageDraw.Draw(frame)
    for bounds,img in zip([RIG,REF,HEAD],imgs):frame.paste(img,bounds[:2])
    logo=master()[1]
    frame.paste(logo,(65,127),logo)
    txt(g,983,56,f'F{f}',23,ICE,'b')
    txt(g,1698,56,asclock(f)[3:],27,FG,'num','rm')
    cut=max(t[0] for t in MARKS if t[0]<=f)
    g.rounded_rectangle((48,997,1872,1002),3,fill='#3c4855')
    g.rectangle((48,997,x(f),1002),fill=FIRE)
    for start,label in MARKS:
        c=x(start)
        g.ellipse((c-4,995,c+4,1003),fill=FG if f>=start else '#90a4b7')
        txt(g,max(72,min(1848,c)),1037,label,21,FG if start==cut else DIM,'zh' if start==cut else 'li','mm')
    g.ellipse((x(f)-8,991,x(f)+8,1007),fill=FG,outline='#fff',width=2)
    return frame
def encode(path,start=START,end=END,title='雪沿起身'):
    assert not path.exists()
    return sp.Popen([
        'ffmpeg','-n','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
        '-framerate',str(RATE),'-i','pipe:0','-i','work/sound_master.wav','-map','0:v:0','-map','1:a:0',
        '-map_metadata','-1','-filter_threads','2','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1',
        '-c:v','libx264','-threads:v','5','-crf','14','-preset','medium','-maxrate','16M','-bufsize','22M','-g','24',
        '-color_trc','bt709','-color_primaries','bt709','-colorspace','bt709','-color_range','tv',
        '-af',f'atrim=start_sample={start*SPF}:end_sample={end*SPF},asetpts=PTS-STARTPTS',
        '-c:a','aac','-b:a','320k','-metadata:s:a:0','language=eng','-metadata',f'title=初次飞行 · {title}',
        '-movie_timescale','48000','-video_track_timescale','48000','-movflags','+faststart',str(path)],stdin=sp.PIPE)
def build(pano,proof=False):
    for file,n in ((SOURCE,LENGTH),(FLAT,N),(pano,N)):
        v=streams(file)[0]
        assert int(v['nb_frames'])==n and duration(v)==n/RATE and v['start_pts']==0,(file,n,duration(v))
    assert not any(Path('work/capidx.bin').read_bytes()[START:END])
    target=WD/'working.mp4';procs=[]
    frames=[1977,1984,1995,2004,2015,2016,2047,2058,2072,2083,2084,2093,2107,2152,2172,2224,2232,2252,2268,2285,2312,2325,2336,2345,2354,2355,2364]
    matrix='in_color_matrix=bt709:in_range=tv:out_range=full'
    vfov=2*math.degrees(math.atan(math.tan(math.radians(51))*364/648))
    eye=f'v360=input=equirect:output=flat:w=648:h=364:h_fov=102:v_fov={vfov}:interp=lanczos,scale=648:364:{matrix}'
    try:
        # Accurate input seek from a small fraction of a frame before the requested frame.
        for file,filt,off in [(SOURCE,f'scale=1152:800:{matrix}',0),
                     (FLAT,f'crop=1920:800:0:140,scale=648:270:flags=lanczos:{matrix}',START-.1),
                     (pano,eye,START-.1)]:
            procs.append(reader(file,filt,off,LENGTH))
        if not proof:
            assert shutil.disk_usage('.').free>1900*2**20
            proc=encode(target);procs.append(proc)
        for f in range(START,END):
            imgs=[read_image(p,box) for p,box in zip(procs,[RIG,REF,HEAD])]
            if f not in frames and proof:continue
            img=draw(f,imgs)
            if f in frames:img.save(WD/f'plate_{f}.jpg',quality=92,subsampling=0)
            if not proof:proc.stdin.write(img.tobytes())
        if not proof:proc.stdin.close()
        for p in procs:
            if p.stdout:assert not p.stdout.read(1)
            assert p.wait()==0
        if not proof:
            v,a=streams(target)
            assert v['start_pts']==a['start_pts']==0 and duration(v)==duration(a)==LENGTH/RATE
            assert int(v['nb_frames'])==LENGTH and a['tags']['language']=='eng'
            target.replace(OUT)
            print(OUT,OUT.stat().st_size,duration(v),flush=True)
    finally:
        for p in procs:
            if p.poll() is None:p.terminate()
            if p.stdout:p.stdout.close()
            try:p.wait(2)
            except sp.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--pano',type=Path,default=Path('delivery/FirstFlight_8K_360.mp4'))
    args.add_argument('--proof',action='store_true')
    opt=args.parse_args()
    build(opt.pano,opt.proof)

