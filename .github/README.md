# 初次飞行 · First Sky 360

《钢铁之躯》试飞片段的第一人称全景重建。正片长 3 分 23.578 秒，英语原声、简体中文字幕。可以跟着原片的动作节奏，在座舱、冰原和云层间自由转头。

[下载 20 秒手部对照](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_Hand_Comparison_1080p.mp4)　·　[拳峰触雪慢放](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_Contact_Slow_1080p.mp4)　·　[在 PICO 上试看 8K 全景](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_Hand_20s_8K_48fps_360.mp4)　·　[所有版本](https://github.com/Air-Sage/FirstSky360/releases)

![第 1582 帧的右手特写、电影参考与头显视角](flight-06.jpg)

## 从哪个文件开始

| 想做什么 | 入口 |
| --- | --- |
| 在 PICO 4 Ultra 中体验 | 将 8K 全景 MP4 复制到 Movies，选择 360° 单目 2D。平面对照适合电脑播放。 |
| 查看片中 01:05.983 的云底 | 用浏览器在本地打开[云层修复对照](../film/delivery/05_翻身掠地/05_云层修复对照.html)，或[重新计算连续帧误差](../archive/README.md#复核云层波纹)。 |
| 旋转手模、拖动握拳进度 | 克隆仓库后，在浏览器打开 [01 手部动作](../film/delivery/06_手部重制/01_手部动作.html)，按 W 检查白模。 |
| 调整手模 | 下载 [Blender 工程](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_Hand.blend) 或 [GLB](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_Hand.glb)。在 Blender 里选中 Controls，关闭 Playback，调整 Grip 和 Splay。 |
| 检查拳峰与冰面的接触 | 把 [姿态工程](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_Contact.blend) 和 [侧面机位](https://github.com/Air-Sage/FirstSky360/releases/download/hands-06/FirstFlight_06_SideCamera.blend) 放在同一目录。 |
| 了解制作方法 | [工作流与平台化评估](../docs/电影转第一人称VR视频_制作流程与平台化评估.docx) · [手部建模记录](../film/delivery/06_手部重制/03_手部建模记录.html) · [重建一帧全景](../archive/README.md) |

![右拳触雪第 3026 帧，左侧是电影局部，右侧是用于检查手模的侧机位](contact-06.jpg)

## 存档与恢复

代码、说明和离线页面保存在主分支。影片及大文件按版本保存在 [GitHub Releases](https://github.com/Air-Sage/FirstSky360/releases)。克隆主分支后即可恢复公开文件。双击 [从 GitHub 恢复历史版](../从GitHub恢复历史版.command)，或在项目根目录运行命令。

```sh
python3 tools/releases.py restore hands-06 Hand.blend Hand.glb
python3 tools/releases.py restore studies-01
```

以 `.part` 分段的文件需要通过[恢复工具](../archive/README.md)校验和拼接。恢复完成后，从[本地观影索引](../README.md)进入相应版本。网页上的 HTML 文件请在本地浏览器打开。

本仓库仅供个人制作与研究。画面中看不到的区域、飞行轨迹与手指受力形变依据原片推演。原始整部影片保留在本地。
