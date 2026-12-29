"""Native 23.976 fps three-panel review. The extra web transitions never enter this timeline."""
import argparse
import json
import math
import os
import subprocess as sp
import time
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import shutil
from score import asclock, BASE, N

ROOT = Path(__file__).resolve().parents[1]
WORK = Path('work/reel')
TAKE = Path('delivery/FirstFlight_Studio_1080p.mp4')
FLAT = Path('delivery/FirstFlight_1080p_EN_ZH.mp4')
VR = Path('work/preview.mp4')
MODEL = WORK / 'white.mp4'
RATE = Fraction(24000, 1001)
SPF = 2002
W, H = 1920, 1080
BIG = 48, 110, 1120, 772
FILM = 1200, 110, 672, 378
EYE = 1200, 504, 672, 378
PLACES = ['极地冰原', '草原', '海岸', '峡谷', '云顶', '近地轨道']
PROOFS = [0, 511, 1304, 1955, 1978, 3244, 3849, 4559, 4808]
SNAPS = set(PROOFS + [
    249, 977, 1321, 1470, 1832, 1929, 1952, 1958, 1977, 2016, 2047, 2200, 3225,
    3430, 3541, 3542, 3792, 3793, 4049, 4050, 4589, 4590, 4718, 4719, N - 1
])

BG, FG, DIM = '#0a1018', '#f6f8fb', '#afc0ce'
LINE, FIRE, ICE = '#344453', '#fa594f', '#75dfdc'


def streams(path):
    return json.loads(sp.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)
    ]))['streams']


def duration(stream):
    return stream['duration_ts'] * Fraction(stream['time_base'])


def validate_inputs(args):
    for file, size in [(args.white, BIG[2:]), (args.flat, (1920, 1080)), (args.pano, None)]:
        inputs = streams(file)
        v = next(s for s in inputs if s['codec_type'] == 'video')
        dims = (v['width'], v['height'])
        assert (dims == size if size else dims[0] == 2 * dims[1]), (file, dims)
        assert v['start_pts'] == 0 and duration(v) == N / RATE, (file, duration(v))
        assert Fraction(v['avg_frame_rate']) == RATE and int(v['nb_frames']) == N, file
    a = next(s for s in inputs if s['codec_type'] == 'audio')
    assert a['codec_name'] == 'aac' and int(a['sample_rate']) == 48000 and a['channels'] == 2
    assert a['start_pts'] == 0 and duration(a) == N / RATE, (args.pano, duration(a))


def packet_hash(path):
    return sp.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-i', str(path),
        '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-'
    ], text=True).strip()


@lru_cache(maxsize=40)
def font(size, kind='zh'):
    name, idx = {
        'zh': ('STHeiti Medium', 1), 'li': ('STHeiti Light', 1),
        'num': ('Menlo', 0), 'b': ('Menlo', 1), 'en': ('HelveticaNeue', 1)
    }[kind]
    return ImageFont.truetype('/System/Library/Fonts/' + name + '.ttc', size, index=idx)


def txt(draw, x, y, value, size=22, color=FG, kind='zh', anchor='lm'):
    draw.text((x, y), value, font=font(size, kind), fill=color, anchor=anchor)


