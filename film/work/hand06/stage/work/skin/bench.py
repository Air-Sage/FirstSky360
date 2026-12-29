from pathlib import Path as P
import os,sys,json,subprocess as sp,numpy as np
os.chdir(P(__file__).resolve().parent)
here=P.cwd()
def build(clip,frames,output,hand=1,width=896,method=4,trueSky=False):
    center=np.array([[float(v)for v in l.split()] for l in sp.check_output(['work/center',*map(str,frames)],text=True).splitlines()]).reshape(len(frames),2,-1)
    dirs=[]
    for f in range(len(frames)):
        i=max(0,min(1,int(hand)))
        dirs.append((frames[f],center[f,i,2:5]))
    formatPos=lambda a:'float3(%sf,%sf,%sf)'%tuple('%.7f'%x for x in a)
    shader='''float3 studyRay(float2 ij,float2 dim,Frame q){
        float3 at=float3(0,0,1);
        %s
        float3 up=look(float3(0,1,0),q),right=safeunit(cross(up,at));
        up=safeunit(cross(at,right));
        float2 offset=(ij-.5*dim)*(.456/dim.x);
        return safeunit(at+right*offset.x-up*offset.y);
    }
    '''%'\n'.join(f'if(q.f=={f:.1f}f)at={formatPos(x)};' for f,x in dirs)
    code=''
    for p in sorted(P('src').glob('m_*.metal')):
        if p.name=='m_4body.metal':
            code+=P(clip).read_text().replace('p.w/(dist*5760.)','7680.f/(dist*5760.)').replace('dist*6283.185/p.w','dist*6283.185/7680.f').replace('float(p.w)','7680.f')
        elif p.name=='m_9main.metal':
            s=p.read_text().replace('look(sphereRay(float2(ij)+off,dim),q)','studyRay(float2(ij)+off,dim,q)')
            if not trueSky:
                s=s.replace('if(live||geo.distance<1e9){','if(!live)return mix(float3(.162,.186,.194),float3(.254,.312,.386),.5+.5*d.y);\n    if(live||geo.distance<1e9){')
            code+=shader+s
        elif p.name=='m_zprint.metal':
            code+=p.read_text().replace('float3 d=sphereRay(pix,dim);','float3 d=unlook(studyRay(pix,dim,p.q),p.q);').replace('bool active=q.scene==3||q.scene==1||q.scene==2||(q.f>=1263. && q.f<=1580.);','bool active=false;').replace('log2(float(p.w)/5760.f)','log2(7680.f/5760.f)')
        else:code+=p.read_text()
    (P('src')/'flight.metal').write_text(code)
    folder=P('compare')/output;folder.mkdir(exist_ok=True)
    with sp.Popen(['work/flight',str(width),'0',str(len(frames)),str(method),'2'],env=dict(os.environ,NO_SUB='1',FRAMES=','.join(map(str,frames))),stdout=sp.PIPE) as renderer:
        for f in frames:
            pkt=renderer.stdout.read(width*width*2)
            assert len(pkt)==width*width*2, f
            sp.run(['ffmpeg','-nostdin','-y','-v','error','-threads','2','-f','rawvideo','-pixel_format','bgra','-video_size',f'{width}x{width//2}','-i','-','-frames:v','1','-update','1',str(folder/f'{f}.png')],input=pkt,check=True)
        assert renderer.wait()==0
    (folder/'renders.json').write_text(json.dumps({'frames':frames,'side':hand,'width':width,'sky':trueSky,'method':method,'shader':clip}))
if __name__=='__main__':
    clip=sys.argv[1]
    frames=[int(k) for k in sys.argv[3:]] or [951,1000,1548,1582,2101,2218,3010,3050,3511,3801,4531,4789]
    build(clip,frames,sys.argv[2],int(os.getenv('HAND','1')),int(os.getenv('WIDTH','896')),int(os.getenv('SAMPLES','4')),bool(os.getenv('SKY')))
