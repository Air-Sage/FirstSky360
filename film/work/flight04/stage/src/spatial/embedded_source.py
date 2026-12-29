"""Offline trajectory payloads, without keeping a second copy on a small SSD."""
import base64, mmap
from pathlib import Path

root=Path(__file__).resolve().parents[2]
archive=root.parents[2]/'delivery/FirstFlight_Trajectory.html'
# The 04 staging tree has no delivery folder. The original, clock-aligned
# English reference lives in the existing standalone trajectory viewer.
if not archive.exists() and (root/'delivery/FirstFlight_Trajectory.html').exists():
    archive=root/'delivery/FirstFlight_Trajectory.html'

def embedded(name):
    key,skip={
        'data.js':(b'<script>window.FlightData=',len(b'<script>')),
        'big.mp4':(b'<script type="application/octet-stream" id="embeddedMovie">',None),
    }[name]
    with archive.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        start=m.find(key)
        if start<0 or m.rfind(key)!=start:
            raise ValueError(f'Missing or duplicate trajectory payload {name}')
        start+=skip or len(key)
        end=m.find(b'</script>',start)
        if end<start+1000:
            raise ValueError(f'Incomplete trajectory payload {name}')
        b=m[start:end]
    if name=='big.mp4':
        b=base64.b64decode(b,validate=True)
        if b[4:8]!=b'ftyp':raise ValueError('Invalid embedded video')
    elif not b.endswith(b'};'):raise ValueError('Invalid trajectory JSON')
    return b

def content(path):
    path=Path(path)
    if path.exists() or path.absolute().parent!=root/'work/orbits':
        return path.read_bytes()
    return embedded(path.name)

