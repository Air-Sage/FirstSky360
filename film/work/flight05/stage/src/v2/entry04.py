"""Make version 04 discoverable. Earlier releases and their hashes remain intact."""
from pathlib import Path as P
import sys,os,subprocess as sp,json,shutil
film=P('../../..').resolve();project=film.parent
dest=film/'delivery/04_远跃与太空'
hfr='--smooth' in sys.argv
local=P('work/v04')
for name in (['release']+(['smooth']if hfr else [])):
    a=json.loads((local/(name+'-audit.json')).read_text())
    assert a['passed'] and (dest/a['file']).stat().st_size==a['size']
assert json.loads(P('work/guide04/qa.json').read_text())['errors']==[]
assert json.loads(P('work/theater/verified-archive.json').read_text())['passed']
assert all((dest/file).exists()for file in ['FirstFlight_04_8K_360.mp4','00_初次飞行_04.html','FirstFlight_04_Review.html','FirstFlight_04_Trajectory.html','复制完整版到PICO.command'])
def promote(file,data):
    tmp=file.parent/('.'+file.name+'.tmp04')
    assert not tmp.exists()
    tmp.write_text(data)
    tmp.chmod(file.stat().st_mode & 0o777)
    tmp.replace(file)
start='<!-- 初次飞行04 BEGIN -->'
finish='<!-- 初次飞行04 END -->'
for folder in (film,project):
    path=folder/'README.md'
    orig=path.read_text()
    prefix=os.path.relpath(dest,folder)+'/'
    old=local/('previous_'+folder.name+'.md')
    if not old.exists() and start not in orig:shutil.copyfile(path,old)
    if start in orig:
        assert finish in orig
        before,block=orig.split(start,1);orig=before.rstrip()+'\n\n'+block.split(finish,1)[1].lstrip()
    assert orig.startswith('# ')
    title,body=orig.split('\n',1)
    hfr_extra=f'　[8K 高帧率版]({prefix}FirstFlight_04_8K_48fps_360.mp4)'if hfr else ''
    note='高帧率版把同一条轨迹的半帧也逐一渲染，原片每帧均对应其中一个偶数帧。' if hfr else ''
    area=f"""{start}
## 04 远跃与太空

[进入 04 观影页]({prefix}00_初次飞行_04.html)　[8K 原帧率版]({prefix}FirstFlight_04_8K_360.mp4){hfr_extra}　[原片、全景与白模联播]({prefix}FirstFlight_04_Review.html)

03:23.578，英语双声道，画面内嵌 15 条简体中文字幕。全景为单目 360°，在头显中可转头环顾。{note}

[同帧比较三跳与太空段]({prefix}FirstFlight_03_vs_04.mp4)　[打开白模轨迹台]({prefix}FirstFlight_04_Trajectory.html)　[逐帧数据]({prefix}FirstFlight_04_Frames.csv)

- 00:52 三次跳跃沿用原来的高度曲线和落地帧。水平跨度约 200、360、801 米。按 T 在联播页直接看三次跳跃。
- 01:12 从高空失速到穿山，02:13 从蹬地到穿云，02:38 开始越崖贴水，02:48 开始峡谷穿拱。
- 03:14 云顶悬停后冲出大气层。按 O 从这里看地球弧线的变化。按 1 切回全景。
- 轨迹距离和速度来自预演模型。四处地理切场不计入路程，云顶与地球弧面使用连续轨迹。头显字幕固定在起始朝向的前方。

## 此前版本与制作记录
{finish}"""
    promote(path,title+'\n\n'+area+'\n\n'+body.lstrip())
    for link in __import__('re').findall(r'\]\(([^)]+)\)',area):assert (folder/link).is_file(),link
# Keep the original script intact as the fallback. Route the existing shortcut
# to the verified 04 movie only for a normal launch or explicit local check.
path=project/'复制到PICO.command'
backup=local/'original-pico.command'
if not backup.exists():
 assert 'exec /bin/zsh' not in path.read_text()
 shutil.copy2(path,backup)
s=backup.read_text()
header="""# 04 is the current edition. Use the trajectory folder shortcut for HFR.
current="${0:A:h}/film/delivery/04_远跃与太空/复制完整版到PICO.command"
if [[ -x "$current" ]] && [[ "$#" == 0 || "$#" == 1 && "${1:-}" == "--check" ]]; then
  exec /bin/zsh "$current" "$@"
fi
if [[ "${1:-}" == "--check" ]]; then
  printf '%s\\n' '04 版尚不可用。'
  exit 1
fi
"""
text=s.replace('set -u\n','set -u\n'+header)
if path.read_text() not in (s,text):raise ValueError('Project shortcut changed separately; preserving it.')
sp.run(['/bin/zsh','-n'],input=text,text=True,check=True)
if text!=path.read_text():promote(path,text)
sp.run([str(path),'--check'],check=True,stdin=sp.DEVNULL)
print('Updated both project guides and validated the one-click PICO command.')
