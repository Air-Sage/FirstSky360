#!/bin/zsh
set -u
export PATH="/opt/homebrew/bin:$HOME/Library/Android/sdk/platform-tools:$PATH"
cd -- "${0:A:h}/../../work/hand06/stage" || exit 1
printf '%s\n' '初次飞行 06 · 手部重制 · 8K 原帧率完整版' '请用 USB 连接 PICO 4 Ultra，开机并允许调试。头显中已有的影片会保留。'
/usr/bin/python3 -B src/hand06/transfer.py --native "$@"
code=$?
if [[ -t 0 ]]; then
  printf '%s' '按回车关闭窗口…'
  IFS= read -r answer
fi
exit "$code"
