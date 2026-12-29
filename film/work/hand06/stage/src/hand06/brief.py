"""A short, offline production note. Use only the user's local film and actual 06 output."""
import sys,os,json,subprocess as sp,base64
from pathlib import Path as P
import numpy as np
from finish_studio import poses,dest,movie,digest
stage=P('work/qa')
photos=json.loads((stage/'photos.json').read_text())
model=json.loads((stage/'blender.json').read_text())
assert model['sha256']==digest(dest/model['file'])
assert not json.loads((stage/'portable.json').read_text())['issues']['numErrors']
report=json.loads(P('../pivot/work/refs/film_review/full_pivot.json').read_text())
assert report['hands_checked']==19524 and not report['hits']
assert json.loads(P('work/hand/close/qa.json').read_text())['tests']==726
motion=np.loadtxt('../pivot/work/qa/contact_live.tsv')
assert (motion[motion[:,2]>0,0].min(),motion[motion[:,0]==3026,1][0])==(3026,.087)
range_=motion[(motion[:,0]>=3026)&(motion[:,0]<=3225),1]
assert range_.min()>-.88 and range_.max()<.09
assert [int(motion[motion[:,0]==f,2][0])for f in (3026,3036,3042)]==[12,79,157]
reach=np.loadtxt(stage/'edge.tsv')
for k,first in [(1,2107),(0,2233)]:
    checks=reach[(reach[:,1]==k)&(reach[:,0]>=first)&(reach[:,0]<=2257),3:8]
    assert len(checks)==(2257-first)*2+1 and (np.abs(checks)<1).all()
fs=[3013,3026,3036,3050]
texts=['四指开始收拢','拳峰触雪','拇指内收','握紧蓄力']
desc=['手背与甲床','半握时的指缝','握紧时高低不同的拳峰','收拢后的虎口','展开的掌纹和指腹','拳峰正面']
studio=[]
for i,(_key,key)in enumerate(poses):
    url=f'手模参考/{key}.png'
    assert photos[key]['sha256']==digest(dest/url)
    studio.append(f'<button aria-pressed="{str(i==2).lower()}" data-src="{url}" data-alt="{desc[i]}">{key[3:]}</button>')
def uri(buf):return 'data:image/jpeg;base64,'+base64.b64encode(buf).decode()
def poster(file,f):
    return uri(sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-ss',str(f),'-i',file,'-an','-frames:v','1','-vf','scale=960:-2:flags=lanczos','-q:v','2','-c:v','mjpeg','-f','image2pipe','-']))
def ref(f):
    return uri(sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',f'{(f-.05)*1001/24000:.9f}','-i',dest.parent/'FirstFlight_1080p_EN_ZH.mp4','-an','-frames:v','1','-vf','crop=678:560:864:151,scale=508:420:flags=lanczos','-q:v','1','-c:v','mjpeg','-f','image2pipe','-']))
def hand(f):
    return uri(sp.check_output(['ffmpeg','-nostdin','-v','error','-i',stage/tag/f'{f}_right.jpg','-vf','crop=460:380:185:88','-q:v','1','-frames:v','1','-c:v','mjpeg','-f','image2pipe','-']))
tag='decoded' if '--decoded'in sys.argv else 'pivot'
a=''.join(f'<img src="{ref(f)}" alt="原片第 {f} 帧">' for f in fs)
b=''.join(f'<div><img src="{hand(f)}" alt="第一视角第 {f} 帧"><span><b>F{f}</b>{txt}</span></div>'for f,txt in zip(fs,texts))
s=P('src/hand06/brief.html').read_text()
slow='FirstFlight_06_Contact_Slow_1080p.mp4'
if (dest/slow).is_file():
    spec=json.loads(P('work/contact/motion.json').read_text())
    assert spec['approved'] and digest(dest/slow)==spec['sha256'] and spec['scene']==digest(dest/'FirstFlight_06_Contact.blend')
    parts=''.join(f'<button type="button" data-land="{f}">{txt} <span>F{f}</span></button>' for f,txt in zip([3013,3026,3036,3043],['收指','触雪','拇指内收','扣合']))
    side=f'''<section class="section" id="contact"><div><div class="kicker">侧面对照</div><h2>拳峰如何承重</h2><p>左边截取电影画面，右边用第一视角影片里的手和护腕，从侧面补拍。可用下方按钮切换半速和原速。</p><p class="aside">左边每个原片画面保持两帧。右边按高帧率重算每半帧的手势，摄影机、灯光、雪粒和碎石为对照单独布置。</p><div class="marks">{parts}</div></div><figure class="land"><video preload="metadata" muted controls playsinline loop poster="{poster(dest/slow,3.68)}" src="{slow}" aria-label="右拳触雪半速回放" id="side"></video><figcaption><button class="rate" aria-pressed="true" data-speed="1">半速</button><button class="rate" aria-pressed="false" data-speed="2">原速</button><a href="{slow}">单独播放 ↗</a></figcaption><p class="aside" aria-live="polite" id="actualSpeed"></p></figure></section>'''
    s=s.replace('%%SIDE%%',side)
else:
    s=s.replace('%%SIDE%%','')
movies=[]
for file,title,body,time in ((movie,'手模环拍','12 秒静音演示，摄影机从手背绕向掌心。',2.25),('FirstFlight_06_Hand_Comparison_1080p.mp4','动作对照','右手特写、原片和模拟头显同时播放。',1.03)):
    if not (dest/file).is_file():continue
    cover=poster(dest/file,time)
    movies.append(f'<figure><h3>{title}</h3><video controls preload="metadata" playsinline poster="{cover}" src="{file}" aria-label="{title}"></video><p>{body} <a href="{file}">单独播放 ↗</a></p></figure>')
video=('<section class="video"'+(' style="grid-template-columns:minmax(0,900px);justify-content:center"'if len(movies)==1 else '')+'>'+''.join(movies)+'</section>')if movies else ''
link='<a href="00_初次飞行_06.html">返回正片 ↗</a>' if (dest/'00_初次飞行_06.html').exists()else ''
msg='下排取自原帧率 8K 正片。' if tag=='decoded' else '下排取自 8K 编码前渲染。'
for k,v in dict(FULL=link,SOURCE=a,RIG=b,POSES=''.join(studio),VIDEO=video,ORIGIN=msg).items():
    assert '%%'+k+'%%'in s
    s=s.replace('%%'+k+'%%',v)
assert '%%' not in s
out=dest/'03_手部建模记录.html'
tmp=out.with_suffix('.partial');tmp.write_text(s);tmp.replace(out)
print('Hand note',out.stat().st_size,'bytes',len(movies),'videos')
