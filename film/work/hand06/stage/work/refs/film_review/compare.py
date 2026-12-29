import subprocess,os
from pathlib import Path
groups={'flight':[1524,1526,1530,1536,1548,1560,1572,1582,1585,1635,1656,1704],'ridge':[2085,2090,2095,2100,2105,2110,2120,2130,2150,2213,2232,2247],'crouch':[2975,2987,2998,3004,3010,3016,3022,3028,3034,3040,3050,3060,3080,3120,3172,3210],'hold':[903,975,1000,3384,3416,3440,3464,4248,4260,4280,4416,4656]}
def ff(name,frames,layout,media='SM',crop=None,w=384,h=216):
 paths=[]
 for ef in media:
  paths+=['-threads','2','-hwaccel','videotoolbox','-ss',f'{(frames[0]-.02)*1001/24000:.10f}','-i',os.getenv(ef)]
 steps=[f'eq(n,{f-frames[0]})' for f in frames]
 source=f"select='{'+'.join(steps)}',"+('crop='+crop+',' if crop else '')+f'scale={w}:{h}:flags=lanczos'
 if len(media)==2:filter=f'[0:v]{source}[a];[1:v]{source}[b];[a][b]hstack=inputs=2,'
 else:filter=f'[0:v]{source},'
 filter+=f'tile={layout}:padding=3:color=0xcadef2'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y',*paths,'-filter_complex_threads','3','-filter_complex',filter,'-an','-frames:v','1','-q:v','2','-update','1',name+'.jpg'],check=True)
 print(name,frames,flush=True)
if __name__=='__main__':
 for key,v in groups.items():
  if key=='hold':
   for j in range(0,12,4):ff(key+str(j//4),v[j:j+4],'1x4')
  else:ff(key,v,f'2x{len(v)//2}')
