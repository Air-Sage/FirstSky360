"""Read-only loopback audit of the release shell and the guide's local links.

From film, run python3 -B src/theater/guide_http.py 8680 after refreshing the archive.
"""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import Request,build_opener,ProxyHandler
from audit_clock import ROOT, NATIVE, load, timeline

# Only connect to the expected loopback origin. Credit links and icons are ignored.
urlopen=build_opener(ProxyHandler({})).open
base='http://127.0.0.1:'+str(int(sys.argv[1]) if len(sys.argv)>1 else 8680)
root=Path(ROOT)
doc=urlopen(base+'/guide').read()
assert doc==(root/'delivery/00_初次飞行.html').read_bytes()
shell=urlopen(base+'/').read()
config=json.loads(shell.split(b'const config = ',1)[1].split(b';\n',1)[0])
_,holds=timeline()
assert len(config['layouts'])==2 and config['extra']==0, 'Serving an old 96-frame ridge archive'
assert config['routes']==holds and config['orbit']
score=load('work/score.json')
for key,field in [('shots','groups'),('actions','actions'),('captions','captions')]:
    assert config[key]==score[field],('stale review config',key)
assert config['anchors']==load('src/theater/anchors.json')
for name in ('player.js','style.css'):
    assert (root/'src/theater'/name).read_bytes() in shell, ('stale packaged shell',name)

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.local=[]
    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        info=urlsplit(dict(attrs).get('href',''))
        if info.scheme=='https':return
        assert not info.scheme and not info.netloc
        if info.path:self.local.append(info)

parser=Links()
parser.feed(doc.decode('utf-8'))
parser.close()
targets=parser.local
checked={}
pages={f'FirstFlight_{n}.html' for n in ('Review','Trajectory','Performer','Frames')}
for t in targets:
    name=unquote(t.path).removeprefix('./')
    assert name and '/' not in name and name.startswith('FirstFlight'),name
    url=base+'/'+name
    if name not in checked:
        res=urlopen(Request(url,method='HEAD'))
        assert res.status==200 and res.headers.get('Cache-Control')=='no-store'
        if name=='FirstFlight_Global_1080p.mp4':
            assert res.headers.get_content_type()=='video/mp4'
            assert res.headers.get('Accept-Ranges')=='bytes'
        size=int(res.headers['content-length'])
        assert size>350
        if name=='FirstFlight_Review.html':
            assert size==len(shell)
        else:
            path=root/'delivery'/name
            assert path.stat().st_size==size,(name,'stale size')
            with path.open('rb') as f:
                for off in [0,int(size*.51),size-128]:
                    f.seek(off)
                    answer=urlopen(Request(url,headers={'Range':f'bytes={off}-{off+127}'}))
                    assert answer.status==206 and f.read(128)==answer.read(),(name,'wrong media',off)
        checked[name]=size
    if t.fragment or t.query:
        if name not in pages:continue
        info=parse_qs(t.query+'&'+t.fragment)
        if 'frame' in info:assert 0<=int(info['frame'][0])<NATIVE
        if 'sub' in info:
            f=int(info['frame'][0])
            gap=next((g for g in holds if g['source_hold']==f),None)
            assert gap and info.get('routes')==['1'] and 1<=int(info['sub'][0])<=gap['frames'],('invalid geographic subframe',name,info)
        if 'slow' in info:assert info['slow'][0] in ('0','1')
required=pages|{'FirstFlight_Global_1080p.mp4','FirstFlight_8K_360.mp4','FirstFlight_1080p_EN_ZH.mp4','FirstFlight_Studio_1080p.mp4',
                'FirstFlight_Rim_1080p.mp4','FirstFlight_RimMotion.mp4','FirstFlight_Climb_1080p.mp4','FirstFlight_Fist_1080p.mp4','FirstFlight_IcePass_Compare.mp4','FirstFlight_IcePass_Sample_4K_360.mp4',
                'FirstFlight.zh-Hans.srt','FirstFlight_Camera.blend'}
required.update('FirstFlight_'+n+'.csv' for n in ('Speed','Shots','Frames','IcePass','IcePass_Frames','Studio_Cuts','Studio_Frames'))
assert not required-set(checked),('unlinked',required-set(checked))
print('PASS',len(checked),'resources,',len(targets),'local links,',sum(bool(t.fragment or t.query) for t in targets),'deep links. Byte ranges, shell, scores and two clocks current.')
