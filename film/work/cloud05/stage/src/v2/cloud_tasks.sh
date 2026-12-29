#!/bin/bash
# Run from this 05 cloud stage. Only the explicit publish step touches
# the established film folder. Files are independently decodable.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/bin:$HOME/Library/Android/sdk/platform-tools:$PATH"
export NODE_PATH="${NODE_PATH:-$HOME/projects/icg-studio-vr/node_modules}"
export PY="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
d=../../../delivery/.cloud05
v=src/v2
test -s "$v/cloud_render.py"
test -e "$d/.cloud-build"
for task in "$@"; do
  echo "$(date '+%F %T') starting $task"
  case "$task" in
    high)
      python3 -Bu "$v/cloud_package.py" 48
      if [[ ! -f "$d/FirstFlight_05_PICO_Preview_48fps_1080p.mp4" ]]; then
        python3 -Bu "$v/preview48_05.py"
      else
        python3 -Bu "$v/preview48_05.py" --check
      fi
      python3 -Bu "$v/verify_captions05.py" smooth flat48
      python3 -Bu "$v/earth05.py" smooth
      ;;
    excerpts)
      python3 -Bu "$v/cloud_package.py" test flat highlight
      python3 -Bu "$v/earth05.py" test
      if [[ ! -f work/highlights05/FirstFlight_05_Highlights_48fps_1080p.mp4 ]]; then
        python3 -Bu "$v/preview48_05.py" --highlights
      else
        python3 -Bu "$v/preview48_05.py" --highlights --check
      fi
      PYTHONPATH=src/v2 python3 -B -c 'from space_source05 import space_source;print(space_source())'
      "$PY" -Bu "$v/compare05.py"
      ;;
    standard)
      python3 -Bu "$v/cloud_package.py" 24
      if [[ ! -f "$d/FirstFlight_05_PICO_Preview_1080p.mp4" ]]; then
        (cd work/mirror04 && bash build.sh && bash export.sh)
      fi
      python3 -Bu "$v/verify_captions05.py" standard flat
      python3 -Bu "$v/earth05.py" standard
      ;;
    previews)
      python3 -Bu "$v/wrappers05.py" </dev/null
      python3 -Bu "$v/highlight_delivery05.py" </dev/null
      python3 -Bu "$v/proof_highlights05.py"
      python3 -Bu "$v/plates05.py"
      "$PY" -Bu "$v/cloud_views.py"
      python3 -Bu "$v/witness05.py"
      ;;
    quad)
      (cd work/quad04
       if [[ ! -f publish/FirstFlight_05_Quad_4K.mp4 ]]; then "$PY" -Bu mix.py; fi
       "$PY" -Bu verify.py 0 1 2 3
       "$PY" -Bu verify.py)
      ;;
    review)
      if [[ ! -f work/preview.mp4 && ! -f "$d/FirstFlight_05_Review.html" ]]; then
        PYTHONPATH=src:src/v2 python3 -Bu -c "from review_encode import encode;from pathlib import Path as P;from cloud_target import dest;encode(dest/'FirstFlight_05_8K_360.mp4',P('work/preview.mp4'),False)"
      fi
      bash work/cloud_app.sh </dev/null
      ;;
    timing)
      python3 -Bu "$v/paircheck05.py"
      python3 -Bu "$v/flow05.py"
      ;;
    guide)
      python3 -Bu "$v/guide05.py" --smooth
      python3 -Bu "$v/report05.py" --smooth
      node "$v/guide05.cjs"
      node "$v/links05.cjs"
      ;;
    evaluate)
      python3 -Bu "$v/cloud_check.py" 48 24
      ;;
    test)
      node "$v/cloud_wipe.cjs"
      python3 -Bu "$v/final05.py"
      ;;
    *) echo "Unknown step $task" >&2; exit 2;;
  esac
  echo "$(date '+%F %T') finished $task"
done
