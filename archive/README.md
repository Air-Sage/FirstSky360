# 初次飞行的版本归档

代码在主分支。大型影片、Blender 工程和独立观影页存放在这个私有仓库的 [Releases](https://github.com/Air-Sage/FirstSky360/releases) 中。仓库不包含下载的整部电影、设备凭据或登录会话。

每个版本的清单记录相对路径、文件大小与 SHA-256。恢复时请保持原目录结构。移动触雪跟拍工程时，需将同版的 `FirstFlight_06_Contact.blend` 与 `FirstFlight_06_SideCamera.blend` 放在一起。

| 标签 | 收录内容 |
| --- | --- |
| `hands-06` | 可编辑的手模、手部动作、对照与 8K 试看 |
| `flight-04` | 远跃与太空版，含原帧率和高帧率两部影片及配套页面 |
| `studies-01` | 早期三跳、穿山、二次起飞和翻身试片，白模中间文件 |

涉及影片的资料仅用于个人项目的私有存档。完整原始素材与本地草稿请分开管理。

## 恢复文件

在 Mac 上双击 [从 GitHub 恢复历史版](../从GitHub恢复历史版.command)，或从项目根目录运行以下命令。需要 GitHub CLI 已经登录，并且当前账号有私有仓库的读取权限。使用其他电脑时，先克隆仓库以获得恢复脚本与清单。

```sh
python3 tools/releases.py list hands-06
python3 tools/releases.py restore hands-06
python3 tools/releases.py restore flight-04
python3 tools/releases.py restore studies-01
```

只需要部分文件时，在标签后面给出文件名的一部分。例如下面的命令只恢复触雪工程和引用它的侧面机位。

```sh
python3 tools/releases.py restore hands-06 Contact.blend SideCamera.blend
```

工具按清单从 GitHub 下载，校验每一段，必要时解压并拼接，最后核对完整文件的 SHA-256。若本地文件已被修改，恢复程序会保留本地内容并停止。仓库中的分段文件请通过工具恢复。文件名完整的单个 MP4、GLB 和 Blender 文件也可以从 Releases 直接下载。

## 工程位置

- 影片主工程位于 [film/src](../film/src)。[05 云层](../film/work/cloud05/stage/src)保留修复后的渲染和验证代码。
- [06 手部](../film/work/hand06/stage/src/hand06)包含手势求解、接触检查、Blender 输出、独立观影页和头显导入脚本。[落雪时的身体姿态](../film/work/hand06/pivot/src/body.hpp)由同一套动作驱动。
- 本地说明文档中的影片链接基于恢复后的目录结构。仓库中的代码和已归档交付件可以独立取回。重新渲染还需本地母片、场景资产与相应的软件环境。
