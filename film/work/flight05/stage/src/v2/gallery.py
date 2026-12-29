"""Build the offline, native-clock shot and revision viewer. No network dependencies."""
from pathlib import Path
import sys, json, os, hashlib, subprocess as sp, base64, cv2, numpy as np
from fractions import Fraction
root=Path(__file__).resolve().parents[2]
os.chdir(root)
sys.path.insert(0,str(root/'src'))
from see import view
from guide import clock,anchors,groups,work,dst
from functools import lru_cache

# Special stops do not alter any of the 46 original shot bounds.
marks={
 0:'第一帧',155:'舱内通道',259:'走过舱门',1264:'屈膝预备',1292:'接近初跃顶点',1350:'第二跃',1414:'越过雪脊',
 1823:'顶点',1929:'进入外景',1947:'交臂护头',1955:'位于山体内部',1958:'越过出口',1961:'飞离碎冰',1977:'触雪',2016:'贴沿滑停',
 2084:'指尖探出',2107:'右掌扣沿',2169:'右臂上拉',2232:'左手压实',2252:'双手支撑',2285:'跪直抬眼',2312:'右脚落稳',2355:'站稳',
 3060:'拳头压雪',3225:'再度起飞',3343:'加速',3478:'越过云头',3493:'云缘',3496:'出云前',3497:'出云',3498:'雪坡显现',3505:'云气散开',
 3542:'转入草原',3658:'掠过兽群',3793:'跨过海崖',3956:'贴水',4050:'峡谷入口',4445:'岩拱逼近',4590:'冲出峡谷',4719:'近地轨道切入',4880:'末帧'
}
keys=sorted(set(anchors)|set(marks))
master=dst/'FirstFlight_8K_360.mp4'
film=dst/'FirstFlight_1080p_EN_ZH.mp4'
def extract(which):
    src=film if which=='film' else master
    tmp=work/which;tmp.mkdir(parents=True,exist_ok=True)
    target=tmp/'meta.json'
    sha=hashlib.sha256()
    with src.open('rb') as stream:
        for buf in iter(lambda:stream.read(2**22),b''):sha.update(buf)
    if which=='before' and target.is_file() and json.loads(target.read_text())['sha256']!=sha.hexdigest():
        raise ValueError('Refusing to overwrite retained first edition.')
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-of','json','-show_streams',str(src)]))['streams'][0]
    assert int(meta['nb_frames'])==4881 and Fraction(meta['avg_frame_rate'])==Fraction(24000,1001)
    w,h=(meta['width'],meta['height'])
    filt='select='+'+'.join(r'eq(n\,%s)'%i for i in keys)+',scale=iw:ih:in_color_matrix=bt709:flags=lanczos+accurate_rnd,format=bgr24'
    cmd=['nice','-n','12','ffmpeg','-nostdin','-v','error','-xerror','-threads','3',
         '-i',str(src),'-map','0:v:0','-an','-filter_threads','2','-vf',filt,'-fps_mode','passthrough',
         '-threads:v','1','-f','rawvideo','-']
    proc=sp.Popen(cmd,stdout=sp.PIPE)
    try:
        for i,k in enumerate(keys):
            buf=proc.stdout.read(h*w*3)
            assert len(buf)==h*w*3,k
            arr=np.frombuffer(buf,np.uint8).reshape(h,w,3)
            if which=='film':
                plate=cv2.resize(arr[138:942],(1280,536),interpolation=cv2.INTER_AREA)
            else:
                plate=view(arr,1280,720,0,0,102)
            if not cv2.imwrite(str(tmp/f'f{k}.jpg'),plate,[cv2.IMWRITE_JPEG_QUALITY,94,cv2.IMWRITE_JPEG_OPTIMIZE,1]): raise OSError('JPEG')
            if not i%10:print(which,i+1,len(keys),k,flush=True)
            del arr,buf
        assert not proc.stdout.read(1) and proc.wait()==0
    finally:
        if proc.poll() is None:proc.terminate();proc.wait()
    target.write_text(json.dumps(dict(sha256=sha.hexdigest(),frames=keys,source=src.name,shape=[w,h],fov=102 if which!='film' else None)))
    print('Archived',which,len(keys),sha.hexdigest())

def build(proof=False):
    for src in ['before','film']+([] if proof else ['now']):
        meta=json.loads((work/src/'meta.json').read_text())
        assert meta['frames']==keys
    def picture(d,f):
        if proof and d=='now':d='before'
        return 'data:image/jpeg;base64,'+base64.b64encode((work/d/f'f{f}.jpg').read_bytes()).decode()
    data=[]
    speed=json.load(open('work/track_speed.json'))['speed']
    for f in keys:
        g=next(g for g in groups if g['f']<=f<g['e'])
        data.append(dict(f=f,shot=g['i'],title=g['title'],name=marks.get(f,g['title']),time=clock(f),
                         source=clock(f+70432),lo=g['f'],hi=g['e']-1,ref=g['shot'],eye=g['pov'],
                         speed=speed[f],anchor=f in anchors,prev=picture('before',f),now=picture('now',f),film=picture('film',f)))
    target=work/'gallery_test.html' if proof else dst/'FirstFlight_Frames.html'
    text=Path('src/v2/gallery.html').read_text().replace('@@DATA@@',json.dumps(data,separators=(',',':'),ensure_ascii=False))
    assert '@@' not in text
    tmp=target.with_suffix('.partial')
    tmp.write_text(text)
    tmp.replace(target)
    print(target,len(data),target.stat().st_size)
if __name__=='__main__':
    cv2.setNumThreads(2)
    for what in sys.argv[1:]:
        if what in ('before','film','now'): extract(what)
        if what in ('build','proof'): build(what=='proof')

