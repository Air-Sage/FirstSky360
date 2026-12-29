"""Check the two moving-camera controls without compiling the Metal renderer."""
import json
from pathlib import Path

import numpy as np

from releases import checkpath, matches, require, sha


def verify():
    folder = Path('film/work/cloud05/stage/work/cloud/time')
    report = json.loads(checkpath(folder / 'qa.json').read_text())
    samples = matches('sky-05', ['.npz'])
    require(len(samples) == 6, 'Incomplete control sample index')
    for e in samples:
        path = checkpath(e['path'])
        require(path.is_file(), '请先运行 python3 tools/releases.py restore sky-05 .npz')
        require(path.stat().st_size == e['bytes'] and sha(path) == e['sha256'], path)
    windows = report['results']
    require([(r['first'], r['count']) for r in windows] == [(3160, 9), (9266, 5)], 'Unexpected samples')
    for window in windows:
        start, n = window['first'], window['count']
        x0, y0, x1, y1 = window['roi']
        require(0 <= x0 < x1 <= 1440 and 0 <= y0 < y1 <= 810, 'Invalid crop')
        def load(kind):
            p = checkpath(folder / f'{kind}-{start}-{n}.npz')
            require(str(p) in {e['path'] for e in samples}, p)
            with np.load(p, allow_pickle=False) as data:
                frames = data['frames']
                require(frames.shape == (n, 810, 1440), p)
                return frames[:, y0:y1, x0:x1].astype('f')
        reference = load('reference')
        scores = {}
        for key in ('before', 'after'):
            error = load(key) - reference
            change = np.diff(error, axis=0)
            scores[key] = {
                'temporal_rms': float(np.sqrt(np.mean(change**2))),
                'spatial_rms': float(np.sqrt(np.mean(error**2))),
            }
            measured = window['measure'][key]
            for metric, value in scores[key].items():
                require(np.isclose(value, measured[metric], atol=1e-5), metric)
            pairs = np.mean(np.abs(change), axis=(1, 2))
            require(np.allclose(pairs, measured['temporal_mean_abs_by_pair'], atol=1e-4), key)
        print(f'原片帧 {start / 2:g} 至 {(start + n - 1) / 2:g}，共 {n} 张高帧率画面')
        for metric, label in [('temporal_rms', '相邻帧误差变化'), ('spatial_rms', '画面误差')]:
            a, b = scores['before'][metric], scores['after'][metric]
            require(0 <= b < a, metric)
            print(f'  {label}  {a:.4f} → {b:.4f}，降低 {(1 - b/a)*100:.1f}%')


if __name__ == '__main__':
    try:
        verify()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
