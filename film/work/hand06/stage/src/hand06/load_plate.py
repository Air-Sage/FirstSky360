"""Re-evaluate the four shots in which the load corrective is active."""
from plates import sp,view,cache,P,os,json
import pressure,shutil,sys
pilot='--pivot'in sys.argv
lab=P('../pivot').resolve() if pilot else pressure.load
if not pilot:pressure.check()
rows=[o for o in json.loads(cache.read_text()) if 3012<o['frame']<3233]
assert [r['frame']for r in rows]==[3013,3026,3036,3050]
folder=P('work/qa/pivot' if pilot else 'work/qa/loaded')
folder.mkdir(exist_ok=True)
for p in P('work/qa/close').glob('*.jpg'):
    if not any(p.name.startswith(str(o['frame'])+'_') for o in rows):
        if not (folder/p.name).exists():os.link(p,folder/p.name)
idx=','.join(str(u['frame'])for u in rows)
with sp.Popen(['work/flight','7680','0','4','4','2'],env=dict(os.environ,FRAMES=idx),cwd=lab,stdout=sp.PIPE)as d:
    for r in rows:
        bgra=d.stdout.read(7680*7680*2);assert len(bgra)==7680*7680*2
        for side in ['head','left','right']:
            view(bgra,folder/f"{r['frame']}_{side}.jpg",r[side],side=='head')
        print('New 8K body',r['frame'],flush=True)
    assert d.wait()==0
assert len(list(folder.glob('*.jpg')))==45
