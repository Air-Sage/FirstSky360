"""Native F1747–2364. 360° crop, 2.40:1 reference and moving vertical profile.

python3 src/comparison.py [--pano delivery/FirstFlight_IcePass_Sample_4K_360.mp4]
python3 src/comparison.py --proof work/myproof   # stills only
"""
import argparse
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
import math
import wave
import subprocess as sp
import json

from PIL import Image, ImageDraw
import numpy as np
from flight_reel import FLAT, RATE, streams, duration, font, txt, packet_hash
from spatial.landing import field
from captions import tc

FR, COUNT = 1747, 618
END = FR + COUNT
RIDGE = range(1929, 2047)
main = Path('delivery/FirstFlight_IcePass_Sample_4K_360.mp4')
orig = str(FLAT)
movie = Path('delivery/FirstFlight_IcePass_Compare.mp4')
W, H = 1920, 1080
big = (48,148,1168,792)
small = (1248,148,624,260)
panel = (1248,457,624,483)
FG, DIM, MUTED, GRID, BG = '#f6f8fb', '#b6c6d1', '#8ba4b5', '#314450', '#0a1018'
FIRE, ICE = '#ff755c', '#75dfdc'
ACTIONS = [(1747,'失速上飘'), (1823,'到达顶点'), (1849,'失控翻落'), (1929,'斜向冰脊'),
           (1945,'交叉护头'), (1952,'山体遮挡'), (1958,'破冰而出'), (1977,'触雪滑行'),
           (2016,'贴沿缓气'), (2047,'抬眼看沿'), (2058,'抬起右臂'), (2084,'指尖初现'), (2107,'右手扣沿'),
           (2169,'头肩探出'), (2217,'左手前伸'), (2232,'双掌撑起'), (2245,'重心前移'),
           (2268,'双膝承重'), (2295,'提膝站起'), (2312,'前脚落稳'), (2325,'后脚跟进'), (2355,'站稳望远')]


def clock(n):
    return tc(n)[3:].replace(',', '.')


def point(draw, x, y, color):
    draw.ellipse((x-11,y-11,x+11,y+11), fill=BG, outline=color, width=2)
    draw.ellipse((x-5,y-5,x+5,y+5), fill=color)


