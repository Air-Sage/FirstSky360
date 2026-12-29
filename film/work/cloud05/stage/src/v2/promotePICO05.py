from pathlib import Path as P
import os,sys,shutil,json,subprocess as sp
root=P(__file__).resolve().parents[4].parent
folder=root/'delivery/05_翻身掠地'
assert root.name=='film',root
path=root.parent/'复制到PICO.command'
cache=P('work/v05')
hand=cache/'old-root.command'
prior=path.read_text()
if not hand.exists():
    assert prior.startswith('#!/bin/zsh') and '04 is the current edition.' in prior and 'exec /bin/zsh "$current"' in prior
    shutil.copy2(path,hand)
def run(high):
    lead=hand.read_text().split('# 04 is the current edition.')[0]
    pick='复制05高帧率版到PICO.command' if high else '复制05原帧率版到PICO.command'
    return lead+'''# Latest approved local release. The two alternate versions keep their own shortcuts.
folder="${0:A:h}/film/delivery/05_翻身掠地"
current="$folder/'''+pick+'''"
if [[ ! -x "$current" ]]; then
  current="$folder/复制05原帧率版到PICO.command"
fi
if [[ ! -x "$current" ]]; then
  printf '%s\\n' '找不到 05 版复制脚本。请检查影片目录。'
  exit 1
fi
exec /bin/zsh "$current" "$@"
'''
assert prior in [hand.read_text(),run(False),run(True)],'Root script changed independently'
high='--smooth' in sys.argv or prior==run(True)
tag='smooth' if high else 'release'
doc=json.loads((cache/(tag+'-audit.json')).read_text())
assert doc['passed'] and (folder/doc['file']).stat().st_size==doc['size']
new=run(high)
if high:assert (cache/'earth-smooth.json').is_file()
if prior!=new:
    tmp=path.parent/'.pico05.command.staging'
    assert not tmp.exists()
    tmp.write_text(new)
    tmp.chmod(path.stat().st_mode & 0o777)
    sp.run(['/bin/zsh','-n',str(tmp)],check=True)
    assert doc['file'] in sp.check_output([str(tmp),'--check'],stdin=sp.DEVNULL,text=True)
    assert prior==path.read_text()
    tmp.replace(path)
result=sp.check_output([str(path),'--check'],stdin=sp.DEVNULL,text=True)
assert doc['file'] in result
print(path,result)
