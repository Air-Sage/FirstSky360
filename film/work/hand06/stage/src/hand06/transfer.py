"""One manual copy to the connected USB headset. Recheck the complete
local digest before creating a non-overwriting, hidden staging file."""
from pathlib import Path as P
import sys,os,hashlib,json,subprocess as sp,shlex
stage=P(__file__).resolve().parents[2]
film=stage.parents[2]
folder=film/'delivery/06_手部重制'
sys.path.insert(0,str(film/'src'))
from pico_copy import Pico,DIR,MIB
variants={
    'high':('FirstFlight_06_8K_48fps_360.mp4','复制06高帧率版到PICO.command','8K 高帧率完整版','高帧率_48fps_8K',9762),
    'native':('FirstFlight_06_8K_360.mp4','复制06原帧率版到PICO.command','8K 原帧率完整版','原帧率_24fps_8K',4881),
    'short':('FirstFlight_06_Hand_20s_8K_48fps_360.mp4','复制20秒手部试看到PICO.command','20 秒手部动作试看','手部试看_20秒_48fps_8K',960)}
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for chunk in iter(lambda:f.read(4*MIB),b''):h.update(chunk)
    return h.hexdigest()
def validate(which):
    name,alias,title,label,target=variants[which]
    p=folder/name
    cache=stage/'work'
    if p.is_symlink()or not p.is_file():raise ValueError('请检查 06 影片文件。')
    audit=cache/'reel/reel.json' if which=='short' else cache/'v05'/('smooth-audit.json' if which=='high' else 'release-audit.json')
    if not audit.is_file():raise ValueError('本地影片验收记录尚未生成。')
    summary=json.loads(audit.read_text())
    ok=False
    if which=='short':
        receipt=cache/'metaQA'/(p.stem+'.json')
        if not receipt.exists():
            receipt=film.parent/'archive/qa'/receipt.name
        proof=json.loads(receipt.read_text())
        v=proof['video'];stats=v['packets'];pix=proof['visual']
        ok=(summary['approved']and summary['sphere']==name and summary['frames']==target and summary['secs']==20.02
            and proof['ok'] and not proof['errors'] and v['codec_name']=='hevc' and v['codec_tag_string']=='hvc1'
            and v['avg_frame_rate']=='48000/1001'and [v['width'],v['height']]==[7680,3840]and proof['audio']['language']=='eng'
            and stats['count']==target and stats['native_timestamps_matched']==target//2 and stats['peak_1s_mbps']<=50
            and pix['decoded_frames']==target and not pix['black_count']and not pix['freeze_ranges_250ms'])
    else:
        qc=summary['qc']
        ok=(summary['passed']and summary['file']==name and summary['size']==p.stat().st_size
            and summary['fps']==('48000/1001'if which=='high'else '24000/1001')
            and summary['frame_count']==qc['decode_count']==target and qc['native']==4881 and not qc['black_count']
            and not qc['warnings'] and qc['one_second_peak']<=(50 if which=='high'else 100)
            and summary['language']=='eng' and summary['shape']==[7680,3840] and summary['projection']=='mono equirectangular'
            and summary['contact_sha256']==digest(cache/'locked/pivot.sha256')and summary['stage_sha256']==digest(cache/'locked/stage.sha256'))
    if not ok:raise ValueError('本片未通过验收，未开始复制。')
    sha=digest(p)
    if sha!=summary['sha256']:raise ValueError('影片与验收记录不一致，未开始复制。')
    return p,sha,p.stat().st_size,f'{DIR}/06_初次飞行_手部重制_{label}_{sha[:10]}_360.mp4'
def main():
    opts=sys.argv[1:]
    flags=[s[2:]for s in opts if s.startswith('--') and s[2:] in variants]
    if len(flags)>1 or set(opts)-{'--'+key for key in variants}-{'--check'}:
        raise ValueError('请指定一个版本，可使用 --high、--native、--short 或附加 --check 仅检查本地文件。')
    which=flags[0] if flags else 'high'
    params=validate(which);p,sha,size,dst=params
    print(f'本地校验通过   {p.name}   {size/1.e6:.0f} MB',flush=True)
    if '--check'in opts:return
    pico=Pico()
    pico.send(*params)
    report=dict(verified=True,name=p.name,size=size,sha256=sha,path=dst)
    try:
        uri='/storage/emulated/0/'+dst.split('/sdcard/')[1]
        report['media']=pico.shell('content query --uri content://media/external/video/media --projection _display_name:_size:duration:width:height --where '+shlex.quote("_data='"+uri+"'"))
    except (OSError,ValueError,sp.SubprocessError):pass
    (stage/'work/qa').mkdir(exist_ok=True)
    (stage/'work/qa'/(p.stem+'.pico.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print('在头显的「Movies / 初次飞行」打开影片，选择 360° 单目 2D。')
    print(dst)
if __name__=='__main__':
    try:main()
    except (KeyError,ValueError,IndexError,TypeError,OSError,sp.SubprocessError) as e:
        print(str(e),file=sys.stderr)
        sys.exit(1)
