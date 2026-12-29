"""Compile the offline 06 viewer with a per-exposure film clock."""
from pathlib import Path as P
import re, json, sys, csv, base64, os, subprocess as sp
from urllib.parse import unquote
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
data=dict(cut=[round(float(r[0])*2) for r in cuts('work/reel/lens.tsv')],
          grip=[round(r[4],5) for r in json.loads(P('work/studio/turn/framing.json').read_text())],
          touch=[contact.get(i+5964,0) for i in range(192)],
          speed=[round(s,3) for s in json.loads(P('work/track_speed.json').read_text())['speed']],
          head=[[round(float(q),3)for q in r[1:3]]for r in cuts('work/mirror04/head.tsv')])
with P('work/quad04/frames.csv').open(encoding='utf-8-sig')as r: names,*rows=csv.reader(r)
assert names[28]=='已跃水平位移(m)' and names[16]=='倾斜角(°)' and names[12]=='视点Y或海拔(m)'
assert all(int(r[0])==i for i,r in enumerate(rows))
data.update(leaps=[round(float(r[28] or 0))for r in rows[1269:1463]],
            turn=[round(-float(r[16]),1)for r in rows[4686:]],alt=[round(float(r[12])/1000,1)for r in rows[4690:]])
assert list(map(len,data.values()))==[960,288,192,4881,4881,194,195,191]
assert data['touch'][88]==12 and not any(data['touch'][:88])
assert [data['leaps'][t-1269]for t in (1321,1378,1462)]==[200,360,801] and data['turn'][-1]==180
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
