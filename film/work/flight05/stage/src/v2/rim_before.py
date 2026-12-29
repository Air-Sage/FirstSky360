"""Six seconds of native-time old/new motion with the supplied film as a third reference."""
from climb_reel import (Path,FLAT,asclock,streams,duration,reader,
    read_image,encode,sp,shutil,Image,ImageDraw,txt,base,LINE,FG,DIM,FIRE,ICE,BG,RATE)
WD=Path('work/revision/rim')
START=2016
SOURCE=WD.parent/'study/figure.mp4'
BEFORE=WD/'before.mp4'
OUT=WD/'SnowRim_Compare.mp4'
END=2160
COUNT=END-START
STEPS=[(2016,'滑停','滑停时，双手已撑在雪沿下。'),
       (2047,'缓气','双脚蹬住斜坡，左手撑住，身体留在原位。'),
       (2058,'探手','右手向上抬，双脚保持原来的支点。'),
       (2084,'露指','指尖刚刚越过雪面，手腕还在沿下。'),
       (2107,'扣稳','右手扣紧雪沿，肩膀跟着手臂发力抬起。')]
BOX=[(48,148,900,625),(972,148,900,625),(48,806,576,240)]
def board():
    pic=Image.new('RGB',(1920,1080),BG)
    pic.paste(base().crop((0,0,316,98)),(0,0))
    g=ImageDraw.Draw(pic)
    txt(g,334,56,'落地到扣沿',30)
    txt(g,522,57,'同帧对照',20,DIM,'li')
    for x,label,col,detail in [(48,'修改前',FIRE,'从坑底向上爬'),(972,'修改后',ICE,'停在雪沿下，伸手就能碰到')]:
        g.rectangle((x,99,x+5,126),fill=col)
        txt(g,x+20,112,label,24,col)
        txt(g,x+127,113,detail,22,FG,'li')
        g.line((x+456,113,x+899,113),fill=LINE)
    for x,y,w,h in BOX:g.rectangle((x-1,y-1,x+w,y+h),outline=LINE)
    txt(g,667,830,'电影原片',25)
    txt(g,800,831,'雪雾挡住了落点，滑停位置按后续伸手镜头推演。',21,DIM,'li')
    g.line((666,872,1872,872),fill=LINE)
    return pic
def x(f):return round(684+(f-START)*1168/(COUNT-1))
def render():
    assert all(int(streams(p)[0]['nb_frames'])==349 for p in [BEFORE,SOURCE])
    assert not any(Path('work/capidx.bin').read_bytes()[START:END])
    assert shutil.disk_usage('.').free>2050*2**20
    work=WD/'compare.writing.mp4'
    pic=board()
    procs=[]
    try:
        for p,(_,_,w,h) in zip([BEFORE,SOURCE,FLAT],BOX):
            vf=('crop=1920:800:0:140,' if p==FLAT else '')+f'scale={w}:{h}:flags=lanczos:in_color_matrix=bt709:in_range=tv:out_range=full'
            procs.append(reader(p,vf,START-.1 if p==FLAT else 0,COUNT))
        encoder=encode(work,START,END,'落地到扣沿 · 动作修改前后');procs.append(encoder)
        for f in range(START,END):
            if f%24==0:assert shutil.disk_usage('.').free>1780*2**20
            img=pic.copy();g=ImageDraw.Draw(img)
            for p,b in zip(procs,BOX):img.paste(read_image(p,b),b[:2])
            txt(g,1640,56,f'F {f}',25,ICE,'b','rm')
            txt(g,1872,56,asclock(f)[3:],26,FG,'num','rm')
            start,tag,line=max(t for t in STEPS if t[0]<=f)
            txt(g,666,919,line,30,FG)
            g.rectangle((x(START),983,x(END-1),987),fill=LINE)
            g.rectangle((x(START),983,x(f),987),fill=ICE)
            for s,name,_ in STEPS:
                radius=6 if s==start else 4
                g.ellipse((x(s)-radius,985-radius,x(s)+radius,985+radius),fill=ICE if s<=f else DIM)
                txt(g,x(s),1026,name,22,ICE if s==start else DIM,'zh' if s==start else 'li','mm')
            g.ellipse((x(f)-7,978,x(f)+7,992),fill=FG)
            if f in (2016,2056,2084,2107,2159):img.save(WD/f'pair_{f}.jpg',quality=93,subsampling=0)
            encoder.stdin.write(img.tobytes())
        encoder.stdin.close()
        for p in procs:
            if p.stdout:assert not p.stdout.read(1)
            assert p.wait()==0
        v,a=streams(work)
        assert duration(v)==duration(a)==COUNT/RATE and int(v['nb_frames'])==COUNT
        work.replace(OUT)
        print(OUT,OUT.stat().st_size,COUNT,COUNT/RATE)
    finally:
        for p in procs:
            if p.poll() is None:p.terminate()
            if p.stdout:p.stdout.close()
            try:p.wait(3)
            except sp.TimeoutExpired:p.kill();p.wait()
def publish():
    import hashlib
    check=lambda path:hashlib.sha256(path.read_bytes()).digest()
    v,a=streams(OUT)
    assert duration(v)==duration(a)==COUNT/RATE and int(v['nb_frames'])==COUNT
    delivery=Path('delivery/FirstFlight_Rim_1080p.mp4')
    scratch=WD/'release-copy.mp4'
    shutil.copyfile(OUT,scratch)
    assert check(OUT)==check(scratch)
    scratch.replace(delivery)
    print(delivery, COUNT)
if __name__=='__main__':
    import sys
    if '--publish-only' not in sys.argv:render()
    publish()
