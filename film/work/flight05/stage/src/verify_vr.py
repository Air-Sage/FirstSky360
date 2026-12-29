#!/usr/bin/env python3
"""Local First Flight MP4 QA. Requires Python 3.9+, NumPy, ffmpeg and ffprobe.

From film/:
    python3 src/verify_vr.py delivery/FirstFlight_360.mp4
    python3 src/verify_vr.py --insert delivery/FirstFlight_IcePass_360.mp4
    python3 src/verify_vr.py --flat delivery/FirstFlight_1080p_EN_ZH.mp4
    python3 src/verify_vr.py --frames 48 --start-frame 0 work/metaQA/test.mp4

Only the report is written. Both streams are decoded in full, without frame
rate conversion. A small overview and both full-height native edge strips per
frame cross the video pipe. Detections use those samples, not full-pixel hashes.
Audio is checked against the supplied downmix and the 15 caption time ranges.
Time grid validation concerns the output timeline, not the depicted actions.
Frame indexes start at zero. Ranges include both endpoints unless marked
exclusive. With --insert, --start-frame and --frames are on the extended
24000/1001 timeline even when the file contains 48000/1001 frames.
"""
import argparse
import contextlib
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile
import time
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
QA_DIR = WORK / "metaQA"
RATE = Fraction(24000, 1001)
NATIVE = 4881
INSERT_FIRST = 1953  # retain source frame 1952, insert 96 frames after it
EXTRA = 96
INSERT_END = INSERT_FIRST + EXTRA
HZ = 48000
SAMPLES = 2002  # 48000 / (24000/1001)
FADE = HZ // 200  # 5 ms on each of the adjacent source segments
W, H, EDGE = 384, 192, 16


def stats(values):
    x = np.asarray(values)
    if x.size == 0:
        return {}
    out = dict(zip(("min", "p50", "p95", "p99", "max"), np.percentile(x, [0, 50, 95, 99, 100])))
    out["mean"] = x.mean()
    return {k: round(float(v), 6) for k, v in out.items()}


def runs(hits, minimum=1, back=0):
    """Compact consecutive hits. Frame differences include their preceding frame."""
    ids = np.flatnonzero(hits)
    if not len(ids):
        return []
    return [[int(g[0]) - back, int(g[-1])] for g in
            np.split(ids, np.flatnonzero(np.diff(ids) != 1) + 1) if len(g) >= minimum]


def require(report, ok, message, warn=False):
    if not ok:
        report["warnings" if warn else "errors"].append(message)


def probe(path):
    args = ["ffprobe", "-v", "error", "-show_streams", "-show_format",
            "-show_packets", "-show_entries", "packet=stream_index,pts,dts,duration,size,flags",
            "-of", "json", str(path)]
    p = sp.run(args, stdout=sp.PIPE, stderr=sp.PIPE)
    if p.returncode or p.stderr:
        raise ValueError(p.stderr.decode(errors="replace")[:1500] or "ffprobe failed")
    return json.loads(p.stdout)


def faststart(path):
    """Walk only the headers of top-level MP4 boxes. Skip large mdat payloads."""
    size = path.stat().st_size
    with path.open("rb") as f:
        offset = 0
        while offset + 8 <= size:
            f.seek(offset)
            length, name = struct.unpack(">I4s", f.read(8))
            if length == 1:
                length, = struct.unpack(">Q", f.read(8))
            if name in (b"moov", b"mdat"):
                return name == b"moov"
            if length < 8 or offset + length > size:
                break
            offset += length
    return False


@contextlib.contextmanager
def decode(args):
    # File-backed stderr prevents deadlocks and keeps stdout exclusively binary.
    with tempfile.TemporaryFile(dir=QA_DIR) as log:
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-max_error_rate", "0",
               "-err_detect", "explode", *args, "pipe:1"]
        with sp.Popen(cmd, stdout=sp.PIPE, stderr=log) as p:
            try:
                yield p.stdout
            except BaseException:
                p.kill()
                raise
            code = p.wait()
            log.seek(0)
            err = log.read(1600).decode(errors="replace")
            if code or err:
                raise RuntimeError("ffmpeg exit %d %s" % (code, err))