def badge(icon, title, detail=''):
    """Render just the small translucent title slug at 3×, then reuse."""
    k = 3
    w = int(64 + font(19).getlength(title) + (34 + font(18).getlength(detail) if detail else 0))
    h = 39
    tag = Image.new('RGBA', (w*k, h*k))
    d = ImageDraw.Draw(tag)
    d.rounded_rectangle((0, 0, w*k-1, h*k-1), 7*k, fill='#09131edc', outline='#8c9eae51', width=2)
    def line(*points):
        d.line([((24+x)*k, (19+y)*k) for x, y in points], fill=FG, width=4, joint='curve')
    if icon == 'cube':
        line((-10,-5), (0,-10), (10,-5), (10,5), (0,11), (-10,5), (-10,-5), (0,1), (10,-5))
        line((0,1), (0,11))
    elif icon == 'film':
        d.rounded_rectangle((13*k, 11*k, 35*k, 28*k), 4, outline=FG, width=4)
        for a in [-1, 1]:
            line((7*a,-8), (7*a,9))
            for b in (-4, 0, 5):
                line((11*a,b), (7*a,b))
    else:
        for w0,h0 in ((9,9), (13,4)):
            d.ellipse(((24-w0)*k, (19-h0)*k, (24+w0)*k, (19+h0)*k), outline=FG, width=4)
    txt(d, 45*k, 19*k, title, 19*k)
    if detail:
        u = round(60 + font(19).getlength(title))
        d.line((u*k, 11*k, u*k, 28*k), fill='#7790a1', width=2)
        txt(d, (u+15)*k, 19*k, detail, 18*k, '#d5e1ea', 'li')
    return tag.resize((w,h), Image.Resampling.LANCZOS)


def position(f):
    return round(48 + 1824*f/(N-1))


def base():
    page = Image.new('RGB', (W,H), BG)
    d = ImageDraw.Draw(page)
    # Match the angular red mark in the 360 player.
    mark = Image.new('RGBA', (240,204))
    p = ImageDraw.Draw(mark)
    p.polygon([(4,170),(106,49),(231,8),(113,167),(47,200),(66,140)], fill='#ef4e44')
    p.polygon([(66,140),(231,8),(113,167),(47,200)], fill='#bd2834')
    p.polygon([(4,170),(66,140),(231,8)], fill='#ff6155')
    mark = mark.resize((60,51), Image.Resampling.LANCZOS)
    page.paste(mark, (47,31), mark)
    txt(d, 126, 56, '初次飞行', 36)
    d.line((301,39,301,73), fill=LINE, width=2)
    txt(d, 330, 56, '三屏审片', 23, '#d7e2eb')
    txt(d, 446, 57, 'F I R S T   F L I G H T', 15, '#8fa7b8', 'en')
    # The source frame is always the common clock for all three pictures.
    d.rounded_rectangle((829,33,1091,79), 23, fill='#101c28', outline='#263744', width=1)
    for x in (859,871,883):
        d.rounded_rectangle((x-4,49,x+4,63), 2, fill=ICE)
    txt(d, 903, 56, '同步', 20, '#ddf2f5')
    d.line((961,46,961,66), fill=LINE, width=2)
    txt(d, 1872, 56, '/ '+asclock(N)[3:], 23, DIM, 'num', 'rm')
    for x,y,w,h in (BIG, FILM, EYE):
        d.rounded_rectangle((x-1,y-1,x+w,y+h), 10, outline=LINE, width=1)
    for x in (257,907,1168):
        d.line((x,917,x,976), fill='#263744', width=1)
    txt(d, 297, 920, '模型估速', 20, DIM)
    txt(d, 48, 1044, '白模与第一人称视角依据原片推演，速度和高度为场景内估值。', 19, DIM, 'li')
    txt(d, 1468, 1044, '全片时间', 19, DIM)
    return page


def speed_text(value, scene):
    return (f'{value/1000:.2f}', 'km/s') if scene == 5 else (f'{value:.2f}' if value < 10 else f'{value:.1f}', 'm/s')


def metric(d, x, value, unit):
    txt(d, x, 960, value, 29, FG, 'num')
    txt(d, x+round(font(29, 'num').getlength(value))+9, 964, unit, 19, DIM, 'num')


