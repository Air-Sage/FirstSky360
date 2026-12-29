from pathlib import Path as P
from subprocess import run
import shutil,os
old=P('../../../../cloud05/stage').resolve()
new=P('legacy')
for d in ('work','src','compare'):
    (new/d).mkdir(parents=True,exist_ok=True)
if not (new/'assets').exists(): (new/'assets').symlink_to(os.path.relpath(old/'assets',new))
for file in P('work').iterdir():
    if file.name in ('center','flight','cloud-read.log'):continue
    to=new/'work'/file.name
    if not to.exists(): to.symlink_to(os.path.relpath(file,new/'work'))
for f in list((old/'src').glob('m_*.metal'))+[old/'src/flight.mm',old/'src/body.hpp']:
    shutil.copyfile(f,new/'src'/f.name)
shutil.copyfile('bench.py',new/'bench.py')
shutil.copyfile('src/center_orig.cpp',new/'src/center.cpp')
run(['clang++','-std=c++17','-fobjc-arc','-O1','-I'+str(old/'src'),'src/flight.mm','-framework','Foundation','-framework','Metal','-framework','CoreGraphics','-framework','ImageIO','-o','work/flight'],cwd=new,check=True)
run(['clang++','-std=c++17','-O1','-I'+str(old/'src'),'src/center.cpp','-o','work/center'],cwd=new,check=True)
# Keep the same camera ray in both versions, including the centre of the crop.
r=run(['work/center','975','1000','1018','1548','1582','2101','2218','3010','3050','4728'],stdout=-1,check=True)
(new/'centers.txt').write_bytes(r.stdout)
src=(new/'bench.py').read_text()
src=src.replace("sp.check_output(['work/center',*map(str,frames)],text=True)","P('centers.txt').read_text()")
(new/'bench.py').write_text(src)
run(['python3','-B','bench.py','src/m_4body.metal','original','975','1000','1018','1548','1582','2101','2218','3010','3050','4728'],cwd=new,env={**os.environ,'SKY':'1'},check=True)
if not P('compare/original').exists(): P('compare/original').symlink_to('../legacy/compare/original')
