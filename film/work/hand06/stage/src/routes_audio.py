"""Five optional location bridges, all well after the unbroken polar take.

Default 4,881-frame playback uses the unmodified English soundtrack. For
the elective route study only, stretch non-dialogue windows locally using
stereo waveform-similarity overlap-add. There is no added recording.
"""
import numpy as np,sys,json,wave,os,subprocess as sp,math
from pathlib import Path
from scipy.signal import correlate
from score import asclock
root=Path(__file__).resolve().parents[1]
os.chdir(root)
SPF=2002
N=4881
loc=[(3542,86,'越过雪峰，向草原降高'),(3793,87,'从低空掠过草地，爬升至海崖'),
     (4050,86,'由海面抬升，转入峡谷入口'),(4590,86,'越过石拱，升至云顶'),(4719,87,'向上加速，转入近地轨道')]
def extend(sig,extra):
    # Find the most similar waveform in a bounded local search, using the same
    # fractional transition and sample positions on L/R to preserve stereo.
    n=len(sig);m=n+extra
    X=sig.astype(float)
    Y=np.zeros((m,2),float)
    hop=1344
    first=4*hop
    Y[:first]=X[:first]
    pos=first-hop
    phase=(np.arange(hop)+.5)/hop
    xfade=(.5-.5*np.cos(phase*np.pi))[:,None]
    search=706
    while pos+5*hop<m:
        t=(pos-(first-hop))/(m-2*(first-hop))
        s=np.clip(t,0,1)
        k=.162
        # Half-cosine velocity ramp leaving/returning to original speed.
        if s<k: progress=.5*(s-k/math.pi*math.sin(math.pi*s/k))/(1.-k)
        elif s>1.-k: progress=1.-.5*((1.-s)-k/math.pi*math.sin(math.pi*(1.-s)/k))/(1.-k)
        else: progress=(s-.5*k)/(1.-k)
        origin=round(pos-extra*progress)
        x0=max(0,origin-search);x1=min(n-2*hop,origin+search)
        tail=Y[pos:pos+hop]
        src=X[x0:x1+hop]
        energy=np.r_[0.,np.cumsum(np.square(src).sum(1))]
        power=energy[hop:]-energy[:-hop]
        similarity=sum(correlate(src[:,c],tail[:,c],mode='valid',method='fft') for c in (0,1))
        similarity/=np.sqrt(np.maximum(1.,power*np.square(tail).sum()))
        merit=similarity-.124*np.square((np.arange(x0,x1+1)-origin)/search)
        move=x0+int(np.argmax(merit))
        out=X[move:move+2*hop]
        Y[pos:pos+hop]=tail*(1.-xfade)+out[:hop]*xfade
        Y[pos+hop:pos+2*hop]=out[hop:]
        pos+=hop
    Y[pos:pos+hop]=Y[pos:pos+hop]*(1.-xfade)+X[pos-extra:pos-extra+hop]*xfade
    Y[pos+hop:]=X[pos+hop-extra:]
    assert np.array_equal(Y[:hop],X[:hop]) and np.array_equal(Y[-hop:],X[-hop:])
    return np.rint(Y).astype('<i2')
def make():
    with wave.open('work/sound_master.wav','rb') as f:
        assert (f.getnframes(),f.getnchannels(),f.getframerate())==(N*SPF,2,48000)
        raw=np.frombuffer(f.readframes(N*SPF),'<i2').reshape(-1,2)
    sections=[];cursor=extra=0;edits=[]
    for cut,frames,reason in loc:
        left,right=(cut-56)*SPF,(cut+56)*SPF
        v=cut+extra
        assert left>cursor and cut>3000
        sections.append(raw[cursor:left])
        edits.append(dict(reason=reason,from_frame=v,through_frame=v+frames-1,frames=frames,
            seconds=round(frames*1001/24000,6),begin=asclock(v)[3:],next_time=asclock(v+frames)[3:],
            source_hold=cut-1,source_resume=cut,stretch_start=cut-56,stretch_end=cut+55))
        sections.append(extend(raw[left:right],frames*SPF))
        cursor=right;extra+=frames
    new=np.vstack([*sections,raw[cursor:]])
    total=N+extra
    assert total==5313 and len(new)==SPF*total
    assert np.array_equal(new[:3486*SPF],raw[:3486*SPF])
    meters=np.abs(new.astype('i4')).reshape(total,-1).max(1)
    for ed in edits:
        level=meters[ed['from_frame']:ed['through_frame']+1]
        print(ed['source_resume'],len(level),'min peak',level.min(),flush=True)
        assert min(level)>15
    target=Path('work/reel/route-sound.mp4')
    meta=dict(frames=total,duration=len(new)/48000,rate='24000/1001',samples=len(new),holds=edits)
    Path('work/reel/edits.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
    # x264 supplies only the AVC timing and AAC sample / edit metadata for packaging.
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=c=black:s=256x144:r=24000/1001',
           '-f','s16le','-ar','48000','-ac','2','-i','pipe:0','-af',f'atrim=end_sample={SPF*total}',
           '-map','0:v:0','-map','1:a:0','-vf',f'trim=end_frame={total}','-threads','2','-c:v','libx264','-preset','fast',
           '-g','48','-bf','2','-sc_threshold','0','-flags','+cgop','-c:a','aac','-b:a','320k','-metadata:s:a:0','language=eng',
           '-video_track_timescale','48000','-movie_timescale','48000','-movflags','+faststart',str(target)],
            input=new.tobytes(),check=True)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=duration_ts,nb_frames,start_pts,time_base','-of','json',str(target)]))['streams']
    assert int(info[0]['nb_frames'])==5313 and all(x['duration_ts']==total*SPF and x['start_pts']==0 for x in info),info
    print(target,meta['duration'],len(new))
if __name__=='__main__':make()