class Layout:
    def __init__(self):
        import base64
        from spatial.landing import clearances
        jumps = clearances()
        self.first_jump = jumps['first']
        self.clearance = np.frombuffer(base64.b64decode(jumps['heights']), '<f4')
        track = json.loads(Path('work/track_speed.json').read_text())
        self.stages = track['stages']
        self.speed = np.array(track['speed'])
        self.groups = json.loads(Path('work/score.json').read_text())['groups']
        self.poses = np.fromfile('work/path.bin', '<f4').reshape(-1,24)[::2]
        assert np.array_equal(self.poses[:,3], np.arange(N)) and len(self.speed) == N
        for sections in (self.stages, self.groups):
            assert [j for g in sections for j in range(g['f'], g['e'])] == list(range(N))
        self.pieces = [position(g['f']) for g in self.groups[1:]]
        self.plate = base()
        self.tags = [badge('cube', '轨迹白模', name) for name in PLACES]
        self.film = badge('film', '电影原片')
        self.eye = badge('eye', '第一人称', '正前方')
        m = Image.new('L', (72,72))
        ImageDraw.Draw(m).rounded_rectangle((0,0,71,71), 36, fill=255)
        m = m.resize((18,18), Image.Resampling.LANCZOS)
        self.corners = [(x, y, m.crop((x,y,x+9,y+9)).point(lambda a:255-a)) for y in (0,9) for x in (0,9)]

    @lru_cache(maxsize=2)
    def segment(self, i, j):
        st, group = self.stages[i], self.groups[j]
        sheet = self.plate.copy()
        d = ImageDraw.Draw(sheet)
        txt(d, 48, 920, f'阶段  {i+1:02d} / {len(self.stages)}', 20, DIM)
        txt(d, 48, 960, st['label'], 30)
        txt(d, 1200, 920, f'分镜  {j+1:02d} / {len(self.groups)}   ·   '+group['title'], 20, DIM)
        note = group['pov']
        size = 25
        while font(size).getlength(note) > 672:
            size -= 1
        txt(d, 1200, 960, note, size)
        # The mini profile starts at zero and spans just this labelled flight stage.
        vals = self.speed[st['f']:st['e']]
        limit = float(vals.max())
        value, unit = speed_text(limit, st['scene'])
        txt(d, 515, 920, '阶段峰值', 19, DIM, 'li')
        txt(d, 866, 920, value+' '+unit, 19, DIM, 'num', 'rm')
        line = Image.new('RGB', (1092,138), BG)
        g = ImageDraw.Draw(line)
        points = [(round(x*1053/max(1,len(vals)-1))+18, 119-round(v*98/max(limit,0.001)))
                  for x,v in enumerate(vals)]
        g.polygon([(18,123), *points, (1071,123)], fill='#122c36')
        g.line(points, fill='#70c8ca', width=6, joint='curve')
        sheet.paste(line.resize((364,46), Image.Resampling.LANCZOS), (509,938))
        return sheet, points

    def draw(self, f, model, film, pano):
        i = next(i for i,s in enumerate(self.stages) if s['f'] <= f < s['e'])
        j = next(i for i,g in enumerate(self.groups) if g['f'] <= f < g['e'])
        stage = self.stages[i]
        assert stage['scene'] == self.poses[f,7]
        template, graph = self.segment(i,j)
        frame = template.copy()
        for img, (x,y,w,h), title, dy in (
            (model, BIG, self.tags[stage['scene']], 16),
            (film, FILM, self.film, 5),
            (pano, EYE, self.eye, 14)
        ):
            frame.paste(img, (x,y))
            # Keep the full raster. Only the nine-pixel corners meet the frame.
            for left, top, mask in self.corners:
                xx = x + (w-9 if left else 0)
                yy = y + (h-9 if top else 0)
                frame.paste(BG, (xx,yy,xx+9,yy+9), mask)
            frame.paste(title, (x+15,y+dy), title)
        d = ImageDraw.Draw(frame)
        txt(d, 983, 56, f'F{f:04d}', 23, ICE, 'b')
        txt(d, 1698, 56, asclock(f)[3:], 27, FG, 'num', 'rm')
        metric(d, 297, *speed_text(self.speed[f], stage['scene']))
        j = f-self.first_jump
        jumping = 0 <= j < len(self.clearance)
        txt(d, 947, 920, '视点离地' if jumping else '场内高度', 20, DIM)
        h = float(self.clearance[j] if jumping else self.poses[f,1])
        metric(d, 947, *((f'{h/1000:.2f}', 'km') if abs(h) >= 1000 else (f'{h:.1f}', 'm')))
        cx,cy = graph[f-stage['f']]
        cx,cy = 509+round(cx/3),938+round(cy/3)
        d.ellipse((cx-6,cy-6,cx+6,cy+6), fill=FG, outline='#147275', width=2)
        x = position(f)
        d.rounded_rectangle((48,1007,1872,1012), 3, fill='#3d4956')
        d.rectangle((48,1007,x,1012), fill=FIRE)
        for mark in self.pieces:
            d.rectangle((mark-1,1007,mark+1,1012), fill=BG)
        d.ellipse((x-8,1001,x+8,1017), fill=FG)
        txt(d, 1569, 1044, asclock(BASE+f), 20, '#d8e7f3', 'num')
        txt(d, 1872, 1044, 'F'+str(BASE+f), 20, DIM, 'num', 'rm')
        return frame


