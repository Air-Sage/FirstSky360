"""Read-only production timing checks shared by the HTML, HEVC and delivery audits."""
from pathlib import Path
from fractions import Fraction
import json

ROOT = Path(__file__).resolve().parents[2]
RATE = Fraction(24000, 1001)
SPF = 2002
NATIVE, STUDY = 4881, 5313
RIDGE = range(1929, 2047)
RESUME = (3542, 3793, 4050, 4590, 4719)
EXTRA = (86, 87, 86, 86, 87)


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def timeline():
    """Make the complete study-to-original frame map independently of the JS player."""
    groups = load('work/score.json')['groups']
    track = load('work/track_speed.json')
    stages = track['stages']
    assert len(groups) == 46 and len(stages) == 31
    for items in (groups, stages):
        assert [n for item in items for n in range(item['f'],item['e'])] == list(range(NATIVE))
        assert all(item['f'] < item['e'] for item in items)
    assert (groups[19]['f'], groups[19]['e']) == (RIDGE.start, RIDGE.stop)
    assert {1264,1321,1378,1470,1952,1958,1977,2016,2107,2232,2305,2355}.issubset({t['f'] for t in stages})
    assert tuple(b['f'] for a,b in zip(stages,stages[1:]) if a['scene']!=b['scene']) == RESUME
    assert len(track['speed']) == NATIVE
    reel = load('work/reel/edits.json')
    holds = reel['holds']
    assert len(holds) == 5 and reel['frames'] == STUDY and reel['samples'] == STUDY*SPF
    assert Fraction(reel['rate']) == RATE
    source, table = 0, []
    for resume, length, h in zip(RESUME, EXTRA, holds):
        assert h['source_hold'] == resume-1 and h['source_resume'] == resume
        assert h['frames'] == length
        assert h['stretch_start'] < resume-1 < resume < h['stretch_end']
        table.extend(range(source,resume))
        assert h['from_frame'] == len(table)
        table.extend([resume-1] * length)
        assert h['through_frame'] == len(table)-1
        source = resume
    table.extend(range(source,NATIVE))
    assert len(table) == STUDY and table[:RESUME[0]] == list(range(RESUME[0]))
    return table, holds


if __name__ == '__main__':
    clock, edits = timeline()
    print(f'PASS. {NATIVE} frames, {len(clock)} with {len(edits)} geographic studies. '
          f'31 stages and 46 shots including an uninterrupted {len(RIDGE)}-frame ridge shot.')
