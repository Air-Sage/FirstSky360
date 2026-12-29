"""Regression for the continuous second takeoff, including the bank contact.

From film/ run python3 -B src/v2/takeoff_check.py after motion and set 0.
Requires Python 3, NumPy, clang++ and the normal body/hand asset caches.
Uses the native mesh and its triangular snow cache, no GPU or video decode.
Only work/revision/rim/takeoff.json persists.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import sys

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import blender_capture as cap

OUT = ROOT / "work/revision/rim"
FIRST, LAST = 2910, 3260
SNOW_END = 3232  # No bank height tests in flight. Pose checks continue to F3260.

# Unlike the joints, rendered vertices have already gone through the body yaw.
# Undo that rotation only for the snow() call. Use the whole shoe and fist
# mesh and the patellar band of the continuous thigh-to-ankle surface.
PROBE = r"""
        if(a.v.size()!=122293)throw std::runtime_error("Update takeoff mesh ranges");
        auto gap=[&](U from,U to){
            if(q.f>3232.f)return 0.f;
            float mm=1e9f;
            for(U i=from;i<to;++i){
                const P p=a.v[i].p;
                mm=min(mm,1000.f*(p.y-a.snow(rotY(p,q.head-q.yaw))));
            }
            return mm;
        };
        constexpr U left=39041,right=42223,shoe=70*37,leg=3182;
        sampled.push_back({gap(left+shoe,left+leg),gap(right+shoe,right+leg),
                           gap(right+25*37,right+49*37)});
        // In deep flexion, the knee bisector should separate all rings
        // on the thigh side from all rings on the calf side. This tests
        // the actual compressed cloth, independently of ankle/knee IK.
        const P* legR=a.rig+40;
        const P femur=norm(legR[5]-legR[4]), shin=norm(legR[6]-legR[5]);
        const P axis=norm(femur+shin);
        float thigh=-1e6f,calf=1e6f;
        for(U i=0;i<shoe;++i){
            float d=1000.f*dot(a.v[right+i].p-legR[5],axis);
            if(i<33*37)thigh=max(thigh,d);
            else calf=min(calf,d);
        }
        sampled.push_back({gap(85689,101179),dot(femur,shin),calf-thigh});
