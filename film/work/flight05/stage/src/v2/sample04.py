"""Inspect the encoded spherical segments using a repeatable horizontal 102° display."""
import sys,subprocess as sp
from pathlib import Path as P
sys.path.insert(0,'src')
from v2.bake04 import sets,cache
from PIL import Image, ImageDraw, ImageFont
keys=dict(fall=[1775,1823,1849,1880,1896,1917,1937,1951],launch=[3080,3225,3271,3336,3339,3341,3343,3345,3349,3351,3358,3412],plain=[3542,3576,3615,3666,3698,3742,3777,3792],water=[3793,3838,3865,3892,3915,3940,3978,3997,4010,4023,4038,4049],rock=[4050,4112,4189,4271,4317,4343,4370,4432,4504,4541,4559,4569,4576,4589,4590,4637],climb=[2070,2108,2186,2215,2256,2279,2308,2355],open=[0,135,267,498,709,818,977,1070,1145,1180,1232,1247])
def select(name):
    first,end,_,_=sets[name]
    fs=keys[name]
    assert fs==sorted(set(fs)) and fs[0]>=first and fs[-1]<end
    base=fs[0]-first; tar=P('work/v04/views');tar.mkdir(exist_ok=True)
    filter="+".join('eq(n\\,%d)'%(i-first-base)for i in fs)
    cmd=['ffmpeg','-nostdin','-hide_banner','-v','error','-hwaccel','videotoolbox','-threads','3']
    if base>0:cmd+=['-ss',f'{(base-.055)*1001/24000:.9f}']
    cmd+=['-i',str(cache(name)),'-map','0:v:0','-an','-filter_threads','4','-vf',f'select={filter},v360=input=equirect:output=flat:w=1280:h=720:h_fov=102:v_fov=69.58:interp=lanczos,scale=1280:720:in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-']
    raw=sp.check_output(cmd)
    assert len(raw)==1280*720*3*len(fs)
    plate=Image.new('RGB',(1280,213*(len(fs)//4)),(7,14,20))
    font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',14)
    for j,f in enumerate(fs):
        pos=j*1280*720*3
        img=Image.frombytes('RGB',(1280,720),raw[pos:pos+1280*720*3])
        img.save(tar/(str(f)+'.jpg'),quality=93)
        x,y=320*(j%4),213*(j//4)
        plate.paste(img.resize((320,180),Image.Resampling.LANCZOS),(x,y))
        ImageDraw.Draw(plate).text((x+9,y+185),'F%04d     %7.3f s'%(f,f*1001/24000),fill='#cef9ef',font=font)
    plate.save(tar/(name+'.jpg'),quality=92)
    print(name,len(fs),'compressed frames reprojected,',fs[0],fs[-1],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:
        select(name)
