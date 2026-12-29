"""Offline delivery checks. Run from the 06 stage, after the individual tests.
Reads local receipts only. Does not connect to a headset or any remote service.
"""
from pathlib import Path as P
from fractions import Fraction
import csv
import json
import re
import sys

from filmcheck import movie, read, ready, qa
from produce import dest, sha, meta
from final05 import probe, sound
from transfer import validate

root=P('../../../..').resolve()
audit=P('work/v05')
theater=P('work/theater')
audio=meta(48)['meta']['aac_sha256']
assert audio==meta(24)['meta']['aac_sha256']


def program(hz):
    info=ready(hz)
    vr=movie(hz)
    flat=movie(hz,True)
    kind,screen=('smooth','flat48') if hz==48 else ('standard','flat')
    checks={}
    assert info['aac_sha256']==audio
    assert info['qc']['decode_count']==info['frame_count']
    assert not info['qc']['black_count'] and not info['qc']['warnings']
    assert validate('high' if hz==48 else 'native')[1]==info['sha256']
    report=read(P('work/metaQA')/(vr.stem+'.json'))
    assert report['ok'] and not report['errors'] and not report['warnings']
    assert report['mode']=='360 mono' and report['target']['samples']==9771762
    assert report['video']['packets']['native_timestamps_matched']==4881
    assert report['seam']['frames']==info['frame_count']
    assert not report['visual']['freeze_ranges_250ms']
    a=report['audio']
    assert a['reference']=='sound_master.wav' and a['compared_samples_per_channel']==9771762
    assert min(a['zero_lag_correlation_LR'])>.999
    assert a['offset_test']['windows']==102
    assert a['offset_test']['lag_samples']['max']==a['offset_test']['lag_samples']['min']==0
    assert a['dialogue']['checked']==15 and all(w['lag_samples']==0 for w in a['dialogue']['windows'])
    for key,path in [(kind,vr),(screen,flat)]:
        spec=probe(path,{4881:audio})
        assert spec['frames']==info['frame_count'] and spec['fps']==info['fps']
        caption=read(audit/('captions_'+key+'.json'))
        assert caption['source']==path.name and len(caption['cues'])==15
        assert sum(r['until']-r['from_frame'] for r in caption['cues'])==caption['total_frames']==887
        sky=read(qa/('sky-'+key+'.json'))
        assert sky['source']==path.name and sky['sha256']==sha(path)
        assert sky['frame']==1582 and sky['reduction_percent']>50
        checks[key]=dict(file=path.name,sha256=sky['sha256'],video=spec,
                         cloud_reduction_pct=sky['reduction_percent'],caption_count=len(caption['cues']))
    earth=read(audit/('earth-'+kind+'.json'))
    assert earth['file']==vr.name and earth['sha256']==info['sha256']
    pts=earth['observations']
    assert len(pts)==162*hz//24 and max(abs(p[3]) for p in pts)<1.5
    assert abs(pts[-1][2]-180)<.5 and pts[-1][9]<.3
    checks[kind]['earth']={str(p[0]):round(p[2],3) for p in pts if p[0] in (4719,4789,4847,4880,4880.5)}
    return checks


def hands():
    saved=read(root/'archive/hands-06.json')['files']
    assert len(saved)==8
    for item in saved:
        file=root/item['path']
        assert file.parent==dest and file.stat().st_size==item['bytes'] and sha(file)==item['sha256']
    assert read(qa/'portable.json')['issues']['numErrors']==0
    assert read(qa/'three.json')['morphs']==24
    mesh=read(P('work/hand/close/qa.json'))
    assert mesh['tests']==726 and not mesh['self_intersections']
    poses=read(P('work/refs/film_review/full_close.json'))
    assert poses['hands_checked']==19524 and not poses['hand_poses_with_hits']
    assert poses['sha256']['work/path.bin']==sha(P('work/path.bin'))
    motion=read(P('work/contact/motion.json'))
    assert motion['approved'] and motion['scene']==sha(dest/'FirstFlight_06_Contact.blend')
    assert motion['frames']==192 and motion['start']==2982 and motion['speed']==.5
    contacts=[r.split() for r in P('../pivot/work/qa/contact_live.tsv').read_text().splitlines() if r.strip()]
    first=next(row for row in contacts if int(row[2])>0)
    assert float(first[0])==3026 and int(first[2])==12
    reel=validate('short')[0]
    comparison=dest/'FirstFlight_06_Hand_Comparison_1080p.mp4'
    assert sound(reel)==sound(comparison)
    return dict(poses=poses['hands_checked'],self_intersections=0,contact_frame=int(float(first[0])),
                contact_distance_mm=float(first[1]),morphs=24)


