"""Identical rectilinear headset crops from the two real, encoded 8K spheres.
No synthetic changes to speed, zoom, head movement or frame order.
"""
from pathlib import Path
import subprocess as sp, numpy as np, math,json,sys,os
from fractions import Fraction
W,H=928,656
HV=98.
VV=math.degrees(2*math.atan(math.tan(math.radians(HV)*.5)*H/W))
FPS=Fraction(24000,1001);root=Path('work/views');root.mkdir(exist_ok=True)
outdir=Path('../../../delivery/04_远跃与太空')
outdir.mkdir(parents=True,exist_ok=True)
old=Path('../../../delivery/FirstFlight_8K_360.mp4')
cuts={'jump':(1248,1512,1248),'orbit':(4656,4881,4638)}
def extract(src,start,stop,dest,sphere=True):
    if dest.exists():return
    render=dest.with_suffix('.temp.mov')
    args=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-y','-threads','4']
    if sphere:args+=['-hwaccel','videotoolbox']
    if start>0:args+=['-ss',str(float((start-.2)/FPS))]
    args+=['-i',str(src),'-map','0:v:0','-an','-frames:v',str(stop-start),'-filter_threads','4']
    filt=(f'v360=input=equirect:output=flat:w={W}:h={H}:h_fov={HV}:v_fov={VV:.8f}:interp=lanczos:yaw=0:pitch=0:roll=0,' if sphere else f'scale={W}:{H},')
    # 4:4:4 + FFV1, visually inspectable and lossless input for the paid-off review.
    args+=['-vf',filt+'scale=iw:ih:in_range=tv:in_color_matrix=bt709:out_range=pc:flags=bicubic+accurate_rnd,format=bgr0,setsar=1',
        '-c:v','ffv1','-level','3','-g','1','-threads:v','4','-fps_mode','passthrough','-f','matroska',str(render)]
    print(src,start,stop,dest,VV,flush=True)
    sp.run(args,check=True)
    result=sp.check_output(['ffprobe','-v','error','-select_streams','v','-count_packets','-show_entries','stream=nb_read_packets','-of','csv=p=0',str(render)])
    assert int(result.strip().rstrip(b","))==stop-start,result
    render.rename(dest)
def file(tag,name):return root/(tag+'_'+name+'.mkv')
def run(tags):
    for tag in tags:
        for name,(l,r,o) in cuts.items():
            if tag=='03':s=old;o=0
            else:s=Path(f'work/v04/{name}.mp4')
            extract(s,l-o,r-o,file(tag,name))
if __name__=='__main__':run(sys.argv[1:])
