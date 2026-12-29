"""Decoded-film checks for version 06. Run from film/work/hand06/stage."""
import json
import sys
from pathlib import Path as P
from produce import dest, history, name, sha

cloud = P('../../cloud05/stage/work/cloud')
qa = P('work/qa')
styles = {'standard': (24, False), 'smooth': (48, False), 'flat': (24, True), 'flat48': (48, True)}


def read(path):
    return json.loads(path.read_text())


def movie(hz, flat=False):
    if not flat:
        return dest / name(hz)
    suffix = '48fps_' if hz == 48 else ''
    return dest / ('FirstFlight_06_PICO_Preview_' + suffix + '1080p.mp4')


def ready(hz):
    meta = read(history(hz))
    assert meta['passed'] and meta['sha256'] == sha(movie(hz))
    assert meta['frame_count'] == 4881 * (hz // 24)
    return meta


def sky(style, reference=False):
    # Reuse the same high-sample image, eye direction and unmodified crop.
    # No image registration or contrast normalisation against the new result.
    from cloud_check import view, stats, decode, stamped
    hz, flat = styles[style]
    exact = cloud / 'exact'
    sample = read(exact / 'match.json')
    assert sample['frame'] == 1582
    truth = stamped(exact / 'fine/3164.png')
    baseline = read(cloud / ('decode%d.json' % hz))['measure']
    row = baseline['focus'][int(flat)]
    path = movie(hz, flat)
    if reference:
        candidate = path.parent.parent / '.cloud05'
        if not (candidate / '.cloud-build').exists():
            candidate = path.parent.parent / '05_翻身掠地'
        path = candidate / path.name.replace('_06_', '_05_')
    expected = baseline['preview' if flat else 'sha']
    assert row['frame'] == 1582 and path.is_file()
    lens = 'scale=1440:810:flags=lanczos' if flat else view(3164)
    image = decode(path, 1582 * (hz // 24), 1000 * hz, lens)
    actual = stats(image, truth, sample['roi'])
    if reference:
        assert sha(path) == expected and actual == row['after'], (actual, row)
        print(style, 'reproduced 05 measurement', actual, flush=True)
        return
    digest = sha(path)
    score = actual['band_rms']
    ratio = score / row['before']['band_rms']
    result = dict(source=path.name, sha256=digest, frame=1582, style=style, crop=sample['roi'],
                  original05=row['before'], repaired05=row['after'], current06=actual,
                  reduction_percent=round(100 * (1 - ratio), 3))
    print(style, result, flush=True)
    assert ratio < .5, 'Cloud banding near the hand has regressed'
    (qa / ('sky-' + style + '.json')).write_text(json.dumps(result, indent=2))


def check_captions(hz):
    import verify_captions05 as captions
    ready(hz)
    for key, (rate, flat) in styles.items():
        if hz != rate:
            continue
        path = movie(hz, flat)
        captions.test(key, path)
        data = read(P('work/v05') / ('captions_' + key + '.json'))
        assert len(data['cues']) == 15 and data['total_frames'] == 887
        assert data['source'] == path.name
        sky(key)


def earth(hz):
    """Measure the last turn from the encoded Earth limb at every exposure."""
    import earth05
    meta = ready(hz)
    style = 'smooth' if hz == 48 else 'standard'
    earth05.run(style, movie(hz))
    path = P('work/v05') / ('earth-' + style + '.json')
    check = read(path)
    obs = check['observations']
    assert len(obs) == 162 * (hz // 24)
    assert all(row[0] == 4719 + i * 24 / hz for i, row in enumerate(obs))
    assert max(abs(row[3]) for row in obs) < 1.5
    assert abs(obs[-1][2] - 180) < .5 and obs[-1][9] < .3
    check['sha256'] = meta['sha256']
    path.write_text(json.dumps(check, indent=1))


def timing():
    import paircheck05 as pairs
    import flow05 as flow
    native = ready(24)
    smooth = ready(48)
    assert native['aac_sha256'] == smooth['aac_sha256']
    root = P('work/hfr')
    root.mkdir(exist_ok=True)
    a, b = movie(24), movie(48)
    pairs.main(a, b, 0, 4881, 'entire')
    result = read(root / 'entire-comparison.json')
    assert result['samples'] == 4881 and result['timing_exceptions'] < 10
    assert result['nonzero'] >= 9752
    scores = {}
    tests = [(1272, 'leap'), (1392, 'long'), (1878, 'fall'), (3318, 'launch'),
             (3965, 'spray'), (4120, 'walls'), (4310, 'turn'), (4540, 'arch'),
             (4700, 'orbit'), (4768, 'bank'), (4828, 'thrust')]
    for t, key in tests:
        flow.test(a, t, b, t, 48, key)
        data = read(root / (key + '.flow.json'))['same_features']
        scores[key] = data
        assert .45 < data['ratio_median'] < .55, key
    result['motion'] = scores
    result['source_sha256'] = [native['sha256'], smooth['sha256']]
    (qa / 'timing06.json').write_text(json.dumps(result, indent=2))
    print('Paired', result['samples'], 'frames and checked motion in', len(scores), 'intervals.')


if __name__ == '__main__':
    if sys.argv[1:] == ['baseline']:
        for key in styles:
            sky(key, True)
    elif sys.argv[1:] == ['timing']:
        timing()
    elif sys.argv[1:] in (['earth', '24'], ['earth', '48']):
        earth(int(sys.argv[2]))
    elif sys.argv[1:] in (['24'], ['48']):
        check_captions(int(sys.argv[1]))
        earth(int(sys.argv[1]))
    else:
        raise SystemExit('Choose baseline, timing, 24, 48, earth 24 or earth 48')
