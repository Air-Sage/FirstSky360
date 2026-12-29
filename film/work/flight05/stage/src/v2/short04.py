"""The two user-selected sections, with original 8K HEVC samples and one exact audio cut."""
from pathlib import Path as P
import subprocess as sp,hashlib,json,sys,wave,numpy as np
sys.path.insert(0,'src')
sys.path.insert(0,'../tools')
import twin,spherical
from v2.bake04 import sets,folder,cache,output
def short():
    clips=['jump','orbit']
    qc=folder/'short04'
    qc.mkdir(exist_ok=True)
    with wave.open('work/sound_master.wav','rb') as f:
        parts=[]; dur=0; samples=[];lst=[]
        for key in clips:
            a,b,*_=sets[key]
            f.setpos(a*2002)
            buf=np.frombuffer(f.readframes((b-a)*2002),'<i2').reshape(-1,2).copy()
            fade=(1.-np.cos(np.linspace(0,np.pi,3200)))*.5
            buf[:len(fade)]=buf[:len(fade)]*fade[:,None]
            buf[-len(fade):]=buf[-len(fade):]*fade[::-1,None]
            parts.append(buf)
            data,pk=twin.inspect(cache(key))
            assert len(pk)==b-a and pk[0].key
            samples.extend(pk)
            dur+=b-a
            lst.append(f"file '{cache(key).resolve()}'\nduration {(b-a)*1001/24000:.9f}\n")
        with wave.open(str(qc/'test.wav'),'wb') as w:
            w.setparams(f.getparams());w.writeframes(np.concatenate(parts).tobytes())
    title='初次飞行 04 · 三跳与冲出大气层 · 8K 360° 试看'
    dest=output/'FirstFlight_04_Test_8K_360.mp4'
    tmp=qc/'preview.mp4'
    playlist=qc/'clips.txt'
    playlist.write_text('ffconcat version 1.0\n'+''.join(lst))
    cmd=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-y','-f','concat','-safe','0',
       '-i',str(playlist),'-i',str(qc/'test.wav'),'-map','0:v:0','-map','1:a:0','-map_metadata','-1',
       '-c:v','copy','-bsf:v','setts=pts=N*2002:dts=N*2002:duration=2002','-tag:v','hvc1','-c:a','aac','-ar','48000','-ac','2','-b:a','320k','-metadata:s:a:0','language=eng',
       '-metadata:s:a:0','handler_name=English','-metadata:s:v:0','handler_name=First Flight 04 | VR 360','-metadata','title='+title,
       '-video_track_timescale','48000','-movie_timescale','48000','-moov_size','1048576',str(tmp)]
    sp.run(cmd,check=True)
    data,pk=twin.inspect(tmp)
    if b'sv3d' not in tmp.open('rb').read(1048576):spherical.patch(str(tmp))
    assert len(pk)==dur and twin.digest(samples)==twin.digest(pk)
    assert data['width']==7680 and data['height']==3840
    assert not dest.exists()
    tmp.rename(dest)
    print('QA 8K excerpt',dest,dur,'HEVC',twin.digest(twin.inspect(dest)[1]))
if __name__=='__main__':short()
