"""Local final audit. Run python3 src/release_check.py --tables for a fast timing check.

For a full audit, first verify the encoded files, Blender project, 8K ridge,
three-panel reel and loopback archive. Then run python3 src/release_check.py.
This script never publishes or replaces delivery files.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess as sp
from urllib.parse import unquote, urlsplit

import numpy as np
from audio_edits import check_subtitles
from theater.audit_clock import ROOT, NATIVE, RATE, RIDGE, SPF, STUDY, load, timeline

OUT=ROOT/'delivery'
GUIDE='00_初次飞行.html'
MASTER='FirstFlight_8K_360.mp4'
REEL='FirstFlight_Studio_1080p.mp4'
GLOBAL='FirstFlight_Global_1080p.mp4'
# Separately produced companions can share this folder. Never treat one
# as a primary master, and never ignore an unexpected output.
COMPANIONS={'FirstFlight_PICO_Preview_1080p.mp4':(NATIVE,1920,1080),
            'FirstFlight_Quad_4K.mp4':(NATIVE,3840,2160)}
RIM='FirstFlight_Rim_1080p.mp4'
SIDE='FirstFlight_RimMotion.mp4'
CLIMB='FirstFlight_Climb_1080p.mp4'
FIST='FirstFlight_Fist_1080p.mp4'
SRT='FirstFlight.zh-Hans.srt'
ALIAS={'FirstFlight_IcePass_8K_360.mp4':MASTER,'FirstFlight_IcePass.zh-Hans.srt':SRT}
MOVIES={GLOBAL:(NATIVE,1920,1080),MASTER:(NATIVE,7680,3840), 'FirstFlight_1080p_EN_ZH.mp4':(NATIVE,1920,1080),
        REEL:(NATIVE,1920,1080), RIM:(144,1920,1080), SIDE:(388,1152,800),
        CLIMB:(388,1920,1080), FIST:(259,1920,1080),'FirstFlight_IcePass_Compare.mp4':(618,1920,1080),
        'FirstFlight_IcePass_Sample_4K_360.mp4':(618,3840,1920)}
SHEETS={'Shots':46,'Speed':31,'Frames':NATIVE,'IcePass':len(RIDGE),'IcePass_Frames':NATIVE,
        'Studio_Cuts':5,'Studio_Frames':STUDY}
PAGES={GUIDE,*['FirstFlight_'+n+'.html' for n in ('Trajectory','Review','Frames','Performer')]}
REQUIRED={*MOVIES,*ALIAS,SRT,'FirstFlight_Camera.blend',*PAGES,*['FirstFlight_'+n+'.csv' for n in SHEETS]}


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def tables():
    table,holds=timeline()
    score=load('work/score.json')
    track=load('work/track_speed.json')
    raw=np.fromfile(ROOT/'work/path.bin','<f4').reshape(-1,24)[::2]
    assert np.array_equal(raw[:,3],np.arange(NATIVE))
    all_rows={}
    for kind,count in SHEETS.items():
        path=OUT/('FirstFlight_'+kind+'.csv')
        with path.open(encoding='utf-8-sig',newline='') as stream:
            head,*rows=csv.reader(stream)
        assert len(rows)==count and all(len(r)==len(head) for r in rows),kind
        assert '补演' not in ''.join(head),kind
        all_rows[kind]=rows
    for g,r in zip(score['groups'],all_rows['Shots']):
        assert (int(r[0]),r[1],int(r[2]),int(r[3])+1)==(g['i'],g['title'],g['f'],g['e'])
        assert r[9:11]==[g['shot'],g['pov']]
    phases=[]
    for s,r in zip(track['stages'],all_rows['Speed']):
        assert (r[1],int(r[2]),int(r[3]),int(r[5]))==(s['label'],s['scene'],s['f'],s['e'])
        assert [float(k) for k in r[9:14]]==[s[k] for k in ['mean','peak','length','h0','h1']]
        phases += [s['label']]*(s['e']-s['f'])
    for name,framecol,offset,audio,pos,speed,stage in [
            ('Frames',0,1,4,11,17,5), ('IcePass_Frames',0,2,20,9,15,7), ('Studio_Frames',0,6,20,24,30,23)]:
        rows=[r for r in all_rows[name] if r[framecol]!='']
        assert [int(r[framecol]) for r in rows]==list(range(NATIVE)),name
        assert [r[stage] for r in rows]==phases,name
        assert [int(r[offset]) for r in rows]==list(range(70432,70432+NATIVE)),name
        assert [int(r[audio]) for r in rows]==list(range(0,NATIVE*SPF,SPF)),name
        assert [float(r[speed]) for r in rows]==track['speed'],name
        assert np.allclose(np.array([r[pos:pos+3] for r in rows],dtype='f8'),raw[:,:3],rtol=0,atol=.000006),name
    ridge=all_rows['IcePass']
    assert [int(r[0]) for r in ridge]==list(RIDGE)
    assert np.allclose(np.array([r[8:11] for r in ridge],dtype='f8'),raw[RIDGE.start:RIDGE.stop,:3],rtol=0,atol=.000006)
    assert [float(r[11]) for r in ridge]==track['speed'][RIDGE.start:RIDGE.stop]
    assert [float(r[13]) for r in ridge if r[13]]==[1952.15,1957.75,1976.5,2016.]
    assert all(int(r[-1])==f*SPF and r[4] and r[6] and r[7] for f,r in zip(RIDGE,ridge))
    study=all_rows['Studio_Frames']
    assert [int(r[2]) for r in study]==list(range(STUDY))
    assert [int(r[4]) for r in study]==table
    assert [int(r[21]) for r in study]==list(range(0,STUDY*SPF,SPF))
    for n,(h,r) in enumerate(zip(holds,all_rows['Studio_Cuts']),1):
        lo,hi=h['from_frame'],h['through_frame']+1
        assert [int(r[i]) for i in (0,2,3,5,6,7,8)]==[n,h['source_hold'],h['source_resume'],lo,hi-1,hi,hi-lo]
        for j,g in enumerate(study[lo:hi]):
            assert not g[0] and not g[18] and not g[20] and int(g[12])==n and int(g[14])==j+1
            assert abs(float(g[16])-j/(hi-lo-1))<1e-6 and int(g[17])==h['source_resume']
    check_subtitles(OUT/SRT)
    print('PASS. All seven CSVs, 31 stages, 46 shots, 15 cues, 118-frame ridge and both screen clocks.')


def verify_movie(path):
    n,w,h=(MOVIES if path.name in MOVIES else COMPANIONS)[path.name]
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    assert (int(v['nb_frames']),v['width'],v['height'])==(n,w,h),path
    assert Fraction(v['avg_frame_rate'])==RATE and v['start_pts']==0
    assert a['codec_name']=='aac' and a['start_pts']==0 and int(a['sample_rate'])==48000
    assert a.get('tags',{}).get('language')=='eng',path
    assert int(v['duration_ts'])*Fraction(v['time_base'])==n/RATE
    assert abs(int(a['duration_ts'])*Fraction(a['time_base'])-n/RATE)<.0012
    item=dict(frame_count=n,frame_rate=str(RATE),duration_seconds=float(n/RATE),codec=v['codec_name'],
              shape=[w,h],sound=a['codec_name'],audio_channels=a['channels'],language='eng')
    if path.name.endswith('_360.mp4'):
        projection={x['side_data_type']:x for x in v['side_data_list']}
        assert projection['Spherical Mapping']['projection']=='equirectangular'
        assert projection['Stereo 3D']['type']=='2D'
        item['projection']='mono equirectangular'
    if path.name==REEL:
        qc=load('work/reel/check.json')
        c=qc['clocks']
        assert qc['ok'] and qc['file']==path.name and c['start']==0 and c['frames']==NATIVE
        assert c['all_packets_match'] and c['samples']==NATIVE*SPF
        assert set(qc['video'])>={'model','film','panorama','ridge_motion'}
        item['qc']={'decode_count':n,'audio_hash':c['audio_hash'],'panels':qc['video']}
    else:
        qc=load('work/metaQA/'+path.stem+'.json')
        assert qc['ok'] and not qc['errors'] and qc['visual']['decoded_frames']==n,path
        assert not qc['visual']['black_count'] and qc['container']['bytes']==path.stat().st_size,path
        assert qc.get('timeline','original')=='original' and 'insert' not in qc['target'],path
        assert qc['target']['native_start']==(1747 if n==618 else 1977 if path.name in (CLIMB,SIDE) else 2016 if path.name==RIM else 2975 if path.name==FIST else 0) and qc['target']['frames']==n
        item['qc']={'decode_count':n,'black':0,'warnings':qc['warnings'],'audio_matches':qc['audio']['zero_lag_correlation_LR']}
        if 'seam' in qc:
            item['qc']['seam_candidates']={c:qc['seam'][c]['suspect_count'] for c in ('Y','Cb','Cr')}
    return item


class GuideLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets=set()
    def handle_starttag(self,tag,attrs):
        link=dict(attrs).get('href','')
        if tag!='a' or not link:
            return
        u=urlsplit(link)
        if u.scheme or u.netloc or not u.path:
            return
        rel=unquote(u.path).removeprefix('./')
        assert rel in REQUIRED,('unknown guide link',rel)
        self.targets.add(rel)


def verify_guide():
    parser=GuideLinks()
    doc=(OUT/GUIDE).read_text(encoding='utf-8')
    assert '@@' not in doc
    parser.feed(doc)
    parser.close()
    # Compatibility links may be deliberately omitted from the new index.
    missing=REQUIRED-{GUIDE}-set(ALIAS)-parser.targets
    assert not missing,('unlinked files',sorted(missing))
    return len(parser.targets)


def verify_blender():
    data=load('work/blender/edition/check.json')
    assert data['file']=='FirstFlight_Camera.blend' and data['passed'] and not data['external_dependencies']
    scenes=data['scenes']
    assert [s['frames'] for s in scenes]==[NATIVE,5235]
    assert all(s['stages']==31 for s in scenes)
    assert scenes[1]['slow_range']['source']==[RIDGE.start,RIDGE.stop-1]
    rig=data['rig']
    assert rig['frames']==NATIVE and rig['bones']==98 and rig['clip_assets']==31
    assert rig['pose_assets']>=41 and rig['thumbnails']>=73
    return dict(frames=[s['frames'] for s in scenes],rig=rig)


def audit():
    tables()
    files={p.name:p for p in OUT.iterdir() if not p.name.startswith('.')}
    extra={name:files.pop(name) for name in COMPANIONS if name in files}
    assert set(files)==REQUIRED,('missing',sorted(REQUIRED-set(files)),'unexpected',sorted(set(files)-REQUIRED))
    result={'release':'FirstFlight','scope':'本机文件、解码、剪辑点、媒体时钟与浏览器检查。未连接物理头显。','files':{}}
    for name,path in sorted(files.items()):
        assert path.is_file(),name
        if name in ALIAS:
            target=OUT/ALIAS[name]
            assert path.is_symlink() and path.resolve()==target and not target.is_symlink(),name
            continue
        assert not path.is_symlink(),name
        item={'size':path.stat().st_size,'sha256':sha(path)}
        assert item['size']>0
        if name in MOVIES:
            item.update(verify_movie(path))
        elif name==SRT:
            item['cues']=15
        elif path.suffix=='.csv':
            item['rows']=SHEETS[path.stem.removeprefix('FirstFlight_')]
        elif path.suffix=='.blend':
            item.update(verify_blender())
        result['files'][name]=item
        print(name,item.get('frame_count',''),item.get('rows',''),item['size'],flush=True)
    for name,target in ALIAS.items():
        result['files'][name]={**result['files'][target],'alias_of':target}
    result['linked']=verify_guide()
    ridge=load('work/export/seam_hashes.json')
    assert ridge['ok'] and ridge['master']==MASTER and ridge['bytes']==files[MASTER].stat().st_size
    assert ridge['ridge_distinct_frames']==len(RIDGE) and ridge['minimum_audio_peak']>1
    result['ridge']={k:v for k,v in ridge.items() if k!='picture_sha256'}
    viewer=load('work/theater/archive_check.json')
    assert viewer['passed'] and [v['frames'] for v in viewer['views']]==[NATIVE,STUDY]
    assert all((v['video']['width'],v['video']['height'])==(3840,1920) for v in viewer['views'])
    assert viewer['shared_frames']==NATIVE and viewer['ridge_motion_frames']==len(RIDGE) and viewer['ridge_pcm_equal']
    assert viewer['held_pano_frames']==STUDY-NATIVE and viewer['geographic_holds']==5
    assert viewer['views'][0]['audio']==ridge['audio_hash']==result['files'][REEL]['qc']['audio_hash']
    result['viewer']=viewer
    result['overview']={}
    for item,name in [('global',GLOBAL),('studio',REEL)]:
        stamp=load(f'work/revision/global/{item}_verified.json')
        assert stamp['clip']==name and stamp['passed'] and stamp['sha256']==result['files'][name]['sha256']
        assert stamp['frames']==NATIVE and stamp['sets']==6 and stamp['stages']==31
        assert stamp['ring_min']>.68 and stamp['ring_mean']>.91 and stamp['audio_hash']==ridge['audio_hash']
        assert stamp['profiles']['positions']>=3650 and stamp['profiles']['opaque']>3350
        assert stamp['profiles']['cursor_min']>=9 and stamp['profiles']['actor_min']>=10
        if item=='global':
            assert stamp['cues']==15 and stamp['chart_cursor_min']>.84
        result['overview'][item]=stamp
    result['companion_files']={}
    for name,path in extra.items():
        assert path.is_file() and not path.is_symlink(),name
        props=verify_movie(path)
        digest=sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'],text=True).strip()
        assert digest==ridge['audio_hash']
        result['companion_files'][name]=dict(size=path.stat().st_size,sha256=sha(path),audio_hash=digest,**props)
    result['passed']=True
    (ROOT/'work/export/final_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('PASS. Release contents, permitted aliases, timing, synchronized English sound and media QA.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tables',action='store_true',help='Check paths, clocks, CSV rows and subtitles only')
    if cli.parse_args().tables:
        tables()
    else:
        audit()
