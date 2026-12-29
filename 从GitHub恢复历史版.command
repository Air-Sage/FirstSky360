#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
restore_viewer06() {
  /usr/bin/python3 -Bu tools/releases.py restore legacy-03 FirstFlight_1080p_EN_ZH.mp4 &&
  /usr/bin/python3 -Bu tools/releases.py restore flight-05 FirstFlight_05_Trajectory.html FirstFlight_05_Frames.csv 05_云层修复对照.html &&
  /usr/bin/python3 -Bu tools/releases.py restore hands-06
}
if [[ "${1:-}" == --viewer ]]; then
  restore_viewer06
  exit $?
fi
if [[ "${1:-}" == --check ]]; then
  for tag in flight-04 studies-01 hands-06 render-06 legacy-03 production-06 flight-05 flight-05-original prototypes-01 sky-05; do
    /usr/bin/python3 -B tools/releases.py list "$tag" > /dev/null
  done
  for name in FirstFlight_05_Trajectory.html FirstFlight_05_Frames.csv 05_云层修复对照.html; do
    /usr/bin/python3 -B tools/releases.py list flight-05 "$name" > /dev/null
  done
  /usr/bin/python3 -B tools/releases.py list legacy-03 FirstFlight_1080p_EN_ZH.mp4 > /dev/null
  print -r -- "已核对本地版本清单。"
  exit 0
fi
if [[ $# -gt 0 ]];then
  exec /usr/bin/python3 -Bu tools/releases.py restore "$@"
fi
print -r -- "
    初次飞行   /   从 GitHub 恢复

    1   04 远跃与太空
    2   早期动作试片与白模
    3   06 手部重制
    4   06 全景单帧渲染所需资产
    5   早期完整观影页、白模轨迹与校准片
    6   06 剪辑与配套素材，含白模和分镜参照
    7   05 翻身掠地，云层已修复
    8   05 云层修复前，恢复到独立目录
    9   06 观影文件，连同原片节选和白模轨迹
   10   早期制作试验的源代码快照
   11   05 云层采样对照，仅用于画质复核
    0   退出
"
printf '%s' '选择要恢复的版本　'
IFS= read -r answer
case "$answer" in
  1) tag=flight-04 ;;
  2) tag=studies-01 ;;
  3) tag=hands-06 ;;
  4) tag=render-06 ;;
  5) tag=legacy-03 ;;
  6) tag=production-06 ;;
  7) tag=flight-05 ;;
  8) tag=flight-05-original ;;
  9) tag=viewer-06 ;;
  10) tag=prototypes-01 ;;
  11) tag=sky-05 ;;
  *) exit 0 ;;
esac
print -r -- "已保存的文件会先核对 SHA-256。遇到本地修改会保留原文件并退出。"
restore_selected() {
  if [[ "$tag" == viewer-06 ]]; then
    restore_viewer06
  elif [[ "$tag" == prototypes-01 ]]; then
    /usr/bin/python3 -Bu tools/releases.py restore "$tag" &&
    /usr/bin/python3 -B tools/check_prototypes.py
  else
    /usr/bin/python3 -Bu tools/releases.py restore "$tag"
  fi
}
if restore_selected; then
  print -r -- "恢复完成，所有文件均已核验。"
else
  print -r -- "本次恢复未完成。已下载的完整分段会保留，再次打开可继续。"
fi
printf '%s' '按回车关闭窗口…'
IFS= read -r answer
