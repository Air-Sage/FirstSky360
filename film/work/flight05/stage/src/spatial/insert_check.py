"""Check the current global release or, with --detail, a legacy close-up.
The detail test rejects knee occlusion across 250 close frames of the right fist.
Sample the movie's actual foreground and hand insert, not a pivot or a rig marker.
Also accepts the full native 1080p three-camera review.
"""
from pathlib import Path
import sys,json,subprocess as sp
import numpy as np,cv2
cv2.setNumThreads(1)
root=Path(__file__).resolve().parents[2]
def check(path):
    first,last=2975,3224
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-of','json','-show_entries',
        'stream=nb_frames,width,height,avg_frame_rate,start_time',str(path)]))['streams'][0]
    assert int(meta['nb_frames'])==4881 and float(meta['start_time'])==0 and meta['avg_frame_rate']=='24000/1001'
    dims=meta['width'],meta['height']
    assert dims in [(1120,772),(1920,1080)]
    area='crop=1120:772:48:110,' if dims[0]==1920 else ''
    # Ignore the thin timecode at the very top of the decorated studio view.
    args=['ffmpeg','-v','error','-xerror','-nostdin','-ss',str((first-.08)*1001/24000),
          '-threads','2','-i',str(path),'-map','0:v:0','-an','-filter_threads','1','-vf',
          area+'scale=336:232:flags=area:in_color_matrix=bt709,format=gray',
          '-frames:v',str(last-first+1),'-fps_mode','passthrough','-f','rawvideo','-']
    imgs=np.frombuffer(sp.check_output(args),dtype=np.uint8).reshape(-1,232,336)
    assert len(imgs)==last-first+1
    notes=[]
    for frame,img in enumerate(imgs,first):
        mask=cv2.morphologyEx((img<112).astype('uint8'),cv2.MORPH_OPEN,np.ones((4,4),np.uint8))
        # At this angle, the knee is a continuous dark silhouette at left.
        columns=mask[35:218,:190].mean(0)>.56
        stop=int(np.flatnonzero(np.r_[~columns,True])[0])
        _,_,bboxes,_=cv2.connectedComponentsWithStats(mask[24:220,184:322],connectivity=8)
        hand=max(bboxes[1:],key=lambda box:box[-1],default=np.zeros(5,dtype='i'))
        x,y,w,h,area=map(int,hand)
        lower=(24+y+h)/232 if area else 0.
        assert .19<stop/336<.54, (frame,'leg covers lens',stop/336)
        if frame>=2997:
            assert 300<area<15500 and .14<lower<.81,(frame,'hand hidden',area,lower)
        notes.append([frame,stop/336,(184+x+w*.5)/336 if area else 0,lower])
    vals=np.array(notes)
    mad=np.abs(np.diff(imgs[:,35:217].astype('i2'),axis=0)).mean((1,2))
    assert mad.max()<25,(int(np.argmax(mad)+first+1),mad.max())
    out=dict(name=path.name,start=first,frames=len(vals),foreground_max=round(float(vals[:,1].max()),4),
        peak_frame_change=round(float(mad.max()),3),at_3040=vals[3040-first].round(5).tolist(),passed=True)
    report=root/'work/reel'/('insert_'+path.stem+'.json')
    report.write_text(json.dumps(out,indent=2))
    print('PASS',out)
if __name__=='__main__':
    if '--detail' in sys.argv:
        clips=[Path(f) for f in sys.argv[1:] if f!='--detail']
        if not clips:raise SystemExit('Pass the archived close-up movie after --detail')
        for file in clips:check(file)
    else:
        from global_check import verify_keyframes,verify_one,names,ROOT,WORK,OUT,sha,read
        records,subs=verify_keyframes()
        selection=sys.argv[1:] or [str(OUT/names[n]) for n in ('global','studio')]
        for path in selection:
            p=Path(path).resolve()
            name=next((key for key,value in names.items() if p.name==value),None)
            if not name or p!=((ROOT/'work/reel' if name=='panel' else OUT)/p.name):
                raise ValueError('Use --detail only for the standalone close-up recordings')
            verify_one(name,records,subs)
