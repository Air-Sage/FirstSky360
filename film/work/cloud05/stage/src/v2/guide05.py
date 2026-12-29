"""Build the small local chapter player. Reference only validated files in release mode."""
import math,os,json,sys,base64,csv,subprocess as sp
from pathlib import Path as P
from cloud_target import dest as cloud_release
import numpy as np
root=P('work/guide05')
dest=cloud_release
assert (root/'cover.jpg').is_file()
stamps=[(0,'舱门打开','回身看舱壁，再看向雪原'),(1254,'三连跳','连续蹬地，越过冰谷'),(1732,'失速与穿山','短暂失重，冰峰迎面逼近'),(2070,'撑起身体','手掌抵住雪沿，视线随身体抬起'),(3210,'二次起飞','先穿云，再冲破凝结环'),(3542,'低掠草原','从兽群之间加速掠过'),(3793,'贴海破浪','越过海崖，贴近波峰'),(4050,'峡谷穿拱','沿岩壁转向，穿过岩拱后拉起'),(4656,'翻身掠地','地球转到头顶，背朝地表加速')]
config=dict(guide='00_初次飞行_05.html',pov='FirstFlight_05_PICO_Preview_1080p.mp4',quad='FirstFlight_05_Quad_4K.mp4',movie='FirstFlight_05_8K_360.mp4',test='FirstFlight_05_Roll_12s_8K_48fps_360.mp4',review='FirstFlight_05_Review.html',map='FirstFlight_05_Trajectory.html',compare='FirstFlight_04_vs_05_Roll.mp4',data='FirstFlight_05_Frames.csv')
data=json.loads(P('work/track_speed.json').read_text())
rows=list(csv.reader((dest/config['data']).open(encoding='utf-8-sig')))
columns=rows.pop(0);lat=columns.index('已跃水平位移(m)')
assert len(rows)==4881
leaps=[round(float(r[lat])) if r[lat] else 0 for r in rows[1269:1463]]
alt=[round(float(r[12])/1000,1) for r in rows[4690:]]
assert [leaps[i-1269] for i in (1321,1378,1462)]==[200,360,801]
turn=[round(-float(r[16]),1) for r in rows[4686:]]
assert len(turn)==195 and turn[-1]==180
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
 assert json.loads(P('work/v05/release-audit.json').read_text())['passed']
 assert json.loads(P('work/theater/check04.json').read_text())['errors']==[]
for kind in ('pov','quad'):
 f=folder/config[kind]
 a=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,avg_frame_rate','-of','json',str(f)]))['streams']
 assert a[0]['nb_frames']=='4881' and a[0]['avg_frame_rate']=='24000/1001' and a[1]['codec_name']=='aac'
link=folder/config['guide']
src=P('src/v2/guide05.html').read_text()
for k,v in config.items():src=src.replace('%%'+k+'%%',v)
for k,v in [('art',cover),('leaps',json.dumps(leaps)),('alt',json.dumps(alt)),('turn',json.dumps(turn)),('stamps',json.dumps(stamps,ensure_ascii=False)),('line',line),('speed',json.dumps(samples.round(2).tolist(),separators=(',',':'))),('keys',json.dumps([(s['f'],s['label']) for s in data['stages']],ensure_ascii=False))]:
 src=src.replace('%%'+k+'%%',v)
if '--smooth' in sys.argv:
    hl="FirstFlight_05_8K_48fps_360.mp4"
    demo="FirstFlight_05_PICO_Preview_48fps_1080p.mp4"
    if not is_test:
        hlp=json.loads(P('work/v05/smooth-audit.json').read_text())
        assert hlp['passed'] and hlp['file']==hl and hlp['frame_count']==9762 and hlp['size']==(dest/hl).stat().st_size
        proxy=json.loads(P('work/mirror48/approved.json').read_text())
        assert proxy['passed'] and proxy['file']==demo and proxy['size']==(dest/demo).stat().st_size
        assert proxy['frames']==9762 and proxy['rate']=='48000/1001' and proxy['audio']==hlp['aac_sha256']
    elif not (folder/demo).exists():
        (folder/demo).symlink_to('../mirror48/demo.mp4')
    src=src.replace('class="full" href="FirstFlight_05_8K_360.mp4">8K 全景正片 ↗</a>', 'href="FirstFlight_05_8K_360.mp4">8K 原帧率 ↗</a><a class="full" href="'+hl+'">8K 高帧率 ↗</a>')
    src=src.replace('头显请选择 8K 正片，使用 360° 全景、单目 2D。','两部 8K 全景片均为 360° 单目 2D。原帧率为 23.976 帧/秒，高帧率为 47.952 帧/秒。')
    src=src.replace('<button data-view="pov" aria-pressed="true">模拟头显</button>','<button data-view="smooth" aria-pressed="true">模拟 48 帧</button><button data-view="pov" aria-pressed="false">模拟 24 帧</button>')
    src=src.replace('src="'+config['pov']+'"','src="'+demo+'"',1).replace("const src={pov:","const src={smooth:'"+demo+"',pov:").replace("let view='pov'","let view='smooth'")
    src=src.replace('</style>','@media(max-width:730px){.switch{flex:1}.switch button{flex:1;white-space:nowrap;padding:8px 7px}}@media(max-width:355px){.switch button{font-size:12px;padding:8px 3px}}\n</style>')
    src=src.replace('</style>','@media(max-width:620px){.links{display:grid;grid-template-columns:1fr 1fr;gap:9px}.links a{padding:8px 5px;border:1px solid #32454f;border-radius:6px;text-align:center}.links .full{padding:8px 5px}}\n</style>')
    if not is_test:
        for view in (demo,config['pov'],config['quad']):
            src=src.replace(view,view+'?v=cloud05')
        assert (dest/'05_云层修复对照.html').exists()
assert '%%' not in src
tmp=link.with_suffix('.tmp');tmp.write_text(src);tmp.replace(link)
print('Built',link,link.stat().st_size)
