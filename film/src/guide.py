"""Portable shot board with real, frame-indexed stills from the camera and the source excerpt."""
from pathlib import Path
import sys,os,json,html,subprocess as sp,re,base64
from fractions import Fraction
root=Path(__file__).resolve().parents[1]
os.chdir(root)
work=Path('work/views')
dst=Path('delivery')
score=json.load(open('work/score.json'))
anchors=json.load(open('src/theater/anchors.json'))
groups=score['groups']
fps=Fraction(24000,1001)
def clock(i):
    m=round(i/fps*1000)
    return f'{m//60000:02}:{m//1000%60:02}.{m%1000:03}'
def still(p):
    return 'data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode()
def reference():
    selected='+'.join('eq(n\\,%d)'%i for i in anchors)
    path=dst/'FirstFlight_1080p_EN_ZH.mp4'
    cmd=['ffmpeg','-nostdin','-v','error','-y','-threads','4','-i',str(path),'-map','0:v:0',
         '-filter_threads','3','-vf',f'select={selected},scale=640:360:in_color_matrix=bt709:out_color_matrix=bt601:flags=lanczos+accurate_rnd,format=yuvj420p,setsar=1',
         '-threads:v','2','-fps_mode','passthrough','-an','-q:v','3','-f','image2',str(work/'film_%02d.jpg')]
    sp.run(cmd,check=True)
    assert all((work/f'film_{g["i"]:02d}.jpg').stat().st_size>600 for g in groups)
    print('46 synchronized film anchors extracted')
def size(file):
    p=dst/file
    if not p.exists() and '--proof' in sys.argv:return '文件大小待核'
    n=p.stat().st_size
    return f'{n/1e6:.0f} MB' if n<10**9 else f'{n/1e9:.2f} GB'
def main():
    work.mkdir(exist_ok=True)
    if '--stills' in sys.argv:reference();return
    if not (work/'film_46.jpg').exists():reference()
    proof='--proof' in sys.argv
    if not proof:
        meta=json.loads((work/'directions.json').read_text())
        assert Path(meta['file']).name=='FirstFlight_8K_360.mp4'
        assert all(f in meta['frames'] for f in anchors)
    board=[]
    for g,anchor in zip(groups,anchors):
        q=g['i'];f=g['f'];e=g['e']
        assert f<=anchor<e
        movie=still(work/f'film_{q:02d}.jpg')
        pov=work/f'pov_{q:02d}.jpg'
        if proof and not pov.exists():pov=work/'pov_19.jpg'
        vr=still(pov)
        title=html.escape(g['title'])
        action=html.escape(g['pov'])
        adjusted=f
        chapter=next(idx for idx,k in enumerate([9,13,21,29,35,39,45,47],1) if q<k)
        board.append(f'''<article id="take{q:02d}" data-phase="{chapter}" data-f="{f}" data-e="{e}">
    <a class="shot" href="FirstFlight_Review.html#view=triple&amp;frame={anchor}" title="在三屏联播查看 F{anchor} 的画面">
      <div class="pair"><img src="{vr}" loading="lazy" alt="第一人称全景正前方"><img src="{movie}" loading="lazy" alt="电影原片"></div>
      <div class="cap"><b>{q:02d}</b><h3>{title}</h3><span>F{anchor:04d} <i>↗</i></span></div>
      <p>{action}</p>
    </a>
    <div class="jump"><a href="FirstFlight_Review.html#view=triple&amp;frame={f}">镜头起点 {clock(adjusted)} ↗</a><span>F{f:04d}–{e-1:04d}</span></div>
    </article>''')
    look=work/'pov_cover.jpg'
    if proof and not look.exists():look=work/'ice_2048.jpg'
    gapnames=['越峰 → 草原','草原 → 海岸','海面 → 峡谷','峡谷 → 云顶','云顶 → 近地轨道']
    actions=[]
    for k,txt in zip([3542,3793,4050,4590,4719],gapnames):
        p=Path('work/reel')/f'model{k-1}_bridge.jpg'
        if proof and not p.exists():p=p.with_name(f'model{k+95}_bridge.jpg')
        route=still(p)
        actions.append(f'<a href="FirstFlight_Review.html#view=triple&amp;routes=1&amp;frame={k-34}"><img loading="lazy" alt="{txt}的白模路线" src="{route}"><small>F{k-1} → F{k}</small>{txt} ↗</a>')
    tour=[]
    for point in json.loads((work/'tour.json').read_text()):
        f,y,p=point['frame'],point['yaw'],point['pitch']
        name=html.escape(point['title'])
        assert proof or point['at']==f
        tour.append(f'''<a href="FirstFlight_Review.html#view=vr&amp;frame={f}&amp;yaw={y}&amp;pitch={p}" title="在全景里打开 F{f} 的{point['label']}视角">
        <img loading="lazy" src="{still(work/point['file'])}" alt="{name}"><div><b>{name}</b><span>F{f:04d} ↗</span></div>
        </a>''')
    content=(root/'src/guide.html').read_text()
    # Native video fragments begin just inside the first frame, avoiding a
    # one-frame rounding error when the clock is expressed in milliseconds.
    jumps=[(1253,'三次跳跃'),(1929,'穿过冰脊'),(2016,'伸手起身'),(3217,'二次起飞'),(4050,'飞入峡谷'),(4692,'冲向太空')]
    shortcuts=[]
    for f,title in jumps:
        t=(f*1001/24000)+.002
        stamp=clock(f).split('.')[0]
        shortcuts.append(f'<a data-start="{f}" href="FirstFlight_Global_1080p.mp4#t={t:.3f}"><time>{stamp}</time> {title}</a>')
    assert content.count('@@JUMP_LINKS@@')==1
    content=content.replace('@@JUMP_LINKS@@',''.join(shortcuts))

    def cover(k,prev):
        p=work/k
        if proof and not p.is_file():p=work/prev
        return still(p)
    for key,value in {'BOARD':'\n'.join(board),'COVER':still(look),'ICE':cover('ice_1955.jpg','ice_2006.jpg'),
        'BEFORE':cover('ice_1952.jpg','ice_1953.jpg'),'AFTER':still(work/'ice_rear.jpg'),'ROUTES':''.join(actions),'TOUR':''.join(tour),
        'FIST':still(Path('work/revision/right/RightFist_F3040.jpg')),
        'RIM':still(Path('work/revision/rim/SnowRim.jpg')),
        'SIZE_GLOBAL':size('FirstFlight_Global_1080p.mp4'),
        'SIZE_A':size('FirstFlight_8K_360.mp4'),
        'SIZE_C':size('FirstFlight_IcePass_Sample_4K_360.mp4'),'SIZE_D':size('FirstFlight_Review.html')}.items():
        assert content.count('@@'+key+'@@')==1
        content=content.replace('@@'+key+'@@',value)
    links={html.unescape(x).split('#')[0] for x in re.findall(r'href="([^"]+)"',content) if not x.startswith(('#','https://'))}
    if not proof:
        missing=[k for k in links if not (dst/k).exists()]
        assert not missing,missing
    output=work/'test_guide.html' if proof else dst/'00_初次飞行.html'
    output.with_suffix('.writing').write_text(content,encoding='utf-8')
    output.with_suffix('.writing').replace(output)
    print(output,output.stat().st_size,'bytes,',len(links),'linked files')
if __name__=='__main__':main()
