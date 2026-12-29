"""Single 48 kHz English master from the supplied movie. No pauses or inserted samples.

Run python3 src/audio_edits.py --check-only to verify the existing master and
the unshifted Chinese cues. The old SRT filename is a release-level alias.
"""
import argparse
from pathlib import Path
import wave

import numpy as np
from theater.audit_clock import NATIVE, SPF, ROOT, RIDGE, load

RATE = 48000
TOTAL = NATIVE * SPF
MASTER = ROOT / 'work/sound_master.wav'


def source():
    with wave.open(str(ROOT/'work/sound.wav'),'rb') as wav:
        assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())==(RATE,2,2)
        raw = wav.readframes(TOTAL)
    audio = np.frombuffer(raw,'<i2').reshape(TOTAL,2).copy()
    # Keep the same 60 ms end fade as the original programme master.
    n = round(.06*RATE)
    weight = .5+.5*np.cos(np.pi*np.linspace(0.,1.,n))
    audio[-n:] = np.rint(audio[-n:]*weight[:,None]).astype('<i2')
    return audio


def check_subtitles(path):
    def stamp(f):
        ms=round(f*1001/24)
        return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    cues=load('work/score.json')['captions']
    assert len(cues)==15
    lines=[f'{i}\n{stamp(s)} --> {stamp(e)}\n{text}' for i,(s,e,text) in enumerate(cues,1)]
    assert path.read_text(encoding='utf-8-sig').strip().split('\n\n')==lines


def check_master(audio, path):
    with wave.open(str(path),'rb') as wav:
        assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth(),wav.getnframes())==(RATE,2,2,TOTAL)
        actual = np.frombuffer(wav.readframes(TOTAL),'<i2').reshape(TOTAL,2)
        assert np.array_equal(actual,audio)
    part = actual[RIDGE.start*SPF:RIDGE.stop*SPF].reshape(len(RIDGE),SPF,2)
    assert np.all(np.any(part,axis=1))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only',action='store_true')
    opts=parser.parse_args()
    check_subtitles(ROOT/'delivery/FirstFlight.zh-Hans.srt')
    audio=source()
    if not opts.check_only:
        stage = MASTER.with_suffix('.writing')
        try:
            with wave.open(str(stage),'wb') as out:
                out.setparams((2,2,RATE,0,'NONE','not compressed'))
                out.writeframes(audio.tobytes())
            check_master(audio,stage)
            stage.replace(MASTER)
        finally:
            stage.unlink(missing_ok=True)
    check_master(audio,MASTER)
    print(f'PASS. {NATIVE} frames, {TOTAL} stereo samples at 48 kHz, {TOTAL/RATE:.6f} s, 15 Chinese cues.')


if __name__=='__main__':
    main()