def check_streams(report, info, args):
    f = info["format"]
    n = args.frames
    target = n / RATE
    video = [s for s in info["streams"] if s["codec_type"] == "video"]
    audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
    require(report, len(video) == 1 and len(audio) == 1, "Expected one video and one audio track")
    v = video[0]
    a = audio[0] if audio else None
    width, height = v["width"], v["height"]
    fps = Fraction(v["avg_frame_rate"])
    mult = 2 if fps > RATE * 3 / 2 else 1
    expect = RATE * mult
    seconds = float(target)
    report["target"] = dict(native_frames=n, native_start=args.start_frame, multiplier=mult,
                            frames=mult*n, fps=str(expect), duration_s=seconds, samples=n*SAMPLES)
    if args.insert:
        report["target"]["insert"] = dict(
            first_frame=INSERT_FIRST, end_exclusive=INSERT_END,
            first_sample=INSERT_FIRST*SAMPLES, end_sample_exclusive=INSERT_END*SAMPLES,
            frames=EXTRA, encoded_frames=EXTRA*mult, samples=EXTRA*SAMPLES,
            duration_s=float(EXTRA/RATE), fade_samples=FADE)
    report["container"] = dict(bytes=int(f["size"]), duration_s=float(f["duration"]),
                               faststart=faststart(args.file), format=f["format_name"])
    require(report, "mp4" in f["format_name"], "Expected an MP4 container")
    require(report, report["container"]["faststart"], "moov not before mdat", True)
    require(report, abs(float(f["duration"]) - seconds) <= .001, "Container duration off by >1 ms")
    duration = int(v["duration_ts"]) * Fraction(v["time_base"])
    side = v.get("side_data_list", [])
    projection = next((s for s in side if s["side_data_type"] == "Spherical Mapping"), {})
    stereo = next((s for s in side if s["side_data_type"] == "Stereo 3D"), {})
    report["video"] = {k: v.get(k) for k in (
        "codec_name", "codec_tag_string", "profile", "level", "width", "height", "pix_fmt",
        "color_range", "color_space", "color_primaries", "color_transfer", "sample_aspect_ratio",
        "avg_frame_rate", "r_frame_rate", "time_base", "start_pts", "duration_ts", "nb_frames")}
    report["video"].update(duration_s=float(duration), spherical_mapping=projection,
                           stereo_mode=stereo.get("type"))
    require(report, fps == expect and Fraction(v["r_frame_rate"]) == expect, "Wrong video cadence")
    require(report, v.get("start_pts") == 0 and duration == target, "Video start or duration differs")
    require(report, int(v.get("nb_frames", -1)) == n*mult, "Wrong declared video frame count")
    require(report, v["codec_name"] in ("h264", "hevc"), "Expected HEVC or AVC")
    require(report, v["pix_fmt"] == "yuv420p", "Expected 8-bit 4:2:0 video", True)
    if v["codec_name"] == "hevc":
        require(report, v["codec_tag_string"] == "hvc1", "HEVC codec tag is not hvc1", True)
    if not args.flat:
        require(report, width == height*2 and v.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A"),
                "Expected a full 2:1 square-pixel panorama")
        require(report, projection.get("projection") == "equirectangular", "Missing full-sphere ERP tag")
        require(report, stereo.get("type") == "2D", "Missing mono st3d tag")
        require(report, all(projection.get(key, 0) == 0 for key in ("yaw", "pitch", "roll")),
                "Unexpected initial heading")
        require(report, not any(s.get("rotation", 0) for s in side), "Unexpected display rotation")
    if a:
        lang = a.get("tags", {}).get("language")
        duration_a = int(a["duration_ts"]) * Fraction(a["time_base"])
        report["audio"] = {k: a.get(k) for k in (
            "codec_name", "profile", "sample_rate", "channels", "channel_layout",
            "bit_rate", "time_base", "start_pts", "duration_ts")}
        report["audio"].update(language=lang, duration_s=float(duration_a),
                               duration_delta_samples=round(float((duration_a - target)*HZ), 4))
        require(report, a["codec_name"] == "aac" and int(a["sample_rate"]) == HZ and lang == "eng",
                "Expected a 48 kHz English AAC track")
        require(report, args.flat or (a["channels"] == 2 and a.get("channel_layout") == "stereo"),
                "Expected stereo audio")
        require(report, a.get("start_pts") == 0 and abs(duration_a-target) <= Fraction(1, 1000),
                "Audio start differs or duration off by >1 ms")
    return v, a, expect


