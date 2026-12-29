from pathlib import Path
from subprocess import run
import os,sys
v=Path(sys.argv[1] if len(sys.argv)>1 else '../../src/m_4body.metal')
for tag in ('old','channels','current'):
    env=Path('test_'+tag)
    env.mkdir(exist_ok=True)
    (env/'src').mkdir(exist_ok=True)
    for n in ('work','assets'):
        if not (env/n).exists(): (env/n).symlink_to('../'+n)
    origin=Path('../../../../cloud05/stage/src' if tag!='current' else '../../src')
    assert (origin/'m_4body.metal').exists()
    pieces=[]
    for page in sorted(origin.glob('m_*.metal')):
        if page.name=='m_4body.metal':page=v
        if tag=='channels' and page.name=='m_0base.metal':
            page=Path('src')/page.name
        pieces.append(page.read_text())
    src=''.join(pieces)
    (env/'src/flight.metal').write_text(src)
    print(tag, 'HAND_ATTRIBUTES' if '#define HAND_ATTRIBUTES' in src else 'legacy', flush=True)
    run(['work/flight','896','3164','1','4','2'],env={**os.environ,'COMPILE':'1'},cwd=env,check=True)
