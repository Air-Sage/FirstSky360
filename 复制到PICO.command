#!/bin/zsh
# Deliberately interactive. Nothing runs on login or on device connection.
set -u
# Latest approved local release. The two alternate versions keep their own shortcuts.
folder="${0:A:h}/film/delivery/05_翻身掠地"
current="$folder/复制05高帧率版到PICO.command"
if [[ ! -x "$current" ]]; then
  current="$folder/复制05原帧率版到PICO.command"
fi
if [[ ! -x "$current" ]]; then
  printf '%s\n' '找不到 05 版复制脚本。请检查影片目录。'
  exit 1
fi
exec /bin/zsh "$current" "$@"
