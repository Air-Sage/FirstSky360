"""Full global-mode registration test on decoded pixels, independent of the browser."""
from pathlib import Path
import sys,os,subprocess as sp,json,hashlib,math
from fractions import Fraction
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work/revision/global'
OUT=ROOT/'delivery'
N=4881
names={'global':'FirstFlight_Global_1080p.mp4','panel':'white.mp4','studio':'FirstFlight_Studio_1080p.mp4'}
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as fp:
        for b in iter(lambda:fp.read(2**20),b''):h.update(b)
    return h.hexdigest()
def soundtrack(p):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def dimensions(p):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))['streams']
def tc(i):
    t=round(Fraction(i*1001,24))
    return f'{t//60000:02d}:{t//1000%60:02d}.{t%1000:03d}'
def verify_keyframes():
    manifest=read(WORK/'frames.json')
    assert manifest['cues']==read(ROOT/'work/score.json')['captions']
    rows=manifest['frames']
    assert len(rows)==N
    stages=read(ROOT/'work/track_speed.json')['stages']
    sm=np.empty(N,np.int32)
    for i,stage in enumerate(stages):
        sm[stage['f']:stage['e']]=i
    groups=[(min(u['f'] for u in stages if u['scene']==i),max(u['e'] for u in stages if u['scene']==i)) for i in range(6)]
    assert groups==[(0,3542),(3542,3793),(3793,4050),(4050,4590),(4590,4719),(4719,N)]
    jumps=[]
    for i,(f,s,k,x,y,c,anchors,lo,hi,time) in enumerate(rows):
        assert f==i and s==stages[sm[i]]['scene'] and k==sm[i] and time==tc(i),(f,time,tc(i))
        assert c==[max(0,min(i-a,b-a-1)) for a,b in groups],(i,c)
        assert 48<x<1872 and 164<y<822,(i,x,y)
        assert len(anchors)==6
        for j,(u,v) in enumerate(anchors):
            assert 94<u<1920-94 and v+72<871,(i,j,u,v)
        assert min(lo[1],hi[1])-89>116
        if i and s!=rows[i-1][1]:jumps.append(i)
    assert jumps==[3542,3793,4050,4590,4719]
    return rows,manifest['cues']
