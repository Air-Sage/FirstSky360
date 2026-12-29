"""Pack the same posed costume in the contact sheet, walk-around and route."""
from pathlib import Path
import os,sys,json,base64,hashlib,subprocess
import numpy as np
root=Path(__file__).resolve().parents[2]
def enc(a,fmt):
 return base64.b64encode(np.ascontiguousarray(a,dtype=fmt)).decode('ascii')
def build(test=False,existing=False):
    folder=root/'assets/wardrobe'
    path=root/('work/spatial04/preview.json' if test else 'work/spatial04/perform.json')
    version=None if test or existing else hashlib.sha256(b''.join((root/n).read_bytes() for n in ['src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','work/path.bin'])).hexdigest()[:16]
    prior=json.loads(path.read_text()) if path.exists() and not test and not existing else {}
    if not test and not existing and (prior.get('id')!=version or prior.get('geometry')!='hand-curl-2'):
        subprocess.run([sys.executable,'src/v2/perform.py'],cwd=root,check=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='3',VECLIB_MAXIMUM_THREADS='4'))
    blob=json.loads(path.read_text())
    if not test:
        if __package__:
            from .hand_shadow import load
        else:
            from hand_shadow import load
        blob['fingerLight']=load(blob)
    h=np.load(folder/'head.npz')
    blob['head']=dict(v=enc(h['v'],'<f4'),uv=enc(h['uv'],'<f4'),id=enc(h['tri'],'<u2'),parts=json.loads(str(h['groups'])))
    images={}
    for file in ['face_skin.jpg','scale.jpg','scale_depth.png','shield.jpg','shield_depth.png','pile.jpg','pile_depth.png']:
        mime='jpeg' if file.endswith('.jpg') else 'png'
        images[file.split('.')[0]]=f'data:image/{mime};base64,'+base64.b64encode((folder/file).read_bytes()).decode('ascii')
    track=np.fromfile(root/'work/path.bin','<f4').reshape(-1,24)[::2]
    h=track[:,1]-track[:,15]
    h[2078:2279]=track[2078:2279,1]-280
    blob.update(images=images,padTrack=enc(np.column_stack([track[:,10],h]),'<f4'))
    return blob
