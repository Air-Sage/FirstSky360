"""Expose only local, QA-passed editions through non-overwriting USB copy."""
from transfer import *
def setup(which):
    name,alias,title,*_=variants[which]
    path=folder/alias
    template='''#!/bin/zsh
set -u
export PATH="/opt/homebrew/bin:$HOME/Library/Android/sdk/platform-tools:$PATH"
cd -- "${0:A:h}/../../work/hand06/stage" || exit 1
printf '%s\\n' '初次飞行 06 · 手部重制 · LABEL' '请用 USB 连接 PICO 4 Ultra，开机并允许调试。头显中已有的影片会保留。'
/usr/bin/python3 -B src/hand06/transfer.py --KIND "$@"
code=$?
if [[ -t 0 ]]; then
  printf '%s' '按回车关闭窗口…'
  IFS= read -r answer
fi
exit "$code"
'''.replace('LABEL',title).replace('KIND',which)
    if not path.is_file():
        validate(which)
        tmp=path.with_suffix('.temp')
        with tmp.open('x')as fd:fd.write(template)
        tmp.chmod(0o755)
        check(tmp,name)
        tmp.replace(path)
    assert not path.is_symlink() and path.read_text()==template
    check(path,name)
def check(p,name):
    sp.run(['/bin/zsh','-n',p],check=True)
    msg=sp.check_output([str(p),'--check'],stdin=sp.DEVNULL,text=True)
    assert name in msg and '校验通过' in msg
    print(p,msg.strip(),flush=True)
def promote():
    path=film.parent/'复制到PICO.command'
    prior=stage/'work/qa/previous05.command'
    old=path.read_text()
    if not prior.exists():
        assert '05_翻身掠地' in old and '复制05高帧率版到PICO.command' in old and path.is_file()and not path.is_symlink()
        prior.write_text(old)
    new=prior.read_text().replace('05_翻身掠地','06_手部重制').replace('复制05','复制06').replace('05 版','06 版')
    assert '复制06高帧率版到PICO.command' in new and '复制06原帧率版到PICO.command' in new
    assert old in (prior.read_text(),new)
    if old!=new:
        tmp=path.parent/'.firstflight-06.command'
        with tmp.open('x')as fd:fd.write(new)
        tmp.chmod(path.stat().st_mode&0o777)
        check(tmp,variants['high'][0])
        assert path.read_text()==old
        tmp.replace(path)
    check(path,variants['high'][0])
if __name__=='__main__':
    args=[k for k in sys.argv[1:]if k!='--promote']
    for which in (args or variants):setup(which)
    if '--promote'in sys.argv:promote()
