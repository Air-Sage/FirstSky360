#!/bin/bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export NODE_PATH="${NODE_PATH:-$HOME/projects/icg-studio-vr/node_modules}"
export PATH="/opt/homebrew/bin:$HOME/Library/Android/sdk/platform-tools:$PATH"
export PY="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
d='../../../delivery/.cloud05'
review="$d/FirstFlight_05_Review.html"
test -s work/v05/release-audit.json
test -s work/quad04/white.mp4
if [[ -e "$d/FirstFlight_05_8K_360.patch.json" ]]; then mv -n "$d/FirstFlight_05_8K_360.patch.json" work/v05/; fi
python3 -Bu src/v2/wrappers05.py
if [[ ! -s "$review" ]]; then
 test -s work/preview.mp4
 python3 -Bu src/theater/build.py --reserve-mib 1850 --studio work/reel/route-sound.mp4 --preview work/preview.mp4 --output "$review" --poster-frame 4750 --score work/score04.json
 chmod 644 "$review"
fi
node src/theater/check04.cjs "$review" >work/theater/final_web.log 2>&1
tail -10 work/theater/final_web.log
python3 -Bu src/theater/verify04.py >work/theater/complete_check.log 2>&1
tail -2 work/theater/complete_check.log
export SNAPSHOTS=0
node src/theater/check.cjs "$review" >work/theater/longcheck_final.log 2>&1
tail -n2 work/theater/longcheck_final.log
node src/theater/studio_check.cjs "$review" >work/theater/longstudio_final.log 2>&1
tail -n3 work/theater/longstudio_final.log
