from pathlib import Path
import sys,os,subprocess as sp,json
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
dest=ROOT/'publish';dest.mkdir(exist_ok=True)
TARGET=dest/'FirstFlight_06_Quad_4K.mp4'
sys.path.insert(0,str(ROOT.parents[1]/'src/v2'))
folder=ROOT.parents[4]/'delivery/06_手部重制'
paths=[str(folder.parent/'FirstFlight_1080p_EN_ZH.mp4'),'white.mp4',str(folder/'FirstFlight_06_PICO_Preview_1080p.mp4'),str(folder/'FirstFlight_06_8K_360.mp4')]
def check(path,size):
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    v=probe['streams'][0]
    assert (v['width'],v['height'])==size
    assert v['avg_frame_rate']=='24000/1001' and v['nb_frames']=='4881' and v['start_pts']==0
    assert abs(float(v['duration'])-203.578375)<.00001
    return probe
def mix(start=0,n=4881,still=False,quick=False):
    assert 0<=start<4881 and n+start<=4881
    images=paths[:]
    dest=TARGET if not still and not quick else Path(f'frame-{start}.jpg' if still else 'test.mp4')
    if (still or quick) and not Path('white.mp4').is_file():
        images[1]=f'model{start:04d}.jpg'
    if not (still or quick):
        for p,dim in zip(images,[(1920,1080),(1600,900),(1920,1080),(7680,3840)]):check(p,dim)
    ss=['-ss',f'{(start-.012)*1001/24000:.8f}'] if start else []
    cmd=['ffmpeg','-hide_banner','-nostdin','-v','warning','-xerror','-stats_period','5','-progress','pipe:1']
    for k,i in enumerate(images):
        if i.endswith('.jpg'):
            cmd+=['-loop','1','-framerate','24000/1001','-i',i]
        elif k==3:
            cmd+=['-hwaccel','videotoolbox','-hwaccel_output_format','videotoolbox_vld','-threads','3']+ss+['-i',i]
        else:
            cmd+=['-threads','4']+ss+['-i',i]
    cmd+=['-f','rawvideo','-pix_fmt','rgba','-s','3840x176','-framerate','24000/1001','-i','pipe:0']
    # Fit each native view without cropping. Reserve 60 px above/below the exact 2:1 display for labels.
    filt="""[0:v]format=yuv420p,setsar=1,settb=1/24000,setpts=N*1001[film];
[1:v]scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p,setsar=1,settb=1/24000,setpts=N*1001[white];
[2:v]format=yuv420p,setsar=1,settb=1/24000,setpts=N*1001[head];
[3:v]scale_vt=w=1920:h=960,hwdownload,format=nv12,format=yuv420p,setsar=1,settb=1/24000,setpts=N*1001[pan];
[4:v]scale=out_color_matrix=bt709,format=yuva420p,setsar=1,settb=1/24000,setpts=N*1001,split=3[t][u][l];
[t]crop=3840:116:0:0[top];
[u]crop=1920:60:0:116,format=yuv420p[hu];
[l]crop=1920:60:1920:116,format=yuv420p[hl];
[film][white]hstack=inputs=2:shortest=1[upper];
[upper][top]overlay=x=0:y=0:shortest=1:repeatlast=0[above];
[hu][pan][hl]vstack=inputs=3:shortest=1[full];
[head][full]hstack=inputs=2:shortest=1[lower];
[above][lower]vstack=inputs=2:shortest=1,setsar=1,drawbox=x=1918:y=0:w=4:h=ih:color=0x101e28:t=fill,drawbox=x=0:y=1078:w=iw:h=4:color=0x101e28:t=fill[v]"""
    cmd+=['-filter_complex_threads','6','-filter_complex',filt,'-map','[v]','-map_metadata','-1','-map_chapters','-1']
    if still:
        cmd+=['-frames:v','1','-q:v','2','-update','1','-y',str(dest)]
    else:
        cmd+=['-map','2:a:0','-c:a','copy','-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English','-c:v','h264_videotoolbox','-profile:v','high','-b:v','16300k','-maxrate','22000k','-bufsize','30000k','-spatial_aq','1','-g','48','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-fps_mode','passthrough','-video_track_timescale','24000','-movie_timescale','48000','-movflags','+faststart','-metadata','title=初次飞行 06 · 原片 / 白模 / PICO 模拟 / 8K 全景 · 四路同步']
        if quick:cmd+=['-t',f'{n*1001/24000:.8f}','-y']
        else:cmd+=['-n']
        cmd+=[str(dest)]
    p=sp.Popen([sys.executable,'hud.py',str(start),str(n)],stdout=sp.PIPE)
    run=sp.Popen(cmd,stdin=p.stdout);p.stdout.close()
    result=run.wait();hdr=p.wait()
    if result or hdr:raise RuntimeError((result,hdr))
    if not (still or quick):
        check(str(dest),(3840,2160))
        final=folder/TARGET.name
        if final.exists():raise FileExistsError(final)
if __name__=='__main__':
    if len(sys.argv)==1:mix()
    elif sys.argv[1]=='test':mix(int(sys.argv[2]),int(sys.argv[3]),quick=True)
    else:mix(int(sys.argv[1]),1,still=True)
