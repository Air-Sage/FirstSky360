from pathlib import Path as P
import numpy as np
import shutil,sys
x=P('../hand')/(sys.argv[1] if len(sys.argv)>1 else 'alpha')
to=P('assets/wardrobe/hands.bin')
assert to.is_file() and not to.is_symlink()
shutil.copyfile(x/'hands.bin',to)
skin=np.load(x/'skin.npz')
with to.open('ab') as f:
    np.c_[skin['nail'],skin['blush']].astype('<f4').tofile(f)
    skin['digit'].astype('<i4').tofile(f)
s=P('base/body_05test.hpp').read_text().replace('probes.size()*8);','''probes.size()*8);
                std::vector<int> actual(count);
                inp.read(reinterpret_cast<char*>(actual.data()),count*4);
                for (U i=0;i<count;i++) if(actual[i]>=0) digit[i]=actual[i];''')
P('src/body.hpp').write_text(s)
