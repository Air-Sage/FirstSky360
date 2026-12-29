"""Release or restore the stage 04 web player proxy from the verified review.
Run in the 04 stage root with one of dedup, restore, check.
"""
from pathlib import Path as P
import sys,json
sys.path.insert(0,'src/theater')
import proxy_cache
stage=P(__file__).resolve().parents[2]
assert stage.name=='stage' and stage.parent.name=='flight04'
assert stage==P.cwd()==proxy_cache.ROOT
proxy_cache.review=stage.parents[2]/'delivery/04_远跃与太空/FirstFlight_04_Review.html'
assert proxy_cache.review.is_file()
assert json.loads(P('work/theater/verified-archive.json').read_text())['passed']
assert proxy_cache.proxy==stage/'work/preview.mp4' and proxy_cache.cache==stage/'work/theater/proxy_index.zlib'
proxy_cache.main()
