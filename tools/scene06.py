"""Recreate a single 06 panoramic frame from archived assets.
Uses a fresh workspace, never writes into the active film's shared cache.
Requires macOS with Metal ray tracing, command-line developer tools,
ffmpeg and Python with numpy, scipy, opencv and the project modules.
"""
import os,sys,shutil,json,argparse,subprocess as sp,hashlib,tempfile
from pathlib import Path as P
from releases import ROOT,sha,save,checkpath,require
kit=P('archive/scene06.json')
main=P('film/work/hand06/stage')
bank=main.parent/'pivot'
def real(p):return p.resolve().relative_to(ROOT)
def shot_files():
    a=main/'assets';w=main/'work'
    source=[*a.glob('*_2k.jpg'),*a.glob('*_2048.jpg'),*a.glob('*_hdri_4k.hdr'),*(a/'photo').glob('*.png'),a/'flight_cloud.mp4']
    source+=[a/'wardrobe'/name for name in ('crest.bin','hands.bin','opposition.bin','skin.bin')]
    source+=[w/item for item in ['path.bin','volume.bin','capidx.bin','captions.bin','subtimes.json','ref/0.jpg','ref/1070.jpg']]
    for src in sorted(source):
        yield str(src.relative_to(main)),real(src)
    yield 'work/fist.bin',real(bank/'work/fist.bin')
def record():
    scene={}
    for name,path in shot_files():
        checkpath(path)
        scene[name]=dict(file=str(path),bytes=path.stat().st_size,sha256=sha(path))
    geometry={q:sha(main/'work'/q)for q in ('orig0.idx','orig0.vtx','set0.idx','set0.vtx')}
    save(kit,dict(scene=scene,terrain=geometry))
    print(len(scene),'bindings,',round(sum(r['bytes']for r in scene.values())/2**20,1),'MiB')
def verified():
    m=json.loads(kit.read_text())
    for name,o in m['scene'].items():
        p=checkpath(o['file'])
        require(name.startswith(('assets/','work/'))and '..' not in P(name).parts,name)
        require(p.is_file() and p.stat().st_size==o['bytes']and sha(p)==o['sha256'],str(p)+' missing or changed. Restore render-06 first.')
    return m
def putlink(p,src):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.symlink_to(os.path.relpath(src,p.parent))
def terrain(d,m,regen=False):
    local=main/'work'
    if not regen and all((local/q).is_file()and sha(local/q)==value for q,value in m['terrain'].items()):
        for q in m['terrain']:putlink(d/'work'/q,local/q)
        return
    require(shutil.disk_usage(d).free>1300*1024**2,'Reserve 1.3 GiB to rebuild the terrain.')
    sp.run([sys.executable,'-B','src/v2/cache.py','0'],cwd=d,check=True)
    for ext in ('vtx','idx'):
        p=d/'work'/('set0.'+ext);p.rename(p.parent/('orig0.'+ext))
    sp.run([sys.executable,'-B','src/v2/far_terrain.py'],cwd=d,check=True)
    for q,expected in m['terrain'].items():
        require(sha(d/'work'/q)==expected,'Regenerated geometry mismatch '+q)
def render(f,w,samples,regen):
    m=verified()
    if not (0<=f<=4880.5 and f*2==int(2*f) and 256<=w<=7680 and w%4==0 and 1<=samples<=16):raise ValueError('Invalid render range.')
    temp=P('.recovery');temp.mkdir(exist_ok=True)
    final=temp/('FirstFlight_06_F%g_%s.png'%(f,w))
    require(not final.exists(),str(final)+' already exists.')
    with tempfile.TemporaryDirectory(dir=temp)as folder:
        d=P(folder).resolve()
        for name,o in m['scene'].items():putlink(d/name,P(o['file']).resolve())
        shutil.copytree(main/'src',d/'src',symlinks=True,ignore=shutil.ignore_patterns('__pycache__'))
        if 2982<=f<3542:
            for name in ('body.hpp','flight.mm'):shutil.copyfile(bank/'src'/name,d/'src'/name)
        terrain(d,m,regen)
        env=dict(os.environ)
        for k in ('FRAMES','EXTENDED','NO_CLOUD','NO_BODY','NO_SUB','PASS','SHUTTER','WHITE','COMPILE','FLIGHT_PRELOAD'):env.pop(k,None)
        env['PATH']=str(P(sys.executable).parent)+':'+env['PATH']
        sp.run(['/bin/bash','src/build.sh'],cwd=d,check=True,env=env)
        with sp.Popen(['work/flight',str(w),str(int(2*f)),'1',str(samples),'1'],stdout=sp.PIPE,cwd=d,env=env)as job:
            pixels=job.stdout.read()
            require(job.wait()==0 and len(pixels)==w*w*2,'Renderer failed')
        tmp=d/'frame.png'
        sp.run(['ffmpeg','-v','error','-xerror','-f','rawvideo','-pixel_format','bgra','-video_size',f'{w}x{w//2}','-i','pipe:0','-frames:v','1',tmp],input=pixels,check=True)
        os.link(tmp,final)
        print('Frame',f,final,'pixels',hashlib.sha256(pixels).hexdigest(),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['check','index','frame'])
    p.add_argument('--frame',type=float,default=3026)
    p.add_argument('--width',type=int,default=3840)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--rebuild',action='store_true')
    a=p.parse_args()
    if a.action=='index':record()
    elif a.action=='check':print('Verified',len(verified()['scene']),'scene inputs')
    else:render(a.frame,a.width,a.samples,a.rebuild)
