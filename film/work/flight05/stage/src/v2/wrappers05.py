from pathlib import Path as P
import subprocess as sp,json,sys,os
root=P(__file__).resolve().parents[2]
dest=root.parents[2]/'delivery'/'05_翻身掠地'
old=dest.parent/'04_远跃与太空'
template=(old/'复制完整版到PICO.command').read_text().replace('初次飞行 04 · 远跃与太空','初次飞行 05 · 翻身掠地').replace('flight04','flight05').replace('transfer04.py','transfer05.py')
for name,tag,arg,caption in [('复制12秒翻身试看到PICO.command','test','--test','12 秒 · 8K 高帧率翻身试看'),('复制05原帧率版到PICO.command','release','','8K 原帧率完整版'),('复制05高帧率版到PICO.command','smooth','--smooth','8K 高帧率完整版')]:
 if not (root/'work/v05'/(tag+'-audit.json')).is_file():continue
 f=dest/name
 doc=template.replace('8K 原帧率完整版',caption).replace('py "$@"','py '+arg+' "$@"')
 if not f.exists():f.write_text(doc)
 assert f.read_text()==doc
 f.chmod(0o755)
 sp.run(['/bin/zsh','-n',str(f)],check=True);sp.run([str(f),'--check'],check=True)
