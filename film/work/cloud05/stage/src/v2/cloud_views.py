"""Inspect the encoded spherical segments using a repeatable horizontal 102° display."""
import sys,subprocess as sp
from pathlib import Path as P
sys.path.insert(0,'src')
from cloud_target import dest
import json
from PIL import Image, ImageDraw, ImageFont
keys={'launch':[3080,3225,3271,3336,3339,3341,3343,3345,3349,3351,3358,3412],'rock':[4050,4112,4189,4271,4317,4343,4370,4432,4504,4541,4559,4569,4576,4589,4590,4637]}
def select(name):
    first,end=0,4881
    src=dest/'FirstFlight_05_8K_360.mp4'
    label={'launch':'穿云','rock':'峡谷'}[name]
    fs=keys[name]
    assert fs==sorted(set(fs)) and fs[0]>=first and fs[-1]<end
    base=fs[0]-first; tar=dest/'轨迹图'
    filter="+".join('eq(n\\,%d)'%(i-first-base)for i in fs)
    cmd=['ffmpeg','-nostdin','-hide_banner','-v','error','-hwaccel','videotoolbox','-threads','3']
    if base>0:cmd+=['-ss',f'{(base-.055)*1001/24000:.9f}']
    cmd+=['-i',str(src),'-frames:v',str(len(fs)),'-map','0:v:0','-an','-filter_threads','4','-vf',f'select={filter},v360=input=equirect:output=flat:w=1280:h=720:h_fov=102:v_fov=69.58:interp=lanczos,scale=1280:720:in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-']
    raw=sp.check_output(cmd)
    assert len(raw)==1280*720*3*len(fs)
    plate=Image.new('RGB',(1280,213*(len(fs)//4)),(7,14,20))
    font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',14)
    for j,f in enumerate(fs):
        pos=j*1280*720*3
        img=Image.frombytes('RGB',(1280,720),raw[pos:pos+1280*720*3])
        x,y=320*(j%4),213*(j//4)
        plate.paste(img.resize((320,180),Image.Resampling.LANCZOS),(x,y))
        ImageDraw.Draw(plate).text((x+9,y+185),'F%04d     %7.3f s'%(f,f*1001/24000),fill='#cef9ef',font=font)
    plate.save(tar/(label+'.jpg'),quality=92)
    print(name,len(fs),'compressed frames reprojected,',fs[0],fs[-1],flush=True)
shots={
'climb':[3304.,3336.,3339.5,3343.,3346.5,3351.,3364.,3382.,3409.],
'peak':[1823.,1910.,1948.,1952.,1954.5,1957.,1958.5,1963.,1977.5],
'fist':[3060.,3135.,3172.,3210.,3222.,3225.,3228.,3236.,3256.],
}
def still(name):
    src=dest/'FirstFlight_05_8K_48fps_360.mp4'
    label={'climb':'穿过凝结环','peak':'穿山与滑停','fist':'蓄力与起飞'}[name]
    tag=dict(a=0,frames=9762)
    frames=shots[name];r=[round(2*(x-tag['a'])) for x in frames]
    assert min(r)>=0 and max(r)<tag['frames']
    start=max(0,r[0]-4);expr='+'.join('eq(n,%d)'%(n-start)for n in r)
    opts=['ffmpeg','-v','error','-xerror','-nostdin','-y','-hwaccel','videotoolbox','-threads','3','-ss',f'{max(0,start-.05)*1001/48000:.10f}','-i',str(src),'-map','0:v','-an','-frames:v','1','-filter_threads','3','-vf',f"select='{expr}',v360=input=equirect:output=flat:w=328:h=186:h_fov=102:v_fov=69.91:interp=lanczos,scale=iw:ih:in_color_matrix=bt709:out_color_matrix=bt601,setsar=1,tile=3x3:padding=3:color=0x090f16",'-q:v','2','-update','1',str(dest/'轨迹图'/(label+'.jpg'))]
    sp.run(opts,check=True)
    print('observations',name,frames,flush=True)

if __name__=='__main__':
    for tag in ['release','smooth']:
        assert json.loads(P('work/v05/'+tag+'-audit.json').read_text())['passed']
    for key in keys:select(key)
    for name in shots:still(name)
