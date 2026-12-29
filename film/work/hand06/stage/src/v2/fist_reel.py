"""Right-fist insert, 259 native frames. No repeated frames, no speed ramps.

The two studio panels are drawn in one call per frame from the offline model.
The right lower panel is sampled from the actual master at a fixed gaze angle.
"""
import shutil,subprocess as sp
from climb_reel import (Path,Image,ImageDraw,txt,asclock,base,FG,DIM,LINE,ICE,FIRE,BG,
    lru_cache,badge,streams,duration,reader,read_image,FLAT,N,RATE,math,encode,argparse)
START,END=2975,3234
LENGTH=END-START
WD=Path('work/revision/right/study')
SOURCE=WD/'figure.mp4'
OUT=Path('delivery/FirstFlight_Fist_1080p.mp4')
REF=(48,170,580,734);HAND=(648,170,580,734)
FIGURE=(1248,170,624,330);POV=(1248,560,624,344)
PLATE=(0,0,1204,734)
NOTES=[
 (2975,'垂手','右肩下沉，小臂带着放松的手掌接近雪面。'),
 (3004,'收指','先卷起四指，拇指留在食指外侧。'),
 (3025,'握紧','手指收紧，手背和小臂保持在同一条受力线上。'),
 (3030,'触雪','拳锋先用一角接触雪面，手腕保持稳定。'),
 (3040,'压稳','重心前移，肘部仍然微弯，拇指略高于积雪。'),
 (3114,'蓄力','指节压住雪面，碎冰从拳头周围浮起。'),
 (3180,'迎风','积雪逐渐挡住原片中的拳头，右臂仍在承重。'),
 (3225,'离地','原片切到俯拍，右肩提起，拳头离开雪面。')]
EXAMPLES=[2975,2991,3004,3015,3025,3030,3036,3040,3054,3114,3178,3224,3225,3228,3230,3233]
def pos(f):return 48+round(1824*(f-START)/(LENGTH-1))
@lru_cache(maxsize=1)
def background():
    canvas=Image.new('RGB',(1920,1080),BG)
    canvas.paste(base().crop((0,0,320,100)),(0,0))
    g=ImageDraw.Draw(canvas)
    txt(g,336,56,'右拳抵雪',30)
    txt(g,504,57,'二 次 起 飞',20,DIM,'li')
    g.rounded_rectangle((832,34,1088,78),22,fill='#11212b',outline='#293e48')
    for u in [859,870,881]:g.rounded_rectangle((u-3,49,u+3,63),2,fill=ICE)
    txt(g,902,56,'同步',20,'#ddf2f5')
    g.line((966,46,966,66),fill=LINE,width=2)
    txt(g,1872,56,'/ '+asclock(END-1)[3:],23,DIM,'num','rm')
    txt(g,1460,56,'片段时间',19,DIM,'li','rm')
    for bounds,icon,title,detail in [(REF,'film','电影原片','局部放大'),
        (HAND,'cube','右拳近景','右后方'),(FIGURE,'cube','全身动作','肩肘与重心'),
        (POV,'eye','第一视角','全景向右下看')]:
        x,y,w,h=bounds
        plate=badge(icon,title,detail)
        canvas.paste(plate,(x-2,y-51),plate)
        g.line((x+plate.width+18,y-31,x+w,y-31),fill=LINE)
        g.rectangle((x-1,y-1,x+w,y+h),outline=LINE)
    g.line((250,935,250,975),fill=LINE,width=2)
    txt(g,1872,952,'原片遮挡处的动作由模型推演',20,DIM,'li','rm')
    return canvas
@lru_cache(maxsize=2)
def note(i):
    sheet=background().copy()
    g=ImageDraw.Draw(sheet)
    txt(g,48,954,f'{i+1:02}',26,ICE,'b')
    txt(g,109,954,NOTES[i][1],29)
    txt(g,279,954,NOTES[i][2],26,'#dce6ee','li')
    return sheet
