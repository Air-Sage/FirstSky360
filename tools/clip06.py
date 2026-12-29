"""Re-render an interval of version 06 as a 360° HEVC video on a Metal Mac.

Frame numbers are on the 24000/1001 timeline, including for --smooth.
This path requires the scene inputs and the 203.578375 s project soundtrack.
All outputs and intermediates are independent of the active production.
"""
import argparse
import json
import os
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
from types import SimpleNamespace
import wave

from releases import ROOT, M, checkpath, manifest, require, sha
import scene06 as scene
import spherical


def spans(start, count):
    end = start + count
    require(0 <= start < end <= 4881, 'Frame range must be within [0, 4881)')
    # The original 23 takes use the weight-bearing rig for three adjacent
    # takes. Switch only at take boundaries to match the released version.
    for left, right, contact in [(0, 2982, False), (2982, 3542, True), (3542, 4881, False)]:
        lo, hi = max(left, start), min(right, end)
        if lo < hi:
            yield lo, hi - lo, contact


def audio():
    source = checkpath('film/work/sound_master.wav')
    item = next(e for e in manifest('production-06')['files'] if e['path'] == str(source))
    require(source.is_file() and sha(source) == item['sha256'],
            'Restore the English audio with tools/releases.py restore production-06 sound_master.wav')
    with wave.open(str(source), 'rb') as sound:
        require((sound.getnchannels(), sound.getsampwidth(), sound.getframerate(),
                 sound.getnframes()) == (2, 2, 48000, 4881 * 2002), 'Incorrect sound timing')
    return source.absolute()


def workspace(temp, info, contacts, env):
    for name, item in info['scene'].items():
        scene.putlink(temp / name, (ROOT / item['file']).resolve())
    shutil.copytree(scene.main / 'src', temp / 'src', symlinks=True,
                    ignore=shutil.ignore_patterns('__pycache__'))
    scene.terrain(temp, info)
    for contact in sorted(contacts):
        rig = scene.bank if contact else scene.main
        for name in ('body.hpp', 'flight.mm'):
            shutil.copyfile(rig / 'src' / name, temp / 'src' / name)
        sp.run(['/bin/bash', 'src/build.sh'], cwd=temp, env=env, check=True)
        (temp / 'work/flight').rename(temp / ('work/rig%d' % contact))


def encode(args, parts, sound, temp, env, output):
    # Use the same colour conversion, spherical header and exact sample
    # offsets as the original export. Keep the encoder running across rig cuts.
    sys.path.insert(0, str(scene.main / 'src'))
    from export import ffargs
    speed = 2 if args.smooth else 1
    ratio = (args.width / 7680) ** 1.4
    bitrate = max(3, round((44 if args.smooth else 60) * ratio))
    peak = max(5, round((47 if args.smooth else 69) * ratio))
    options = SimpleNamespace(start=args.start, avc=False, x265=False, insert=False,
                              peak=peak, bitrate=bitrate)
    command = ffargs(options, args.width, args.width // 2, args.frames, output, sound, 4881, speed)
    encoder = sp.Popen(command, cwd=temp, stdin=sp.PIPE, env=env)
    try:
        for start, length, contact in parts:
            job = ['work/rig%d' % contact, str(args.width), str(start * 2),
                   str(length * speed), str(args.samples), str(2 // speed)]
            print('Frames', start, 'to', start + length - 1, 'contact' if contact else 'standard', flush=True)
            with sp.Popen(job, cwd=temp, stdout=encoder.stdin, env=env) as render:
                try:
                    while render.poll() is None:
                        require(encoder.poll() is None, 'Encoder stopped early')
                        require(shutil.disk_usage(temp).free > 512 * M, 'Low scratch space')
                        try:
                            render.wait(timeout=2)
                        except sp.TimeoutExpired:
                            continue
                    require(render.returncode == 0, 'Metal render failed')
                finally:
                    if render.poll() is None:
                        render.terminate()
        encoder.stdin.close()
        require(encoder.wait() == 0, 'Encoder did not finish')
    finally:
        if encoder.poll() is None:
            encoder.terminate()
        if not encoder.stdin.closed:
            encoder.stdin.close()
        encoder.wait()
    spherical.patch(str(output))
    return verify(output, args.width, args.frames, speed)


def verify(path, width, frames, speed):
    result = sp.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path])
    video, audio_track = json.loads(result)['streams']
    require(video['codec_tag_string'] == 'hvc1' and
            (video['width'], video['height']) == (width, width // 2), 'HEVC format mismatch')
    require(int(video['nb_frames']) == frames * speed and
            Fraction(video['avg_frame_rate']) == Fraction(24000 * speed, 1001), 'Video timing drift')
    require(any(x.get('projection') == 'equirectangular' for x in video.get('side_data_list', [])),
            'Missing spherical projection')
    require(audio_track['codec_name'] == 'aac' and audio_track['tags']['language'] == 'eng' and
            audio_track['channels'] == 2 and int(audio_track['sample_rate']) == 48000, 'Incorrect audio')
    duration = Fraction(frames * 1001, 24000)
    for stream in (video, audio_track):
        require(stream['start_pts'] == 0 and
                Fraction(stream['time_base']) * stream['duration_ts'] == duration, 'Duration mismatch')
    return dict(width=width, height=width // 2, frames=frames * speed,
                duration=float(duration), sha256=sha(path))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--start', type=int, default=2982)
    p.add_argument('--frames', type=int, default=96)
    p.add_argument('--smooth', action='store_true')
    p.add_argument('--width', type=int, choices=(1536, 1920, 3840, 5760, 7680), default=3840)
    p.add_argument('--samples', type=int, choices=range(1, 17), default=4)
    p.add_argument('--plan', action='store_true', help='Show the frame ranges without rendering')
    args = p.parse_args()
    parts = list(spans(args.start, args.frames))
    if args.plan:
        for start, count, contact in parts:
            print(start, count, 'contact' if contact else 'standard')
        return
    info = scene.verified()
    sound = audio()
    path = ROOT / '.recovery'
    require(not path.is_symlink(), 'Invalid recovery path')
    path.mkdir(exist_ok=True)
    final = path / ('FirstFlight_06_F%d-%d_%d_%dp_360.mp4' %
                    (args.start, args.start + args.frames - 1, args.width, 48 if args.smooth else 24))
    require(not final.exists() and not final.is_symlink(), 'Already exists: ' + str(final))
    env = dict(os.environ)
    for key in ('FRAMES', 'EXTENDED', 'NO_CLOUD', 'NO_BODY', 'NO_SUB', 'PASS', 'SHUTTER',
                'WHITE', 'COMPILE', 'FLIGHT_PRELOAD'):
        env.pop(key, None)
    env['PATH'] = os.path.dirname(sys.executable) + os.pathsep + env['PATH']
    require(shutil.disk_usage(path).free > 1400 * M + args.frames * 2002 * 70_000_000 // 384_000,
            'Not enough space for geometry and the requested export')
    with tempfile.TemporaryDirectory(dir=path) as folder:
        temp = Path(folder)
        workspace(temp, info, {p[2] for p in parts}, env)
        output = temp / 'video.mp4'
        record = encode(args, parts, sound, temp, env, output)
        os.link(output, final)
        print(final.relative_to(ROOT), json.dumps(record))


if __name__ == '__main__':
    main()
