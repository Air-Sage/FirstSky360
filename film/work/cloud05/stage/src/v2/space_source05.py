"""Reconstitute the exact 04 tail, if it was packed after release."""
from pathlib import Path
import subprocess,sys,hashlib,json
def space_source():
    stage=Path(__file__).resolve().parents[2].parent.parent/'flight04/stage'
    source=stage/'work/hfr/space.mp4'
    if not source.exists():
        subprocess.run([sys.executable,'-B','src/v2/segment_store04.py','smooth','restore','space'],cwd=stage,check=True)
    approved=json.loads(source.with_suffix('.json').read_text())['sha256']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==approved
    return source
