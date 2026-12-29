from pathlib import Path as P
import subprocess as sp
import os,sys
dest=P('../../../delivery/04_远跃与太空')
original=dest/'复制26秒试看版到PICO.command'
for opt,title,filename in [('', '远跃与太空 · 8K 原帧率完整版', '复制完整版到PICO.command'), ('--smooth ', '远跃与太空 · 8K 高帧率完整版', '复制48帧版到PICO.command')]:
 if opt and '--smooth' not in sys.argv:continue
 s=original.read_text().replace('三跳与太空 · 8K 全景试看',title).replace('transfer04.py --test ','transfer04.py '+opt)
 s=s.replace('set -u\n','set -u\nexport PATH="/opt/homebrew/bin:$HOME/Library/Android/sdk/platform-tools:$PATH"\n')
 if opt:assert '--smooth' in s
 assert '--test' not in s
 path=dest/filename
 sp.run(['/usr/bin/python3','-B','src/v2/transfer04.py',*opt.split(),'--check'],check=True)
 tmp=path.with_suffix('.command.tmp')
 tmp.write_text(s);tmp.chmod(0o755)
 sp.run(['/bin/zsh','-n',str(tmp)],check=True)
 tmp.replace(path)
 sp.run([str(path.resolve()),'--check'],stdin=sp.DEVNULL,check=True)
 print('OK',path)
