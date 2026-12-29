"""Check the timing of every visible panel against its actual upstream movie.
Use on the native-frame studies after recording the final articulated mesh.
No extracted frame sequence is stored on disk.
"""
from pathlib import Path
import argparse,subprocess as sp,os,sys,math,json,shutil
import numpy as np
root=Path(__file__).resolve().parents[2]
os.chdir(root)
sys.path.insert(0,str(root/'src'))
from flight_reel import seconds,streams,duration,RATE
out=Path('delivery')
work=Path('work/revision')
movie=out/'FirstFlight_1080p_EN_ZH.mp4'
vr=out/'FirstFlight_8K_360.mp4'
actor=work/'study/figure.mp4'
fist=work/'right/study/figure.mp4'
pair=work/'rim/support'
def projection(w,h,fov,yaw=0,pitch=0):
    vertical=math.degrees(2*math.atan(math.tan(math.radians(fov/2))*h/w))
    return f'v360=input=equirect:output=flat:w={w}:h={h}:yaw={yaw}:pitch={pitch}:h_fov={fov}:v_fov={vertical}:interp=lanczos,'
def scale(w,h):return f'scale={w}:{h}:flags=lanczos,'
def clip(x,y,w,h):return f'crop={w}:{h}:{x}:{y},'
def panels(tag):
    if tag=='climb':
        return out/'FirstFlight_Climb_1080p.mp4',1977,388,[
          ('white',work/'study/slide.mp4',0,scale(1152,800),48,110,1152,800,96),
          ('film',movie,1977,clip(0,140,1920,800)+scale(648,270),1224,172,648,270,8),
          ('pov',vr,1977,projection(648,364,102),1224,546,648,364,10)]
    if tag=='fist':
        crop="crop=476:602:'if(lt(n,250),1010,642)':'if(lt(n,250),152,234)',"
        return out/'FirstFlight_Fist_1080p.mp4',2975,259,[
          ('hand',fist,0,clip(0,0,580,734),648,170,580,734,10),
          ('figure',fist,0,clip(580,0,624,330),1248,170,624,330,10),
          ('film',movie,2975,crop+scale(580,734),48,170,580,734,10),
          ('pov',vr,2975,projection(624,344,84,18,-12),1248,560,624,344,10)]
    if tag=='rim':
        file=out/'FirstFlight_Rim_1080p.mp4'
        start,count=2016,144
        previous=work/'rim/before.mp4'
    elif tag=='support':
        file=pair/'OnePush.mp4'
        start,count=2107,146
        previous=pair/'before.mp4'
    else:raise ValueError(tag)
    return file,start,count,[
        ('previous',previous,start-2016,scale(900,625),48,148,900,624,12),
        ('white',actor,start-2016,scale(900,625),972,148,900,624,12),
        ('film',movie,start,clip(0,140,1920,800)+scale(576,240),48,806,576,240,8)]
def decode(file,start,n,filt):
    seek=['-ss',seconds(start-.1)] if start else []
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-filter_threads','2',*seek,'-i',str(file),
         '-an','-sn','-vf',filt+'format=yuv420p,extractplanes=y,scale=160:96:flags=area,format=gray',
         '-frames:v',str(n),'-f','rawvideo','-']
    buf=sp.check_output(cmd)
    assert len(buf)==n*160*96,(file,len(buf))
    return np.frombuffer(buf,'u1').reshape(n,-1).astype('i2')
def check(tag):
    file,first,n,screens=panels(tag)
    v,a=streams(file)
    assert int(v['nb_frames'])==n and duration(v)==duration(a)==n/RATE
    stats=dict(clip=file.name,first=first,frames=n,panels={})
    for label,src,offset,filt,x,y,w,h,head in screens:
        assert shutil.disk_usage('.').free>1740*2**20
        width,height=w-24,h-head-10
        act=decode(file,0,n,clip(x+12,y+head,width,height))
        truth=decode(src,offset,n,filt+clip(12,head,width,height))
        # Use the same picture set for testing all five trial offsets.
        mad=np.stack([np.abs(act[2:n-2]-truth[2+i:n-2+i]).mean(axis=1) for i in range(-2,3)])
        average=mad.mean(axis=1)
        err=np.abs(act-truth).mean(axis=1)
        peak=int(np.argmax(err))
        wrong=np.flatnonzero((mad[2]-mad.min(axis=0))>.8)
        lag=int(average.argmin())-2
        report=dict(mean_Y_error=round(float(err.mean()),3),peak_Y_error=round(float(err.max()),3),
            worst_frame=first+peak,offset_frames=lag,errors_by_offset=average.round(4).tolist(),
            wrong_frame_candidates=(first+2+wrong).tolist())
        print(tag,label,report,flush=True)
        assert lag==0 and err.max()<4.0 and not len(wrong),(file,label,report)
        stats['panels'][label]=report
    target=root/'work/metaQA'/('panels_'+tag+'.json')
    target.write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print('PASS',file,'frames',n,'panels',len(screens),flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('tags',nargs='*')
    for tag in cli.parse_args().tags or ('rim','climb','fist'):check(tag)