def draw(f,plate,ref,pov):
    i=max(i for i,item in enumerate(NOTES) if item[0]<=f)
    frame=note(i).copy()
    g=ImageDraw.Draw(frame)
    frame.paste(ref,REF[:2]);frame.paste(plate.crop((0,0,580,734)),HAND[:2])
    frame.paste(plate.crop((580,0,1204,330)),FIGURE[:2]);frame.paste(pov,POV[:2])
    txt(g,983,56,f'F{f}',23,ICE,'b')
    txt(g,1698,56,asclock(f)[3:],27,FG,'num','rm')
    g.rounded_rectangle((48,997,1872,1002),3,fill='#3c4855')
    g.rectangle((48,997,pos(f),1002),fill=FIRE)
    for j,(start,label,_) in enumerate(NOTES):
        c=pos(start)
        g.ellipse((c-4,995,c+4,1003),fill=FG if f>=start else '#90a4b7')
        label_x=c+(-18 if start==3025 else 10 if start==3030 else 0)
        txt(g,max(72,min(1848,label_x)),1037,label,21,FG if i==j else DIM,'zh' if i==j else 'li','mm')
    g.ellipse((pos(f)-8,991,pos(f)+8,1007),fill=FG,outline='#fff',width=2)
    return frame
def build(pano,proof=False,first=0):
    length=int(streams(pano)[0]['nb_frames'])
    assert 0<=first<=START and first+length>=END
    for file,n in [(SOURCE,LENGTH),(FLAT,N),(pano,length)]:
        v=streams(file)[0]
        assert int(v['nb_frames'])==n and duration(v)==n/RATE and v['start_pts']==0,(file,n,duration(v))
    assert not any(Path('work/capidx.bin').read_bytes()[START:END])
    target=WD/'compose.partial.mp4';procs=[]
    matrix='in_color_matrix=bt709:in_range=tv:out_range=full'
    vfov=2*math.degrees(math.atan(math.tan(math.radians(42))*344/624))
    eye=f'v360=input=equirect:output=flat:w=624:h=344:yaw=18:pitch=-12:h_fov=84:v_fov={vfov}:interp=lanczos,scale=624:344:{matrix}'
    # Only change the reference crop on the original cut to the high angle.
    crop="crop=476:602:'if(lt(n,250),1010,642)':'if(lt(n,250),152,234)'"
    try:
        for file,filt,off in [(SOURCE,f'scale=1204:734:{matrix}',0),
                     (FLAT,crop+f',scale=580:734:flags=lanczos:{matrix}',START-.1),
                     (pano,eye,max(0,START-first-.1))]:
            procs.append(reader(file,filt,off,LENGTH))
        if not proof:
            assert shutil.disk_usage('.').free>1900*2**20
            proc=encode(target,START,END,'右拳抵雪');procs.append(proc)
        for f in range(START,END):
            imgs=[read_image(p,box) for p,box in zip(procs,[PLATE,REF,POV])]
            if f not in EXAMPLES and proof:continue
            img=draw(f,*imgs)
            if f in EXAMPLES:img.save(WD/f'plate_{f}.jpg',quality=94,subsampling=0)
            if not proof:proc.stdin.write(img.tobytes())
        if not proof:proc.stdin.close()
        for p in procs:
            if p.stdout:assert not p.stdout.read(1)
            assert p.wait()==0
        if not proof:
            v,a=streams(target)
            assert v['start_pts']==a['start_pts']==0 and duration(v)==duration(a)==LENGTH/RATE
            assert int(v['nb_frames'])==LENGTH and a['tags']['language']=='eng'
            target.replace(OUT);print(OUT,OUT.stat().st_size,duration(v),flush=True)
    finally:
        for p in procs:
            if p.poll() is None:p.terminate()
            if p.stdout:p.stdout.close()
            try:p.wait(2)
            except sp.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--pano',type=Path,default=Path('delivery/FirstFlight_8K_360.mp4'))
    args.add_argument('--first',type=int,default=0)
    args.add_argument('--proof',action='store_true')
    opt=args.parse_args();build(opt.pano,opt.proof,opt.first)

