"""Lay out matched decoded frames. All three panels follow the same source-index clock."""
import json,os,subprocess as sp
from pathlib import Path as P
import numpy as np
root=P('work/roll05')
dest=P('../../../delivery/05_翻身掠地')
art=dest/'轨迹图'
art.mkdir(exist_ok=True)
frames=[4719,4789,4847,4880]
angles=np.rad2deg(-np.fromfile('work/path.bin','<f4').reshape(-1,24)[::2,6])
ff=['ffmpeg','-nostdin','-v','error','-y','-threads','3']
def render(source,frame,w,h,out,filter=''):
    if not out.exists():
        sp.run(ff+['-ss',str((frame-.01)*1001/24000),'-i',str(source),'-an','-frames:v','1','-filter_threads','3','-vf',filter+f'scale={w}:{h}:flags=lanczos,setsar=1','-q:v','2','-update','1',str(out)],check=True)
def strip():
    for f in frames:
        render(dest.parent/'FirstFlight_1080p_EN_ZH.mp4',f,560,315,root/f'film_{f}.jpg')
        render(dest/'FirstFlight_05_8K_360.mp4',f,560,315,root/f'eye_{f}.jpg','v360=input=equirect:output=flat:w=1120:h=630:h_fov=102:v_fov=69.58:interp=lanczos,')
    args=ff[:]
    labels=[]
    for f in frames:
        for pic in [root/f'film_{f}.jpg',P('work/spatial04')/f'turn-follow-{f}.jpg',root/f'eye_{f}.jpg']:
            args+=['-i',str(pic)]
            labels.append(pic.name)
    prep=[]
    for i in range(12):
        crop='crop=830:466:70:38,' if i%3==1 else ''
        prep.append(f'[{i}:v]{crop}scale=544:306:flags=lanczos,setsar=1,format=yuvj444p[p{i}]')
    layout='|'.join(f'{i%3*552}_{i//3*314}' for i in range(12))
    prep.append(''.join('[p%d]'%i for i in range(12))+f'xstack=inputs=12:layout={layout}:fill=0x0c1825[v]')
    args+=['-filter_complex_threads','3','-filter_complex',';'.join(prep),'-frames:v','1','-map','[v]','-q:v','2','-update','1',str(art/'原片白模与第一视角.jpg')]
    sp.run(args,check=True)
    print(labels)
def around():
    source=dest/'FirstFlight_05_8K_360.mp4'
    cams=[(0,0),(90,0),(180,0),(-90,0),(0,72),(0,-72)]
    at=[4685,4686,4719,4789,4847,4880]
    for f in at:
        args=ff+['-hwaccel','videotoolbox','-ss',f'{(f-.01)*1001/24000:.10f}','-i',str(source)]
        pre='[0:v]split=6'+''.join('[p%d]'%i for i in range(6))+';'
        for i,(yaw,pitch) in enumerate(cams):
            pre+=f'[p{i}]v360=input=equirect:output=flat:w=364:h=206:h_fov=100:v_fov=68:yaw={yaw}:pitch={pitch}:interp=lanczos,setsar=1[s{i}];'
        pre+=''.join('[s%d]'%i for i in range(6))+'hstack=inputs=6[v]'
        sp.run(args+['-filter_complex_threads','4','-filter_complex',pre,'-an','-frames:v','1','-map','[v]','-q:v','2','-update','1',str(root/f'around_{f}.jpg')],check=True)
    sp.run(ff+['-pattern_type','glob','-i',str(root/'around_*.jpg'),'-filter_threads','3','-vf','tile=1x6:padding=4:color=0x648099','-an','-frames:v','1','-q:v','2','-update','1',str(art/'六向环顾.jpg')],check=True)
    print('Headings',cams,at)
strip()
if not (art/'六向环顾.jpg').exists():around()
