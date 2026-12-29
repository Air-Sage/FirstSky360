"""Validate every native frame against each input picture and every copied AAC packet."""
import argparse
import json
import os
import subprocess as sp
from fractions import Fraction
from pathlib import Path

import numpy as np

from flight_reel import ROOT, TAKE, FLAT, MODEL, VR, N, WORK, RATE, SPF, streams, duration, packet_hash, seconds


def packets(path, audio=False):
    extra = ['-show_data_hash','sha256'] if audio else []
    return json.loads(sp.check_output([
        'ffprobe','-v','error','-select_streams','a:0' if audio else 'v:0',
        '-show_entries','packet=pts,duration,data_hash',*extra,'-of','json',str(path)
    ]))['packets']


def clocks(args):
    movie, n = args.movie, args.count
    v,a = streams(movie)
    assert (v['width'],v['height'],v['codec_name']) == (1920,1080,'h264')
    assert Fraction(v['avg_frame_rate']) == RATE and int(v['nb_frames']) == n
    assert v['time_base'] == '1/48000' and v['start_pts'] == 0 and duration(v) == n / RATE
    pictures = packets(movie)
    assert sorted(p['pts'] for p in pictures) == list(range(0, n*SPF, SPF))
    assert all(p['duration'] == SPF for p in pictures)

    assert a['codec_name'] == 'aac' and a['tags']['language'] == 'eng'
    assert a['channels'] == 2 and int(a['sample_rate']) == 48000 and a['time_base'] == '1/48000'
    assert a['start_pts'] == 0 and abs(duration(a)-duration(v)) < Fraction(1024,48000)
    src = packets(args.pano, True)
    out = packets(movie, True)
    offset = args.start * SPF
    # Include the encoder priming packet and the trailing fractional packet.
    if n == N:
        assert duration(a) == duration(v) and src == out
        assert packet_hash(movie) == packet_hash(args.pano)
    else:
        by_pts = {p['pts']:p['data_hash'] for p in src}
        assert all(by_pts[p['pts']+offset] == p['data_hash'] for p in out)
        assert out[0]['pts'] <= 0 and out[-1]['pts']+out[-1]['duration'] >= n*SPF
    return dict(start=args.start, frames=n, duration=seconds(n), rate=str(RATE),
                samples=n*SPF, audio_packets=len(out), audio_hash=packet_hash(movie),
                first_copied_pts=out[0]['pts']+offset, all_packets_match=True)


def video(args):
    # Crop away design elements and compare low-pass luminance on each frame.
    # Use independent decoders for the inputs and for the final review.
    jobs = []
    n = args.count
    def launch(file, graph, composite=False):
        seek = ['-ss', seconds(args.start)] if args.start and not composite else []
        vf = ['-filter_complex',graph,'-map','[v]'] if composite else ['-vf',graph,'-map','0:v:0']
        p = sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3',*seek,'-i',str(file),
                      '-filter_threads','2','-filter_complex_threads','3',*vf,
                      '-frames:v',str(n),'-fps_mode','passthrough','-f','rawvideo','-'], stdout=sp.PIPE)
        jobs.append(p)
        return p

    def crop(w,h,x,y):
        return f'crop={w}:{h}:{x}:{y},format=yuv420p,extractplanes=y,scale=160:80:flags=area,format=gray'

    def read(p, panels):
        data = p.stdout.read(panels*160*80)
        if len(data) != panels*160*80:
            raise EOFError(p.args[p.args.index('-i')+1])
        return np.frombuffer(data, 'u1').reshape(panels,-1).astype('f')

    try:
        graph = ('[0:v]split=3[m][f][p];[m]'+crop(1088,686,64,180)+'[a];[f]'+
                 crop(640,254,1216,172)+'[b];[p]'+crop(640,296,1216,572)+
                 '[c];[a][b][c]vstack=inputs=3[v]')
        movie = launch(args.movie, graph, True)
        model = launch(args.white, crop(1088,686,16,70))
        flat = launch(args.flat, 'scale=672:378:flags=lanczos,'+crop(640,254,16,62))
        fov = np.rad2deg(2*np.arctan(np.tan(np.deg2rad(51))*9/16))
        pano = launch(args.pano, f'v360=input=equirect:output=flat:w=672:h=378:h_fov=102:v_fov={fov}:interp=lanczos,'+
                      crop(640,296,16,68))
        errors = np.empty((n,3))
        motion = np.zeros((n,3))
        prev = None
        for i in range(n):
            sample = read(movie,3)
            source = np.vstack([read(p,1) for p in [model,flat,pano]])
            errors[i] = np.abs(sample-source).mean(axis=1)
            if i:
                motion[i] = np.abs(sample-prev).mean(axis=1)
            prev = sample
        for p in jobs:
            if p.stdout.read(1) or p.wait():
                raise RuntimeError(p.args)
    finally:
        for p in jobs:
            if p.poll() is None:
                p.terminate()
            p.stdout.close()
        for p in jobs:
            try:
                p.wait(timeout=4)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()

    report = {}
    for i,name in enumerate(('model','film','panorama')):
        worst = int(errors[:,i].argmax())
        report[name] = dict(mean_mae=round(float(errors[:,i].mean()),4),
                            maximum_mae=round(float(errors[worst,i]),4), worst_frame=args.start+worst)
        print(name, report[name], flush=True)
        assert errors[:,i].mean() < 4 and errors[worst,i] < 12, (name,report[name])
    if args.start <= 1951 and args.start+n >= 1960:
        window = motion[1952-args.start:1960-args.start]
        report['ridge_motion'] = np.round(window,4).tolist()
        assert np.all(window.mean(axis=0) > .02), report['ridge_motion']
    return report


def main():
    os.chdir(ROOT)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--movie',type=Path,default=TAKE)
    p.add_argument('--pano',type=Path,default=VR)
    p.add_argument('--white',type=Path,default=MODEL)
    p.add_argument('--flat',type=Path,default=FLAT)
    p.add_argument('--report',type=Path,default=WORK/'check.json')
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--count',type=int,default=N)
    p.add_argument('--review-port',type=int,help='Use the exact 4K panorama from the loopback review server')
    args = p.parse_args()
    if args.review_port is not None:
        if args.pano!=VR or not 1<=args.review_port<=65535:
            p.error('Specify either a local panorama or a valid review port')
        args.pano=f'http://127.0.0.1:{args.review_port}/original.mp4'
    if args.start < 0 or args.count < 1 or args.start+args.count > N:
        p.error('Invalid sample range')
    result = dict(file=args.movie.name,clocks=clocks(args),video=video(args),ok=True)
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('PASS',args.movie.name,args.count,'pictures on all three panels and matching AAC packet data.')


if __name__ == '__main__':
    main()
