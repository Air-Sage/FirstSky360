from pathlib import Path
import uuid, json, subprocess, sys
w=Path('work/dream')
project=json.loads((w/'canvas.json').read_text())['data']['project']['projectId']
def uid():return str(uuid.uuid4())
if not (w/'ids.json').exists():
    (w/'ids.json').write_text(json.dumps(dict(nid='node_'+uuid.uuid4().hex[:10],uid=uid(),sid=uid(),project=project)))
d=json.loads((w/'ids.json').read_text());assert project==d['project']
prompt="""12秒、单一连续镜头，写实胶片电影的第一人称飞行视点，作为360度合成的前方云层动态底片。摄影机就是飞行者的眼睛，面对上方蓝天向前急速穿云，画面中只有天空、真实大气与云。视线消失点固定在画面正中心，超广角直线投影镜头，不旋转不歪斜不变焦，摄影机高速真实位移带来强烈向外围掠过的近景视差。0到1秒，起始于一团逆光的白色雪雾之中，细小冰晶从中心向四周散开。1到5秒，冲出雾层，午后阳光从左上角照入，高耸的积云山谷在两侧，云顶银白耀眼，云底有层次丰富的冷灰蓝阴影，蓝绿色高空，摄影视点沿云间缝隙飞速向上。5到9秒，突然二次加速，一道短暂的半透明白色水汽凝结环向四周迅速扩散，从视野边缘掠过，近处云丝极速掠过两侧，远处云峰仍然清楚。9到12秒，直冲进前方巨大的暖白色积云，迅速被亮白色雾气完全吞没直至尾帧。全片质感连贯、写实自然曝光、真实体积光与空气透视，瞬时真实的速度模糊。画面内不要出现任何人物、肢体、飞船、飞机、地面、文字、边框、水印或仪表，禁止慢动作、剪辑、抽象科幻光线、彩虹隧道。无需对白或配乐。"""
args=['dreamina-canvas','node','create','video','--project-id',project,'--node-id',d['nid'],'--update-id',d['uid'],'--submit-id',d['sid'],'--mode','t2v','--model','seedance_2.6','--ratio','16:9','--resolution','1080p','--duration','12','--count','1','--title','二次起飞 · 第一视角穿云音爆','--prompt',prompt,'--non-interactive','--format','json','--run']
if len(sys.argv)>1:args+=['--credit-ceiling',sys.argv[1]]
r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
y=json.loads(r.stdout)
print({k:y.get(k) for k in ['ok','error','creditConfirmation','partialData']},'status',r.returncode,flush=True)
print('keys',list(y.get('data',{})),d)
sys.exit(r.returncode)
