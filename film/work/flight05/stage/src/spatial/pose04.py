"""Offline actor bake for release 04. No renderer is invoked.
The animation samples are evaluated at the GPU's native floating origin.
The interactive scene applies the common stage offset after skinning.
"""
import hashlib,os,sys,json,time
from pathlib import Path
here=Path(__file__).resolve().parent
stage=here.parents[1]
os.chdir(stage)
cache=stage/'work/spatial04'
cache.mkdir(exist_ok=True)
for k in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='2'
os.environ['TMPDIR']=str(cache)
sys.path.insert(0,str(stage.parents[2]/'work/hero/py'))
sys.path.insert(0,str(stage/'src'))
sys.path.insert(0,str(here))
def fingerprint():
    return {name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in [
       'work/path.bin','src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','src/blender_capture.py']}
if __name__=='__main__':
    base=fingerprint()
    checksum=cache/'pose.sha256.json'
    if not (checksum.exists() and json.loads(checksum.read_text())==base and (cache/'perform.json').exists()):
        # Use the production CPU rig and topology compressor, but keep this
        # revision's intermediates separate from the original production cache.
        path=stage/'src/v2/perform.py'
        text=path.read_text().replace('cache=Path("work/hero")','cache=Path("work/spatial04")')
        text=text.replace('(4688,4777,2)','(4680,4880,1),(4320,4343,1)')
        ns={'__file__':str(path),'__name__':'actor04'}
        exec(compile(text,str(path),'exec'),ns)
        ns['run']()
        if base!=fingerprint():
            raise RuntimeError('Active production poses changed during sampling. Rerun this command.')
        checksum.write_text(json.dumps(base,indent=2))
    from hand_shadow import load
    data=json.loads((cache/'perform.json').read_text())
    load(data)
    import landing
    if not (cache/'bones.sha256.json').is_file() or (cache/'bones.sha256.json').read_text()!=checksum.read_text():
        bones=landing.capture()
        (cache/'bones.json').write_text(json.dumps(bones,separators=(',',':')))
        (cache/'bones.sha256.json').write_text(checksum.read_text())
    print('04 actor ready',data['id'],len(data['time']),'samples',flush=True)
