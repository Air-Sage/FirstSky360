"""Contact sheets used only during QA."""
import numpy as np,cv2,sys,json
from pathlib import Path as P
root=P('work/qa')
for item in sys.argv[1:]:
    ids=json.loads((root/'lenses.json').read_text())
    cells=[]
    for data in ids:
        f=data['frame']
        a,b=(item,'')if ':'not in item else item.split(':')
        photo=root/a/(str(f)+('_'+b if b else'')+'.jpg')
        if not photo.exists():continue
        v=cv2.imread(str(photo));v=cv2.resize(v,(297,198 if b in ('right','left') else 167),interpolation=cv2.INTER_AREA)
        cv2.putText(v,str(f),(9,21),cv2.FONT_HERSHEY_DUPLEX,.57,(0,0,0),3,cv2.LINE_AA)
        cv2.putText(v,str(f),(9,21),cv2.FONT_HERSHEY_DUPLEX,.57,(255,255,255),1,cv2.LINE_AA)
        cells.append(v)
    if len(cells)==15:
        out=root/('sheet-'+item.replace(':','-')+'.jpg')
        cv2.imwrite(str(out),np.vstack([np.hstack(cells[i:i+3]) for i in range(0,15,3)]));print(out)
