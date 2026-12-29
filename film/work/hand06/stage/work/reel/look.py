import sys,os
from pathlib import Path as P
import subprocess as sp,numpy as np
import direct as d
a=P('work/reel/look')
c=np.loadtxt('work/reel/study.tsv')
np.savetxt(a/'lens.tsv',np.vstack((c,np.zeros((960-len(c),9)))))
indices=list(map(int,sys.argv[1:]))or[912,922,937,944,951,957,2118,2142,2165,3086,4686,4695,4719,4739,4750,4772,4791,4826,4849,4879]
with sp.Popen(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pixel_format','bgra','-video_size','1920x1080','-i','pipe:0','-vf','crop=1152:904:48:106,scale=222:174,tile=4x5:padding=3','-q:v','2','-frames:v','1','-y','-update','1',a/'all.jpg'],stdin=sp.PIPE)as v:
    for f in indices:
        pos=np.flatnonzero(c[:,0]==f)[0]
        data=sp.check_output(['../mirror',(d.root/d.name(48,'05')).resolve(),'1',str(pos),str(f*2)],cwd=a,input=bytes(640*360*4),stderr=sp.DEVNULL)
        v.stdin.write(data)
    v.stdin.close()
    assert v.wait()==0
