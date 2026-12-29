"""CPU-only rehearsal tree, isolated from the current Metal executable."""
from posture import root,program
from pathlib import Path
import sys,shutil,hashlib
area=root/'work/revision/stage4'
area.mkdir(exist_ok=True)
for inp in ['work','assets','delivery']:
    dst=area/inp
    if not dst.is_symlink():dst.symlink_to(root/inp,target_is_directory=True)
    assert dst.is_symlink() and dst.resolve()==root/inp
variant=sys.argv[1]
src=root/'src'
text=program(variant,(src/'body.hpp').read_bytes())
shutil.copytree(src,area/'src',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.DS_Store','*.pyc'))
(area/'src/body.hpp').write_bytes(text)
print('CPU-only',variant,hashlib.sha256(text).hexdigest())

