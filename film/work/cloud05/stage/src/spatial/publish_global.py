"""Promote only a complete global recording, preserving both independent encodes."""
from pathlib import Path
import os,sys,json
from global_check import ROOT,WORK,OUT,names,sha,read,verify_keyframes,verify_one

def publish():
    os.chdir(ROOT)
    rows,cues=verify_keyframes()
    movie=WORK/names['global']
    panel=WORK/names['panel']
    report=ROOT/'work/metaQA'/movie.with_suffix('.json').name
    qa=read(report)
    assert Path(qa['file']).resolve()==movie.resolve() and qa['ok'] and not qa['errors']
    assert qa['container']['bytes']==movie.stat().st_size and qa['visual']['decoded_frames']==len(rows)==4881
    assert not qa['visual']['black_count']
    for name,source in [('global',movie),('panel',panel)]:
        assert source.is_file() and not source.is_symlink()
        check=read(WORK/(name+'_verified.json'))
        assert check['passed'] and check['sha256']==sha(source) and check['frames']==4881
        assert check['ring_min']>.68 and check['ring_mean']>.91
        assert check['profiles']['opaque']>3350 and check['profiles']['actor_min']>=10
        assert check['profiles']['cursor_min']>=9
        if name=='global':assert check['cues']==len(cues)==15 and check['chart_cursor_min']>.84
    stand=OUT/movie.name
    side=ROOT/'work/reel'/panel.name
    assert not stand.is_symlink() and not side.is_symlink()
    panel.replace(side)
    movie.replace(stand)
    print('Published',stand,side)

if __name__=='__main__':publish()