def verify_one(name,rows,cues,staged=False):
    p=(WORK if staged and name!='studio' else (ROOT/'work/reel' if name=='panel' else OUT))/names[name]
    assert not p.is_symlink() and p.is_file()
    v,*audio=dimensions(p)
    narrow=name!='global'
    assert (v['width'],v['height'])==((1120,772) if name=='panel' else (1920,1080))
    assert v['start_pts']==0 and int(v['nb_frames'])==N and Fraction(v['avg_frame_rate'])==Fraction(24000,1001)
    assert Fraction(v['time_base'])*int(v['duration_ts'])==Fraction(N*1001,24000)
    report=dict(clip=p.name,sha256=sha(p),target=name,frames=N,sets=6,stages=31)
    if name!='panel':
        assert len(audio)==1 and audio[0]['tags']['language']=='eng'
        assert audio[0]['codec_name']=='aac' and audio[0]['start_pts']==0
        h=soundtrack(p)
        assert h==soundtrack(OUT/'FirstFlight_8K_360.mp4')
        report.update(audio_hash=h,audio_packets=int(audio[0]['nb_frames']))
    size=(960,662 if narrow else 540)
    offset=71*960/1120 if narrow else 0
    graph=('crop=1120:772:48:110,' if name=='studio' else '')+f'scale=960:{size[1]}:flags=area:in_color_matrix=bt709,format=rgb24'
    if not narrow:
        # Preserve the thin chart cursor at its actual pixel width. A second
        # 4:2:0 chroma resample at half resolution attenuates its red channel.
        graph='split=2[a][b];[a]'+graph+'[sm];[b]crop=960:92:906:928,scale=iw:ih:in_color_matrix=bt709,format=rgb24[chart];[sm][chart]vstack=inputs=2'
        size=(960,632)
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',str(p),'-map','0:v:0','-an','-filter_threads','2','-vf',graph,'-fps_mode','passthrough','-f','rawvideo','-']
    angles=np.arange(96)*math.pi/48
    radius=np.linspace(16.1,18.9,5)[:,None]
    dx=radius*np.cos(angles);dy=radius*np.sin(angles)
    seen=np.zeros(N,bool)
    for a,b,t in cues:seen[a:b]=True
    from profile_check import profile_points,sample_profile
    profiles=profile_points(read(WORK/'frames.json'))
    stamps={}
    hits=[];subtitle=[];progress=[]
    with sp.Popen(cmd,stdout=sp.PIPE) as child:
        try:
            for f,s,k,x,y,counts,anchors,*_ in rows:
                a=np.frombuffer(child.stdout.read(size[0]*size[1]*3),np.uint8)
                assert len(a)==size[0]*size[1]*3,(f,len(a))
                pix=a.reshape(size[1],size[0],3)
                if f in profiles:
                    pair=sample_profile(pix,profiles[f],offset)
                    if pair:stamps[f]=pair
                xs=(x*.5+dx).astype(np.int32);ys=(y*.5+offset+dy).astype(np.int32)
                sample=pix[ys,xs].astype(np.int16)
                color=(sample[:,:,0]-sample[:,:,1]>43)&(sample[:,:,0]-sample[:,:,2]>48)
                hits.append(color.any(axis=0).mean())
                if not narrow:
                    dark=float(pix[399:421,445:515,1].mean())<163.
                    subtitle.append(dark)
                    cx=int(919-906+945*f/(N-1))
                    line=pix[546:622,cx-4:cx+5].astype(np.int16)
                    contrast=np.minimum(line[:,:,0]-line[:,:,1],line[:,:,0]-line[:,:,2])
                    assert abs(int(contrast.mean(axis=0).argmax())-4)<=2,(f,'cursor position')
                    progress.append((contrast.max(axis=1)>53).mean())
                if f%960==0:print(name,f,round(min(hits),3),flush=True)
            assert not child.stdout.read(1) and child.wait()==0
        finally:
            if child.poll() is None:child.terminate()
    scores=np.asarray(hits)
    report.update(ring_min=round(float(min(hits)),4),ring_mean=round(float(scores.mean()),4),worst=int(np.argmin(scores)))
    print(name,report,flush=True)
    assert min(hits)>.68 and scores.mean()>.91,report
    if not narrow:
        assert np.array_equal(subtitle,seen),np.flatnonzero(np.asarray(subtitle)!=seen).tolist()[:20]
        print('Subtitle frames',seen.sum(),'progress',min(progress),np.mean(progress),flush=True)
        assert np.mean(progress)>.90 and min(progress)>.84
        report.update(subtitle_frames=int(seen.sum()),cues=len(cues),chart_cursor_min=round(float(min(progress)),4))
    weakest=min(stamps,key=lambda i:stamps[i][0])
    smallest=min(stamps,key=lambda i:stamps[i][1])
    print('Profile samples',len(profiles),'opaque',len(stamps),
          'cursor',weakest,stamps[weakest],'mesh',smallest,stamps[smallest],flush=True)
    assert len(stamps)>3350 and stamps[weakest][0]>=9 and stamps[smallest][1]>=10
    report['profiles']=dict(positions=len(profiles),opaque=len(stamps),cursor_min=stamps[weakest][0],
                            actor_min=stamps[smallest][1],cursor_frame=weakest,actor_frame=smallest)
    report.update(passed=True)
    (WORK/(name+'_verified.json')).write_text(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    os.chdir(ROOT)
    rows,cues=verify_keyframes()
    for name in (list(a for a in sys.argv[1:] if not a.startswith('--')) or ['global','panel','studio']):
        verify_one(name,rows,cues,staged='--staged' in sys.argv)
    print('PASS decoded position and timing')

