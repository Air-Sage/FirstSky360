"""Build the hand edition's network-free 360 viewer and matching 4-up
from each of the original full-frame sources. No published 05 assets change."""
from pathlib import Path as P
import sys,os,shutil,json,subprocess as sp,hashlib
from produce import dest,history,sha,name
qprev=P('../../cloud05/stage/work/quad04').resolve()
quad=P('work/quad04').resolve()
theatre=P('src/theater').resolve()
logs=P('work/theater')
archive=dest/'FirstFlight_06_Review.html'
mix=dest/'FirstFlight_06_Quad_4K.mp4'
def prepare():
    quad.mkdir(exist_ok=True);logs.mkdir(exist_ok=True)
    for n in ['clock.json','frames.csv','view.tsv','white.mp4']:
        symlink=quad/n;target=(qprev/n).resolve()
        if not symlink.exists():symlink.symlink_to(os.path.relpath(target,quad))
        assert symlink.samefile(target)
    for n in ['hud.py','mix.py','verify.py']:
        text=(qprev/n).read_text().replace('FirstFlight_05_', 'FirstFlight_06_').replace('初次飞行 05 ·','初次飞行 06 ·')
        text=text.replace('from cloud_target import dest as folder',"folder=ROOT.parents[4]/'delivery/06_手部重制'")
        if n=='verify.py':
            text=text.replace('shots=[0,155,508,','shots=[0,155,508,975,1018,').replace('2107,2660,','2107,2218,2660,3013,3026,3036,3050,')
        path=quad/n
        if not path.exists():path.write_text(text)
        assert path.read_text()==text
    assert quad.parents[4]==P('../../..').resolve()
    for n in ['index.html','player.js','verify04.py','check04.cjs']:
        path=theatre/n
        assert not path.is_symlink() and path.stat().st_nlink==1
        raw=path.read_text()
        rep=raw.replace('初次飞行 05 · 翻身掠地','初次飞行 06 · 手部重制').replace('FIRST FLIGHT &nbsp; 05','FIRST FLIGHT &nbsp; 06').replace('FirstFlight_05_8K_360.mp4','FirstFlight_06_8K_360.mp4').replace('FirstFlight_05_Review.html','FirstFlight_06_Review.html')
        rep=rep.replace('FirstFlight_04_vs_05_Roll.mp4','FirstFlight_06_Hand_Comparison_1080p.mp4').replace('原片、白模和前后两版的第一视角同步播放','原片、模拟头显与右手特写同步播放').replace('翻身前后对照 ↗','手部动作对照 ↗')
        rep=rep.replace('from cloud_target import dest as vr_root',"vr_root=P('../../../delivery/06_手部重制')")
        rep=rep.replace("info[0].includes('05')","info[0].includes('06')").replace("refs04.every(x=>x.includes('05'))","refs04[0].includes('05_Trajectory')&&refs04.slice(1).every(x=>x.includes('06_'))")
        if '../05_翻身掠地/' not in rep:
            rep=rep.replace('FirstFlight_05_Trajectory.html','../05_翻身掠地/FirstFlight_05_Trajectory.html')
        if rep!=raw:path.write_text(rep)
    for k in ['work/reel/route-sound.mp4','work/reel/edits.json','work/orbits/embed.html','work/reference.mp4','work/score04.json']:
        assert P(k).exists(),k
    assert not archive.is_symlink()
    print('06 viewer set, white and source paths verified',flush=True)
def ready():
    audit=json.loads(history(24).read_text())
    assert audit['passed'] and sha(dest/name(24))==audit['sha256']
    return audit
def run(cmd,cwd=None):
    print('Running',*cmd,flush=True)
    sp.run(cmd,cwd=cwd,check=True)
def run_quad():
    a=ready()
    py=os.environ['PY']
    assert (dest/'FirstFlight_06_PICO_Preview_1080p.mp4').exists()
    if not (quad/'publish'/mix.name).exists():run([py,'-Bu','mix.py'],quad)
    run([py,'-Bu','verify.py','0','1','2','3'],quad)
    run([py,'-Bu','verify.py'],quad)
    assert mix.samefile(quad/'publish'/mix.name)
    import twin
    assert twin.digest(twin.inspect(mix,True)[1])==a['aac_sha256']
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',mix,'-f','null','-'],check=True)
    (logs/'quad.json').write_text(json.dumps(dict(file=mix.name,approved=True,size=mix.stat().st_size,sha256=sha(mix),source=a['sha256']),indent=2))
def run_review():
    a=ready()
    proxy=P('work/preview.mp4')
    if not archive.exists():
        if not proxy.exists():
            from review_encode import encode
            encode(dest/name(24),proxy,False)
        run([sys.executable,'-Bu','src/theater/build.py','--reserve-mib','1900','--studio','work/reel/route-sound.mp4','--preview',str(proxy),'--output',str(archive),'--poster-frame','1582','--score','work/score04.json'])
        archive.chmod(0o644)
    os.environ['SNAPSHOTS']='0'
    run(['node','src/theater/check04.cjs',str(archive)])
    run([sys.executable,'-Bu','src/theater/verify04.py'])
    for js in ['check','studio_check']:run(['node','src/theater/'+js+'.cjs',str(archive)])
    assert (logs/'verified-archive.json').is_file()
    (logs/'app.json').write_text(json.dumps(dict(file=archive.name,approved=True,size=archive.stat().st_size,sha256=sha(archive),source=a['sha256']),indent=2))
if __name__=='__main__':
    for task in sys.argv[1:]:
        {'prepare':prepare,'quad':run_quad,'review':run_review}[task]()
