"""Write a short local motion review from the actual final QA results."""
from pathlib import Path as P
import sys,hashlib,json,os,shutil,re
dest=P('../../../delivery/04_远跃与太空')
meta=P('work/v04')
smooth='--smooth' in sys.argv
read=lambda p:json.loads(P(p).read_text())
full=read(meta/'release-audit.json')
old=read(meta/'trajectory.json')
assert full['passed'] and full['frame_count']==4881
qa=read('work/metaQA/FirstFlight_04_8K_360.json')
assert qa['ok'] and qa['visual']['decoded_frames']==4881
assert qa['visual']['black_count']==0 and not qa['visual']['freeze_ranges_250ms']
assert full['aac_sha256']=='fbb505cfdf124721fa0cc0557b41af347627223f4294bdc9bb48a96fc7f40521'
assert read(meta/'captions_standard.json')['total_frames']==887
assert read(meta/'captions_flat.json')['total_frames']==887
assert not read('work/guide04/qa.json')['errors']
assert read('work/theater/verified-archive.json')['passed']
mov=read(meta/'FirstFlight_04_8K_360.patch.json')
assert mov['unmodified_frames']==790
assets=dest/'轨迹图'
assets.mkdir(exist_ok=True)
for src,name in [(P('work/views/jump1424.jpg'),'三跳同帧'),(P('work/views/orbit4854.jpg'),'太空同帧'),(meta/'views'/'water.jpg','贴水'),(meta/'views'/'rock.jpg','峡谷'),(meta/'views'/'launch.jpg','穿云')]:
 out=assets/(name+'.jpg')
 if not out.exists():shutil.copy2(src,out)
checks='';extra=''
depth=read('work/v04/depth-cues.json')
depthRows=[]
for idx,f in enumerate(('1296','1349','1424')):
 before,after=(depth[k][f][1] for k in ('before','after'))
 assert before['frames']==after['frames']==12 and before['half_window']==after['half_window']==6
 first=before['degrees_per_second'];second=after['degrees_per_second']
 depthRows.append(f"| 第{'一二三'[idx]}跳 · F{f} | {first:.1f}°/秒 | {second:.1f}°/秒 | {second/first:.1f} 倍 |")
