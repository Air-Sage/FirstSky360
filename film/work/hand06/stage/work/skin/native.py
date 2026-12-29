from pathlib import Path as P
import shutil,sys
root=P('../../src')
for f in list(root.glob('m_*.metal'))+[root/'body.hpp',root/'flight.mm']:
    to=P('src')/f.name
    assert not to.is_symlink()
    shutil.copyfile(f,to)
for name in ('hands.bin','opposition.bin','skin.bin'):
    to=P('assets/wardrobe')/name
    assert not to.is_symlink()
    src=P('../hand')/(sys.argv[1] if len(sys.argv)>1 else 'alpha')/name
    shutil.copyfile(src,to)
