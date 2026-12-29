"""Index the uncut three-panel movie against the optional geographic study on the web."""
import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np

from flight_reel import N, ROOT, WORK, PLACES, RATE, SPF
from score import asclock, BASE


def write(path, header, rows):
    staging = path.with_suffix('.working.csv')
    with staging.open('w', encoding='utf-8-sig', newline='') as file:
        wr = csv.writer(file)
        wr.writerow(header)
        for row in rows:
            assert len(row) == len(header)
            wr.writerow(row)
    staging.replace(path)


def export(folder):
    edits = json.loads((WORK/'edits.json').read_text())
    holds = edits['holds']
    assert edits['frames'] == 5313 and edits['samples'] == 5313*SPF and edits['rate'] == str(RATE)
    assert [h['source_resume'] for h in holds] == [3542, 3793, 4050, 4590, 4719]
    assert [h['frames'] for h in holds] == [86, 87, 86, 86, 87]
    cuts = []
    after = {}
    offset = 0
    for i,h in enumerate(holds,1):
        a, b = h['from_frame'], h['through_frame']
        f, r = h['source_hold'], h['source_resume']
        left, right = h['stretch_start'], h['stretch_end']
        assert r == f+1 and a == r+offset and b-a+1 == h['frames']
        assert left < f < r < right
        after[f] = (i,h)
        cuts.append([i, h['reason'], f, r, asclock(r), a, b, b+1, h['frames'], h['seconds'],
                     asclock(a), asclock(b+1), left, right, left+offset, right+offset+h['frames'],
                     '仅网页开启跨场时，白模演示推测路线，原片和全景停在切点前一帧，原声局部拉伸'])
        offset += h['frames']
    assert N+offset == edits['frames']
    score = json.loads(Path('work/score.json').read_text())
    track = json.loads(Path('work/track_speed.json').read_text())
    marks = dict(score['actions'])
    path = np.fromfile('work/path.bin','<f4').reshape(-1,24)[::2]
    assert np.array_equal(path[:,3],np.arange(N))
    rows = []
    for f, pose in enumerate(path):
        x,y,z,_,yaw,pitch,roll,scene = pose[:8]
        stage = next(t for t in track['stages'] if t['f'] <= f < t['e'])
        group = next(g for g in score['groups'] if g['f'] <= f < g['e'])
        assert scene == stage['scene']
        base = [f, asclock(f), f+BASE, asclock(f+BASE), group['i'], group['title']]
        values = [float(v) for v in (x,y,z,*np.rad2deg([yaw,pitch,roll]))]
        spatial = [PLACES[int(scene)], stage['label'], *[round(v,6) for v in values], track['speed'][f]]
        g = len(rows)
        in_stretch = any(h['stretch_start'] <= f <= h['stretch_end'] for h in holds)
        rows.append([f,asclock(f),g,asclock(g),*base,marks.get(f,''),'三屏同步',*['']*6,
                     '英语原声','原声局部拉伸' if in_stretch else '英语原声', f*SPF,g*SPF,*spatial])
        if f in after:
            i,h = after[f]
            assert len(rows) == h['from_frame']
            for u in range(h['frames']):
                g = len(rows)
                rows.append(['','',g,asclock(g),*base,'','仅白模跨场',i,h['reason'],u+1,h['frames'],
                             round(u/(h['frames']-1),7),f+1,'','原声局部拉伸','',g*SPF,'跨场示意',*['']*8])
            assert len(rows) == h['through_frame']+1
    assert [r[0] for r in rows if r[0] != ''] == list(range(N))
    assert [r[2] for r in rows] == list(range(edits['frames']))
    for h in holds:
        assert rows[h['from_frame']-1][0] == h['source_hold']
        assert rows[h['through_frame']+1][0] == h['source_resume']
    folder.mkdir(exist_ok=True, parents=True)
    write(folder/'FirstFlight_Studio_Frames.csv', [
        '原速三屏帧(0起)','原速三屏时间','网页跨场版帧(0起)','网页跨场版时间',
        '原片与全景帧(0起)','原片时间','全片帧(0起)','全片时间','镜头号','镜头','动作标记',
        '网页跨场版状态','跨场序号','跨场段落','推演帧(1起)','推演段长(帧)','推演进度(0至1)','原片接回帧',
        '原速三屏声音','网页跨场版声音','原速三屏起始采样(48kHz)','网页跨场版起始采样(48kHz)',
        '场景','阶段','模型X(m)','场内高度Y(m)','模型Z(m)','航向(°)','仰角(°)','倾斜角(°)','模型估速(m/s)'
    ], rows)
    write(folder/'FirstFlight_Studio_Cuts.csv', [
        '网页跨场序号','推演段落','原片切点前帧(0起)','原片接回帧','原速三屏切点时间','网页推演起帧(0起)',
        '网页推演末帧(含)','网页接回帧','推演帧数','推演秒数','网页推演开始时间','网页接回时间',
        '原声拉伸区间原片起帧','原声拉伸区间原片末帧(含)','网页拉伸起帧','网页拉伸末帧(含)','说明'
    ], cuts)
    print(f'{N} native frames, {len(rows)} optional web frames, {len(cuts)} location transitions')


if __name__ == '__main__':
    os.chdir(ROOT)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output-dir', type=Path, default=Path('delivery'))
    export(cli.parse_args().output_dir)
