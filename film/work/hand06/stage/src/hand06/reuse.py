"""On APFS, share only verified, duplicate project scratch extents. The
original, independent files stay editable and are never replaced by links."""
from pathlib import Path as P
from collections import defaultdict
import hashlib,subprocess,os,stat,shutil,json,sys
assert P.cwd().name=='film' and sys.platform=='darwin'
d=defaultdict(list)
for root in ('work','delivery'):
    for base,dirs,files in os.walk(root):
        for fn in files:
            f=P(base,fn)
            if f.is_symlink() or any(x in str(f) for x in ['.venv','writing','.tmp','.part','backup','locked/']):continue
            info=f.stat()
            if info.st_size<3*2**20 or info.st_size>260*2**20 or not stat.S_ISREG(info.st_mode):continue
            d[info.st_size].append(f)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as r:
        for v in iter(lambda:r.read(2**20),b''):h.update(v)
    return h.hexdigest()
def tmp(p):
    return str(p).startswith(('work/flight04/stage/work/orbits/FirstFlight_04_Trajectory','work/flight05/stage/work/orbits/FirstFlight_05_Trajectory','work/flight04/stage/work/orig0.', 'work/cloud05/stage/work/quad04/white.', 'work/hand06/stage/work/studio/FirstFlight_06_Hand.', 'work/hand06/stage/work/hand/film/','work/hand06/stage/work/release/01_','work/hand06/stage/work/contact/f1.'))
seq=[]
for size,paths in sorted(d.items(),reverse=True):
    if not any(map(tmp,paths)) or len({p.stat().st_ino for p in paths})==1:continue
    byhash=defaultdict(list)
    for p in paths:byhash[sha(p)].append(p)
    for h,twins in byhash.items():
        if len(twins)<2:continue
        src=next((p for p in twins if not tmp(p)),None)
        if not src:continue
        for p in twins:
            if not tmp(p) or p.stat().st_nlink>1 or src.samefile(p):continue
            st=p.stat()
            if st.st_mode!=src.stat().st_mode or subprocess.check_output(["xattr","-lx",p])!=subprocess.check_output(["xattr","-lx",src]):continue
            print(size//2**20,src,'→',p,flush=True)
            if '--clone' in sys.argv:
                copy=p.with_suffix('.replica')
                assert not copy.exists() and not copy.is_symlink()
                free=shutil.disk_usage('.').free
                subprocess.run(['cp','-c','-p',src,copy],check=True)
                os.utime(copy,ns=(st.st_atime_ns,st.st_mtime_ns))
                assert sha(copy)==h and not src.samefile(copy) and st.st_mtime_ns==p.stat().st_mtime_ns and sha(p)==h
                copy.replace(p); seq.append((str(src),str(p),h,(shutil.disk_usage('.').free-free)//2**20))
                print('ΔMiB',seq[-1][-1])
if seq:P('work/hand06/stage/work/qa/reused.json').write_text(json.dumps(seq,ensure_ascii=False,indent=2))