"""


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def capture(rows):
    main = cap.MAIN
    anchor = "if(fwrite(sampled.data()"
    require(main.count(anchor) == 1, "Update native sampler anchor")
    try:
        cap.MAIN = main.replace(anchor, PROBE + anchor)
        with cap.Capture(OUT) as actor:
            raw = actor._call(rows)
    finally:
        cap.MAIN = main
    points = np.frombuffer(raw, "<f4").reshape(len(rows), cap.N + 2, 3).astype(float)
    require(np.isfinite(points).all(), "Invalid joint or snow samples")
    joints = dict(zip(cap.NAMES, points.transpose(1, 0, 2)))
    gaps = dict(zip(("boot.L", "boot.R", "knee.R", "fist.R"),
                    points[:, -2:].reshape(len(rows), 6).T[:4]))
    return joints, gaps, points[:, -1, 1:]


def length(v):
    return np.linalg.norm(v, axis=-1)


def angles(a, b):
    denom = length(a) * length(b)
    require(denom.min() > 1e-9, "Zero length joint axis")
    return np.degrees(np.arccos(np.clip((a*b).sum(axis=1) / denom, -1, 1)))


def run():
    require(shutil.disk_usage(ROOT).free >= 1850 * 2**20, "Under 1850 MiB free, skipping build")
    snow = ROOT/"work/set0.vtx"
    require(snow.is_file() and snow.stat().st_size > 0, "Missing work/set0.vtx snow mesh")
    sources = ("src/body.hpp", "src/v2/hero.hpp", "src/v2/climb.hpp", "work/path.bin")

    def revision():
        return hashlib.sha256(b"".join((ROOT/p).read_bytes() for p in sources)).hexdigest()[:16]

    key = revision()
    cache_stamp = snow.stat().st_mtime_ns
    rows = np.fromfile(ROOT/"work/path.bin", "<f4").reshape(-1, 24)[2*FIRST:2*LAST+1]
    t = rows[:, 3]
    require(np.isfinite(rows).all() and np.array_equal(t, np.arange(FIRST, LAST+.5, .5)),
            "Expected F2910–3260 in half frames")
    OUT.mkdir(parents=True, exist_ok=True)
    joints, gaps, fold = capture(rows)
    eye = rows[:, :3].astype(float) - [0., 280., 2528.]

    def at(f):
        return int(2*(f-FIRST))

    def span(start, end):
        return slice(at(start), at(end)+1)

    def drift(name, start, end):
        p = (joints[name]+eye)[span(start, end), :]
        return round(float(length((p-p[0])[:, [0, 2]]).max()*1000), 3)

    # The continuous VR action uses the second crouch shot at F3225.
    # A contact is counted within 1.5 mm. Check both edges to half a frame
    # and detect any missing support or extra touchdown inside the interval.
    expected = {
        "boot.L": [(FIRST, 3231)],
        "boot.R": [(FIRST, 2924.5), (2982.5, 3226.5)],
        "knee.R": [(2973.5, 3226.5)],
        "fist.R": [(3029, 3226)]
    }
    contact = {}
    for name, target in expected.items():
        g = gaps[name][:at(SNOW_END)+1]
        idx = np.flatnonzero(g < 1.5)
        touches = [[float(t[p[0]]), float(t[p[-1]])]
                   for p in np.split(idx, np.where(np.diff(idx)>1)[0]+1) if len(p)]
        require(len(touches) == len(target) and np.abs(np.array(touches)-target).max() <= .5,
                f"{name} support intervals {touches}, expected {target}")
        require(g.min() > -1.5, f"{name} pierced snow by {-g.min():.2f} mm")
        contact[name] = dict(frames=touches, min_gap_mm=round(float(g.min()), 3))

    limits = [
        ("Ankle.L", FIRST, 3231, .25), ("Toe.L", FIRST, 3231, .25),
        ("Ankle.R", FIRST, 2924.5, .25), ("Ankle.R", 2982.5, 3226.5, 1.5),
        ("Toe.R", 2982.5, 3226.5, 1.5), ("Knee.R", 2973.5, 3226.5, 1.5),
        ("Wrist.R", 3029, 3226, 8.)
    ]
    slide = {}
    for name, start, end, limit in limits:
        mm = drift(name, start, end)
        require(mm <= limit, f"{name} slid {mm} mm over F{start}–{end}")
        slide[f"{name}@{start}"] = mm

    right = joints["Ankle.R"] + eye
    distance = (right[at(2924), 2] - right[at(2983), 2])*1000
    lift = gaps["boot.R"][span(2925, 2982)].max()
    require(390 < distance < 490 and 35 < lift < 85, f"Rear step {distance}/{lift} mm")
    step = np.diff(right[span(2924.5, 2982.5)], axis=0)*1000
    require(step[:, 2].max() < .2 and length(step).max() < 15., "Reverse or discontinuous step")
    release = {}
    for part, frame, minimum in [("fist.R", 3228, 10), ("knee.R", 3228, 18),
                                 ("knee.R", 3230, 70), ("boot.R", 3231, 50),
                                 ("boot.L", 3231.5, 20), ("boot.L", 3232, 120)]:
        mm = gaps[part][at(frame)]
        require(mm >= minimum, f"{part} still too low at F{frame}, {mm:.2f} mm")
        release[f"{part}@{frame}"] = round(float(mm), 2)

    # The knuckle line points down under load, with the same outward face
    # throughout. A mirrored hand can keep the correct wrist position.
    held = span(3029, 3226)
    palm = joints["PalmForward.R"]
    back = joints["PalmNormal.R"][held]
    wrist = angles(joints["Wrist.R"]-joints["Elbow.R"], palm)[held].max()
    require(wrist < 12 and palm[held, 1].max() < -.96 and back[:, [0, 2]].min() > .5,
            f"Wrong right fist orientation or wrist angle {wrist:.2f} degrees")

    bent = fold[:, 0] < -.5  # Above 120 degrees flexion
    require(bent[span(3175, 3226)].all(), "Right leg not folded in crouch")
    separation = np.where(bent, fold[:, 1], np.inf)
    tight = separation.argmin()
    require(separation[tight] > .75,
            f"Rear thigh/calf folds crossed or pinched at F{t[tight]}, {separation[tight]:.2f} mm")

    turns = {}
    length_steps = []
    for side in ("L", "R"):
        thigh, knee, ankle = (joints[p+"."+side] for p in ("Thigh", "Knee", "Ankle"))
        for label, vec in (("thigh", knee-thigh), ("shin", ankle-knee)):
            mm = length(vec)*1000
            require(mm.min() > 390 and mm.max() < 530,
                    f"{side} {label} length {mm.min():.1f}–{mm.max():.1f} mm")
            jump = np.abs(np.diff(mm)).max()
            require(jump < 6.5, f"{side} {label} changed length by {jump:.2f} mm in half a frame")
            length_steps.append(jump)
            turns[label+"."+side] = vec
        turns["sole."+side] = joints["SoleNormal."+side]
    turns.update(palm=palm, back=joints["PalmNormal.R"], thumb=joints["PalmLateral.R"])
    peaks = {}
    for label, axis in turns.items():
        rot = angles(axis[1:], axis[:-1])
        i = rot.argmax()
        require(rot[i] < 9, f"{label} snapped {rot[i]:.2f} degrees after F{t[i]}")
        peaks[label] = round(float(rot[i]), 2)

    require(key == revision() and cache_stamp == snow.stat().st_mtime_ns,
            "Native inputs changed during the check. Run again on the updated mesh.")
    report = dict(key=key, frames=[FIRST, LAST], half_frame_samples=len(rows),
                  contacts=contact, max_horizontal_drift_mm=slide,
                  right_step_mm=round(float(distance), 2), right_step_clearance_mm=round(float(lift), 2),
                  release_gaps_mm=release, loaded_right_wrist_deg=round(float(wrist), 2),
                  max_segment_length_change_mm_per_half_frame=round(float(max(length_steps)), 3),
                  min_separation_at_knee_mm=round(float(separation[tight]), 3),
                  max_deg_per_half_frame=peaks)
    (OUT/"takeoff.json").write_text(json.dumps(report, indent=2)+"\n")
    print("PASS", key, len(rows), "samples, max turn", max(peaks.values()), "deg/half frame")


if __name__ == "__main__":
    run()