@lru_cache(None)
def chart(mode):
    # Eye path in native scene units, sampled once per displayed frame.
    pos = np.fromfile('work/path.bin', '<f4').reshape(-1,24)[::2]
    assert len(pos)==4881 and np.array_equal(pos[:,3],np.arange(4881))
    S = 3
    pic = Image.new('RGB', (624*S,483*S), '#121f2a')
    pen = ImageDraw.Draw(pic)
    def line(p,c,w=1):
        pen.line([(round(x*S),round(y*S)) for x,y in p], fill=c, width=w*S, joint='curve')
    def fill(p,c):
        pen.polygon([(round(x*S),round(y*S)) for x,y in p],fill=c)
    def profile(points):
        pad = [(points[-1][0],304), (points[0][0],304)]
        fill(points+pad,'#254154')
        line(points,'#9fbfcd',2)
    if mode == 0:
        first,end = 1470,1929
        peak = int(pos[first:end,1].argmax()) + first
        X = lambda f: 30+564*((f-first)/(end-first))
        Y = lambda y: 300-212*y/pos[peak,1]
        pts = [(X(j),Y(pos[j,1])) for j in range(first,end+1)]
        for v in [1000,2000,3000]:
            line([(30,Y(v)),(594,Y(v))], GRID)
        fill(pts + [(594,300),(30,300)], '#1c3847')
        title, note = '攀升与翻落', '场内高度随时间变化'
        labels = ('持续起飞  F1470', '进入外景  F1929')
    elif mode == 1:
        first,end = 1929,2016
        X = lambda z: 30+564*(z-2122)/420
        Y = lambda y: 299-(y-272)*1.09
        # Side silhouette of the section, anchored at the two mapped portals.
        # The route through occluded ice is an inference, not a camera sample.
        outline = [(2122,280),(2162,280),(2185,290),(2203,295),(2217,306),
                   (2228,306),(2254,326),(2265,337),(2276,339),(2299,362),
                   (2312,367),(2316,371),(2319,381),(2326,384),(2335,389),
                   (2344,387),(2350,380),(2356,376),(2360,349),(2371,340),
                   (2375,335),(2392,326),(2401,315),(2409,314),(2421,297),
                   (2428,295),(2440,282),(2463,280),(2497,280),(2524,277.6),
                   (2528,280),(2542,280)]
        profile([(X(z),Y(y)) for z,y in outline])
        pts = [(X(z),Y(y)) for _,y,z in pos[first:end+1,:3]]
        line(pts, BG, 8)
        line([(X(2316),Y(371)-6), (X(2316)-24,103), (X(2316)-36,103)], DIM)
        line([(X(2360),Y(349)+6), (X(2360)+20,266), (X(2360)+32,266)], DIM)
        title, note = '冰脊侧剖', '青色段为冰内路径推算'
        labels = ('遮挡  F1952–1957', '触雪约  F1976.5')
    else:
        first,end = 1986,END-1
        # The exact centreline of the same non-uniform snow grid used in VR.
        g = field()
        z, x = g[:,0,2], g[0,:,0]
        height = g[:,np.argmin(abs(x)),1]
        low,high = min(2517.85, float(pos[first,2])-.2),2530.33
        X = lambda v: 30+(v-low)*564/(high-low)
        Y = lambda y: 300-(y-277.34)*45.2
        samples = np.linspace(low,high,660)
        h = np.interp(samples,z,height)
        lip = float(np.interp(2527.836,z,height))
        depth = lip-float(height[(z>2518.836)&(z<2527.836)].min())
        stop = float(pos[2016,2])
        snow = float(np.interp(stop,z,height))
        assert abs(depth-2.4)<.05, depth
        line([(30,Y(280)), (594,Y(280))], GRID)
        profile([(X(z0),Y(v)) for z0,v in zip(samples,h)])
        pts = [(X(z0),Y(y)) for _,y,z0 in pos[first:end+1,:3]]
        line(pts, BG, 7)
        title, note = '冲沟侧剖', f'坑最深 {depth:.1f} 米'
        labels = ('贴沿滑停  F2016', '右手扣沿  F2107')
    line(pts, '#637f91', 3)
    if mode == 1:
        line(pts[1952-first:1959-first], ICE, 5)
    pic = pic.resize((624,483),Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(pic)
    txt(d,26,37,title,26)
    txt(d,598,37,note,20,DIM,'li','rm')
    if mode == 0:
        txt(d,30,91,f'最高 {pos[peak,1]:,.0f} 米  ·  F{peak}',19,ICE)
    if mode == 1:
        txt(d,X(2316)-44,103,'入冰',20,ICE,'zh','rm')
        txt(d,X(2360)+39,266,'出冰',20,ICE)
    if mode == 2:
        txt(d,30,86,'橙点跟随视点',19,DIM,'li')
        txt(d,30,118,f'停点雪面低于坑沿 {lip-snow:.2f} 米',19,ICE,'li')
        sx,sy=X(stop),Y(snow)
        d.ellipse((sx-4,sy-4,sx+4,sy+4),fill=ICE)
    txt(d,26,333,labels[0],19,DIM,'li')
    txt(d,598,333,labels[1],19,DIM,'li','rm')
    d.line((26,365,598,365),fill=GRID,width=1)
    txt(d,26,399,'模型估速',19,DIM,'li')
    txt(d,335,399,'场内高度',19,DIM,'li')
    return pic,first,[(float(x)+panel[0],float(y)+panel[1]) for x,y in pts],pos


@lru_cache(None)
def base():
    page = Image.new('RGB',(W,H),BG)
    d = ImageDraw.Draw(page)
    txt(d,48,59,'初次飞行',42)
    d.line((248,39,248,79),fill=GRID,width=2)
    txt(d,274,60,'失速与穿山',30,DIM,'li')
    txt(d,1872,58,'钢铁之躯   /   第一人称 360°',24,DIM,'li','rm')
    txt(d,49,119,'第一视角',23,DIM)
    txt(d,184,119,'全景截取',20,MUTED,'li')
    txt(d,1248,119,'电影原片',23,DIM)
    txt(d,1249,433,'画面与英文原声同步',20,DIM)
    txt(d,1871,433,'原速',20,ICE,'zh','rm')
    txt(d,1872,1029,'原片同一外景   F1929 – 2046   ·   118 帧',20,DIM,'li','rm')
    return page, json.loads(Path('work/track_speed.json').read_text())['speed']


def overlay(k):
    mode = 0 if k<1929 else 1 if k<1986 else 2
    backdrop,speed = base()
    img = backdrop.copy()
    d = ImageDraw.Draw(img)
    pic,first,pts,p = chart(mode)
    img.paste(pic,panel[:2])
    ix = k-first
    color = ICE if 1952<=k<1958 else FIRE
    txt(d,1216,117,next(t for f,t in reversed(ACTIONS) if f<=k),26,color,'zh','rm')
    txt(d,1871,117,'F '+str(k)+'   '+clock(k),22,FG,'num','rm')
    if ix>0:
        d.line(pts[:ix+1],fill=FIRE,width=4,joint='curve')
    if mode==1 and k>=1953:
        d.line(pts[1952-first:min(ix,1958-first)+1],fill=ICE,width=5,joint='curve')
    point(d,*pts[ix],color)
    txt(d,1274,899,f'{speed[k]:,.1f} m/s',30,FG,'b')
    txt(d,1583,899,f'{p[k,1]:,.1f} m',30,FG,'b')
    xx = lambda n: round(48+(n-FR)/(COUNT-1)*1824)
    d.line((48,984,1872,984),fill='#304352',width=6)
    d.line((48,984,xx(k),984),fill=FIRE,width=6)
    d.line((xx(1952),984,xx(1958),984),fill=ICE,width=6)
    for cue in (1929,2047,2137,2245):
        d.rectangle((xx(cue)-1,978,xx(cue)+1,990), fill=BG)
    d.ellipse((xx(k)-8,976,xx(k)+8,992),fill=FG)
    txt(d,48,1028,clock(k-FR)+'  /  '+clock(COUNT),22,DIM,'num')
    txt(d,xx(1955),1028,'山体遮挡',19,ICE,'zh','mm')
    return np.array(img)


def validate(pano):
    v,a = streams(pano)
    assert v['width']==v['height']*2 and int(v['nb_frames'])==COUNT
    assert Fraction(v['avg_frame_rate'])==RATE and a['codec_name']=='aac'
    assert int(a['sample_rate'])==48000 and a['channels']==2
    for track in (v,a):
        assert track['start_pts']==0 and duration(track)==COUNT/RATE
    # Validate the soundtrack on both sides of the ridge and at the final step.
    with wave.open('work/sound_master.wav','rb') as wav:
        assert (wav.getnchannels(),wav.getframerate(),wav.getsampwidth())==(2,48000,2)
        wav.setpos(FR*2002)
        source=np.frombuffer(wav.readframes(COUNT*2002),'<i2').reshape(COUNT,-1)
    pcm=sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(pano),
                         '-map','0:a:0','-f','s16le','-'])
    decoded=np.frombuffer(pcm,'<i2',source.size).reshape(source.shape)
    correlations=[]
    for n in [1790,1952,1968,2025,2220,2310,2347]:
        p=slice(n-FR,n-FR+18)
        correlations.append(float(np.corrcoef(source[p].ravel(),decoded[p].ravel())[0,1])
                            if np.ptp(decoded[p].astype('f')) else 0.)
    if not all(c>.95 for c in correlations):
        raise ValueError('Expected the uninterrupted F1747–2364 audio. Regenerate the 618-frame sample. '+str(correlations))
    return correlations


