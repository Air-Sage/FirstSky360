from pathlib import Path as P
import sys,subprocess as sp,json
sys.path.insert(0,'src')
from v2.bake04 import sets,cache
for key in sys.argv[1:]:
 file=cache(key);l,r,_,_=sets[key]
 assert file.exists()
 with file.with_suffix('.qc').open('w') as filelog:
   p=sp.run([sys.executable,'-B','src/verify_vr.py','--frames',str(r-l),'--start-frame',str(l),'--threads','4',str(file)],stdout=filelog,stderr=sp.STDOUT)
 m=json.loads((P('work/metaQA')/(key+'.json')).read_text())
 print('QA',key,l,r,m['ok'],m.get('visual',{}).get('decoded_frames'),m['errors'],m['warnings'],flush=True)
 assert p.returncode==0 and m['ok']
