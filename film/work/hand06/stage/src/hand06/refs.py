from pathlib import Path as P
import json,subprocess as sp
out=P('work/qa/source');out.mkdir(exist_ok=True)
for item in json.loads(P('work/qa/lenses.json').read_text()):
    f=item['frame']
    sp.run(['ffmpeg','-nostdin','-y','-threads','3','-v','error','-ss',f'{(f-.05)*1001/24000:.9f}','-i','../../../delivery/FirstFlight_1080p_EN_ZH.mp4','-vf','scale=1152:648:flags=lanczos','-an','-frames:v','1','-q:v','2','-update','1',out/f'{f}.jpg'],check=True)
print('reference samples',len(list(out.glob('*.jpg'))))
