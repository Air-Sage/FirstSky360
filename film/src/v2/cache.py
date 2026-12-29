from pathlib import Path
import sys,os
os.chdir(Path(__file__).resolve().parents[2])
sys.path.insert(0,'src')
import sets
pipe=None
if '--pipe' in sys.argv:
    sys.argv.remove('--pipe')
    # Mesh bytes use a private stdout. Construction messages stay on stderr.
    pipe=sys.stdout.buffer
    sys.stdout=sys.stderr
for which in map(int,sys.argv[1:] or range(6)):
    s=sets.Set(which,False)
    [sets.polar,sets.plains,sets.shore,sets.canyon,sets.clouds,sets.orbit][which](s)
    s.save(stream=pipe);del s
