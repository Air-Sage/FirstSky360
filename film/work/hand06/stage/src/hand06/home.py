"""Compile the offline 06 viewer with a per-exposure film clock."""
from pathlib import Path as P
import re, json, sys, csv, base64, struct, math, subprocess as sp
from fractions import Fraction as F
draft='--test' in sys.argv
target=P('../../../delivery/06_手部重制').resolve()
root=P('work/site-test/06_手部重制') if draft else target
root.mkdir(parents=True,exist_ok=True)
out=root/'00_初次飞行_06.html'
src=P('src/hand06')
qa=P('work/qa')
pictures=qa/('pivot' if draft else 'decoded')
def jpg(img):
    assert img.read_bytes()[:2]==b'\xff\xd8'
    return 'data:image/jpeg;base64,'+base64.b64encode(img.read_bytes()).decode()
def cuts(file):return [line.split() for line in P(file).read_text().splitlines() if line.strip()]
contact={round(float(r[0])*2):int(r[2]) for r in cuts('../pivot/work/qa/contact_live.tsv')}
poses=list(struct.iter_unpack('<24f', P('work/path.bin').read_bytes()))
assert len(poses)==9762 and all(q[3]==i/2 for i,q in enumerate(poses))

def world(q):
    x,y,z,f=q[:4]
    if 1632<=f<3542:
        z+=900  # Local ice coordinates were rebased within the shot.
    if f>=4590:
        radius=6371000
        arc=z/radius
        y,z=(radius+y)*math.cos(arc)-radius,(radius+y)*math.sin(arc)
    return x,y,z

points=list(map(world, poses))
native=json.loads(P('work/track_speed.json').read_text())['speed']
assert len(native)==4881
speed=[]
for i,v in enumerate(native):
    # Keep the exact readings shared with the white-model timeline. Estimate
    # the intervening exposure from its neighbours in the same location.
    a=2*i
    end=i+1 in (3542,3793,4050,4590,4881)
    b=a+1 if end else a+2
    mid=math.dist(points[a],points[b])*48000/(1001*(b-a))
    speed.extend((round(v,3),round(mid,3)))

def span(q):
    start=1269 if q[3]<=1321 else 1321 if q[3]<=1378 else 1378
    origin=poses[2*start]
    return round(math.hypot(q[0]-origin[0],q[2]-origin[2]))

data=dict(cut=[round(float(r[0])*2) for r in cuts('work/reel/lens.tsv')],
          grip=[round(r[4],5) for r in json.loads(P('work/studio/turn/framing.json').read_text())],
          touch=[contact.get(i+5964,0) for i in range(192)],
          speed=speed,
          head=[[round(float(q),3)for q in r[1:3]]for r in cuts('work/mirror04/head.tsv')])
with P('work/quad04/frames.csv').open(encoding='utf-8-sig')as r: names,*rows=csv.reader(r)
assert names[28]=='已跃水平位移(m)' and names[16]=='倾斜角(°)' and names[12]=='视点Y或海拔(m)'
assert all(int(r[0])==i for i,r in enumerate(rows))
data.update(leaps=[span(q) for q in poses[2*1269:2*1462+1]],
            turn=[round(-math.degrees(q[6]),1) for q in poses[2*4686:]],
            alt=[round(q[1]/1000,1) for q in poses[2*4686:]])
assert list(map(len,data.values()))==[960,288,192,9762,4881,387,390,390]
assert data['leaps'][::2]==[round(float(r[28])) for r in rows[1269:1463]]
assert data['turn'][::2]==[round(-float(r[16]),1) for r in rows[4686:]]
assert data['alt'][::2]==[round(float(r[12])/1000,1) for r in rows[4686:]]
assert all(abs(float(r[17])-speed[2*i])<.001 for i,r in enumerate(rows))
assert data['touch'][88]==12 and not any(data['touch'][:88])
assert [data['leaps'][2*(t-1269)]for t in (1321,1378,1462)]==[200,360,801] and data['turn'][-1]==180
assert data['cut']==[i for l,k in [(960,1032),(1536,1632),(2166,2262),(2982,3078),(4590,4638),(4767,4839)] for i in range(l*2,k*2)]
def card(f,t,v):
    return f'<a href="02_同帧对照.html#frame={f}&amp;view={v}"><figure><img alt="{t}，第 {f} 帧" src="{jpg(pictures / (str(f)+"_"+v+".jpg"))}"></figure><div class="tools"><strong>{t}</strong><span>F{f} ↗</span></div></a>'
gallery=''.join(card(*k)for k in [(1018,'四指收拢','right'),(1582,'云下前伸','head'),(2218,'手掌撑冰','right'),(3026,'拳峰触雪','right')])
js=(src/'home.js').read_text().replace('%%INFO%%',json.dumps(data,separators=(',',':'),allow_nan=False))
html=(src/'home.html').read_text().replace('%%JS%%',js).replace('%%IMAGES%%',gallery).replace('%%POSTER%%',jpg(pictures/'1582_head.jpg'))
assert '%%' not in html and 'https:' not in html
files={p.split('#')[0]for p in re.findall(r'(?:src|href)="([^"]+)"',html) if not p.startswith('data:')}|set(re.findall(r"src:'([^']+\.mp4)'",js))
for f in sorted(files):
    p=root/f
    if draft:
        if f.startswith('../'):
            parent=target.parent/'05_翻身掠地'
            link=root.parent/parent.name
            if not link.exists():link.symlink_to(parent)
        else:
            original=target/f
            if f=='FirstFlight_06_Trajectory.html' and not original.exists():
                original=(P('work/theater')/f).resolve()
            if not original.exists():
                original=target.parent/'05_翻身掠地'/f.replace('_06_','_05_')
                if not original.exists():
                    original=target.parent/'05_翻身掠地'/'FirstFlight_05_PICO_Preview_48fps_1080p.mp4'
            if p.is_symlink():p.unlink()
            assert not p.exists()
            p.symlink_to(original)
    assert p.is_file() and p.stat().st_size>20000,p
if not draft:
    for f,n,fps in [('PICO_Preview_48fps_1080p',9762,'48000/1001'),('PICO_Preview_1080p',4881,'24000/1001'),('Quad_4K',4881,'24000/1001'),('Hand_Comparison_1080p',960,'48000/1001'),('Contact_Slow_1080p',192,'24000/1001'),('Hand_Studio',288,'24/1')]:
        v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',root/('FirstFlight_06_'+f+'.mp4')]))['streams'][0]
        assert v['avg_frame_rate']==fps and int(v['nb_frames'])==n and int(v['duration_ts'])*F(v['time_base'])==n/F(fps),f
tmp=out.with_suffix('.writing.html')
tmp.write_text(html);tmp.replace(out)
print('Viewer prepared',out,len(files),'links',out.stat().st_size)
