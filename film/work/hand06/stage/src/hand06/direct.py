"""Create a silent-testable three-view inspection movie. Film time, framing
and captions in the two VR views are taken from the rendered 06 sphere."""
from produce import *
from fractions import Fraction
import numpy as np
out=P('work/reel')
movie=out/'FirstFlight_06_Hand_Comparison_1080p.mp4'
src=P('../../../delivery/FirstFlight_1080p_EN_ZH.mp4').resolve()
lens=np.loadtxt(out/'lens.tsv')
assert lens.shape==(960,9)
def setup():
    assert np.allclose(lens[:,0],np.concatenate([np.arange(a,b,.5) for a,b in focus.values()]))
    assert lens[:,7:].max()<.88
    base=P('work/mirror04')
    s=(base/'mirror.mm').read_text()
    s=s[s.index('int main(int argc'):]
    s=s[:s.index('    int count=')]+'''    assert(argc==5);
    int count=atoi(argv[2]),offset=atoi(argv[3]),first=atoi(argv[4]);
    std::vector<Lens> head;
    FILE *fp=fopen("lens.tsv","r");
    Lens l;
    while(fscanf(fp,"%lf%lf%lf%lf%lf%lf%lf%lf%lf",&l.frame,&l.yaw,&l.pitch,&l.scale,&l.headY,&l.headP,&l.degrees,&l.boundX,&l.boundY)==9)head.push_back(l);
    fclose(fp);assert(head.size()==960 && count+offset<=960);
''' +s[s.index('    NSError*err='):]
    s=s.replace('    CVMetalTextureCacheRef cache=', '    id<MTLBuffer>film=[dev newBufferWithLength:640*360*4 options:MTLResourceStorageModeShared];\n    CVMetalTextureCacheRef cache=')
    s=s.replace('    read.alwaysCopies', '    if(first>0)reader.timeRange=CMTimeRangeMake(CMTimeMake(first*1001,48000),CMTimeMake((count+1)*1001,48000));\n    read.alwaysCopies')
    s=s.replace('24000/1001-i','48000/1001-i-first')
    s=s[:s.index('        auto [yaw,pitch]')]+'''        int j=offset+i;
        if(!(i&1)){ if(fread(film.contents,1,640*360*4,stdin)!=640*360*4)return 9; }
        Lens optics=head[j];
        screen(j,optics);
        [ui replaceRegion:MTLRegionMake2D(0,0,W,HH) mipmapLevel:0 withBytes:layer bytesPerRow:W*4];
''' +s[s.index('        id<MTLCommandBuffer>'):]
    s=s[:s.index('        float angles[2]')]+'''        const double rad=M_PI/180;
        float angles[5]={float(optics.yaw*rad),float(optics.pitch*rad),float(optics.scale),float(optics.headY*rad),float(optics.headP*rad)};
        [enc setBytes:angles length:sizeof(angles) atIndex:1];
        [enc setBuffer:film offset:0 atIndex:2];
''' +s[s.index('        [enc dispatch'):]
    (out/'mirror.mm').write_text(P('src/hand06/dual.lens').read_text()+s)
    sp.run(['bash',str((base/'build.sh').resolve())],cwd=out,check=True)
def film(f,n):
    a=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-ss',f'{(f-.05)*1001/24000:.8f}','-i',src,'-an','-filter_threads','2','-vf','scale=640:360:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_range=full','-frames:v',str(n),'-pix_fmt','rgba','-f','rawvideo','-'])
    assert len(a)==n*640*360*4
    return a
def sample(f):
    i=np.flatnonzero(lens[:,0]==f)[0]
    assert i%2==0
    a=film(f,1);g=next(k for k,(l,r) in focus.items()if l<=f<r)
    srcv=take(g,48)
    start=(f-groups[g][0])*2
    if not srcv.exists():srcv=root/name(48,'05');start=f*2
    data=sp.check_output(['./mirror',srcv.resolve(),'1',str(i),str(start)],cwd=out,input=a)
    assert len(data)==1920*1080*4
    p=out/f'shot{f}.jpg'
    sp.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pixel_format','bgra','-video_size','1920x1080','-i','pipe:0','-frames:v','1','-q:v','1','-update','1','-y',p],input=data,check=True)
    print('Proof:',p,srcv.name,flush=True)
def master():
    plan=json.loads((out/'reel.json').read_text())
    sphere=out/plan['sphere']
    assert plan['approved'] and plan['sha256']==sha(sphere)
    assert plan['ranges']==[list(q)for q in focus.values()]
    temp=movie.with_suffix('.writing.mp4')
    if not movie.exists() and not temp.exists():
        enc=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-n','-f','rawvideo','-pixel_format','bgra','-video_size','1920x1080','-framerate','48000/1001','-i','pipe:0','-i',sphere,'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-filter_threads','3','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+bicubic,setsar=1,format=yuv420p','-c:v','libx264','-threads','6','-preset','slow','-crf','15.5','-g','96','-force_key_frames','expr:eq(n,144)+eq(n,336)+eq(n,528)+eq(n,720)+eq(n,816)','-maxrate','23M','-bufsize','36M','-profile:v','high','-level:v','4.2','-fps_mode','passthrough','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','copy','-metadata:s:a:0','language=eng','-metadata','title=初次飞行 06 · 手部动作对照','-video_track_timescale','48000','-movie_timescale','48000','-movflags','+faststart',temp]
        with sp.Popen(['./mirror',sphere.resolve(),'960','0','0'],cwd=out,stdin=sp.PIPE,stdout=sp.PIPE)as engine:
            with sp.Popen(enc,stdin=engine.stdout)as encoder:
                engine.stdout.close()
                for a,b in focus.values():
                    for f in range(a,b,12):engine.stdin.write(film(f,12))
                engine.stdin.close()
                assert engine.wait()==0 and encoder.wait()==0
    p=movie if movie.exists()else temp
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_entries','packet=stream_index,pts,duration','-of','json',p]))
    v,a=data['streams']
    assert v['avg_frame_rate']=='48000/1001' and int(v['nb_frames'])==960 and a['tags']['language']=='eng'
    assert (v['width'],v['height'],v['codec_name'])==(1920,1080,'h264')
    assert all(s['start_pts']==0 and int(s['duration_ts'])*Fraction(s['time_base'])==Fraction(1001,50)for s in [a,v])
    pts=sorted(x['pts']for x in data['packets']if x['stream_index']==0)
    assert pts==[1001*j for j in range(960)]
    assert twin.digest(twin.inspect(p,True)[1])==twin.digest(twin.inspect(sphere,True)[1])
    sp.run(['ffmpeg','-v','error','-xerror','-threads','4','-i',p,'-f','null','-'],check=True)
    if p==temp:temp.rename(movie)
    audit=dict(frames=960,time=20.02,sha256=sha(movie),source=plan['sha256'],maximum_bound=float(lens[:,7:].max()),file=movie.name)
    (out/'compare.json').write_text(json.dumps(audit,indent=2))
    print('PASS',audit,flush=True)
    if '--publish'in sys.argv:
        for item in (movie,sphere):
            dst=dest/item.name
            if not dst.exists():os.link(item,dst)
            assert sha(item)==sha(dst)
if __name__=='__main__':
    setup()
    for f in sys.argv[1:]:
        if f.isnumeric():sample(int(f))
    if '--movie'in sys.argv:master()