def peak(packets, span):
    """Maximum over all [DTS, DTS + span) intervals in stream ticks."""
    i, nbytes, maximum, start = 0, 0, 0, 0
    for p in packets:
        nbytes += int(p["size"])
        while p["dts"] - packets[i]["dts"] >= span:
            nbytes -= int(packets[i]["size"])
            i += 1
        if nbytes > maximum:
            maximum, start = nbytes, packets[i]["dts"]
    return maximum*8e-6, start


def packets(report, info, stream, fps):
    is_video = stream["codec_type"] == "video"
    kind = "video" if is_video else "audio"
    seq = [p for p in info["packets"] if p["stream_index"] == stream["index"]]
    tick = Fraction(stream["time_base"])
    gaps = sum(p["dts"] + p["duration"] != q["dts"] for p, q in zip(seq, seq[1:]))
    invalid = sum(p["duration"] <= 0 or "C" in p["flags"] for p in seq)
    data = report[kind]["packets"] = dict(count=len(seq), dts_breaks=gaps, invalid=invalid)
    require(report, not gaps and not invalid, f"{kind} packet discontinuities or corrupt flags")
    if not is_video:
        pts_breaks = sum(p["pts"]+p["duration"] != q["pts"] for p, q in zip(seq, seq[1:]))
        data.update(pts_breaks=pts_breaks, first_pts=seq[0]["pts"],
                    last_end_pts=seq[-1]["pts"]+seq[-1]["duration"])
        require(report, not pts_breaks, "Audio PTS breaks")
        return
    # B-frames are coded out of display order. Check exact rational PTS, never rounded seconds.
    grid = tick * fps
    display = sorted(seq, key=lambda p:p["pts"])
    bad = [i for i, p in enumerate(display) if p["pts"]*grid.numerator != i*grid.denominator]
    bad_dur = sum(p["duration"]*grid.numerator != grid.denominator for p in seq)
    present = {p["pts"]*grid.numerator for p in seq}
    dup = len(seq) - len(present)
    target = report["target"]
    absent = [i for i in range(target["frames"]) if i*grid.denominator not in present]
    # Check the selected output timeline at the source cadence, including inserts.
    anchors = sum(i*target["multiplier"]*grid.denominator in present
                  for i in range(target["native_frames"]))
    data.update(off_grid_count=len(bad), first_off_grid_indexes=bad[:12],
                native_timestamps_matched=anchors, duplicate_pts=dup, missing_pts=len(absent),
                first_missing_indexes=absent[:12], wrong_durations=bad_dur)
    require(report, len(seq) == target["frames"] and not (bad or dup or absent or bad_dur),
            "Video PTS grid or durations differ from the target")
    one, start = peak(seq, 1/tick)
    two, _ = peak(seq, 2/tick)
    limit = 50 if fps > 30 else 100
    data.update(mean_mbps=round(8e-6*sum(int(p["size"]) for p in seq)/report["video"]["duration_s"], 4),
                peak_1s_mbps=round(one, 4), peak_1s_dts_s=round(float(start*tick), 6),
                peak_2s_mbps=round(two/2, 4), keyframes=sum("K" in p["flags"] for p in seq))
    require(report, one <= limit, "1 s video peak exceeds %d Mbit/s guidance" % limit, True)


