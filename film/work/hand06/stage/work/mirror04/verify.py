import json,sys,subprocess as sp
from fractions import Fraction
def check(path):
 o=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',path]))
 v,a=o['streams']
 assert (v['width'],v['height'],v['nb_frames'],v['avg_frame_rate'],v['codec_name'])==(1920,1080,'4881','24000/1001','h264')
 assert a['tags']['language']=='eng' and a['codec_name']=='aac'
 for s in [v,a]:assert s['start_pts']==0 and int(s['duration_ts'])*Fraction(s['time_base'])==Fraction(4881*1001,24000)
 pts=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-of','json','-show_entries','packet=pts',path]))['packets']
 assert sorted(r['pts']for r in pts)==[i*1001 for i in range(4881)]
 sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','5','-i',path,'-f','null','-'],check=True)
 print('flat verified',v['nb_frames'],v['duration'],a['duration'])
def audio(path):return sp.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-c','copy','-f','hash','-hash','sha256','-']).strip()
check(sys.argv[2]);assert audio(sys.argv[1])==audio(sys.argv[2])
print(audio(sys.argv[2]))
