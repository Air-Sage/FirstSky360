#!/bin/zsh
set -u
export PATH="/opt/homebrew/bin:$HOME/Library/Android/sdk/platform-tools:$PATH"
cd -- "${0:A:h}/../../../work/cloud05/stage" || exit 1
printf '%s\n' '初次飞行 05 · 翻身掠地 · 云层修复 · 39 秒高帧率动作试看' '请用 USB 连接 PICO 4 Ultra，开机并允许调试。已有影片会保留。'
/usr/bin/python3 -B src/v2/transfer05.py --highlights  "$@"
result=$?
if [[ -t 0 ]]; then
  printf '%s' '按回车关闭窗口…'
  IFS= read -r answer
fi
exit "$result"
