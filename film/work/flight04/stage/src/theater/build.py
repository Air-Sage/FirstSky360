#!/usr/bin/env python3
"""Build a network-free, self-contained 360°/flat comparison viewer.

Run python3 src/theater/build.py [--studio work/reel/route-sound.mp4] from film/.
Requires only ffmpeg, ffprobe
and the Python 3 standard library. No CDN, npm, or local server.
"""
import argparse
from contextlib import contextmanager
import hashlib
import shutil
import base64
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from duet import package, Segment, studio_layout

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FPS = Fraction(24000, 1001)
N = 4881
HOLD, EXTRA = 1952, 0


def inspect(path, flat, count=N):
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_data', '-show_entries',
        'stream=codec_name,codec_type,width,height,avg_frame_rate,time_base,duration,'
        'nb_frames,start_pts,extradata', '-of', 'json', str(path)]))
    stream = next(s for s in info['streams'] if s['codec_type'] == 'video')
    if not flat and not any(s['codec_name']=='aac' and abs(float(s['duration'])-float(count/FPS))<.055
                            for s in info['streams']):
        raise ValueError(f'{path} requires AAC audio spanning the full cut')
    if (stream['codec_name'] != 'h264' or stream['start_pts'] != 0 or
            Fraction(stream['avg_frame_rate']) != FPS or int(stream['nb_frames']) != count):
        raise ValueError(f'{path} must start at PTS 0 and have {count} H.264 frames at {FPS} fps')
    width, height = stream['width'], stream['height']
    if not flat and width != 2 * height:
        raise ValueError('The panoramic movie must have a 2:1 aspect ratio')
    print(f'{path.name}  {width} × {height}  {FPS}  {count} frames', flush=True)
    # Keep samples in decode order and store display indices separately.
    packets = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'packet=pts,dts,pos,size,flags', '-of', 'json', str(path)]))['packets']
    units = Fraction(stream['time_base']) * FPS
    index = []
    for row in packets:
        stamp = row['pts'] * units
        frame = round(stamp)
        if abs(frame - stamp) > .05:
            raise ValueError(f'Irregular frame timing in {path.name} at {stamp}')
        index.append([frame, int(row['pos']), int(row['size']), int('K' in row['flags'])])
    if sorted(a[0] for a in index) != list(range(count)) or not index[0][3]:
        raise ValueError(f'{path.name} has an incomplete frame index')
    # AVCDecoderConfigurationRecord required for length-prefixed MP4 samples.
    avcc = bytes.fromhex(''.join(line.split(': ', 1)[1][:39]
                        for line in stream['extradata'].splitlines() if ': ' in line))
    if avcc[0] != 1:
        raise ValueError('Expected an AVC configuration record')
    return dict(codec='avc1.' + avcc[1:4].hex(), width=width, height=height,
                description=list(avcc), samples=index,step=round(1/units),delay=-packets[0]['dts'])


def jpeg(path, frames, width, projection=False):
    # One sequential decode for scene thumbnails. Only a single keyframe seek
    # for the full resolution panoramic jacket.
    args = ['ffmpeg', '-v', 'error', '-threads', '3', '-filter_threads', '2']
    if len(frames) == 1:
        args += ['-ss', f'{float((frames[0] - .1) / FPS):.9f}', '-i', str(path),
                 '-frames:v', '1', '-vf', f'scale={width}:-2:flags=lanczos', '-q:v', '2']
    else:
        select = '+'.join('eq(n\\,%d)' % n for n in frames)
        view=(f'v360=input=equirect:output=flat:w={width*2}:h={width*9//8}:h_fov=102:v_fov=69.58:interp=lanczos,' if projection else '')
        args += ['-i', str(path), '-vf', f'select={select},{view}scale={width}:-2:flags=area',
                 '-fps_mode', 'passthrough', '-q:v', '4']
    result = subprocess.check_output(args + ['-an', '-c:v', 'mjpeg', '-f', 'image2pipe', '-'])
    images = re.findall(b'\xff\xd8.*?\xff\xd9', result, flags=re.DOTALL)
    if len(images) != len(frames):
        raise ValueError(f'Could not extract thumbnails for {path.name}')
    return ['data:image/jpeg;base64,' + base64.b64encode(x).decode('ascii') for x in images]


def reserve(folder, mib, incoming=0):
    if not mib:
        return
    avail = shutil.disk_usage(folder).free
    if avail < mib*1048576+incoming:
        raise OSError(f'Free {avail//1048576} MiB, expected {incoming//1048576} MiB '
                      f'of writes plus {mib} MiB kept free')

