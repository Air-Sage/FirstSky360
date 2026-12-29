"""Switch all 05 views as one local APFS directory exchange, with rollback.

The pre-repair edition stays in work/previous. Neither movie, the document
nor the headset is modified by the preflight or test commands.
"""
import ctypes,datetime,os,sys,json,hashlib,tempfile,subprocess as sp
from pathlib import Path as P
from cloud_target import draft,live
from cloud_render import prev,checkpoint,name,sha

before=P('work/previous').resolve()
audit=P('work/v05')
facts=P('work/cloud')
marker='.cloud-build'
pair='05_云层修复对照.html'
guide='00_初次飞行_05.html'
oldcheck=prev/'work/v05/final-check.json'
qc=audit/'final-check.json'
project=live.parents[2]
read=lambda p:json.loads(p.read_text())
def exchange(a,b):
    assert a.parent==b.parent and a.is_dir() and b.is_dir() and not a.is_symlink() and not b.is_symlink()
    assert a.stat().st_dev==b.stat().st_dev
    lib=ctypes.CDLL(None,use_errno=True)
    fn=lib.renamex_np
    fn.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint]
    fn.restype=ctypes.c_int
    if fn(os.fsencode(a),os.fsencode(b),2):
        err=ctypes.get_errno()
        raise OSError(err,os.strerror(err))
def trial():
    with tempfile.TemporaryDirectory(dir=facts) as base:
        a=P(base)/'观影页';b=P(base)/'.new'
        a.mkdir();b.mkdir()
        (a/'old').write_text('A');(b/'new').write_text('B')
        os.link(a/'old',b/'same')
        exchange(a,b)
        assert (a/'new').read_text()=='B' and (b/'old').read_text()=='A' and (a/'same').samefile(b/'old')
        exchange(a,b)
        assert (a/'old').read_text()=='A' and (b/'new').read_text()=='B'
    print('APFS local exchange and rollback passed')
def inventory(base):
    assert not base.is_symlink()
    labels={}
    for p in base.rglob('*'):
        if p.is_symlink():raise RuntimeError(str(p))
        if not p.is_file() or p.name in (marker,'.DS_Store'):continue
        labels[str(p.relative_to(base))]=sha(p)
    return labels
def old():
    assert not before.exists() and not before.is_symlink()
    assert (draft/marker).exists() and not (live/marker).exists()
    assert (live/pair).samefile(draft/pair)
    h=read(oldcheck)
    assert h['passed']
    expected=h['checksums']
    expected[pair]=sha(draft/pair)
    actual=inventory(live)
    assert actual==expected,sorted(set(actual.items())^set(expected.items()))
    print('Source edition',len(actual),'entries, all previous hashes confirmed',flush=True)
    return actual
def candidate(known):
    assert read(qc)['passed']
    actual=inventory(draft)
    assert actual==read(qc)['checksums']
    assert set(actual)==set(known) and len(actual)==33
    for k,v in actual.items():
        if k.endswith('.mp4') or k.endswith('.command') or k in [guide,'FirstFlight_05_Review.html','05_全程轨迹复核.md']:
            assert v!=known[k],k
        if k.endswith('.csv') or k.endswith('_Trajectory.html') or k==pair:assert v==known[k]
    assert pair in (draft/guide).read_text()
    for k in [guide,'05_全程轨迹复核.md',*[x for x in actual if x.endswith('.command')]]:
        assert '.cloud05' not in (draft/k).read_text()
    assert read(P('work/pair/qa.json'))['verified'] and read(facts/'exact/match.json')['ratio']<.25
    for hz in (48,24):
        m=read(facts/('decode%d.json'%hz))['measure']
        assert m['sha']==actual[name(hz)]
        assert m['preview']==actual['FirstFlight_05_PICO_Preview_'+('48fps_' if hz==48 else '')+'1080p.mp4']
        assert all(o['after']['band_rms']<.5*o['before']['band_rms'] for o in m['focus'])
    for p in live.rglob('.DS_Store'):
        if p.is_file() and not (draft/p.relative_to(live)).exists():os.link(p,draft/p.relative_to(live))
    print('Confirmed candidate',len(actual),'files, all movies and commands updated')
    return actual
def notes(path,prefix):
    data=path.read_text()
    anchor='<!-- 初次飞行05 BEGIN -->'
    key='03:23.578，英语原声，简体中文字幕。'
    assert data.count(anchor)==1 and key in data.split('<!-- 初次飞行05 END -->',1)[0]
    msg=(f'[查看云层修复前后]({prefix}{pair})　[在全片中定位 01:05.983]({prefix}{guide}#frame=1582&view=smooth)\n\n')
    if msg in data:return data
    return data.replace(key,msg+key,1)
def update():
    checkpoint()
    known=old()
    target=candidate(known)
    texts={}
    for path,prefix in [(project/'README.md','film/'),(project/'film/README.md','')]:
        texts[path]=(path.read_text(),notes(path,prefix+'delivery/05_翻身掠地/'))
    labels=['.cloud-build',guide,'FirstFlight_05_8K_360.mp4',pair]
    ident=[(draft/p).stat().st_ino for p in labels]
    exchange(live,draft)
    try:
        assert ident==[(live/p).stat().st_ino for p in labels]
        assert not (draft/marker).exists()
        assert (draft/pair).samefile(live/pair)
        sp.run([str(project/'复制到PICO.command'),'--check'],stdin=sp.DEVNULL,check=True)
    except Exception:
        exchange(live,draft)
        raise
    draft.rename(before)
    (live/marker).unlink()
    for path,(original,doc) in texts.items():
        if doc==original:continue
        if path.read_text()!=original:raise RuntimeError('Changes in '+str(path))
        tmp=path.with_suffix('.cloud05.tmp')
        with tmp.open('x')as f:f.write(doc)
        tmp.chmod(path.stat().st_mode&0o777)
        tmp.replace(path)
    # Keep review and decoding records accurate when paths move.
    for path in list(P('work/metaQA').glob('*.json'))+[P('work/theater/verified-archive.json')]:
        text=path.read_text()
        if str(draft) in text:path.write_text(text.replace(str(draft),str(live)))
    (facts/'published.json').write_text(json.dumps(dict(date=datetime.datetime.now().isoformat(timespec='seconds'),
      directory=str(live),prior=str(before),changes=[k for k in known if known[k]!=target[k]],original=known,
      current=target),ensure_ascii=False,indent=2))
    print('Published',live,'previous files preserved',before)
if __name__=='__main__':
    if sys.argv[1:]==['test']:trial();old()
    elif sys.argv[1:]==['check']:candidate(old())
    elif sys.argv[1:]==['publish']:update()
    else:raise ValueError('test | check | publish')
