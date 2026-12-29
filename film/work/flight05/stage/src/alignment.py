"""Export shot, action, source brightness and motion on the native 4,881-frame clock."""
import argparse
import csv
from pathlib import Path

import numpy as np
from continuity import native, description, write_csv, DEST, WORK, SPF, RIDGE, N
from score import BASE, asclock


def source_luma():
    if not (WORK/'frames.bin').exists():
        # Keep the original film measurements when the transient decode is gone.
        with (DEST/'FirstFlight_Frames.csv').open(encoding='utf-8-sig') as sheet:
            ref = list(csv.reader(sheet))[1:]
        assert [int(line[0]) for line in ref] == list(range(N))
        assert all(0. <= float(line[-2]) <= 255. for line in ref)
        return [line[-2:] for line in ref]
    import cv2
    from detect import load,base
    film = load()[BASE-base:BASE-base+N]
    assert len(film) == N
    entries, chroma, previous = [], [], None
    for image in film:
        gray = cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
        change = round(cv2.absdiff(previous,gray).mean(),4) if previous is not None else ''
        entries.append([round(float(gray.mean()),4),change])
        chroma.append([*cv2.mean(image)[:3],*np.percentile(gray[::2,::2],[4,25,50,75,96])])
        previous = gray
    np.save(WORK/'chroma.npy',np.float32(chroma))
    return entries


def export(folder=DEST):
    raw, track, score = native()
    actions = dict(score['actions'])
    motion = raw[::2]
    luma = source_luma()
    rows = []
    for f,row in enumerate(motion):
        g = next(s for s in score['groups'] if s['f']<=f<s['e'])
        stage = next(s for s in track['stages'] if s['f']<=f<s['e'])
        note = '场景切换' if f and row[7]!=motion[f-1,7] else ''
        if f in RIDGE:
            note = '首次触雪估计在 F1976.5' if f==1976 else description(f)[0]
        rows.append([f,BASE+f,asclock(f+BASE),asclock(f),f*SPF,stage['label'],g['i'],g['title'],
            actions.get(f,''),note,int(row[7])+1,*row[:3].round(5),*np.rad2deg(row[4:7]).round(4),
            track['speed'][f],track['distance'][f],*luma[f]])
    folder.mkdir(exist_ok=True,parents=True)
    write_csv(folder/'FirstFlight_Frames.csv',[
        '原片帧(0起)','全片帧(0起)','全片时间','片段时间','原声起始采样点(48kHz)','阶段',
        '镜头编号','镜头','原片动作标记','轨迹说明','场景(1起)','模型视点X(m)','场内高度Y(m)',
        '模型视点Z(m)','航向(°)','仰角(°)','倾斜角(°)','模型估速(m/s)','累计场内轨迹(m)',
        '画面平均亮度(0-255)','较前帧亮度平均绝对差(0-255)'
    ],rows)
    print(len(rows),'frames,',len(score['groups']),'shots,',len(track['stages']),'stages')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output-dir',type=Path,default=DEST)
    export(cli.parse_args().output_dir)