@contextmanager
def stage_proxy(args, media):
    """Only the regenerable local 4K proxy may be staged in RAM.

    Restore it before exit, including a failed/aborted build. The previous review
    stays in place until its replacement is complete.
    """
    if not args.stage_in_ram:
        yield
        return
    proxy = ROOT/'work/preview.mp4'
    stat = proxy.stat()
    if (args.preview != proxy or proxy.is_symlink() or proxy.resolve()!=proxy or
            stat.st_nlink!=1 or not 0 < stat.st_size < 512*1048576 or
            args.output.resolve()!=ROOT/'delivery/FirstFlight_Review.html'):
        raise ValueError('RAM staging is limited to work/preview.mp4 and the standard review target')
    data = proxy.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    unchanged = proxy.stat()
    if (stat.st_ino,stat.st_size,stat.st_mtime_ns)!=(unchanged.st_ino,len(data),unchanged.st_mtime_ns):
        raise RuntimeError('Proxy modified during packaging')
    parts = [m for m in media.values() if m.data==proxy]
    if not parts or any(m.packets is None for m in parts):
        raise RuntimeError('Expected a packet-based proxy')
    for m in parts:
        m.data = data
    reserve(proxy.parent, args.reserve_mib)
    try:
        proxy.unlink()
        print('4K temporary proxy staged in memory',len(data),digest,flush=True)
        yield
    finally:
        if not proxy.exists():
            with proxy.open('xb') as dst:
                dst.write(data)
            os.utime(proxy,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        check=hashlib.sha256()
        with proxy.open('rb') as src:
            while block:=src.read(1048576):
                check.update(block)
        if check.hexdigest()!=digest:
            raise RuntimeError('Proxy differs after packaging')
        print('Proxy restored, SHA-256 matches',flush=True)

def embed(file, media, name, folder, reserve_mib):
    # Large DOM strings and data: URLs are not portable. Each small, temporary
    # text node is consumed and discarded while the browser reads the HTML.
    size = media.size
    file.write(f'<script>archive.begin("{name}",{size})</script>\n'.encode())
    for index, part in enumerate(media.chunks()):
        if index%12==0:
            reserve(folder,reserve_mib,16*1048576)
        file.write(b'<script type="application/octet-stream">')
        file.write(base64.b64encode(part))
        file.write(b'</script><script>archive.part()</script>\n')
    file.write(b'<script>archive.finish()</script>\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage-in-ram', action='store_true', help='Temporarily stage the generated 4K proxy in RAM to reduce disk use')
    p.add_argument('--reserve-mib',type=int,default=0,help='Minimum free space on the output volume')
    p.add_argument('--preview', type=Path, default=ROOT / 'work/preview.mp4')
    p.add_argument('--studio', type=Path, help='5,313-frame timeline carrying the route study soundtrack')
    p.add_argument('--reference', type=Path, default=ROOT / 'work/reference.mp4')
    p.add_argument('--output', type=Path, default=ROOT / 'delivery/FirstFlight_Review.html')
    p.add_argument('--orbit', type=Path, default=ROOT/'work/orbits/embed.html')
    p.add_argument('--poster-frame', type=int, default=3430)
    p.add_argument('--source-start', type=int, default=70432, help='First frame in the full movie')
    p.add_argument('--score', type=Path, default=ROOT / 'work/score.json')
    args = p.parse_args()
    if not 0 <= args.poster_frame < N:
        p.error('poster-frame is outside the cut')
    score = json.loads(args.score.read_text(encoding='utf-8'))
    groups = score['groups']
    if (groups[0]['f'] or groups[-1]['e'] != N or
            any(a['e'] != b['f'] for a, b in zip(groups, groups[1:]))):
        raise ValueError('The shot list must span the complete cut without gaps')
    base = inspect(args.preview, False)
    media, layouts = package(args.preview,base)
    routes=[]
    if args.studio:
        routes=json.loads((ROOT/'work/reel/edits.json').read_text())['holds']
        studio_layout(media,layouts,args.preview,base,args.studio,inspect(args.studio,True,5313),routes)
    if args.orbit.exists():media['orbit']=Segment(args.orbit)
    media['reference'] = Segment(args.reference)
    reference = inspect(args.reference, True)
    poster, = jpeg(args.preview, [args.poster_frame], 2560)
    anchors=json.loads((HERE/'anchors.json').read_text())
    assert len(anchors)==len(groups) and all(g['f']<=i<g['e'] for i,g in zip(anchors,groups))
    thumbs=jpeg(args.reference,anchors,288)
    cards=jpeg(args.preview, anchors,288,True)
    print('Paired',len(cards),'spherical perspectives with movie thumbnails',flush=True)
    config = dict(shots=groups, refs=reference, thumbs=thumbs, cards=cards, anchors=anchors,
                  captions=score.get('captions', []),actions=score.get('actions', []),
                  sourceStart=args.source_start, layouts=layouts,routes=routes, hold=HOLD, extra=EXTRA,
                  orbit='orbit' in media, size=sum(seg.size for seg in media.values()))
    shell = ((HERE / 'index.html').read_text(encoding='utf-8')
             .replace('<!-- css -->', (HERE / 'style.css').read_text(encoding='utf-8'))
             .replace('<!-- poster -->', poster)
             .replace('/* application */', (HERE / 'player.js').read_text(encoding='utf-8'))
             .replace('/* configuration */', json.dumps(config, ensure_ascii=False,
                      separators=(',', ':')).replace('</', '<\\/')))
    before, after = shell.split('<!-- archive -->')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with stage_proxy(args,media):
        anticipated = len(shell.encode('utf-8')) + config['size']*4//3 + 2097152
        reserve(args.output.parent,args.reserve_mib,anticipated)
        with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as out:
            tmp = Path(out.name)
            try:
                out.write(before.encode('utf-8'))
                for name,part in media.items():
                    embed(out,part,name,args.output.parent,args.reserve_mib)
                out.write(after.encode('utf-8'))
                out.close()
                os.replace(tmp, args.output)
            finally:
                tmp.unlink(missing_ok=True)
    print(f'{args.output}  {args.output.stat().st_size / 1048576:.1f} MiB')


if __name__ == '__main__':
    main()
