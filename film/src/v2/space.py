"""Scratch-space guard for the local, uncompressed-frame-free export.
Only disposable, preloaded copies in this project's work/ are candidates.
Rebuild with python3 src/v2/cache.py 1 2 3 4 5 and python3 src/vol.py.
"""
from pathlib import Path
import shutil,sys,threading,time
from subprocess import TimeoutExpired
MIB=1024**2
LOW=2432
STOP=1664
SCRATCH=Path(__file__).resolve().parents[2]/"work"
CACHES=tuple([f"set{i}.{ext}" for i in (3,1,2,4,5) for ext in ("vtx","idx")]+["env.bin"])

class Reserve:
    def __init__(self,destination,preload=False):
        self.dst=Path(destination).parent.resolve()
        self.ready=threading.Event()
        self.skies=threading.Event()
        self.trim_env=not SCRATCH.is_symlink() and SCRATCH.stat().st_dev==self.dst.stat().st_dev
        self.eligible=preload and SCRATCH.stat().st_dev==self.dst.stat().st_dev and not SCRATCH.is_symlink()
        self.last=0.
        self.min=2**40
        self.released=set()
    def follow(self,stderr):
        for row in stderr:
            if row.startswith(b"ENVIRONMENT_OK 3 skies resident"):
                self.skies.set()
            if row.startswith(b"PRELOAD_OK 6 sets and local ground ready"):
                self.ready.set()
            sys.stderr.buffer.write(row)
            sys.stderr.buffer.flush()
        stderr.close()
    def available(self):
        return shutil.disk_usage(self.dst).free//MIB
    def check(self,final=False):
        mb=self.available()
        self.min=min(mb,self.min)
        # Never release environment data before the texture transfer ends.
        # Never touch user input, archives, aliases or active part files.
        allowed=CACHES if self.eligible and self.ready.is_set() else ("env.bin",) if self.trim_env and self.skies.is_set() else ()
        if not final and mb<LOW:
            for name in allowed:
                if mb>=LOW+96:break
                fi=SCRATCH/name
                if name in self.released or fi.is_symlink() or not fi.is_file() or fi.stat().st_nlink!=1:continue
                try:
                    amount=fi.stat().st_size/MIB
                    fi.unlink()
                except OSError as err:
                    print('[reserve] skipping',fi,err,flush=True)
                    continue
                self.released.add(name)
                mb=self.available()
                print(f'[reserve] {name} was preloaded, released {amount:.1f} MiB, now {mb} MiB free',flush=True)
        if final or time.monotonic()-self.last>65:
            self.last=time.monotonic()
            print(f'[reserve] {mb} MiB free, minimum {self.min} MiB',flush=True)
        if not final and mb<STOP:
            raise OSError(f'Critical free space {mb} MiB, stopping export. Previous release remains untouched.')
        return mb
    def watch(self,renderer,coder):
        reader=threading.Thread(target=self.follow,args=(renderer.stderr,),daemon=True)
        reader.start()
        try:
            while coder.poll() is None:
                self.check()
                try:coder.wait(timeout=3.)
                except TimeoutExpired:pass
            if coder.returncode and renderer.poll() is None:renderer.terminate()
            return coder.returncode,renderer.wait()
        finally:
            for process in (renderer,coder):
                if process.poll() is None:
                    process.terminate()
                    try:process.wait(timeout=5)
                    except TimeoutExpired:process.kill();process.wait()
            reader.join(5.)
            self.check(True)