mask=assets/'三跳测量范围.jpg'
if not mask.exists():shutil.copy2(meta/'depth-mask.jpg',mask)
rim=assets/'太空前进方向.jpg'
if not rim.exists():shutil.copy2(meta/'earth-edge.jpg',rim)
limb=read(meta/'earth-1.json')
assert limb['source']==full['file'] and len(limb['views'])==162
heights=[int(round(100*limb['views'][i-4719][7])) for i in (4759,4818,4880)]
if smooth:
 a=read(meta/'smooth-audit.json')
 assert a['passed'] and a['frame_count']==9762 and a['qc']['native']==4881
 assert read(meta/'captions_smooth.json')['total_frames']==887
 assert read(meta/'captions_flat48.json')['total_frames']==887
 assert read('work/guide04/qa.json')['smooth']
 assert read('work/mirror48/approved.json')['frames']==9762
 pairs=read('work/hfr/entire-comparison.json')
 assert pairs['samples']==4881 and pairs['nonzero']>=9752
 globe=read(meta/'earth-2.json')['views']
 assert len(globe)==324 and max(abs(x[7]-y[7]) for x,y in zip(limb['views'],globe[::2]))<.025
 flowrows=[]
 for key,label in [('long','第三跳'),('spray','贴海加速'),('turn','峡谷转弯'),('thrust','太空前冲')]:
    trial=read('work/hfr/'+key+'.flow.json')
    matches=trial['same_features']
    assert trial['n']==48 and trial['nonduplicated']>=46
    if matches and matches['matched']>=500:
        flowrows.append(f"| {label} | {matches['matched']:,} | {matches['median_px_standard']:.2f} | {matches['median_px_hfr']:.2f} |")
 extra='　[8K 高帧率版](FirstFlight_04_8K_48fps_360.mp4)'
 checks=f"""
高帧率版为 47.952 帧/秒，共 9,762 帧。每两个原片时刻之间都用同一套三维场景和姿态再渲染一次，片长和音频保持不变。4,881 个原片时间点都落在对应的偶数帧上。实测最高一秒视频码率为 {a['qc']['one_second_peak']:.2f} Mbps，编码时参考了 [PICO 4 Ultra 官方设备规格](https://developer.picoxr.com/zh/document/discover/xr-devices/) 列出的 8K、60 帧/秒、50 Mbps 档位。

在[观影页](00_初次飞行_04.html)选择「模拟 48 帧」或「模拟 24 帧」，对照相同方向下岩壁、海浪和冰谷的移动。两条预览在每个原片时刻采用同样的视线，也可以单独打开[高帧率头显模拟视频](FirstFlight_04_PICO_Preview_48fps_1080p.mp4)。如果头显播放不流畅，可以切回 8K 原帧率版。"""
 if len(flowrows)>=2:
    checks+=f"""

### 高速画面的连贯性

从两部全景片取水平视场角 102°、864 × 486 像素的正前方视野。每段取约两秒，在同一区域前后跟踪移动细节，排除几乎静止的点，比较每帧移动的像素数。表中为中位数。

| 同一段动作 | 有效匹配组数 | 原帧率版，像素/帧 | 高帧率版，像素/帧 |
|---|---:|---:|---:|
{chr(10).join(flowrows)}

高帧率版在相同时间里展示更多位置，所以每一帧跨过的画面距离更小。表中测量来自电脑解码的文件，头显实际播放帧率取决于设备与播放器。"""
text=f"""# 初次飞行 04　全程轨迹复核

[按片段看视频](00_初次飞行_04.html)　[8K 原帧率版](FirstFlight_04_8K_360.mp4){extra}　[新旧版同帧对比](FirstFlight_03_vs_04.mp4)

## 三次起跳为什么更有距离感

以前每次到最高点，视线很快就朝向脚下，很难同时看见起跳处和下一处落脚点。04 版保留了每一帧的视点高度，把前方的地形延长了约 900 米。视线向下的最大角度由约 56° 收到 26°，起伏时仍然能看到前方山口。三次落地依旧对齐原片。

| 动作 | 03 版水平跨度 | 04 版水平跨度 | 视点最高位置 | 落地帧和片内时间 |
|---|---:|---:|---:|---|
| 第一跳，越过冰裂缝 | 75 米 | 200 米 | 54 米 | F1321 · 00:55.10 |
| 第二跳，穿过山脊缺口 | 118 米 | 360 米 | 100 米 | F1378 · 00:57.47 |
| 第三跳，越过蓝冰谷 | 268 米 | 801 米 | 212 米 | F1462 · 01:00.98 |

![第三跳同一帧的视线和水平跨度](轨迹图/三跳同帧.jpg)

表中的高度统一以场景的雪面基准计。脚下有山脊和沟谷，视点与脚下地形的实际间距会变化。[逐帧轨迹表](FirstFlight_04_Frames.csv) 分开列出了这两个数。

### 从画面看，究竟有没有飞出去

两版都从已编码的 8K 全景中取出同样的朝向，消除自动抬头、低头和侧倾的影响。每跳选最高点前后各六帧，在相同的角度范围内跟踪雪面和岩壁。地形从前方向两侧散开的速度越快，向前冲的线索就越明显。

| 取样中心 | 03 版地形外移角速度 | 04 版地形外移角速度 | 04 相对 03 |
|---|---:|---:|---:|
{chr(10).join(depthRows)}

![左为 03，右为 04，绿色区域为测量范围，三行依次为三次跳跃](轨迹图/三跳测量范围.jpg)

图左为 03 版，右为 04 版。绿色区域离前方中线 18° 至 43°，位于水平线下 13° 至 32°。数值取 12 个相邻帧间隔的中位数，反映画面中实际可见的地形变化。三跳的高度不同，应在同一行里横向比较。头显里的主观感受仍要靠试戴判断。

## 从失重到冲出大气层

| 时间 | 看片时可以留意 | 轨迹调整 |
|---|---|---|
| 00:00 | 舱内回头，再朝舱口看 | 出舱、步行和三跳共用新冰谷，起跳前山脊位置连续。 |
| 01:01.31 | 最后一次落脚后继续升空 | 脚下雪坡向后退，视线顺着山口抬起。 |
| 01:16.03 | 手松开，云海重新进入视野 | 失速点 F1823 的模型速度由约 56 降到 11 米/秒，随后俯冲，冰峰从云隙中出现。 |
| 01:21.41 | 护头、入冰、破冰和滑停 | 正片保留原片六帧的穿山节奏。撑起时放缓自动抬头，手掌先稳住，视线再移到前方。 |
| 02:14.51 | 蹬地，穿云，冲出凝结环 | F3343 前后的约半秒，模型估速由 396 提到 1,120 米/秒。可看[穿云画面](轨迹图/穿云.jpg)。 |
| 02:27.73 | 低掠草地，看到最后一群动物 | 出草原前再次加速，保留远山，同时让近处草地从两侧掠过。 |
| 02:38.20 | 越崖下压，在浪尖上拉平 | F3997 的模型速度由约 157 提至 247 米/秒。可看[贴水画面](轨迹图/贴水.jpg)。 |
| 02:48.92 | 沿岩壁转弯，穿过岩拱 | 峡谷段自动转头峰值约从 110 降到 74 度/秒，俯仰峰值由约 101 降到 42 度/秒。可看[峡谷画面](轨迹图/峡谷.jpg)。 |
| 03:14.19 | 云顶悬停，抬头向上，掠过地球 | 高度和沿地表移动的距离分开计算，视线从云层连续过渡到球形地平线。最后双臂向后展开，地球留在下方。 |

![末段同一帧的地平线和视角变化](轨迹图/太空同帧.jpg)

### 最后的方向感

末段容易看成向下栽，主要是上一版在加速时把视线压到了水平线下约 28°。这一版先让地球进入眼前，再让它沉到视野下方。F4854 的视线接近水平，双臂向后让出前方，仍然能在下方看到弧形地平线。

![固定正前方视角下的地球弧线，依次为 F4759、F4818、F4880](轨迹图/太空前进方向.jpg)

上图取自实际 8K 成片，水平视场角保持 102°。从左到右，画面中间的蓝色大气边缘距画面顶端约为画面高度的 {heights[0]}%、{heights[1]}%、{heights[2]}%。在这几秒中，模型同时增加海拔和沿地表的位移。实际观看时低头还能看到地球表面。

## 怎么对照

- 在[观影页](00_初次飞行_04.html)点「循环本段」或按 **L** 重看选中的一段。按 **T** 看三连跳，按 **O** 看太空段。拖动曲线到任意帧，切到四路对照时保留时间位置。
- 在[三屏联播](FirstFlight_04_Review.html)按 **T** 直接看三跳，按 **O** 看末段。按 **1** 切成全景，按 **4** 回到原片、全景和白模同步对照。拖动画面可以转头。
- 在[白模轨迹台](FirstFlight_04_Trajectory.html)切换全局和分段，拖动旋转，滚轮缩放。其穿山补演会暂停原片并加入推演时间，两部全景正片均沿用原片时长。
- 头显播放时使用 **360° 单目 2D**。画面可以随头部转动，位置沿预定路线移动。嵌入的中文字幕固定在起始视野前方。模拟头显画面是预设的观察方向。

## 文件与核验

原帧率正片为 7680 × 3840，23.976 帧/秒，片长 03:23.578。全片对齐用户提供的视频第 70,432 至 75,312 帧，帧号从零开始。4,091 帧重新渲染，790 帧沿用上一版。所有 4,881 帧均通过解码检查，英语 AAC 音频与上一版逐包一致。15 条简体中文字幕覆盖 887 个原片帧，已抽查每条字幕的实际画面。
{checks}

**数值的含义**　速度和距离来自按原片时间设计的三维模型，尤其是最后数秒的飞行包含大幅时间压缩。草原、海岸、峡谷、云顶四次地理切场不计入累计里程。最后的地球视角按半径 6,371 千米的球面计算。上述核验在电脑上完成。"""
if not smooth:text=text.replace('两部全景正片均','全景正片')
for key,phrase,label in [('peak','护头、入冰、破冰和滑停','穿山与滑停'),('climb','蹬地，穿云，冲出凝结环','穿过凝结环'),('stand','撑起时放缓自动抬头','撑地起身'),('fist','手掌先稳住，视线再移到前方。','蓄力与起飞')]:
    image=P('work/hfr')/(key+'.sample.jpg')
    if not image.exists():continue
    assert read(image.parent/(key+'.json'))['peak']<=50
    framepath=assets/(label+'.jpg')
    if not framepath.exists():shutil.copy2(image,framepath)
    if key=='fist':
        text=text.replace('可看[穿云画面]',f'可看[蓄力与起飞](轨迹图/{label}.jpg)和[穿云画面]')
    else:text=text.replace(phrase,f'[{phrase}](轨迹图/{label}.jpg)')
if (meta/'highlight-audit.json').exists():
    urgent=read(meta/'highlight-audit.json')
    flat=read('work/highlights04/approved.json')
    assert urgent['passed'] and flat['passed'] and urgent['frame_count']==flat['frames']==1856
    quick=f"""## 先看 39 秒

[平面预览](39秒动作试看/{flat['file']})　[8K 全景试看](39秒动作试看/{urgent['file']})　[把试看版复制到 PICO](39秒动作试看/复制39秒高帧率试看到PICO.command)

从三连跳到贴海，接着穿过岩拱、冲出大气层。四段都按原速播放。8K 试看直接选取高帧率成片的画面，音频在剪接处做了短暂淡入淡出。03:23.578 的正片保留完整的时间和声音。

"""
    text=text.replace('## 三次起跳为什么更有距离感',quick+'## 三次起跳为什么更有距离感')
for link in re.findall(r'\]\(([^)]+)\)',text):
 if not link.startswith('https:'):assert (dest/link).is_file(),link
p=dest/'04_全程轨迹复核.md'
p.write_text(text+'\n')
print(p,'local links OK')
