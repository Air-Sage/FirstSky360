# 初次飞行的版本归档

代码在主分支。大型影片、Blender 工程和独立观影页存放在本仓库的 [Releases](https://github.com/Air-Sage/FirstSky360/releases) 中。仓库不包含下载的整部电影、设备凭据或登录会话。

每个版本的清单记录相对路径、文件大小与 SHA-256。恢复时请保持原目录结构。移动触雪跟拍工程时，需将同版的 `FirstFlight_06_Contact.blend` 与 `FirstFlight_06_SideCamera.blend` 放在一起。

| 标签 | 收录内容 |
| --- | --- |
| [`flight-06`](https://github.com/Air-Sage/FirstSky360/releases/tag/flight-06) | 手部重制版的两部 8K 全景、两部模拟头显视频、4K 四宫格、三屏联播和白模轨迹 |
| `hands-06` | 可编辑的手模、手部动作、对照与 8K 试看 |
| `render-06` | 06 版全景单帧渲染需要的 34 项场景资产，不含声音 |
| `production-06` | 分镜参考、英语音轨、白模、贴图、逐帧触雪形变和旧版路径数据 |
| `flight-05` | 翻身掠地、云层修复对照、轨迹台、全景影片与配套预览 |
| `flight-05-original` | 云层修复前的同机位影片和页面，恢复到 `film/work/05_云层修复前` |
| `sky-05` | 云层取样试验的 224 张对照帧和 6 组连续画面数据 |
| `flight-04` | 远跃与太空版，含原帧率和高帧率两部影片及配套页面 |
| `legacy-03` | 早期观影页、试飞节选、全景与穿山、人物跟拍、轨迹台和 PICO 校准片 |
| `studies-01` | 早期三跳、穿山、二次起飞和翻身试片，白模中间文件 |
| `prototypes-01` | 摄影机、运动、环境和服装手部的早期代码快照，按原工程路径存放 |

影片节选用于个人学习和制作对照。原片与第三方素材的权利归各自的权利人所有。

标记为 Pre-release 的版本正在上传或核验，可能尚未收齐清单中的文件。05 两版分别恢复到不同目录，完整恢复后可使用各自目录中的 PICO 复制脚本。历史版在头显上的文件名会注明「云层修复前」。

## 恢复文件

在 Mac 上双击 [从 GitHub 恢复历史版](../从GitHub恢复历史版.command)，或从项目根目录运行以下命令。使用其他电脑时，先克隆仓库以获得恢复脚本与清单。未登录 GitHub CLI 时，工具会通过 curl 直接下载公开文件，按清单核对文件大小和 SHA-256，无需调用匿名 API。已登录时也可加 `--anonymous` 使用公开直链。

```sh
python3 tools/releases.py list flight-06
python3 tools/releases.py plan flight-06
python3 tools/releases.py restore flight-06
python3 tools/releases.py plan flight-04
python3 tools/releases.py restore hands-06
python3 tools/releases.py restore production-06
python3 tools/releases.py restore flight-05
python3 tools/releases.py restore flight-05-original
python3 tools/releases.py restore flight-04
python3 tools/releases.py restore studies-01
```

`plan` 可离线查看需要多少磁盘空间。只需要部分文件时，在标签后面给出文件名的一部分。例如下面的命令只恢复触雪工程和引用它的侧面机位。

```sh
python3 tools/releases.py restore hands-06 Contact.blend SideCamera.blend
python3 tools/releases.py restore flight-04 FirstFlight_04_Trajectory.html FirstFlight_03_vs_04.mp4
```

工具按清单从 GitHub 下载，校验每一段，必要时解压并拼接，最后核对完整文件的 SHA-256。若本地文件已被修改，恢复程序会保留本地内容并停止。仓库中的分段文件请通过工具恢复。文件名完整的单个 MP4、GLB 和 Blender 文件也可以从 Releases 直接下载。

### 06 观影和对照

只在头显上看可直接下载 [8K 高帧率](https://github.com/Air-Sage/FirstSky360/releases/download/flight-06/FirstFlight_06_8K_48fps_360.mp4) 或 [8K 原帧率](https://github.com/Air-Sage/FirstSky360/releases/download/flight-06/FirstFlight_06_8K_360.mp4)，将 MP4 复制到 PICO 的 `Movies` 目录，选择 **360° 单目 2D**。在电脑上可看 [4K 四宫格](https://github.com/Air-Sage/FirstSky360/releases/download/flight-06/FirstFlight_06_Quad_4K.mp4)。[七项文件的校验清单](flight-06.json)

克隆主分支后，在 Mac 的恢复菜单选 **12** 可取回本版七个文件。选 **9** 或执行 `./从GitHub恢复历史版.command --viewer` 可恢复完整观影包，包含手模、原片节选和云层对照。初次下载约 4.42 GB，已通过校验的本地文件会跳过。恢复后用浏览器打开 [06 观影页](../film/delivery/06_手部重制/00_初次飞行_06.html)。也可以分别运行以下命令。

```sh
python3 tools/releases.py restore flight-06
python3 tools/releases.py restore hands-06
python3 tools/releases.py restore legacy-03 FirstFlight_1080p_EN_ZH.mp4
python3 tools/releases.py restore flight-05 05_云层修复对照.html
```

### 历史剪辑工程

只看成片可跳过本步。要接着编辑 04、05 初版或重跑 06 的帧率校验，先恢复相应版本，再按 [工作路径清单](links.json)补回原有的硬链接。04 有 3 条，05 初版有 5 条，其中两条供 06 用作原始时轴参照。可在标签后指定单个影片名。

```sh
python3 tools/releases.py restore flight-04
python3 tools/releases.py links flight-04
python3 tools/releases.py restore flight-05-original
python3 tools/releases.py links flight-05-original
```

工作路径与已恢复的影片共享磁盘内容，修改前请另存副本。工具只在同一文件系统中创建缺失的硬链接，开始前先检查所有源文件和目的地。已有文件会保留，遇到内容不符或符号链接时会停止。

### 早期试验

从恢复菜单选择 **10**，可以取回四个 ZIP 并核对包内每个文件。它们记录了镜头和运动的备选方案，部分脚本依赖当时的试验数据。回看代码时建议解压到独立目录，避免覆盖正式工程。只看影片或重建 06 手模可跳过这些文件。

| 文件包 | 主要内容 | 源文件数 |
| --- | --- | ---: |
| `FirstSky-01-camera.zip` | 穿山镜头补间、白模、头显机位、分屏检查 | 387 |
| `FirstSky-02-motion.zip` | 远跃、坠落、撑冰和滑停的运动试验 | 1,195 |
| `FirstSky-03-environment.zip` | 冰原、海岸、峡谷和地球渲染试验 | 103 |
| `FirstSky-04-costume.zip` | 服装、披风、手部姿态拟合与接触测试 | 363 |

[文件路径与摘要](prototypes/contents.json)中可以按名称搜索。每个试验目录都保留了当时使用的文件名，多个版本会共用部分相同内容。

```sh
python3 tools/releases.py restore prototypes-01
python3 tools/check_prototypes.py
```

## 复核云层波纹

在本地打开[云层修复对照](../film/delivery/05_翻身掠地/05_云层修复对照.html)，拖动分隔线查看云底。第 1582 帧对应 01:05.983。原始镜头的方向约为右转 12.43°、向下 4.56°。旧版沿视线累积云雾时，多个像素在云层边缘跨过相同的采样深度，出现成排的亮暗带。修复版调整了采样间距和采样位置，保留了原有视线。

用同一条头部运动曲线分别渲染旧版、修复版和更密集的参考画面。先逐帧减去参考画面，再测相邻帧误差的变化，避免把云本身的移动当成闪烁。第 1580 至 1584 帧的局部误差变化降低 84.0%，第 4633 至 4635 帧降低 78.1%。这是压制前的两个小范围测试，成片结果见 [05 高帧率解码记录](../film/work/cloud05/stage/work/cloud/decode48.json)。

只复核这两个区间可下载 6 个 NPZ 文件。安装 NumPy 后，运行以下命令即可对照[原始测量值](../film/work/cloud05/stage/work/cloud/time/qa.json)，不需要显卡或整部影片。

```sh
python3 tools/releases.py restore sky-05 .npz
python3 tools/check_sky.py
```

## 从手部网格重新制作 Blender 与 GLB

仓库内含一份 [CC0 手部网格](../film/work/hand06/stage/work/model/hand1.npz)和[护腕几何](../film/work/hand06/stage/work/studio/sleeve.bin)。原始网格取自 [Blender Studio 的 Human Base Meshes](https://www.blender.org/download/demo-files/) 中 Dan Ulrich 制作的 Hand - Realistic。保留了[素材包说明](../film/work/hand06/stage/work/model/Bundle.txt)。[提取脚本](../film/work/hand06/stage/src/hand06/cc0.py)记录了原始面组和 UV 的来源。

在支持 Metal 的 Mac 上安装 Xcode 命令行工具与 FFmpeg。用 [Python 3.13 手模环境](../tools/env/hand06-macos.txt)运行下方脚本。它从空目录求解手势、生成 4K 材质、封装 Blender 和 GLB，并重新打开 Blender 核对 66 个控制器姿态。全程离线，不读取本地影片。输出目录须为新目录。省略 `--out` 可只做检查。

```sh
python3 tools/remake_hand.py --out Hand06
```

复核制作时使用的字节级校验值，需要另外指定 [Python 3.9 几何计算环境](../tools/env/render06-macos.txt)。例如在已经激活 Python 3.13 手模环境、且 Python 3.9 已安装对应依赖时，可运行下方命令。

```sh
python3 tools/remake_hand.py --geometry-python python3.9 --strict
```

不同数值库版本会引起浮点末位变化。严格模式逐字节对比三份形变数据与 GLB，Blender 工程则逐项检查嵌入贴图、网格、驱动器与动画形变。[重建实测记录](qa/rebuild-hand-06.json)

## 用归档资产重建一帧 360° 全景

需要支持 Metal 光线追踪的 Mac、Xcode 命令行工具、FFmpeg 和 Python。验证环境使用 NumPy 2.0.2、SciPy 1.13.1、OpenCV 4.10 和 Pillow 11。首次运行时会在临时工作区重建冰原地形并比对四个几何文件的哈希，建议预留至少 2 GiB。渲染结果保存在项目的 `.recovery` 目录，同名文件会得到保护。

环境版本分开记录在[全景渲染依赖](../tools/env/render06-macos.txt)和[手模制作依赖](../tools/env/hand06-macos.txt)里。全景验证使用 Python 3.9，手模脚本使用 Python 3.13 和 bpy 5.2.6。两套环境的 NumPy 版本不同，请分别安装。只看影片或用 Blender 打开现成的工程，无须配置 Python 渲染环境。

```sh
python3 tools/releases.py restore render-06
python3 tools/scene06.py check
python3 tools/scene06.py frame --frame 3026 --width 3840
```

帧号从 0 到 4880.5，单位是原片的一帧，支持半帧。改为 1582 可以检查第一次穿云，3026 对应右拳触雪。宽度 7680 输出 8K 等距柱状图。可用 `--rebuild` 强制重建地形。重复渲染时光线与三角形边界的交点可能出现少量像素差异。下载原始交付件时仍要求逐字节一致。

## 重渲染任意一段 360° 视频

[分段渲染工具](../tools/clip06.py)按原片帧号取景。需要与单帧渲染相同的环境、视频硬件编码，以及项目的英语音轨。在项目根目录执行下方命令，可以重新计算右拳触雪前后的 96 帧。使用 `--smooth` 后多算半帧位置，共输出 192 帧。去掉该参数可以输出原帧率版本。声音仍取同一段采样，时长保持 4.004 秒。

```sh
python3 tools/releases.py restore render-06
python3 tools/releases.py restore production-06 sound_master.wav
python3 tools/clip06.py --start 2982 --frames 96 --smooth --width 3840
```

输出保存在 `.recovery`。用 `--start 0 --frames 4881 --width 7680` 可重绘完整 8K 画面。先加上 `--plan` 可只查看分段。第 2982–3541 帧采用触雪时的受力姿态，前后采用常规动作。工具按帧切换两套动作，用同一个编码器连续写入。这个工具方便改完模型后重看一段，硬件重新压制的字节可能不同。取回原文件请使用恢复命令。

## 实际核验

- [04 归档页恢复记录](qa/restore-04-pages.json)。从公开仓库恢复原观影页和轨迹复核说明，分别验证替换前后的文件摘要。

- [第 3026 帧全景参考](qa/isolated-3026.png) · [独立重建记录](qa/isolated-3026.json)。以 1536 × 768、每像素两次采样渲染。用 GitHub 读回的摘要核实 34 项本地输入后，将它们复制到独立工作区。重新生成地形、编译并渲染，这次生成的 PNG 与对照文件哈希相同。
- [从 GitHub 下载后重建的记录](qa/restore-public-3026.json)。在独立目录恢复 34 项场景输入，逐个核对原文件的 SHA-256，重新编译并生成第 3026 帧。新渲染的 1,179,648 个像素中有 4 个与参考帧不同。每通道的平均绝对偏差约为 0.00001 个 8 位色阶。
- [早期试片恢复记录](qa/restore-study.json)。清理本地文件后，重新从 GitHub 恢复过一条三跳试片。
- [两处动作切换的片段实测](qa/clip06.json)。重新生成第 2978–2989 帧的高帧率全景和第 3539–3545 帧的原帧率全景，逐帧解码并与相应的英语音频采样对齐检查。
- [手部拓扑](../film/work/hand06/stage/work/hand/close/qa.json) · [触雪姿态](../film/work/hand06/pivot/work/qa/contact_blend.json) · [侧面机位](../film/work/hand06/stage/work/qa/sidecamera.json) · [GLB 验证](../film/work/hand06/stage/work/qa/portable.json)。手部是依据电影画面拟合的模型，未使用演员扫描数据。

## 工程位置

- 影片主工程位于 [film/src](../film/src)。[05 云层](../film/work/cloud05/stage/src)保留修复后的渲染和验证代码。
- [06 手部](../film/work/hand06/stage/src/hand06)包含手势求解、接触检查、Blender 输出、独立观影页和头显导入脚本。[落雪时的身体姿态](../film/work/hand06/pivot/src/body.hpp)由同一套动作驱动。
- 本地说明文档中的影片链接基于恢复后的目录结构。仓库中的代码和已归档交付件可以独立取回。重新渲染还需本地母片、场景资产与相应的软件环境。
