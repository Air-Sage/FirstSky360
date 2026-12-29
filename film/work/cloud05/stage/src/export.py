"""Stream the full-sphere GPU camera to an HEVC or portable AVC master, without raw frame caches.
All frame ranges refer to this cut’s zero-based 24000/1001 timeline. --double evaluates half steps.
"""
import argparse, pathlib, os, time, sys, subprocess as sp, json, shutil
from fractions import Fraction
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'tools'))
import spherical
from v2.space import Reserve,STOP
HZ=48000
def ffargs(args, width, height, n, out, audio, total, speed):
    if speed==2: rate='48000/1001'
    else: rate='24000/1001'
    cmd=['ffmpeg','-nostdin','-v','error','-y','-threads','2','-f','rawvideo','-pixel_format','bgra',
         '-video_size',f'{width}x{height}','-framerate',rate,'-i','pipe:0','-i',audio,'-map','0:v:0','-map','1:a:0']
    start=args.start*2002
    cmd+=['-af',f'atrim=start_sample={start}:end_sample={start+n*2002},asetpts=PTS-STARTPTS',
          '-filter_threads','6']
    scale='scale=iw:ih:in_range=full:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd,setsar=1'
    if args.avc:
        # A fixed closed GOP also lets the offline player share all but 118 frames between cuts.
        splice2=2070 if args.insert else 1974
        cmd+=['-vf',scale+',format=yuv420p','-c:v','libx264','-preset',args.preset or 'fast','-crf','17.8','-maxrate','19M','-bufsize','25M',
              '-g','48','-bf','2','-flags','+cgop','-sc_threshold','0','-force_key_frames',f'expr:eq(n,1952)+eq(n,{splice2})','-threads:v','8']
    else:
        if args.x265:
            cmd+=['-vf',scale+',format=yuv420p','-c:v','libx265','-preset',args.preset or 'faster','-crf','16.7','-x265-params',
                  f'vbv-maxrate={args.peak*1000}:vbv-bufsize={args.peak*625}:pools=8:frame-threads=3:log-level=error:repeat-headers=0:open-gop=0:aq-mode=3']
        else:
            cmd+=['-vf',scale+',format=nv12','-c:v','hevc_videotoolbox','-allow_sw','0','-prio_speed','0','-realtime','0',
                  '-spatial_aq','1','-maxrate',f'{args.peak}M','-bufsize',f'{args.peak}M','-b:v',f'{args.bitrate}M']
        cmd+=['-profile:v','main','-g',str(speed*48),'-tag:v','hvc1']
        joins=[1952,2070 if args.insert else 1974]
        cuts=[3542,3793,4050,4590,4719]
        align=[(k-args.start)*speed for k in joins+[c+(96 if args.insert else 0) for c in cuts] if args.start<k<args.start+n]
        if align:
            cmd+=['-force_key_frames','expr:'+'+'.join(f'eq(n,{k})' for k in align)]
    cmd+=['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
          '-fps_mode','passthrough','-map_metadata','-1','-c:a','aac','-b:a','320k','-ar','48000','-ac','2',
          '-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=English',
          '-metadata','title=钢铁之躯 · 初次飞行'+(' · 穿山补演' if args.insert else ' · 原片同步')+' | 360°',
          '-metadata:s:v:0','handler_name=First Flight | VR 360',
          '-video_track_timescale','48000','-movie_timescale','48000','-moov_size',str(1048576),
          '-f','mp4',str(out)]
    return cmd
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--insert',action='store_true')
    p.add_argument('--double',action='store_true')
    p.add_argument('--avc',action='store_true',help='Subsampled review copy for the WebGL player')
    p.add_argument('--x265',action='store_true')
    p.add_argument('--preset')
    p.add_argument('--width',type=int,default=7680)
    p.add_argument('--spp',type=int,default=4)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--count',type=int)
    p.add_argument('--bitrate',type=int,default=42)
    p.add_argument('--peak',type=int,default=48)
    p.add_argument('--force',action='store_true')
    p.add_argument('--fastproof',action='store_true')
    args=p.parse_args()
    assert (here/'export.py').resolve()==(Path.cwd()/'src/export.py').resolve()
    final=args.file.resolve()
    if final.exists() and not args.force:raise FileExistsError(final)
    final.parent.mkdir(parents=True,exist_ok=True)
    tmp=final.with_suffix('.writing.mp4')
    total=4977 if args.insert else 4881
    count=args.count if args.count is not None else total-args.start
    speed=2 if args.double else 1
    assert 0<=args.start<total and 0<count<=total-args.start
    assert args.width%4==0 and args.spp>0
    audio='work/sound_'+('insert' if args.insert else 'master')+'.wav'
    gpu=['work/flight',str(args.width),str(args.start*2),str(count*speed),str(args.spp),str(2//speed)]
    codec=ffargs(args,args.width,args.width//2,count,tmp,audio,total,speed)
    avail=shutil.disk_usage(final.parent).free/(1024**3)
    print('Available %.3f GiB'%avail, '→',final.name, flush=True)
    if avail < STOP/1024.+(0. if args.fastproof else count*.041709*(args.peak+1)*1.e6/8/(1024**3)):
        raise RuntimeError('Not enough free disk space for this full render')
    print(*gpu,flush=True);print(*codec,flush=True)
    env=os.environ.copy()
    for key in ['FRAMES','EXTENDED','NO_CLOUD','NO_BODY','NO_SUB','PASS','SHUTTER','WHITE','COMPILE']:
        env.pop(key,None)
    if args.insert:env['EXTENDED']='1'
    now=time.monotonic()
    reserve=Reserve(final,preload="FLIGHT_PRELOAD" in env)
    reserve.check()
    renderer=sp.Popen(gpu,stdout=sp.PIPE,stderr=sp.PIPE,env=env)
    try:
        coder=sp.Popen(codec,stdin=renderer.stdout)
        renderer.stdout.close()
        a,b=reserve.watch(renderer,coder)
        if a or b:raise RuntimeError(f'encoder={a}, renderer={b}')
    finally:
        if renderer.poll() is None:renderer.terminate();renderer.wait()
    if not args.avc:spherical.patch(str(tmp))
    stat=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(tmp)]))['streams']
    v,a=stat[0:2]
    assert int(v['nb_frames'])==count*speed and Fraction(v['avg_frame_rate'])==Fraction(24000*speed,1001),v
    assert int(v['duration_ts'])*Fraction(v['time_base'])==Fraction(count*2002,HZ),v
    assert int(a['duration_ts'])*Fraction(a['time_base'])==Fraction(count*2002,HZ),a
    print('Validated',v['width'], '×',v['height'],v['nb_frames'],v['avg_frame_rate'],'in %.3fs'%(time.monotonic()-now),flush=True)
    tmp.replace(final)
if __name__=='__main__':main()

