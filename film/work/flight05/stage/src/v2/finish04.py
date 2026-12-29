"""Run from stage. Full-quality VR plus the offline comparison proxy and local QA."""
from pathlib import Path as P
import sys,os,json,subprocess as sp,hashlib,shutil
sys.path.insert(0,'src')
from v2.bake04 import source,out,output,sets,bake,cache,folder
from v2.gop import sha
import twin
from fractions import Fraction
root=P('work/v04')
def qc(dst,count,reference=None):
    path=P('work/metaQA')/(dst.stem+'.json')
    more=[] if reference is None else ['--reference',str(reference)]
    with (root/(dst.stem+'.check.log')).open('w') as log:
        process=sp.run([sys.executable,'-B','src/verify_vr.py','--threads','5','--frames',str(count),*more,str(dst)],stdout=log,stderr=sp.STDOUT)
    o=json.loads(path.read_text())
    print(dst.name,'QC',o['ok'],o['visual']['decoded_frames'],'warnings',o['warnings'],'errors',o['errors'],flush=True)
    assert process.returncode==0 and o['ok'] and o['visual']['decoded_frames']==count
    assert not o['visual']['black_count']
    return o
def attest(dst,short=False):
    count=627 if short else 4881
    manifest=qc(dst,count,root/'short04/test.wav' if short else None)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams','-show_format',str(dst)]))
    v,a=info['streams']
    assert v['codec_name']=='hevc' and v['width']==7680 and v['height']==3840 and v['codec_tag_string']=='hvc1'
    assert int(v['nb_frames'])==count and Fraction(v['avg_frame_rate'])==Fraction(24000,1001)
    assert a['tags']['language']=='eng' and a['codec_name']=='aac'
    assert any(x.get('projection')=='equirectangular' for x in v['side_data_list'])
    assert any(x.get('type')=='2D' for x in v['side_data_list'])
    for s in (v,a):assert Fraction(s['time_base'])*int(s['duration_ts'])==Fraction(count*1001,24000)
    digest=twin.digest(twin.inspect(dst,True)[1])
    if not short:
        assert digest==twin.digest(twin.inspect(source,True)[1])
        assert digest=='fbb505cfdf124721fa0cc0557b41af347627223f4294bdc9bb48a96fc7f40521'
    meta=dict(file=dst.name,frame_count=count,passed=True,shape=[7680,3840],fps='24000/1001',projection='mono equirectangular',
       language='eng',aac_sha256=digest,sha256=sha(dst),size=dst.stat().st_size,
       qc=dict(decode_count=manifest['visual']['decoded_frames'],black_count=manifest['visual']['black_count'],warnings=manifest['warnings']))
    (root/('short-audit.json' if short else 'release-audit.json')).write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta),flush=True)
def proxy():
    from review_encode import encode
    encode(out,P('work/preview.mp4'),False,threads=7,width=3840,limit=18,crf=17.7)
if __name__=='__main__':
    for action in sys.argv[1:]:
        if action=='short':attest(output/'FirstFlight_04_Test_8K_360.mp4',True)
        elif action=='release':attest(out)
        elif action=='proxy':proxy()
