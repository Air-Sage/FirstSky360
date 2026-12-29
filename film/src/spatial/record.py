"""Emit a deterministic renderer for the flat review movie. Never start live playback."""
from pathlib import Path
import argparse,json,subprocess as sp,os,sys
root=Path(__file__).resolve().parents[2]
wd=root/'work/reel'
data_file=root/'work/orbits/data.js'
comp=Path(__file__).resolve().parent
lib=Path(os.getenv('NODE_PATH',str(Path.home()/'projects/icg-studio-vr/node_modules')))
def clocks(routes=False,expanded=False):
    offset=96 if expanded else 0
    cuts={i+offset:(idx,n) for idx,(i,n) in enumerate(zip((3542,3793,4050,4590,4719),(86,87,86,86,87)))}
    seq=[]
    for v in range(4881+offset):
        if routes and v in cuts:
            ix,n=cuts[v]
            seq.extend([[v-1,ix,j/(n-1)] for j in range(n)])
        seq.append([v,-1,0])
    assert len(seq)==4881+offset+(432 if routes else 0)
    (wd/'clock.json').write_text(json.dumps(seq,separators=(',',':')))
    print(f'{len(seq)} frames in {wd}')
def page(expanded=False):
    from embedded_source import content
    source=(comp/'view.js').read_text()
    source=source.replace('if(!embedded&&gl){','if(gl){').replace('move(0,true);requestAnimationFrame(raf)','move(0,true);')
    source=source.replace("gl.autoClear=true;gl.render(scene,cam)","if(window.studyClose) for(const guide of [a.line,a.travel,a.under])guide.visible=false;gl.autoClear=true;gl.render(scene,cam)")
    source+='\n'+(comp/'record.js').read_text()
    result=sp.run([str(lib/'.bin/esbuild'),'--bundle','--minify','--format=iife','--loader=js'],cwd=comp,input=source.encode(),stdout=sp.PIPE,check=True,env={**os.environ,'NODE_PATH':str(lib)})
    css=(comp/'style.css').read_text()+(comp/'studio.css').read_text()+'\n.studio #routeView{position:absolute!important;inset:0!important;width:100%;height:100%}'
    text=(comp/'view.html').read_text().replace('<html lang="zh-Hans">','<html lang="zh-Hans" data-studio>').replace('<body class="compare">','<body class="studio">')
    if expanded:text=text.replace(' data-studio>', ' data-studio data-expanded>',1)
    text=text.replace('/*MOVIE*/','').replace('/*STYLE*/',css).replace('/*DATA*/',content(data_file).decode('utf-8')).replace('/*APP*/',result.stdout.decode().replace('</script>','<\\/script>'))
    (wd/'scene.html').write_text(text)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routes', action='store_true',help='Include the five geographic studies (432 frames).')
    parser.add_argument('--legacy-expanded', action='store_true',help='Read the old 96-sample ice clock for archived projects only.')
    parser.add_argument('--work-dir', type=Path,default=wd)
    parser.add_argument('--data-file', type=Path,default=data_file)
    args=parser.parse_args()
    wd=args.work_dir
    data_file=args.data_file
    wd.mkdir(exist_ok=True,parents=True)
    clocks(args.routes,args.legacy_expanded)
    page(args.legacy_expanded)