def offset(x, ref, full=False):
    """Normalized correlation of a mono waveform pair, searching +/-200 ms."""
    margin = min(HZ//5, len(x)//4)
    length = len(x)-2*margin
    if not full:
        length = min(HZ//4, length)
    start = (len(x)-length)//2
    a = x[start-margin:start+length+margin]
    b = ref[start:start+length]
    b = b - b.mean()
    energy = np.sum(b*b)
    if length < 512 or energy < length*16:
        return None
    size = 1 << (len(a)+length-2).bit_length()
    score = np.fft.irfft(np.fft.rfft(a, size) * np.fft.rfft(b[::-1], size), size)[length-1:len(a)]
    cs = np.cumsum(np.r_[0., a])
    sq = np.cumsum(np.r_[0., a*a])
    power = sq[length:] - sq[:-length] - (cs[length:]-cs[:-length])**2/length
    score /= np.sqrt(energy*np.maximum(power, 1.))
    i = int(np.argmax(score))
    return i-margin, float(score[i])


def dialogue_band(signal):
    """180–4500 Hz of the center mix. Includes any music or FX within this band."""
    n = 1 << (len(signal)-1).bit_length()
    spectrum = np.fft.rfft(signal, n)
    spectrum[:round(180*n/HZ)] = 0.
    spectrum[round(4500*n/HZ):] = 0.
    return np.fft.irfft(spectrum, n)[:len(signal)]


def dialogue_checks(report, sections):
    checks = []
    for index, (start, end, data) in sections.items():
        if not data:
            continue
        x, ref = (dialogue_band(np.concatenate(chunks)) for chunks in zip(*data))
        result = offset(x, ref, full=True)
        lag, confidence = result if result else (None, 0.)
        aligned = np.sum(x*ref)/np.sqrt(max(1., np.sum(x*x)*np.sum(ref*ref)))
        checks.append(dict(line=index, first_frame=start, end_exclusive=end,
                           lag_samples=lag, confidence=round(confidence, 6),
                           zero_lag_correlation=round(float(aligned), 6)))
    report["audio"]["dialogue"] = dict(
        scope="Caption intervals, L+R 180–4500 Hz, including overlapping music and FX",
        checked=len(checks), windows=checks)
    failed = [v["line"] for v in checks if v["lag_samples"] is None
              or abs(v["lag_samples"]) > 24 or v["zero_lag_correlation"] < .94]
    require(report, not failed and len(sections) == len(checks),
            f"Missing audio or timing mismatch during caption ranges {failed}")


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def inserted_audio(report, args, chunks, first):
    """Check the gap and both joins locally. A global correlation can hide a brief leak."""
    if not chunks:
        return
    decoded, reference = (np.concatenate(parts) for parts in zip(*chunks))
    left = INSERT_FIRST*SAMPLES - first
    right = INSERT_END*SAMPLES - first
    lo, hi = max(0, left), min(len(decoded), right)
    result = report["audio"]["insert"] = {}
    if hi > lo:
        pcm = reference[lo:hi]
        result.update(reference_samples=len(pcm), reference_peak=int(np.abs(pcm).max()))
        require(report, not np.any(pcm), "Comparison WAV is not silent across the insert")
        # AAC-LC transforms overlap block boundaries. Allow limited ringing
        # in the first and last block, with a tighter test for the core.
        a, b = max(lo, left+1024), min(hi, right-1024)
        if a > lo or b < hi:
            tails = np.concatenate((decoded[lo:min(hi, a)], decoded[max(lo, b):hi]))
            tail_peak, tail_rms = int(np.abs(tails).max()), rms(tails)
            result.update(aac_edge_samples=len(tails), aac_edge_peak=tail_peak,
                          aac_edge_rms_pcm16=round(tail_rms, 5))
            require(report, tail_peak <= 768 and tail_rms <= 97.,
                    "Excess audio at an edge of the inserted pause")
        if b > a:
            quiet = decoded[a:b]
            peak = int(np.abs(quiet).max())
            noise = rms(quiet)
            result.update(guard_samples=1024, checked_samples=len(quiet),
                          aac_peak=peak, aac_rms_pcm16=round(noise, 5))
            require(report, peak <= 32 and noise <= 2., "Non-silent audio inside the inserted pause")
    # A short clip can include only one join. Check just the material covered.
    original = WORK/"sound.wav"
    default_reference = args.reference.resolve() == (WORK/"sound_insert.wav").resolve()
    for name, cut, direction in (("before", left, -1), ("after", right, 1)):
        if not 0 <= cut <= len(decoded):
            continue
        if direction < 0:
            a, b = max(0, cut-HZ), cut
        else:
            a, b = cut, min(cut+HZ, len(decoded))
        if b-a < HZ//10:
            continue
        actual, expected = decoded[a:b], reference[a:b]
        timing = offset(actual.mean(axis=1), expected.mean(axis=1), full=True)
        lag, score = timing or (None, 0.)
        match = float(np.sum(actual*expected)/np.sqrt(max(1., np.sum(actual*actual)*np.sum(expected*expected))))
        check = result[name] = dict(samples=b-a, lag_samples=lag, confidence=round(score, 6),
                                    zero_lag_correlation=round(match, 6))
        require(report, timing is not None and abs(lag) <= 24 and match >= .94,
                f"AAC timing or waveform mismatch {name} the inserted pause")
        if default_reference:
            # Independently verify that the new reference resumes at the right
            # sample of the original downmix and only fades the adjoining 5 ms.
            with wave.open(str(original), "rb") as src:
                src.setpos(first+a-(EXTRA*SAMPLES if direction > 0 else 0))
                base = np.frombuffer(src.readframes(b-a), "<i2").reshape(-1, 2).astype(float)
            if direction < 0:
                expected, base = expected[::-1], base[::-1]
            residual = rms(expected[FADE:]-base[FADE:])
            fade_in = .5-.5*np.cos(np.linspace(0., np.pi, FADE))
            ideal = np.rint(base[:FADE] * fade_in[:, None])
            maximum = int(np.max(np.abs(expected[:FADE]-ideal)))
            near = rms(expected[:FADE//5])/max(1., rms(base[:FADE//5]))
            far = rms(expected[FADE*4//5:FADE])/max(1., rms(base[FADE*4//5:FADE]))
            check.update(source_residual_rms_pcm16=round(residual, 5), fade_max_error_pcm16=maximum,
                         inner_1ms_gain=round(near, 5), outer_1ms_gain=round(far, 5))
            require(report, residual <= 2., f"Source samples differ {name} the 5 ms transition")
            require(report, maximum <= 1, f"Expected 240-sample cosine fade {name} the pause")


def audio(report, args):
    expected = args.frames*SAMPLES
    decoded = compared = clipped = peak_pcm = 0
    energy = np.zeros((3, 2))
    lags, scores, mismatches = [], [], []
    cues = WORK / "score.json"
    sections = {}
    start_sample = args.start_frame*SAMPLES
    splice_start = max(start_sample, INSERT_FIRST*SAMPLES-HZ)
    splice_end = min(start_sample+expected, INSERT_END*SAMPLES+HZ)
    joins = []
    if cues.exists():
        captions = json.loads(cues.read_text(encoding="utf-8"))["captions"]
        for i, (start, end, _) in enumerate(captions, 1):
            if args.insert:
                start += EXTRA if start >= INSERT_FIRST else 0
                end += EXTRA if end > INSERT_FIRST else 0
            if args.start_frame <= start < end <= args.start_frame + args.frames:
                sections[i] = (start, end, [])
    if args.frames == NATIVE + (EXTRA if args.insert else 0) and args.start_frame == 0:
        require(report, len(sections) == 15, "Expected 15 dialogue cues in work/score.json")
    params = ["-threads", "2", "-i", str(args.file), "-map", "0:a:0", "-ac", "2",
              "-ar", str(HZ), "-c:a", "pcm_s16le", "-f", "s16le"]
    with wave.open(str(args.reference), "rb") as source, decode(params) as pipe:
        if (source.getframerate(), source.getnchannels(), source.getsampwidth()) != (HZ, 2, 2):
            raise ValueError("Expected 48 kHz stereo PCM16 comparison WAV")
        source.setpos(start_sample)
        while True:
            b = pipe.read(2*HZ*4)
            if not b:
                break
            output = np.frombuffer(b, "<i2").reshape(-1, 2).astype(np.float64)
            decoded += len(output)
            peak_pcm = max(peak_pcm, int(np.max(np.abs(output))))
            clipped += int(np.count_nonzero(np.abs(output) >= 32767))
            ref = np.frombuffer(source.readframes(min(len(output), expected-compared)),
                                "<i2").reshape(-1, 2).astype(np.float64)
            if not len(ref):
                continue
            x = output[:len(ref)]
            # Per-channel normalized waveform similarity on every overlapping sample.
            sx, sr, cross = (np.einsum("ij,ij->j", a, b) for a, b in ((x,x), (ref,ref), (x,ref)))
            energy += (sx, sr, cross)
            mono, original = x.mean(axis=1), ref.mean(axis=1)
            cursor = start_sample+compared
            if args.insert:
                lo, hi = max(0, splice_start-cursor), min(len(x), splice_end-cursor)
                if hi > lo:
                    joins.append((x[lo:hi].copy(), ref[lo:hi].copy()))
            for start, end, chunks in sections.values():
                lo, hi = max(0, start*SAMPLES-cursor), min(len(x), end*SAMPLES-cursor)
                if lo < hi:
                    chunks.append((mono[lo:hi].copy(), original[lo:hi].copy()))
            here = offset(mono, original)
            if here:
                lag, score = here
                lags.append(lag)
                scores.append(score)
                if (abs(lag) > 24 and score > .85) or score < .80:
                    mismatches.append([round(compared/HZ, 4), lag, round(score, 5)])
            compared += len(ref)
    similarity = energy[2]/np.sqrt(np.maximum(1., energy[0]*energy[1]))
    report["audio"].update(decoded_samples_per_channel=decoded, padding_samples=decoded-expected,
        compared_samples_per_channel=compared, pcm16_abs_peak=peak_pcm, full_scale_samples=clipped,
        reference=args.reference.name, zero_lag_correlation_LR=[round(float(v), 7) for v in similarity],
        offset_test=dict(windows=len(lags), interval_s=2, positive_means="output late",
                         lag_samples=stats(lags), confidence=stats(scores),
                         anomalies_s_lag_score=mismatches[:20]))
    # MP4 edit lists may shorten the last packet. A raw AAC decoder may still emit its padding.
    require(report, expected-48 <= decoded <= expected+1023 and compared >= expected-48,
            "Unexpected PCM extent or short reference")
    if args.insert:
        inserted_audio(report, args, joins, splice_start)
    silence_only = (args.insert and args.start_frame >= INSERT_FIRST
                    and args.start_frame + args.frames <= INSERT_END)
    if not silence_only:
        # In a short insert-only excerpt with audible tails, two-second
        # windows may all be centered in silence. Use local join tests too.
        local = report["audio"].get("insert", {})
        have_lag = bool(lags or "before" in local or "after" in local)
        require(report, min(similarity) >= .97 and have_lag and not mismatches,
                "Audio differs from reference, is silent or has a timing error")
    dialogue_checks(report, sections)


def seam(plane):
    # Compare the wrap to other one-pixel steps in 16 native columns on each side.
    # Opposite edges are neighbors on the sphere, not the same pixel.
    d = np.abs(np.diff(plane.astype(np.int16), axis=1))
    middle = plane.shape[1]//2-1
    boundary = d[:, middle]
    nearby = (d.sum(axis=1) - boundary)/(d.shape[1]-1)
    odd = boundary > 4*nearby+12
    # A seam can be confined to one latitude. Check 3-degree windows as well as
    # global averages so that sky-only or near-horizon artifacts are not hidden.
    k = max(4, round(len(plane)/60))
    sums = np.empty(len(odd)+1, np.int32)
    sums[0] = 0
    np.cumsum(odd, out=sums[1:])
    count = sums[k:]-sums[:-k]
    row = int(np.argmax(count))
    return boundary.mean(), nearby.mean(), odd.mean(), count[row]/k, row


def edge_pack(rows, small):
    """Pack both native edge strips alongside the overview without resampling."""
    blocks = math.ceil(rows/H)
    graph = (f"[0:v:0]split=3[base][l][r];[l]crop={EDGE}:ih:0:0[left];"
             f"[r]crop={EDGE}:ih:iw-{EDGE}:0[right];[base]{small}[overview];"
             f"[right][left]hstack,setsar=1,pad=iw:{blocks*H}:0:0")
    if blocks == 1:
        graph += "[edges];[overview][edges]hstack[out]"
    else:
        graph += f",split={blocks}" + "".join(f"[s{i}]" for i in range(blocks)) + ";"
        graph += "".join(f"[s{i}]crop=iw:{H}:0:{i*H}[e{i}];" for i in range(blocks))
        graph += "[overview]" + "".join(f"[e{i}]" for i in range(blocks))
        graph += f"hstack=inputs={blocks+1}[out]"
    return graph, W+blocks*2*EDGE


def native_strip(plane, rows, factor):
    """Undo horizontal packing of full-resolution Y or half-resolution UV."""
    n = 2*EDGE//factor
    packed = plane[:, W//factor:].reshape(H//factor, -1, n)
    return packed.transpose(1,0,2).reshape(-1, n)[:rows//factor]


def video(report, args, fps):
    small = f"scale={W}:{H}:flags=fast_bilinear,setsar=1"
    rows = report["video"]["height"]
    if args.flat:
        graph, width = f"[0:v:0]{small}[out]", W
    else:
        graph, width = edge_pack(rows, small)
    cmd = ["-threads", str(args.threads), "-hwaccel", "none", "-noautorotate", "-i", str(args.file),
           "-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[out]",
           "-fps_mode", "passthrough", "-c:v", "rawvideo", "-threads:v", "1",
           "-pix_fmt", "yuv420p", "-f", "rawvideo"]
    seam_stats, black, exact, motion, luma = [], [], [], [], []
    prev = prev_y = None
    n = width*H
    with decode(cmd) as pipe:
        while True:
            buf = pipe.read(n*3//2)
            if not buf:
                break
            if len(buf) != n*3//2:
                raise ValueError("Incomplete decoded video frame")
            y = np.frombuffer(buf, np.uint8, n).reshape(H, width)
            frame = y[:, :W]
            # Do not classify dark sky with visible stars or Earth as a solid black flash.
            black.append(np.count_nonzero(frame > 20) < frame.size*.002 and frame.max() < 40)
            exact.append(prev is not None and prev == buf)
            luma.append(frame.mean())
            motion.append(np.abs(np.subtract(frame, prev_y, dtype=np.int16)).mean() if prev is not None else 0.)
            if not args.flat:
                uv = np.frombuffer(buf, np.uint8, offset=n).reshape(2, H//2, width//2)
                seam_stats.append([seam(native_strip(plane, rows, factor)) for plane, factor in
                                   ((y,1), (uv[0],2), (uv[1],2))])
            prev, prev_y = buf, frame
    count = len(black)
    if not count:
        raise ValueError("No decoded video frames")
    still = np.array(motion) < .10
    still[0] = False
    pauses = runs(still, math.ceil(float(fps)*.5), back=1)
    repeated = runs(exact, back=1)
    freezes = runs(exact, math.ceil(float(fps)*.25), back=1)
    report["visual"] = dict(decoded_frames=count, overview_size=[W, H], luma=stats(luma),
        frame_delta_luma_MAD=stats(motion[1:]), black_count=sum(map(int, black)),
        black_ranges=runs(black)[:40], identical_to_previous_count=sum(exact),
        identical_ranges=repeated[:40], freeze_ranges_250ms=freezes[:40],
        low_motion_ranges_500ms=pauses[:40])
    require(report, count == report["target"]["frames"], "Decoded video frame count mismatch")
    require(report, not any(black), "Black frame candidates detected")
    require(report, not freezes, "Identical sampled frames held for at least 250 ms")
    require(report, not repeated or freezes, "Short repeated frames to inspect", True)
    require(report, not pauses or freezes, "Very low motion to inspect", True)
    if args.insert:
        mult = report["target"]["multiplier"]
        first = max(0, (INSERT_FIRST-args.start_frame)*mult)
        end = min(count, (INSERT_END-args.start_frame)*mult)
        if first < end:
            report["visual"]["insert"] = dict(
                first_encoded_index=first, end_exclusive=end, frames=end-first,
                luma=stats(luma[first:end]), frame_delta_luma_MAD=stats(motion[max(1, first):end]),
                identical_to_previous_count=sum(exact[first:end]))
    if args.flat:
        return
    values = np.asarray(seam_stats)
    summary = report["seam"] = dict(native_columns_per_side=EDGE, sampled_rows=rows,
        chroma_rows=rows//2, frames=count, luma_pixel_pairs=count*rows,
        units="8-bit absolute differences, all native rows, no edge resizing")
    for i, name in enumerate(("Y", "Cb", "Cr")):
        boundary, nearby, outliers, local, locations = values[:, i, :].T
        # Independent blocks across the coding seam can increase small residuals.
        # Flag a *large* excess covering a substantial fraction of sampled rows.
        global_seam = (boundary > 4*nearby + 5) & (outliers > .15)
        suspect = global_seam | (local >= .80)
        persistent = runs(suspect, max(3, math.ceil(float(fps)*.15)))
        bad = runs(global_seam, max(3, math.ceil(float(fps)*.25)))
        scaled = 1 if i==0 else 2
        worst = int(np.argmax(local))
        summary[name] = dict(wrap_MAD=stats(boundary), nearby_MAD=stats(nearby),
                             worst_frame=int(np.argmax(boundary)), suspect_count=int(suspect.sum()),
                             max_3deg_anomalous_fraction=round(float(local[worst]), 4),
                             worst_band_frame=worst, worst_band_start_y=int(locations[worst])*scaled,
                             suspect_ranges=runs(suspect)[:25], persistent_ranges=persistent[:25])
        require(report, not bad, f"Large persistent {name} wrap discontinuities")
        require(report, not persistent or bad, f"Inspect localized {name} seam candidates", True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--flat", action="store_true", help="Allow flat video and downmix multichannel audio")
    ap.add_argument("--insert", action="store_true",
                    help="Check the 4977-frame version with a silent 96-frame insert after frame 1952")
    ap.add_argument("--frames", type=int, help="Expected count at 24000/1001 fps (default 4881 or 4977)")
    ap.add_argument("--start-frame", type=int, default=0, help="Offset in comparison WAV, in native frames")
    ap.add_argument("--reference", type=Path,
                    help="PCM16 stereo 48k WAV (default work/sound_master.wav or work/sound_insert.wav)")
    ap.add_argument("--threads", type=int, default=min(6, os.cpu_count() or 4))
    args = ap.parse_args()
    if args.frames is None:
        args.frames = NATIVE + (EXTRA if args.insert else 0)
    if args.reference is None:
        args.reference = WORK/("sound_insert.wav" if args.insert else "sound_master.wav")
        if not args.insert and not args.reference.exists():
            args.reference = WORK/"sound.wav"
    if args.frames <= 0 or args.start_frame < 0 or args.threads < 1:
        ap.error("Invalid frame range or thread count")
    args.file = args.file.resolve()
    QA_DIR.mkdir(parents=True, exist_ok=True)
    dest = QA_DIR / (args.file.stem + ".json")
    if dest.resolve() in (args.file, args.reference.resolve()):
        ap.error("Report would overwrite an input")
    t0 = time.monotonic()
    report = dict(file=str(args.file), mode="flat" if args.flat else "360 mono",
                  timeline="insert" if args.insert else "original",
                  scope="Stream timing, audio waveform and sampled frame QC. No headset or scene-match test.",
                  errors=[], warnings=[])
    try:
        info = probe(args.file)
        v, a, fps = check_streams(report, info, args)
        stages = [("video packets", packets, (info, v, fps))]
        if a:
            stages += [("audio packets", packets, (info, a, fps)), ("audio decode", audio, (args,))]
        stages += [("video decode", video, (args, fps))]
        for name, fn, params in stages:
            try:
                fn(report, *params)
            except Exception as exc:
                report["errors"].append(f"{name}: {type(exc).__name__} {exc}")
    except Exception as exc:
        report["errors"].append(f"probe: {type(exc).__name__} {exc}")
    report.update(ok=not report["errors"], elapsed_s=round(time.monotonic()-t0, 3), report=str(dest))
    text = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=QA_DIR, delete=False) as tmp:
        tmp.write(text + "\n")
    os.replace(tmp.name, dest)
    print(text)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
