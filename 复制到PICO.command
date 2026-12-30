#!/bin/zsh
# Deliberately interactive. Nothing runs on login or on device connection.
set -u
# Latest approved local release. The two alternate versions keep their own shortcuts.
folder="${0:A:h}/film/delivery/06_手部重制"
current="$folder/复制06高帧率版到PICO.command"
if [[ ! -x "$current" ]]; then
  current="$folder/复制06原帧率版到PICO.command"
fi
if [[ ! -x "$current" ]]; then
  printf '%s\n' '找不到 06 版复制脚本。请检查影片目录。'
  exit 1
fi
exec /bin/zsh "$current" "$@"
