import json,sys,subprocess as sp
import numpy as np
from PIL import Image
from mix import paths,check,TARGET,folder
shots=[0,155,508,975,1018,1321,1349,1424,1536,1582,1590,1616,1691,1764,1823,1952,1955,2107,2218,2660,3013,3026,3036,3050,3225,3302,3343,3658,3997,4526,4634,4719,4789,4811,4854,4880]
def samples(source,width,height):
    expr='+'.join('eq(n,%d)'%f for f in shots)
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-hwaccel','videotoolbox','-threads','3','-i',str(source),'-vf',f"select='{expr}',scale={width}:{height}:flags=area,format=rgb24",'-fps_mode','passthrough','-an','-f','rawvideo','-']
    a=sp.check_output(cmd)
    return np.frombuffer(a,'u1').reshape(len(shots),height,width,3)
def validate():
    v=check(str(TARGET),(3840,2160))['streams']
    a=v[1]
    assert a['sample_rate']=='48000' and a['tags']['language']=='eng'
    print([{k:s.get(k) for k in ['codec_name','width','height','avg_frame_rate','nb_frames','start_time','duration','sample_rate','channels','bit_rate']} for s in v])
    stamps=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','json',str(TARGET)]))['packets']
    assert sorted(int(f['pts']) for f in stamps)==[1001*i for i in range(4881)]
    print('4881 exact picture timestamps, 24000 tbn')
    def audio(s): return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(s),'-map','0:a:0','-c','copy','-f','hash','-']).decode().strip()
    sig=audio(TARGET)
    print('English audio',sig,'file bytes',TARGET.stat().st_size,flush=True)
    assert sig==audio(paths[2])
    print('checking entire video stream',flush=True)
    proof=samples(TARGET,1280,720)
    Image.fromarray(np.vstack([np.hstack([a,b]) for a,b in zip(proof[::2],proof[1::2])])).resize((1216,342*(len(shots)//2)),Image.Resampling.LANCZOS).save('proof.jpg',quality=93)
    Image.fromarray(proof[2]).save('subtitle.jpg',quality=94)
    for i,src in enumerate(paths):
        local=f'src-{i}.npy'
        if not __import__('os').path.exists(local): capture(i)
        orig=np.load(local)
        offY=(0,0,360,380)[i]; offX=640*(i%2)
        q=proof[:,offY:offY+orig.shape[1],offX:offX+640]
        mae=np.abs(q.astype('f')-orig).mean(axis=3)[:,45:-6,4:-4].mean(axis=(1,2))
        print(f'{src}: RGB mean absolute differences for {shots}: ',[round(float(v),2) for v in mae],flush=True)
        assert mae.max()<10,(i,shots[mae.argmax()])
def capture(i):
    print('source',i,flush=True)
    np.save(f'src-{i}.npy',samples(paths[i],640,320 if i==3 else 360))
if __name__=='__main__':
    if len(sys.argv)>1:
        for src in sys.argv[1:]:capture(int(src))
    else:
        validate()
        import os
        if not (folder/TARGET.name).exists():os.link(TARGET,folder/TARGET.name)
