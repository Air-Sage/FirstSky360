"""Copy only validated 05 files to the previously paired headset on USB.
Never overwrite other versions, never monitor a connection.
"""
from pathlib import Path as P
import sys,os,subprocess as sp,hashlib,shlex,json
stage=P(__file__).resolve().parents[2]
film=stage.parents[2]
sys.path.insert(0,str(film/'src'))
from pico_copy import Pico,DIR,MIB
def checked(test=False,smooth=False,highlights=False):
    if sum((test,smooth,highlights))>1:raise ValueError('每次只能选择一部影片。')
    name='FirstFlight_05_Roll_12s_8K_48fps_360.mp4' if test else 'FirstFlight_05_8K_360.mp4'
    if smooth:name='FirstFlight_05_8K_48fps_360.mp4'
    folder=film/'work'/'05_云层修复前'
    archived=folder.is_dir()
    if not archived:folder=film/'delivery'/'05_翻身掠地'
    item=folder/name; target=582 if test else (9762 if smooth else 4881)
    audit=stage/'work/v05'/('test-audit.json' if test else 'release-audit.json')
    if smooth:audit=stage/'work/v05/smooth-audit.json'
    if highlights:
        name='FirstFlight_05_Highlights_8K_48fps_360.mp4'
        item=folder/'39秒动作试看'/name
        audit=stage/'work/v05/highlight-audit.json'
        target=1856
    if not item.exists() or not audit.exists():raise ValueError('对应的 05 影片尚未就绪，未向设备写入。')
    m=json.loads(audit.read_text())
    assert m['fps']==('48000/1001' if smooth or test or highlights else '24000/1001')
    if smooth or test or highlights:assert m['qc']['native']==target//2 and m['qc']['one_second_peak']<=50
    if not(m.get('passed') and m.get('file')==name and m.get('frame_count')==target and
        m.get('shape')==[7680,3840] and m.get('projection')=='mono equirectangular' and
        m.get('language')=='eng' and m.get('qc',{}).get('decode_count')==target and
        m.get('qc',{}).get('black_count')==0 and item.stat().st_size==m.get('size')):
        raise ValueError('影片还没有通过整体验收。')
    h=hashlib.sha256()
    with item.open('rb') as f:
        for block in iter(lambda:f.read(4*MIB),b''):h.update(block)
    if h.hexdigest()!=m.get('sha256'):raise ValueError('当前文件与验收记录不符。')
    tag='05_初次飞行_翻身掠地_12秒试看_48fps_8K' if test else '05_初次飞行_翻身掠地_完整版_8K'
    if smooth:tag='05_初次飞行_翻身掠地_高帧率_48fps_8K'
    if highlights:tag='05_初次飞行_39秒动作试看_48fps_8K'
    if archived:tag=tag.replace('05_初次飞行','05_云层修复前_初次飞行',1)
    return item,m['sha256'],m['size'],f"{DIR}/{tag}_{m['sha256'][:10]}_360.mp4"
def main():
    if set(sys.argv[1:])-{'--check','--test','--smooth','--highlights'}:raise ValueError('支持 --test、--smooth、--highlights、--check。')
    selected=checked('--test' in sys.argv,'--smooth' in sys.argv,'--highlights' in sys.argv)
    item,digest,n,dst=selected
    print(f'本地校验通过   {item.name}   {n/1.e6:.0f} MB',flush=True)
    if '--check' in sys.argv:return
    p=Pico();p.send(*selected)
    print('复制完成，打开头显内的「Movies / 初次飞行」并选择 360° 单目 2D。')
    print(dst,flush=True)
    meta={'name':item.name,'sha256':digest,'size':n,'verified':True,'path':dst}
    uri='/storage/emulated/0/'+dst.split('/sdcard/')[1]
    try:
        info=p.shell('content query --uri content://media/external/video/media --projection _display_name:_size:duration:width:height --where '+shlex.quote("_data='"+uri+"'"))
        meta['media']=info
        if info:print(info)
    except (ValueError,sp.SubprocessError):pass
    (stage/'work/v05'/(item.stem+'.pico.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2))
if __name__=='__main__':
    try:main()
    except (AssertionError,KeyError,ValueError,TypeError,IndexError,OSError,sp.SubprocessError) as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)
