from pathlib import Path as P
import argparse,shutil,hashlib,os,json
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser()
ap.add_argument('tag')
ap.add_argument('--model',action='store_true')
args=ap.parse_args()
folder=P('work/hand')/args.tag
public=P('../../../delivery/06_手部重制')
info=json.loads((folder/'qa.json').read_text())
assert info['tests']>=700 and not info['self_intersections']
assert sha(folder/'hands.bin')==info['cache']
def install(org,dst):
    assert not dst.is_symlink()
    tmp=dst.with_suffix(dst.suffix+'.part')
    shutil.copyfile(org,tmp);assert sha(tmp)==sha(org)
    os.replace(tmp,dst)
    print(dst,sha(dst)[:16])
if args.model:
    assert sha(P('assets/wardrobe/hands.bin'))==info['cache']
    for ext in ('blend','glb'):
        f='FirstFlight_06_Hand.'+ext
        if ext=='blend':assert json.loads(P('work/qa/blender.json').read_text())['sha256']==sha(P('work/studio')/f)
        else:assert not any(json.loads(P('work/qa/portable.json').read_text())['issues'][x]for x in ['numErrors','numWarnings'])
        install(P('work/studio')/f,public/f)
else:
    for name in ('hands.bin','skin.bin','opposition.bin'):
        install(folder/name,P('assets/wardrobe')/name)
