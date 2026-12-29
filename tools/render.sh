#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
mkdir -p deliver
export LC_ALL=C
w=${WIDTH:-5760}
h=$((w/2))
out="deliver/PICO4U_360_Mono_${w}x${h}_60.mp4"
if [ -f "$out" ]; then echo "Output already exists" >&2; exit 1; fi
work/bench "$w" 0 1320 4 | ffmpeg -nostdin -v warning -f rawvideo -framerate 60 -pixel_format bgra -s "${w}x${h}" -i - \
-vf "scale=out_color_matrix=bt709:out_range=tv:flags=bicubic,format=nv12" -c:v hevc_videotoolbox -tag:v hvc1 -profile:v main \
-b:v 55M -maxrate 74M -bufsize 110M -spatial_aq 1 -g 60 -bf 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
-metadata title="PICO / 360 Mono / Direction and motion test" -an -moov_size 524288 -n "$out"
python3 tools/spherical.py "$out"
