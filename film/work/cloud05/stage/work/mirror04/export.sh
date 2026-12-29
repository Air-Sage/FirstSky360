#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
folder="../../../../../delivery/.cloud05"
src="$folder/FirstFlight_05_8K_360.mp4"
out="$folder/FirstFlight_05_PICO_Preview_1080p.mp4"
test -f ../v05/release-audit.json
test ! -e "$out"
test ! -e flat.writing.mp4
./mirror "$src" 4881 2>render.log | ffmpeg -nostdin -v warning -hide_banner -f rawvideo -pix_fmt bgra -s 1920x1080 -framerate 24000/1001 -i pipe:0 -i "$src" -map 0:v:0 -map 1:a:0 -map_metadata -1 -map_chapters -1 -vf 'scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd,format=yuv420p,setsar=1' -filter_threads 4 -c:v libx264 -profile:v high -preset fast -crf 16.5 -threads:v 8 -g 48 -maxrate 15000k -bufsize 21000k -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -fps_mode passthrough -video_track_timescale 24000 -movie_timescale 48000 -c:a copy -metadata:s:a:0 language=eng -metadata:s:a:0 handler_name=English -metadata title='初次飞行 05 · PICO 4 Ultra 模拟试玩视角' -movflags +faststart -n flat.writing.mp4
python3 -B verify.py "$src" flat.writing.mp4
mv -n flat.writing.mp4 "$out"
tail -3 render.log
