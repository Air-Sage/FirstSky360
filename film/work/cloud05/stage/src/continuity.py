"""Export the single exterior take and all source-aligned frames, without rebuilding motion.

Run python3 src/continuity.py from film/. The model stores two samples per frame.
The extra sample is for interpolation and contact timing only. Each row of either
CSV describes one real frame on the uncut soundtrack.
"""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

from score import BASE, asclock
from theater.audit_clock import NATIVE as N, RATE, RIDGE, ROOT, RESUME, SPF, load

WORK, DEST = ROOT/'work', ROOT/'delivery'
PLACES = ['极地冰原','草原','海岸','峡谷','云顶','近地轨道']
EVENTS = {
    1952: (1952.15, '进入山脊'),
    1957: (1957.75, '越过背坡'),
    1976: (1976.5, '首次触雪'),
    2016: (2016., '贴沿滑停'),
}


def write_csv(path, header, rows):
    temp = path.with_suffix('.writing')
    try:
        with temp.open('w',encoding='utf-8-sig',newline='') as out:
            writer = csv.writer(out)
            writer.writerow(header)
            for row in rows:
                assert len(row) == len(header)
                writer.writerow(row)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def native():
    raw = np.fromfile(WORK/'path.bin','<f4').reshape(2*N,24).astype('f8')
    assert np.isfinite(raw).all() and np.array_equal(raw[:,3],np.arange(N*2)*.5)
    motion = raw[::2]
    cuts = np.flatnonzero(np.diff(motion[:,7]))+1
    assert cuts.tolist() == list(RESUME)
    track = load('work/track_speed.json')
    assert len(track['stages']) == 31
    speed = np.asarray(track['speed'])
    for a,b in zip([0,*cuts],[*cuts,N]):
        actual = np.linalg.norm(np.gradient(motion[a:b,:3],1/float(RATE),axis=0),axis=1)
        assert np.allclose(speed[a:b],actual,rtol=0,atol=.000001)
    pieces = np.linalg.norm(np.diff(motion[:,:3],axis=0),axis=1)
    pieces[cuts-1] = 0
    assert np.allclose(track['distance'],np.r_[0,np.cumsum(pieces)],rtol=0,atol=.000001)
    score = load('work/score.json')
    assert len(score['groups'])==46
    assert (score['groups'][19]['f'],score['groups'][19]['e'])==(RIDGE.start,RIDGE.stop)
    return raw, track, score


def description(f):
    # Separate the visible reference cue from the first-person interpretation.
    if f < 1949:
        return '俯冲接近山脊','外景跟拍','依据人物与山脊的相对运动估算接近方向'
    if f < 1952:
        return '交叉手臂护头','远景难辨手势','防护姿态按第一人称视角推演'
    if f < 1958:
        return '撞入冰层并贯穿山脊','山体遮挡，雪雾涌出' if f>=1955 else '山体遮挡','依据入山与出山位置推算山内路线'
    if f < 1976:
        return '从背坡斜下降向雪面','人影已离开山脊','依据背坡出口与触地点估算下降轨迹'
    if f < 1982:
        return '触雪并沿地面滑行','触雪处扬起雪尘','模型把初次接触定在 F1976.5'
    if f < 2016:
        return '沿冲沟减速滑向坑沿','雪幕遮挡细节','依据扬雪方向和下一镜头的伸手距离估算落点'
    if f == 2016:
        return '贴沿滑停','雪尘仍在扩散','模型在坑沿旁结束滑行，右手可从原地够到雪沿'
    return '贴沿缓气，身体留在滑停处','远景难辨肢体','依据下一镜头手指探出雪沿的位置衔接'


def write(folder=DEST):
    folder.mkdir(parents=True,exist_ok=True)
    raw, track, score = native()
    actions = dict(score['actions'])
    full, close, checkpoints = [], [], []
    for f,row in enumerate(raw[::2]):
        stage = next(s for s in track['stages'] if s['f']<=f<s['e'])
        shot = next(g for g in score['groups'] if g['f']<=f<g['e'])
        assert stage['scene'] == row[7]
        pos = row[:3].round(5).tolist()
        heading = np.rad2deg(row[4:7]).round(4).tolist()
        action = actions.get(f,'')
        base = [f,asclock(f),BASE+f,asclock(BASE+f)]
        desc, visible, reason = description(f) if f in RIDGE else ('','','')
        speed = track['speed'][f]
        full.append([*base,shot['i'],shot['title'],action,stage['label'],PLACES[int(row[7])],*pos,
                     *heading,speed,track['distance'][f],desc,visible,reason,f*SPF])
        if f in RIDGE:
            event = ['']*6
            if f in EVENTS:
                exact, name = EVENTS[f]
                xyz = [round(float(np.interp(exact,raw[:,3],k)),5) for k in raw[:,:3].T]
                event = [name,exact,asclock(exact),*xyz]
                checkpoints.append(dict(frame=exact, event=name, position=xyz))
            close.append([*base,desc,action,visible,reason,*pos,speed,*event,f*SPF])
    assert len(full) == N and [r[0] for r in close] == list(RIDGE)
    assert len(checkpoints)==4
    names = ['原片帧(0起)','片段时间','全片帧(0起)','全片时间']
    metric = ['模型视点X(m)','场内高度Y(m)','模型视点Z(m)']
    write_csv(folder/'FirstFlight_IcePass.csv',[
        *names,'模型动作','动作标记','原片可见性','推演依据',*metric,'模型估速(m/s)',
        '帧内事件','事件估计帧(片段)','事件估计时间','事件视点X(m)','事件视点Y(m)','事件视点Z(m)',
        '原声起始采样点(48kHz)'
    ],close)
    write_csv(folder/'FirstFlight_IcePass_Frames.csv',[
        *names,'镜头号','镜头','动作标记','阶段','场景',*metric,'航向(°)','仰角(°)','倾斜角(°)',
        '模型估速(m/s)','累计场内里程(m)','穿山镜头模型动作','原片可见性','推演依据','原声起始采样点(48kHz)'
    ],full)
    proof = dict(native=N,rate=str(RATE),samples=N*SPF,shots=len(score['groups']),
        stages=len(track['stages']),ridge=[RIDGE.start,RIDGE.stop-1],cuts=RESUME,checkpoints=checkpoints)
    if folder.resolve()==DEST.resolve():
        dest=WORK/'export'/'continuity.json'
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(json.dumps(proof,indent=2,ensure_ascii=False))
    print(json.dumps(proof,ensure_ascii=False))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output-dir',type=Path,default=DEST)
    write(cli.parse_args().output_dir)