def trajectory():
    with P('work/quad04/frames.csv').open(encoding='utf-8-sig') as f:
        _,*rows=csv.reader(f)
    assert len(rows)==4881
    assert all((int(r[0]),int(r[1]),int(r[4]))==(i,i+70432,i*2002) for i,r in enumerate(rows))
    jumps=[float(rows[f][28]) for f in (1321,1378,1462)]
    assert list(map(round,jumps))==[200,360,801]
    angles=[float(rows[f][31]) for f in (4719,4789,4847,4880)]
    assert list(map(round,angles))==[23,90,145,180]
    return dict(jump_m=jumps,turn_deg=angles,frames=len(rows),seconds=float(Fraction(len(rows)*1001,24000)))


def pages():
    proof=read(theater/'verified-archive.json')
    assert proof['passed'] and proof['shared_frames']==4881 and proof['ridge_pcm_equal']
    assert proof['views'][0]['audio'].endswith(audio)
    result={}
    for key in ['viewer_checks','wipe','brief']:
        task=read(qa/(key+'.json'))
        assert not task['errors'] and task['links']
        result[key]=len(task['checks'])
    guide=read(qa/'viewer_checks.json')
    assert len(guide['exposures'])>=24
    matrix=read(qa/'links.json')
    assert not matrix['draft'] and not matrix['errors']
    assert [r['frame'] for r in matrix['matrix']]==[1321,1582,1955,3026,4719,4789,4847,4880]
    for path in [root/'README.md',root/'film/README.md']:
        section=path.read_text().split('<!-- 初次飞行06 BEGIN -->')[1].split('<!-- 初次飞行06 END -->')[0]
        for ref in re.findall(r'\]\(([^)]+)\)',section):
            assert (path.parent/ref.split('#')[0]).is_file(),ref
    assert '06_手部重制' in (root/'复制到PICO.command').read_text()
    result['map_links']=len(matrix['matrix'])
    return result


def finish(high_only):
    report=dict(hands=hands(),trajectory=trajectory(),media=program(48))
    receipt=qa/'FirstFlight_06_8K_48fps_360.pico.json'
    if receipt.exists():
        item=read(receipt)
        assert item['verified'] and item['name']==movie(48).name
        assert item['size']==movie(48).stat().st_size and item['sha256']==report['media']['smooth']['sha256']
        assert all(s in item['media'] for s in ['width=7680','height=3840','_size='+str(item['size']),P(item['path']).name])
        print('Existing USB copy receipt and media index match the 48 fps master.')
    if high_only:
        print('48 fps film, preview, trajectory and models passed.')
        return
    report['media'].update(program(24))
    report['ui']=pages()
    pair=read(qa/'timing06.json')
    assert pair['source_sha256']==[report['media'][k]['sha256'] for k in ('standard','smooth')]
    assert pair['samples']==4881 and pair['timing_exceptions']<10 and pair['nonzero']>=9752
    assert len(pair['motion'])==11 and all(.45<v['ratio_median']<.55 for v in pair['motion'].values())
    report['timing']=pair
    report['media']['quad']=probe(dest/'FirstFlight_06_Quad_4K.mp4',{4881:audio})
    files=sorted(p for p in dest.rglob('*') if p.is_file() and not p.name.startswith('.'))
    assert all(not p.is_symlink() and p.stat().st_size>0 for p in files)
    inventory={str(p.relative_to(dest)):sha(p) for p in files}
    assert all(inventory[v['file']]==v['sha256'] for v in report['media'].values() if 'file' in v)
    for asset in [read(theater/'quad.json'),read(theater/'app.json'),read(theater/'maps.json')[0]]:
        assert inventory[asset['file']]==asset['sha256']
    report.update(passed=True,checksums=inventory)
    target=audit/'final-check.json'
    writing=target.with_suffix('.writing.json')
    writing.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    writing.replace(target)
    print('PASS',len(inventory),'local files, 5 full movies,',len(pair['motion']),'motion tests')


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--high-only'])
    finish('--high-only' in sys.argv)
