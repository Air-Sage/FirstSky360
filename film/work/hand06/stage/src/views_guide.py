"""Perspective choices in the guide, decoded directly from the verified 8K MP4."""
import math,json,subprocess as sp
from look_review import PANO,out,view,cv2,WIDTH,HEIGHT,np
from pathlib import Path
from fractions import Fraction
choices=[
 (155,177,-6,'转身看舱内通道','回望'),
 (259,0,-80,'低头看胸徽与战衣','俯视'),
 (1823,-16,-72,'从第一次飞行顶点俯瞰云层','俯视'),
 (3430,145,-10,'从肩后看披风','回望'),
 (3658,70,-6,'侧看草地上的长颈鹿','右侧'),
 (4811,-54,-36,'沿地球弧面向下看','左下')]
def render(items):
    cv2.setNumThreads(2)
    manifest=[]
    for f,y,p,title,label in items:
        k=f
        start=max(0.,float(Fraction(k*20-1,20)*1001/24000))
        filters=f'scale={WIDTH}:{HEIGHT}:flags=lanczos:in_color_matrix=bt709,format=bgr24'
        data=sp.check_output(['nice','-n','12','ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-ss',f'{start:.9f}','-i',str(PANO),
            '-map','0:v:0','-an','-frames:v','1','-filter_threads','2','-vf',filters,'-f','rawvideo','-'])
        frame=np.frombuffer(data,'uint8').reshape(HEIGHT,WIDTH,3)
        image=view(frame,y,p,768,432,102)
        name='turn_%04d.jpg'%f
        assert cv2.imwrite(str(out/name),image,[cv2.IMWRITE_JPEG_QUALITY,92])
        print(name,y,p,title,flush=True)
        manifest.append(dict(file=name,frame=f,at=k,yaw=y,pitch=p,title=title,label=label))
    (out/'tour.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
if __name__=='__main__':render(choices)

