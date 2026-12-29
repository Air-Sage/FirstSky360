"""Offline consistency check of the 05 folder. Consumes only delivered files and recorded measurements."""
from pathlib import Path as P
from fractions import Fraction as Q
import subprocess as sp
import csv,json,hashlib,re,sys,math,os
w=P('work/v05')
project=P('../../../..').resolve()
from cloud_target import dest as d
def obj(p):return json.loads(P(p).read_text())
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(4*2**20),b''):h.update(block)
    return h.hexdigest()
def sound(path):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
def probe(f,proof):
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(f)]))['streams']
    assert a['codec_name']=='aac' and a['tags']['language']=='eng'
    ratio=Q(v['avg_frame_rate'])
    n=int(v['nb_frames']);duration=Q(n)/ratio
    native=duration*Q(24000,1001)
    assert native in proof and ratio in (Q(24000,1001),Q(48000,1001))
    assert sound(f)==proof[native],f
    assert all(Q(x['time_base'])*x['duration_ts']==duration and x['start_pts']==0 for x in (a,v)),f
    ticks=Q(1)/(Q(v['time_base'])*ratio)
    stamps=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','json',str(f)]))['packets']
    assert sorted(x['pts']for x in stamps)==[i*ticks for i in range(n)]
    if f.name.endswith('_360.mp4'):
        assert (v['width'],v['height'],v['codec_tag_string'])==(7680,3840,'hvc1')
        assert 'Spherical Mapping' in [x['side_data_type'] for x in v['side_data_list']]
        assert any(x.get('projection')=='equirectangular' for x in v['side_data_list'])
    elif 'Quad' in f.name:assert (v['width'],v['height'])==(3840,2160)
    elif '_vs_' in f.name:assert (v['width'],v['height'])==(2560,1440)
    else:assert (v['width'],v['height'])==(1920,1080)
    print(f.name,n,v['avg_frame_rate'],'OK',flush=True)
    return dict(frames=n,fps=v['avg_frame_rate'],native=int(native),seconds=float(duration),audio=proof[native])
def verify():
    manifests={key:obj(w/(key+'-audit.json')) for key in ['smooth','release','test','highlight']}
    review=obj('work/theater/verified-archive.json')
    matrix=obj(w/'links.json')
    assert not matrix['errors'] and [x['frame']for x in matrix['matrix']]==[4719,4789,4847,4880]
    assert review['passed'] and review['shared_frames']==4881 and review['ridge_pcm_equal']
    guide=obj('work/guide05/qa.json')
    assert guide['smooth'] and not guide['errors'] and len(guide['hits'])==9 and len(guide['sample'])==12
    assert 'PASS. Both timelines' in P('work/theater/longstudio_final.log').read_text()
    assert '106 seek checks passed' in P('work/theater/longcheck_final.log').read_text()
    assert obj(w/'witness.json')['passed']
    assert [obj(w/('captions_'+tag+'.json'))['total_frames'] for tag in ['smooth','standard','flat','flat48']]==[887]*4
    rows=list(csv.reader((d/'FirstFlight_05_Frames.csv').open(encoding='utf-8-sig')))[1:]
    assert len(rows)==4881 and all(int(r[0])==i and int(r[1])==70432+i and int(r[4])==2002*i for i,r in enumerate(rows))
    assert [round(float(rows[i][28]))for i in (1321,1378,1462)]==[200,360,801]
    assert [i for i,r in enumerate(rows)if r[32]]==list(range(4719,4848))
    assert [round(float(rows[i][31]))for i in (4719,4789,4847,4880)]==[23,90,145,180]
    assert all(a<=b for a,b in zip(obj('work/roll05/spin.json')['angle'],obj('work/roll05/spin.json')['angle'][1:]))
    rig=obj('work/roll05/rigcheck.json')['samples']
    assert all(x[1]==180 and x[2]==180 and x[3]>.98 and x[-1]<0 for x in rig[-2:])
    limb=obj(w/'earth-smooth.json')['observations']
    assert len(limb)==324 and max(abs(x[3])for x in limb)<1.5 and abs(limb[-1][2]-180)<.5 and limb[-1][9]<.3
    for p in (project/'README.md',project/'film/README.md',d/'05_全程轨迹复核.md'):
        text=p.read_text().split('<!-- 初次飞行05 END -->',1)[0]
        for s in re.findall(r'\]\(([^)]+)\)',text):assert (p.parent/s.split('#',1)[0]).is_file(),s
    files=[f for f in sorted(d.rglob('*')) if f.is_file() and not f.name.startswith('.') and f.name!='SHA256SUMS.txt']
    assert all(not f.is_symlink() and f.stat().st_size>0 for f in files)
    # The earlier 1080p reference is an independent AAC encode. Both 05 editions
    # preserve the actual programme master (including its 60 ms tail fade).
    proof={4881:sound(d.parent/'FirstFlight_8K_360.mp4'),291:manifests['test']['aac_sha256'],928:obj('work/highlights05/approved.json')['audio']}
    for variant in ('release','smooth'):
        audio=obj(P('work/metaQA')/(P(manifests[variant]['file']).stem+'.json'))['audio']
        assert audio['reference']=='sound_master.wav' and min(audio['zero_lag_correlation_LR'])>.999
        assert audio['offset_test']['windows']==102 and audio['compared_samples_per_channel']==9771762
        assert audio['offset_test']['lag_samples']['max']==audio['offset_test']['lag_samples']['min']==0
        assert audio['dialogue']['checked']==15 and all(x['lag_samples']==0 for x in audio['dialogue']['windows'])
    assert review['views'][0]['audio'].endswith(proof[4881])
    videos={f.name:probe(f,proof) for f in files if f.suffix=='.mp4'}
    assert len(videos)==10 and sum(x['native']==4881 for x in videos.values())==5
    sums={f.name:sha(f) for f in files}
    for x in [*manifests.values(),obj('work/mirror48/approved.json'),obj('work/highlights05/approved.json')]:
        assert x['passed'] and sums[x['file']]==x['sha256']
    for x in manifests.values():assert not x['qc']['warnings'] and not x['qc']['black_count']
    assert sums[obj(w/'comparison.json')['filename']]==obj(w/'comparison.json')['sha256']
    assert sums[obj(w/'flat12.json')['name']]==obj(w/'flat12.json')['sha']
    line=sp.check_output([str(project/'复制到PICO.command'),'--check'],stdin=sp.DEVNULL,text=True)
    assert manifests['smooth']['file'] in line
    for f in files:
        if f.suffix=='.command':
            assert os.access(f,os.X_OK)
            sp.run(['/bin/zsh','-n',str(f)],check=True)
            sp.run([str(f),'--check'],check=True,stdin=sp.DEVNULL,stdout=sp.DEVNULL)
    flows={v.name.split('.')[0]:obj(v)['same_features']for v in P('work/hfr').glob('*.flow.json')}
    assert len(flows)==11 and all(.45<x['ratio_median']<.55 for x in flows.values())
    comp=obj('work/hfr/entire-comparison.json')
    assert comp['samples']==4881 and comp['luma_matches'][1]<1 and comp['luma_matches'][2]<5
    assert comp['nonzero']>=9752 and comp['timing_exceptions']<10
    result=dict(passed=True,checksums={str(f.relative_to(d)):sums[f.name] for f in files},videos=videos,flow=flows,pose=matrix['matrix'],earth=limb[-1],pair=comp)
    (w/'final-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('PASS',len(files),'files,',len(videos),'movies,',len(flows),'motion windows,',comp['nonzero'],'distinct steps',flush=True)
if __name__=='__main__':verify()
