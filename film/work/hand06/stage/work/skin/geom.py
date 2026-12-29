from pathlib import Path
import sys,shutil
sys.path.insert(0,'src/hand06')
from bake import studio,Hand
d=Path('work/skin/model_trial').resolve()
studio(d,Hand())
for name in ('hands.bin','opposition.bin','skin.bin'):
 to=Path('work/skin/assets/wardrobe')/name
 assert not to.is_symlink()
 shutil.copyfile(d/name,to)