def seconds(f):
    return f'{float(f/RATE):.9f}'


def reader(file, filters, start, count, hardware=False):
    # Accurate input seeking decodes forward from the nearest keyframe.
    seek = ['-ss', seconds(start)] if start else []
    cap = ['-frames:v', str(count)] if start+count < N else []
    hw = ['-hwaccel', 'videotoolbox'] if hardware else []
    return sp.Popen([
        'ffmpeg', '-nostdin', '-xerror', '-v', 'error', '-threads', '3', *hw, *seek, '-i', str(file),
        '-map', '0:v:0', '-filter_threads', '3', '-vf', filters+',format=rgb24',
        *cap, '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'
    ], stdout=sp.PIPE)


def read_image(process, bounds):
    w,h = bounds[2:]
    raw = process.stdout.read(w*h*3)
    if len(raw) != w*h*3:
        raise EOFError(process.args[process.args.index('-i')+1])
    return Image.frombytes('RGB', (w,h), raw)


def encoder(args, target, start, count):
    # Never resample or rebuild the soundtrack. A short test excerpt may end
    # partway into an AAC packet. The complete movie uses every original packet.
    audio_span = [] if count == N else ['-ss', seconds(start), '-t', seconds(count)]
    return sp.Popen([
        'ffmpeg', '-y', '-v', 'error', '-nostdin',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-video_size', '1920x1080',
        '-framerate', str(RATE), '-i', 'pipe:0', *audio_span, '-i', str(args.pano),
        '-map', '0:v:0', '-map', '1:a:0', '-map_metadata', '-1',
        '-filter_threads', '3', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1',
        '-c:v', 'libx264', '-threads:v', '6', '-crf', '16', '-preset', 'fast',
        '-maxrate', '9M', '-bufsize', '12M', '-g', '48',
        '-color_trc', 'bt709', '-color_primaries', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
        '-c:a', 'copy', '-metadata:s:a:0', 'language=eng', '-metadata', 'title=初次飞行 · 三屏同步审片',
        '-movie_timescale', '48000', '-video_track_timescale', '48000', '-movflags', '+faststart', str(target)
    ], stdin=sp.PIPE)


