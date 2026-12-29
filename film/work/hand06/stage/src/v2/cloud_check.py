"""Check real HEVC decodes, perpendicular views, and the exact 05 screen grab.

The reference uses a separately traced, denser volume integral. Normalize
neither the view nor the brightness to the newly encoded HEVC samples.
Spatial filters below are confined to diagnostic measurements.
"""
from pathlib import Path as P
import os,sys,subprocess as sp,json
import cv2,numpy as np
from cloud_render import name,shots,file,variant,prev,release,cache,sha,twin,checkpoint
from cloud_target import dest
from sky_probe import view
cv2.setNumThreads(1)
base=P('work/cloud')
pair=P('work/pair')
directions={'':(0,0),'_back':(174,7),'_down':(0,-47),'_side':(78,0)}
def load(p):return json.loads(p.read_text())
def stamped(p):return cv2.imread(str(p),0).astype('f')
def old():
    b=P('work/previous')
    return b if (b/name(48)).exists() else release
def decode(path,code,step,filter):
    args=['ffmpeg','-v','error','-nostdin','-xerror','-threads','3']
    if code:args+=['-ss','%.12f'%((code-.049)*1001/step)]
    args+=['-i',str(path),'-map','0:v:0','-an','-frames:v','1','-filter_threads','3',
        '-vf',filter+',format=bgr24','-pix_fmt','bgr24','-f','rawvideo','-']
    return cv2.cvtColor(np.frombuffer(sp.check_output(args),np.uint8).reshape(810,1440,3),cv2.COLOR_BGR2GRAY).astype('f')
def stats(im,ref,roi=None):
    err=im-ref
    # Band-limited difference discounts 8-bit noise, slow colour drift and offsets.
    band=cv2.GaussianBlur(err,(0,0),1.4)-cv2.GaussianBlur(err,(0,0),6.)
    if roi is not None:
        x0,y0,x1,y1=roi
        band=band[y0:y1,x0:x1];err=err[y0:y1,x0:x1]
    return dict(mae=round(float(abs(err).mean()),4),p99=round(float(np.percentile(abs(err),99)),3),
                band_rms=round(float(np.mean(band*band)**.5),5))
def comparison(path,origin,hz,h=3164,dir='',crop=None,flat=False):
    key=str(h)+dir+'.png'
    truth=base/('exact/fine' if h==3164 else 'ref')/key
    ref=stamped(truth)
    assert h*hz%48==0
    frame=h*hz//48
    reader='scale=1440:810:flags=lanczos' if flat else view(h,*directions[dir])
    refpath=old() / (path.name if flat else name(hz))
    a=decode(refpath,frame,1000*hz,reader)
    b=decode(path,frame-origin*hz//24,1000*hz,reader)
    results=dict(frame=h/2,projection=dir or 'front',before=stats(a,ref,crop),after=stats(b,ref,crop))
    print(hz,'flat' if flat else 'sphere',h/2,dir,'MAE',results['before']['mae'],results['after']['mae'],
            'rms',results['before']['band_rms'],results['after']['band_rms'],flush=True)
    return results
def coverage():
    # Match the opacity windows and scene gates of m_6fog.metal. This also
    # accounts for the second volume evaluated over the high canyon.
    q=np.fromfile('work/path.bin','<f4').reshape(-1,24)
    assert len(q)==9762
    y,f,s=q[:,1],q[:,3],q[:,7]
    def ramp(a,b,x):
        v=np.clip((x-a)/(b-a),0.,1.)
        return v*v*(3-2*v)
    def win(l,a,b,r):return ramp(l,a,f)*(1-ramp(b,r,f))
    weight=np.where(s==0,np.maximum.reduce((win(1239,1575,1875,1944)*(.109+.891*ramp(1430,1615,f)),
        win(3118,3305,3500,3558),ramp(370,1090,y))),0.)
    weight[s==1]=(.246*win(3524,3526,3533,3564))[s==1]
    weight[s==3]=np.maximum(.53*ramp(4458,4583,f),.636*ramp(4573,4584,f))[s==3]
    weight[s==4]=((.636+.198*ramp(4693,4703,f))*(1.-ramp(14500.,35100.,y)))[s==4]
    mask=np.zeros(len(q),bool)
    for a,b in shots.values():
        assert not mask[a*2:b*2].any()
        mask[a*2:b*2]=True
    rest=float(max(weight[~mask]))
    assert mask.sum()==3098 and rest<.00002
    print('covered',mask.sum(),'other frames at most',round(rest,8),'volume weight',flush=True)
    return dict(changed=int(mask.sum()),max_other_weight=rest)
def demo():
    results=[]
    for hz in (48,24):
        m=comparison(file('takeoff',hz),1536,hz,crop=load(base/'exact/match.json')['roi'])
        assert m['after']['band_rms']<.5*m['before']['band_rms']
        results.append(m)
    return results
def final(hz):
    proof=load(P('work/v05')/(variant(hz)+'-audit.json'))
    path=dest/name(hz)
    assert sha(path)==proof['sha256']
    twin.SPF=48048//hz
    pk=twin.inspect(path)[1]
    for k,(a,b) in shots.items():
        tag=load(file(k,hz).with_suffix('.json'))
        assert twin.digest(pk[a*hz//24:b*hz//24])==tag['hevc']
    sim=dest/('FirstFlight_05_PICO_Preview_'+('48fps_' if hz==48 else '')+'1080p.mp4')
    focus=[]
    for f in (path,sim):
        m=comparison(f,0,hz,crop=load(base/'exact/match.json')['roi'],flat=f==sim)
        assert m['after']['band_rms']<.5*m['before']['band_rms']
        focus.append(m)
    others=[]
    for ref in sorted((base/'ref').glob('*.png')):
        h=int(ref.stem[:4]);dir=ref.stem[4:]
        if hz==24 and h%2:continue
        others.append(comparison(path,0,hz,h,dir))
    assert len(others)==(24 if hz==48 else 20)
    a,b=[np.array([r[k]['band_rms'] for r in others])for k in ('before','after')]
    print('Views',len(others),'improved',int((b<a).sum()),'RMS means',a.mean(),b.mean(),flush=True)
    assert np.mean(b)<.70*np.mean(a)
    return dict(sha=proof['sha256'],preview=sha(sim),focus=focus,directions=others)
if __name__=='__main__':
    checkpoint()
    for arg in sys.argv[1:]:
        r=demo() if arg=='demo' else final(int(arg))
        (base/('decode'+arg+'.json')).write_text(json.dumps(dict(coverage=coverage(),measure=r),indent=2))
