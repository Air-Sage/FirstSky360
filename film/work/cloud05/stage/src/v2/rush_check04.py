"""Create contact sheets directly from head-centred projections of the native
high-rate video caches for reviewing release-critical movement.
"""
from pathlib import Path as P
import sys,json,subprocess as sp
shots={
'climb':[3304.,3336.,3339.5,3343.,3346.5,3351.,3364.,3382.,3409.],
'peak':[1823.,1910.,1948.,1952.,1954.5,1957.,1958.5,1963.,1977.5],
'fist':[3060.,3135.,3172.,3210.,3222.,3225.,3228.,3236.,3256.],
'stand':[2071.,2106.,2151.,2181.,2224.,2247.,2256.,2275.,2349.],
'rest':[2360.,2406.,2494.,2584.,2667.,2752.,2836.,2895.,2933.],
'ship':[0.,72.,135.,162.,238.,317.,357.,486.,511.],
'sun':[601.,687.,742.,853.,940.,1077.,1162.,1214.,1247.]
}
for name in sys.argv[1:]:
    src=P(f'work/hfr/{name}.mp4')
    tag=json.loads(src.with_suffix('.json').read_text())
    assert tag['name']==name and tag['peak']<=50.0
    frames=shots[name];r=[round(2*(x-tag['a'])) for x in frames]
    assert min(r)>=0 and max(r)<tag['frames']
    start=max(0,r[0]-4);expr='+'.join('eq(n,%d)'%(n-start)for n in r)
    opts=['ffmpeg','-v','error','-xerror','-nostdin','-y','-hwaccel','videotoolbox','-threads','3','-ss',f'{max(0,start-.05)*1001/48000:.10f}','-i',str(src),'-map','0:v','-an','-frames:v','1','-filter_threads','3','-vf',f"select='{expr}',v360=input=equirect:output=flat:w=328:h=186:h_fov=102:v_fov=69.91:interp=lanczos,scale=iw:ih:in_color_matrix=bt709:out_color_matrix=bt601,setsar=1,tile=3x3:padding=3:color=0x090f16",'-q:v','2','-update','1',str(src.with_suffix('.sample.jpg'))]
    sp.run(opts,check=True)
    print('observations',name,frames,flush=True)