def render(args, layout, start, count):
    target = args.output
    stage = target.with_suffix('.working.mp4')
    if not args.proof and not args.replace and target.exists():
        raise FileExistsError(f'{target} exists. Use --replace to publish the verified revision.')
    if not args.proof:
        target.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(target.parent).free< (1760+math.ceil(230*count/N))*2**20:
            raise OSError('Insufficient space to stage and verify the review.')
    matrix = 'in_color_matrix=bt709:in_range=tv:out_range=full'
    vfov = 2 * math.degrees(math.atan(math.tan(math.radians(51))*9/16))
    rectilinear = (f'v360=input=equirect:output=flat:w=672:h=378:h_fov=102:v_fov={vfov}:interp=lanczos,'
                   f'scale=672:378:{matrix}')
    jobs = []
    now = time.monotonic()
    try:
        jobs.append(reader(args.white, f'scale=1120:772:{matrix}', start, count))
        jobs.append(reader(args.flat, f'scale=672:378:flags=lanczos:{matrix}', start, count))
        jobs.append(reader(args.pano, rectilinear, start, count, args.hw))
        a,b,c = jobs
        if not args.proof:
            out = encoder(args, stage, start, count)
            jobs.append(out)
        for f in range(start, start+count):
            if not args.proof and (f-start)%48==0 and shutil.disk_usage(target.parent).free<1700*2**20:
                raise OSError('Stopping at reserve. The previously published review stays in place.')
            img = layout.draw(f, read_image(a,BIG), read_image(b,FILM), read_image(c,EYE))
            if args.proof or (count == N and f in SNAPS):
                name = ('layout' if args.proof else 'final')+f'_{f:04d}.jpg'
                img.save(args.work_dir / name, quality=94, subsampling=0)
            if args.proof:
                print(args.work_dir / name, flush=True)
            else:
                out.stdin.write(img.tobytes())
                if (f-start+1)%240 == 0:
                    print(f-start+1, '/', count, round(time.monotonic()-now,1), 's', flush=True)
        if not args.proof:
            out.stdin.close()
        for proc in (a,b,c):
            if proc.stdout.read(1):
                raise RuntimeError('Unexpected frames from '+proc.args[proc.args.index('-i')+1])
        for proc in jobs:
            if proc.wait():
                raise sp.CalledProcessError(proc.returncode, proc.args)
        if not args.proof:
            v,a = streams(stage)
            assert int(v['nb_frames']) == count and duration(v) == count / RATE and v['start_pts'] == 0
            assert a['codec_name'] == 'aac' and abs(duration(a)-duration(v)) <= Fraction(1024,48000)
            if count == N:
                assert a['start_pts'] == 0 and duration(a) == duration(v)
                assert packet_hash(args.pano) == packet_hash(stage), 'AAC copy mismatch'
            stage.replace(target)
            print(target, target.stat().st_size, seconds(count), 's', flush=True)
    finally:
        for proc in jobs:
            if proc.poll() is None:
                proc.terminate()
            if proc.stdout:
                proc.stdout.close()
        for proc in jobs:
            try:
                proc.wait(timeout=4)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait()
        if not args.proof:
            stage.unlink(missing_ok=True)


def main():
    os.chdir(ROOT)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pano', type=Path, default=VR)
    p.add_argument('--white', type=Path, default=MODEL)
    p.add_argument('--flat', type=Path, default=FLAT)
    p.add_argument('--output', type=Path, default=TAKE)
    p.add_argument('--work-dir', type=Path, default=WORK, help='Still image directory')
    p.add_argument('--replace', action='store_true', help='Replace the previous output after verification')
    p.add_argument('--proof', action='store_true', help='Only export selected single-frame JPEG proofs')
    p.add_argument('--start', type=int, default=0)
    p.add_argument('--count', type=int)
    p.add_argument('--hw', action='store_true', help='Use VideoToolbox to decode the panorama')
    p.add_argument('--review-port',type=int,help='Use the exact 4K panorama from the loopback review server')
    args = p.parse_args()
    count = N - args.start if args.count is None else args.count
    if args.start < 0 or count <= 0 or count + args.start > N:
        p.error('Invalid native frame range')
    if count != N and not args.proof and args.output.resolve() == TAKE.resolve():
        p.error('For an excerpt specify a separate --output file.')
    if args.output.resolve() in (src.resolve() for src in (args.pano,args.flat,args.white)):
        p.error('An input cannot be used for the output.')
    if args.review_port is not None:
        if args.pano!=VR or not 1<=args.review_port<=65535:
            p.error('Specify either a local panorama or a valid review port')
        args.pano=f'http://127.0.0.1:{args.review_port}/original.mp4'
    validate_inputs(args)
    args.work_dir.mkdir(parents=True, exist_ok=True)
    layout = Layout()
    if args.proof:
        for f in PROOFS:
            render(args, layout, f, 1)
    else:
        render(args, layout, args.start, count)


if __name__ == '__main__':
    main()
