# 初次飞行 06 · 手部动作

用支持 WebGL 2 和 DecompressionStream 的新版浏览器直接打开 `review.html`。两套网格、动作和着色器都在网页内。默认页不发起外部请求。

- 拖动旋转，滚轮或双指缩放，右键拖动或双指平移。双击画面或按 R 复位视角。
- 按 1、2、3、4 切换斜侧、手背、掌心和出拳。出拳会把手指收紧至 100%。
- 按 C 原位比较 05 与 06，按 W 切换白模。先暂停再比较，可以固定同一时刻。
- 按空格播放或暂停，拖动滑杆定位任意握拳程度。左右键每次微调 1%，按住 Shift 微调 5%。Home 和 End 对应完全展开和握紧。
- 网页地址末尾可加 `#view=flight`、`#view=palm&grip=0.55` 或 `#view=back&model=old&clay=1&zoom=1.3`。

页面使用固定摄影棚布光和直腕姿势检视右手的开合形变。袖口以外的远端融入背景。影片中的相机路径、接触冰面的压力及具体动作时间仍由影片渲染器控制。页面的 4.6 秒循环方便逐项检查手型。网页不包含 PICO 全景视频。

## 本地生成

在本目录执行。需要含 NumPy 的 Python 3、C++17 编译器以及归档的 flight05 舞台。网页运行时仅用浏览器自带 API，无第三方 JavaScript 依赖。

```sh
python3 -B build.py --new ../hand/gamma/hands.bin --aux ../hand/gamma/skin.npz --out review.html --ao 128
```

旧版默认取 `../../../../flight05/stage/assets/wardrobe/hands.bin`，由同一归档的 `body.hpp` 在临时目录生成 05 手腕、指节和袖口。可用 `--old` 和 `--legacy-src` 指定其他同格式路径。新版取两组指间距样本，以 `--spread 0.54` 插值，再应用与 06 直腕相同的腕口收束。新版的手指接触及软组织形变已包含在姿态中。生成器保留各版独立拓扑及姿态采样数，位置按 0.01 毫米量化，附加每个姿态的余弦加权环境可见性。

`--aux` 接收与新网格顶点一一对应的 nail、blush、crease、digit 及可选 ao、albedo 数组。若要附本地参考视频，可重复传入 `--link '参考片段=参考.mp4'`，相对路径按网页所在位置解析。链接不会自动播放或嵌入影片。

## 本地验证

```sh
NODE_PATH="${NODE_PATH:-$HOME/projects/icg-studio-vr/node_modules}" node check.cjs review.html
python3 -B gaps.py ../hand/alpha/hands.bin ../hand/beta/hands.bin ../hand/gamma/hands.bin
```

第一个命令在离线 Chrome 中检查同一机位下的往返切换、握拳循环、拖动定位、白模、全屏、触屏手势和布局，输出 `qa.json` 与截图。测试用 Chrome 和 playwright-core，手机模式使用浏览器触摸模拟。第二个命令还需要 OpenCV，按固定 18 个视角在 960 × 960 的二值投影中统计全握时被手轮廓包围的背景面积，忽略少于 8 个像素的小区域，结果写入 `gaps.json`。这项测量反映所选视角的透空程度，无法据此判断网格是否封闭或手指是否相交。
