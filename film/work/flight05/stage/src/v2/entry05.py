"""Make local entry points route to the verified roll edition. Keep existing documentation below."""
import os,re,shutil,sys,subprocess as sp,json
from pathlib import Path as P
film=P('../../..').resolve()
project=film.parent
dest=film/'delivery/05_翻身掠地'
cache=P('work/v05')
high='--smooth' in sys.argv
test=json.loads(P('work/guide05/qa.json').read_text())
assert not test['errors'] and test['smooth']==high
assert json.loads(P('work/theater/verified-archive.json').read_text())['passed']
assert 'PASS. Both timelines' in P('work/theater/longstudio_final.log').read_text()
for name in ['release']+(['smooth']if high else []):
 r=json.loads((cache/(name+'-audit.json')).read_text())
 assert r['passed'] and r['size']==(dest/r['file']).stat().st_size
def write(path,doc):
 if doc==path.read_text():return
 tmp=path.parent/('.'+path.name+'.tmp05')
 assert not tmp.exists()
 tmp.write_text(doc);tmp.chmod(path.stat().st_mode&0o777);tmp.replace(path)
for folder in (project,film):
 path=folder/'README.md'
 s=path.read_text();bak=cache/('previous_'+folder.name+'.md')
 if not bak.exists():shutil.copyfile(path,bak)
 start='<!-- 初次飞行05 BEGIN -->';stop='<!-- 初次飞行05 END -->'
 if start in s:
    title,tail=s.split(start,1);s=title.rstrip()+'\n\n'+tail.split(stop,1)[1].lstrip()
 title,body=s.split('\n',1)
 assert title.startswith('# ') and '<!-- 初次飞行04 BEGIN -->' in body
 pf=os.path.relpath(dest,folder)+'/'
 cmd='复制05高帧率版到PICO.command' if high else '复制05原帧率版到PICO.command'
 hfr=f'[8K 高帧率版]({pf}FirstFlight_05_8K_48fps_360.mp4)　' if high else ''
 text=f"""{start}
## 05 翻身掠地

[打开观影页]({pf}00_初次飞行_05.html)　{hfr}[8K 原帧率版]({pf}FirstFlight_05_8K_360.mp4)　[复制到 PICO]({pf}{cmd})

03:23.578，英语原声，简体中文字幕。在头显里选 **360° 单目 2D**。可转头环顾，位置跟随影片中的预设路径。

- 按 **O** 从云顶看翻身。地球从右侧转到头顶，最后背朝地表。按 **L** 循环本段。分解栏可停在 23°、90°、145°、180°。
- 按 **T** 看三跳。三次水平跨度约为 200、360 和 801 米。跳跃高度和落地时间与 04 版相同。
- 在[三屏联播]({pf}FirstFlight_05_Review.html)里按 **O** 可以同时看原片、全景和人物跟拍。打开[三维轨迹台]({pf}FirstFlight_05_Trajectory.html)切换全局、分段、跟随和第一视角。
- 从原片连续 129 帧地球弧线拟合视角，约 145° 后按照背朝地球的姿态补完。全程的速度和距离来自模型推演。

[12 秒翻身对照]({pf}FirstFlight_04_vs_05_Roll.mp4)　[39 秒动作剪辑]({pf}39秒动作试看/FirstFlight_05_Highlights_48fps_1080p.mp4)　[4K 四路对照]({pf}FirstFlight_05_Quad_4K.mp4)　[轨迹复核与图解]({pf}05_全程轨迹复核.md)　[逐帧数据]({pf}FirstFlight_05_Frames.csv)
{stop}"""
 for ref in re.findall(r'\]\(([^)]+)\)',text):assert (folder/ref).is_file(),ref
 part,sep,tail=body.partition('<!-- 初次飞行04 END -->')
 if sep:
    part=part.replace('## 04 远跃与太空','## 04 远跃与太空（末段地平线稳定）') if '## 04 远跃与太空\n' in part else part
    if high and 'FirstFlight_04_8K_48fps_360.mp4' not in part:
        assert (dest.parent/'04_远跃与太空/FirstFlight_04_8K_48fps_360.mp4').is_file()
        link='[8K 原帧率版]('+os.path.relpath(dest.parent/'04_远跃与太空/FirstFlight_04_8K_360.mp4',folder)+')'
        part=part.replace(link,link+'　'+link.replace('原帧率','高帧率').replace('8K_360','8K_48fps_360'))
    body=part+sep+tail.replace('最新观影索引','此前版本观影索引')
 write(path,title+'\n\n'+text+'\n\n'+body.lstrip())
 print('Published',path)
