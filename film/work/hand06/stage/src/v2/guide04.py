"""Build the small local chapter player. Reference only validated files in release mode."""
import math,os,json,sys,base64,csv,subprocess as sp
from pathlib import Path as P
import numpy as np
root=P('work/guide04')
dest=P('../../../delivery/04_远跃与太空')
assert (root/'cover.jpg').is_file()
stamps=[(0,'舱门打开','回身看舱壁，再看向雪原'),(1254,'三连跳','连续蹬地，越过冰谷'),(1732,'失速与穿山','短暂失重，冰峰迎面逼近'),(2070,'撑起身体','手掌抵住雪沿，视线随身体抬起'),(3210,'二次起飞','先穿云，再冲破凝结环'),(3542,'低掠草原','从兽群之间加速掠过'),(3793,'贴海破浪','越过海崖，贴近波峰'),(4050,'峡谷穿拱','沿岩壁转向，穿过岩拱后拉起'),(4656,'冲出大气层','冲出云顶，沿地球弧线向前飞')]
config=dict(guide='00_初次飞行_04.html',pov='FirstFlight_04_PICO_Preview_1080p.mp4',quad='FirstFlight_04_Quad_4K.mp4',movie='FirstFlight_04_8K_360.mp4',test='FirstFlight_04_Test_8K_360.mp4',review='FirstFlight_04_Review.html',map='FirstFlight_04_Trajectory.html',compare='FirstFlight_03_vs_04.mp4',data='FirstFlight_04_Frames.csv')
data=json.loads(P('work/track_speed.json').read_text())
rows=list(csv.reader((dest/config['data']).open(encoding='utf-8-sig')))
columns=rows.pop(0);lat=columns.index('已跃水平位移(m)')
assert len(rows)==4881
leaps=[round(float(r[lat])) if r[lat] else 0 for r in rows[1269:1463]]
alt=[round(float(r[12])/1000,1) for r in rows[4690:]]
assert [leaps[i-1269] for i in (1321,1378,1462)]==[200,360,801]
samples=np.array(data['speed']);assert len(samples)==4881
# Plot the high-speed end with a logarithmic scale. Only the label is a physical value.
speed=np.log1p(samples/20)
y=65-61*speed/np.max(speed)
line=' '.join(f'{i/4.88:.2f},{y[i]:.1f}' for i in range(0,4881,2))
cover='data:image/jpeg;base64,'+base64.b64encode((root/'cover.jpg').read_bytes()).decode()
def framefile(typ,i):
    if typ=='test':return P('../../../delivery')/('FirstFlight_PICO_Preview_1080p.mp4' if i=='pov' else 'FirstFlight_Quad_4K.mp4')
    return dest/config[i]
is_test='--dry' in sys.argv
if is_test:
 for i in ('pov','quad'):
    p=root/config[i]
    if not p.exists():p.symlink_to(os.path.relpath(framefile('test',i),root))
 folder=root
else:
 folder=dest
 for i,name in config.items():
    if i!='guide':assert (dest/name).is_file() and (dest/name).stat().st_size>0,name
 assert json.loads(P('work/v04/release-audit.json').read_text())['passed']
 assert json.loads(P('work/theater/check04.json').read_text())['errors']==[]
for kind in ('pov','quad'):
 f=folder/config[kind]
 a=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,avg_frame_rate','-of','json',str(f)]))['streams']
 assert a[0]['nb_frames']=='4881' and a[0]['avg_frame_rate']=='24000/1001' and a[1]['codec_name']=='aac'
link=folder/config['guide']
src=P('src/v2/guide04.html').read_text()
for k,v in config.items():src=src.replace('%%'+k+'%%',v)
for k,v in [('art',cover),('leaps',json.dumps(leaps)),('alt',json.dumps(alt)),('stamps',json.dumps(stamps,ensure_ascii=False)),('line',line),('speed',json.dumps(samples.round(2).tolist(),separators=(',',':'))),('keys',json.dumps([(s['f'],s['label']) for s in data['stages']],ensure_ascii=False))]:
 src=src.replace('%%'+k+'%%',v)
if '--smooth' in sys.argv:
    hl="FirstFlight_04_8K_48fps_360.mp4"
    demo="FirstFlight_04_PICO_Preview_48fps_1080p.mp4"
    if not is_test:
        hlp=json.loads(P('work/v04/smooth-audit.json').read_text())
        assert hlp['passed'] and hlp['file']==hl and hlp['frame_count']==9762 and hlp['size']==(dest/hl).stat().st_size
        proxy=json.loads(P('work/mirror48/approved.json').read_text())
        assert proxy['passed'] and proxy['file']==demo and proxy['size']==(dest/demo).stat().st_size
        assert proxy['frames']==9762 and proxy['rate']=='48000/1001' and proxy['audio']==hlp['aac_sha256']
    elif not (folder/demo).exists():
        (folder/demo).symlink_to('../mirror48/demo.mp4')
    src=src.replace('class="full" href="FirstFlight_04_8K_360.mp4">8K 全景正片 ↗</a>', 'href="FirstFlight_04_8K_360.mp4">8K 原帧率 ↗</a><a class="full" href="'+hl+'">8K 高帧率 ↗</a>')
    src=src.replace('头显请选择 8K 正片，使用 360° 全景、单目 2D。','两部 8K 全景片均为 360° 单目 2D。原帧率为 23.976 帧/秒，高帧率为 47.952 帧/秒。')
    src=src.replace('<button data-view="pov" aria-pressed="true">模拟头显</button>','<button data-view="smooth" aria-pressed="true">模拟 48 帧</button><button data-view="pov" aria-pressed="false">模拟 24 帧</button>')
    src=src.replace('src="'+config['pov']+'"','src="'+demo+'"',1).replace("const src={pov:","const src={smooth:'"+demo+"',pov:").replace("let view='pov'","let view='smooth'")
    src=src.replace('</style>','@media(max-width:730px){.switch{flex:1}.switch button{flex:1;white-space:nowrap;padding:8px 7px}}@media(max-width:355px){.switch button{font-size:12px;padding:8px 3px}}\n</style>')
    src=src.replace('</style>','@media(max-width:620px){.links{display:grid;grid-template-columns:1fr 1fr;gap:9px}.links a{padding:8px 5px;border:1px solid #32454f;border-radius:6px;text-align:center}.links .full{padding:8px 5px}}\n</style>')
if not is_test and P('work/v04/highlight-audit.json').exists():
    clip=json.loads(P('work/v04/highlight-audit.json').read_text())
    screen=json.loads(P('work/highlights04/approved.json').read_text())
    prefix='39秒动作试看/'
    assert clip['passed'] and screen['passed'] and clip['frame_count']==screen['frames']==1856
    for record in [clip,screen]:assert (dest/prefix/record['file']).stat().st_size==record['size']
    ref='<a href="'+config['test']+'">26 秒全景试看 ↗</a>'
    assert ref in src
    src=src.replace(ref,'<a href="'+prefix+screen['file']+'">39 秒动作试看 ↗</a>')
    src=src.replace('<div class="references">','<div class="references"><div class="shortcuts"><a href="'+prefix+clip['file']+'">39 秒高帧率全景 ↗</a>'+ref+'</div>')
    src=src.replace('</style>','.references{display:grid;grid-template-columns:auto auto;gap:4px 18px}.shortcuts{display:contents}@media(max-width:355px){.references{gap:4px 10px;font-size:11px}}\n</style>')
assert '%%' not in src
tmp=link.with_suffix('.tmp');tmp.write_text(src);tmp.replace(link)
print('Built',link,link.stat().st_size)