def projection():
    fov=102.
    vf=2*math.degrees(math.atan(math.tan(math.radians(fov/2))*big[3]/big[2]))
    return f'v360=input=equirect:output=flat:w={big[2]}:h={big[3]}:h_fov={fov}:v_fov={vf}:interp=lanczos'


def reader(source,vf,count,frame=0):
    args=['ffmpeg','-nostdin','-v','error','-threads','3']
    if frame:args+=['-ss',f'{(frame-.05)/float(RATE):.9f}']
    return sp.Popen(args+['-i',str(source),'-an','-frames:v',str(count),'-filter_threads','3','-vf',vf,
        '-fps_mode','passthrough','-threads:v','2','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)


def read_into(dst,src,box):
    x,y,w,h=box
    raw=src.stdout.read(w*h*3)
    if len(raw)!=w*h*3:raise IOError('Unexpected end of clip')
    dst[y:y+h,x:x+w]=np.frombuffer(raw,dtype='u1').reshape((h,w,3))


def frames(pano,first,count):
    eye=reader(pano,projection(),count,first-FR)
    film=reader(orig,f'crop=1920:800:0:140,scale={small[2]}:{small[3]}:flags=lanczos',count,first)
    try:
        for k in range(first,first+count):
            rgb=overlay(k)
            read_into(rgb,eye,big)
            read_into(rgb,film,small)
            yield rgb
        assert eye.wait()==0 and film.wait()==0
    finally:
        for process in (eye,film):
            if process.poll() is None:
                process.terminate()
                process.wait()


def run(pano,output):
    validate(pano)
    assert output.resolve() not in (Path(orig).resolve(),pano.resolve())
    output.parent.mkdir(parents=True,exist_ok=True)
    target=output.with_suffix('.inprogress.mp4')
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-framerate',str(RATE),
         '-video_size','1920x1080','-i','-','-i',str(pano),'-map','0:v:0','-map','1:a:0',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1',
         '-c:v','libx264','-crf','16','-preset','fast','-threads:v','6',
         '-color_trc','bt709','-color_primaries','bt709','-colorspace','bt709','-color_range','tv',
         '-g','48','-c:a','copy','-metadata:s:a:0','language=eng','-movie_timescale','48000',
         '-video_track_timescale','48000','-movflags','+faststart',str(target)]
    with sp.Popen(cmd,stdin=sp.PIPE) as dst:
        for k,rgb in enumerate(frames(pano,FR,COUNT),FR):
            dst.stdin.write(rgb.tobytes())
            if k%120==0:print('frame',k,flush=True)
        dst.stdin.close()
        assert dst.wait()==0
    v,a=streams(target)
    assert int(v['nb_frames'])==COUNT and duration(v)==duration(a)==COUNT/RATE
    assert packet_hash(target)==packet_hash(pano)
    target.replace(output)
    print(output,COUNT,'frames, original English AAC copied')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pano',type=Path,default=main)
    p.add_argument('--output',type=Path,default=movie)
    p.add_argument('--proof',type=Path,metavar='DIR',help='Render sample stills only')
    args=p.parse_args()
    if args.proof:
        validate(args.pano)
        args.proof.mkdir(exist_ok=True,parents=True)
        for k in (1810,1929,1955,1977,2016,2252,2340,2355,2364):
            pic,=frames(args.pano,k,1)
            Image.fromarray(pic).save(args.proof/f'duo{k}.jpg',quality=89)
    else:
        run(args.pano,args.output)
