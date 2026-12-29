"""相机轨迹的动画模型估算，非电影实测。位置和高度单位为米，时间单位为秒。

只使用 0..4880 原生帧。每段为 [f,e)，每帧速度在场内用 XYZ 中心差分估算，
场头、场尾改用单侧差分。里程按逐帧折线累计，把每个有效步长归到出发帧。
场景切换时无连接线，末帧也不向外推算。均速为里程除以有效位移区间时长。
h0 和 h1 分别是本段首帧与末帧相机的场景 Y 坐标，不代表统一海拔或离地高度。
"""
import csv
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
FPS = 24000 / 1001
N = 4881

# Besides narrative cues, local motion extrema isolate settling, dive and launch.
KEYS = [
    (0, "舱内前行"), (249, "走上冰原"), (898, "握拳蓄力"),
    (1264, "初跃落地"), (1321, "再次弹起"), (1378, "跨越雪脊"),
    (1470, "持续攀升"), (1747, "高空失速"), (1849, "高空翻落"),
    (1952, "撞入山脊"), (1958, "破出下冲"), (1977, "触雪滑行"),
    (2016, "贴沿缓气"), (2047, "伸手探沿"), (2107, "右手扣沿"),
    (2232, "双掌撑起"), (2305, "提膝站起"), (2355, "站稳望远"), (2918, "蹲伏抵地"), (3225, "二次起飞"),
    (3343, "云中加速"), (3440, "越峰俯冲"),
    (3542, "降向草原"), (3619, "低掠草地"),
    (3793, "越过海崖"), (3908, "贴水破浪"),
    (4050, "峡谷转向"), (4432, "穿拱拔升"),
    (4590, "云顶悬停"), (4692, "冲向太空"), (4719, "掠过地球"),
]


def build():
    score = json.loads((WORK/"score.json").read_text(encoding="utf-8"))
    cues = {g["f"] for g in score["groups"]} | {f for f, _ in score["actions"]}
    assert score["groups"][-1]["e"] == N and {f for f, _ in KEYS} - cues <= {3440, 4692}
    source = np.fromfile(WORK/"path.bin", "<f4").reshape(N*2, 24)
    native = source[::2].astype(np.float64)
    assert np.array_equal(native[:, 3], np.arange(N)) and np.isfinite(native).all()
    xyz, scene = native[:, :3], native[:, 7].astype(int)
    cuts = np.flatnonzero(np.diff(scene)) + 1
    assert cuts.tolist() == [3542, 3793, 4050, 4590, 4719]
    assert np.array_equal(scene[np.r_[0, cuts]], np.arange(6))
    speed = np.empty(N)
    d = np.linalg.norm(np.diff(xyz, axis=0), axis=1)
    print("Excluded frame pairs and local coordinate gaps (m):",
          [(int(c-1), int(c), round(float(d[c-1]), 3)) for c in cuts])
    d[cuts-1] = 0
    distance = np.r_[0., np.cumsum(d)]
    for first, end in zip(np.r_[0, cuts], np.r_[cuts, N]):
        points = xyz[first:end]
        velocity = np.gradient(points, 1/FPS, axis=0, edge_order=1)
        speed[first:end] = np.linalg.norm(velocity, axis=1)
        # A teleport would be conspicuous against both its adjacent steps.
        ds = d[first:end-1]
        spikes = np.flatnonzero(ds[1:-1] > 4*np.maximum(ds[:-2], ds[2:]) + .5)
        assert not len(spikes), ("Check step outliers", spikes + first + 1)
    assert np.all(np.diff(distance) >= 0) and np.all(distance[cuts] == distance[cuts-1])
    # Independently sum Euclidean steps with Python's stable fsum.
    direct = math.fsum(math.dist(p, q) for i, (p, q) in enumerate(zip(xyz, xyz[1:]))
                       if scene[i] == scene[i+1])
    assert abs(direct-distance[-1]) < 1e-6
    stages, rows = [], []
    for (f, label), (e, _) in zip(KEYS, KEYS[1:]+[(N, "")]):
        assert f < e and np.all(scene[f:e] == scene[f])
        stop = e - int(e == N or scene[e] != scene[f])
        length = distance[stop] - distance[f]
        mean = length*FPS/(stop-f)
        peak = speed[f:e].max()
        i = f + int(speed[f:e].argmax())
        vals = [mean, peak, length, xyz[f, 1], xyz[e-1, 1]]
        row = dict(label=label, f=f, e=e, scene=int(scene[f]))
        row.update(zip(("mean", "peak", "length", "h0", "h1"), (round(float(x), 6) for x in vals)))
        stages.append(row)
        rows.append([len(stages), label, int(scene[f]), f, e-1, e, round(f/FPS, 6), round(e/FPS, 6),
                     round((stop-f)/FPS, 6), *(round(float(v), 6) for v in vals), i,
                     "动画模型估算，非电影实测。各场景独立计高，跨场跳切不计里程。"])
        print(f"{f:4d}..{e-1:4d} {label} {mean:.3f} m/s avg  {peak:.3f} m/s max @ {i}  {length:.3f} m")
    assert sum(s["e"]-s["f"] for s in stages) == N
    assert abs(sum(s["length"] for s in stages)-direct) < .00002
    data = dict(speed=speed.round(6).tolist(), distance=distance.round(6).tolist(), stages=stages)
    (WORK/"track_speed.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    path = ROOT/"delivery"/"FirstFlight_Speed.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        w = csv.writer(out)
        w.writerow(["阶段", "动作", "场景编号", "起始帧（含，从0计）", "末帧（含）", "结束帧（不含）",
                    "开始时间（秒）", "结束时间（秒，不含）", "有效位移采样时长（秒）",
                    "平均速度（米每秒）", "峰值速度（米每秒）", "轨迹里程（米）",
                    "首帧场景高度Y（米）", "末帧场景高度Y（米）", "峰值所在帧", "数据说明"])
        w.writerows(rows)
    print(f"{N} native frames, {len(stages)} stages, {direct:.6f} m")


if __name__ == "__main__":
    build()
