"""Assemble a local viewing guide from data recorded in the actual media files."""
from pathlib import Path as P
from cloud_target import dest as cloud_release
import os,sys,csv,json,re,hashlib,shutil
d=cloud_release.resolve()
w=P('work/v05')
source=d.parent/'04_远跃与太空'
art=d/'轨迹图'
high='--smooth' in sys.argv
obj=lambda p:json.loads(P(p).read_text())
def delivered(kind):
 a=obj(w/(kind+'-audit.json'));path=d/a['file']
 assert a['passed'] and a['size']==path.stat().st_size and a['shape']==[7680,3840] and a['language']=='eng'
 assert a['qc']['black_count']==0 and a['qc']['decode_count']==a['frame_count']
 return a
std=delivered('release');test=delivered('test')
assert std['frame_count']==4881 and test['frame_count']==582
assert obj('work/roll05/rigcheck.json')['samples'][-2][3]>.98
assert obj('work/roll05/rigcheck.json')['samples'][-2][-1]<0
assert len(obj(w/'earth-standard.json')['observations'])==162
assert len(obj(w/'earth-test.json')['observations'])==324
assert obj(w/'captions_standard.json')['total_frames']==887
assert obj(w/'captions_flat.json')['total_frames']==887
assert obj(w/'FirstFlight_05_8K_360.patch.json')['unmodified_frames']==3332
assert obj('work/pair/qa.json')['verified'] and obj('work/cloud/exact/match.json')['ratio']<.25
assert obj('work/highlights05/approved.json')['frames']==1856 and len(obj('work/highlights05/paired.json')['selected'])==27
for name in ['三跳同帧','穿山与滑停','蓄力与起飞','穿过凝结环','穿云','贴水','峡谷','三跳测量范围']:
 f=source/'轨迹图'/(name+'.jpg')
 if not (art/f.name).exists():shutil.copyfile(f,art/f.name)
for src,name in [('work/roll05/panel580.jpg','末帧对照'),('work/highlights05/sheet.jpg','动作试看'),('work/roll05/quad_end.jpg','四路同帧')]:
 if name=='动作试看' or not (art/(name+'.jpg')).exists():shutil.copyfile(src,art/(name+'.jpg'))
rows=list(csv.reader((d/'FirstFlight_05_Frames.csv').open(encoding='utf-8-sig')))[1:]
assert len(rows)==4881 and all(int(r[0])==i for i,r in enumerate(rows))
assert sum(bool(r[32])for r in rows)==129
earth=obj(w/('earth-smooth.json' if high else 'earth-standard.json'))
phase=2 if high else 1
last=earth['observations'][161*phase]
assert last[0]==4880 and abs(last[2]-180)<1 and last[9]<.5
hlink=hquote=''
if high:
 h=delivered('smooth');m=obj('work/mirror48/approved.json')
 assert h['aac_sha256']==std['aac_sha256']==m['audio'] and h['frame_count']==m['frames']==9762
 assert obj(w/'FirstFlight_05_8K_48fps_360.patch.json')['unmodified_frames']==6664
 assert obj(w/'captions_smooth.json')['total_frames']==887 and obj(w/'captions_flat48.json')['total_frames']==887
 observed=obj('work/hfr/bank.flow.json')['same_features']
 assert observed['matched']>5000 and .45<observed['ratio_median']<.55
 witness=obj(w/'witness.json')
 assert witness['passed'] and [p['checks']for p in witness['panes']]==[582]*4
 assert sorted(p['frames']for p in witness['hevc'].values())==[582,1856]
 hlink='[8K 高帧率版](FirstFlight_05_8K_48fps_360.mp4)　'
 hquote=f"""高帧率版每秒 47.952 帧，共 9,762 帧。相邻两帧原片之间按同一条轨迹额外渲染一次。原片第 n 帧对应高帧率版第 2n 帧，两部正片的英语音频逐包一致。整片已解码，连续一秒的最高视频码率约 {h['qc']['one_second_peak']:.1f} Mbps，片长与原帧率版相同。

[模拟头显高帧率平面视频](FirstFlight_05_PICO_Preview_48fps_1080p.mp4)　[复制高帧率完整版到 PICO](复制05高帧率版到PICO.command)

**看翻身时的流畅度**　在 F4768 起的约两秒内，从两部 8K 文件各取相同的 102° 视野，投影成 864 × 486 画面。追踪到 {observed['matched']:,} 组可对应的运动点。相邻画面的位移中位数从 {observed['median_px_standard']:.1f} 像素降到 {observed['median_px_hfr']:.1f} 像素。两版在同一时刻转完半圈，高帧率版把运动分成了更小的步幅。实际播放效果还取决于头显解码。

两条 8K 试看分别含 582 帧和 1,856 帧。它们与完整版对应时间内的视频数据逐包一致。12 秒对照视频的四个分区也已逐帧与各自素材比对。

"""
angles='\n'.join('| ['+r[3][3:]+'](00_初次飞行_05.html#frame='+r[0]+') | [F'+r[0]+'](FirstFlight_05_Review.html#frame='+r[0]+'&view=triple) | '+f'{float(r[31]):.1f}°'+' | '+label+' |'for r,label in [(rows[4719],'出云后向前飞，地球出现在右下方。'),(rows[4789],'身体转到侧面，地球弧线近乎竖直。'),(rows[4847],'双臂向后收，地球移到右上方。'),(rows[4880],'胸口朝向太空，披风在背部和地球之间。')])
text=f"""# 初次飞行 05　翻身掠地

[打开观影页](00_初次飞行_05.html)　{hlink}[8K 原帧率版](FirstFlight_05_8K_360.mp4)　[原片、白模与全景联播](FirstFlight_05_Review.html)

## 云底的波纹

[拖动白线比较修复前后](05_云层修复对照.html)　对照页停在 01:05.983。看山脊上方，再播放前后共 4 秒，可以看出云底原先的平行条纹。

镜头贴近云底时，相邻视线原本会在近似的深度取样，远处薄云因此显出一层层台阶。新版在近处加密取样，错开相邻视线的采样点，并算到实际的云层边界。山脊、手臂和字幕保持原来的锐度，飞行轨迹和声音时间点不变。

## 最后半圈是怎么转的

[12 秒第一视角](FirstFlight_05_Roll_12s_1080p.mp4)　[翻身前后同步对照](FirstFlight_04_vs_05_Roll.mp4)　[12 秒 8K 全景](FirstFlight_05_Roll_12s_8K_48fps_360.mp4)

在观影页按 **O** 从云顶开始。点「侧身」或「背朝地球」可停在对应帧。切换到三屏联播，拖动全景可以环顾，白模的「跟随」能看清肩膀和披风。按 **L** 可以在观影页循环当前段落。

![从左至右是电影原片、白模跟随与第一视角，四行对应下表](轨迹图/原片白模与第一视角.jpg)

点时间看模拟头显画面，点帧号打开同一帧的三屏联播。

| 片内时间 | 原帧率帧号 | 视角滚转 | 画面 |
|---|---:|---:|---|
{angles}

**实测与补演**　从用户提供的影片中追踪 F4719 至 F4847 连续 129 帧的地球亮边。沿这段弧线拟合，外部镜头中的地平线从约 23° 转到约 145°。用这段变化引导第一视角，是一次视角转换。外部摄影机旋转量无法单独确定角色身体的真实角度。

从 F4686 起提前平滑起转。原片摄影机在 F4847 后从人物身边掠过，方向变化很快。这里延续飞行方向，按「背朝地面」补足约 35°，到末帧将转速降到零。保留向前的速度、高度和原声时点。手臂与身体共同旋转，披风随身后气流拖曳。

从已编码的全景画面重新测量，最后一帧地球弧面方向约为 **{last[2]:.1f}°**。正前方取 102° 水平视场时，蓝色边缘位于距画面顶端约 **{last[9]*100:.0f}%** 的位置。头显里向上看能看到更多地球表面。全景里没有分度盘和按钮。

[查看六个朝向](轨迹图/六向环顾.jpg)　每行从左至右依次为正前、右侧、后方、左侧、抬头和低头。六行依次为 F4685、F4686、F4719、F4789、F4847、F4880。前两行专门检查了前后两段的衔接。

## 三连跳与全程的速度变化

[看 39 秒动作剪辑](39秒动作试看/FirstFlight_05_Highlights_48fps_1080p.mp4)　[8K 全景动作剪辑](39秒动作试看/FirstFlight_05_Highlights_8K_48fps_360.mp4)　[白模轨迹台](FirstFlight_05_Trajectory.html)　[逐帧轨迹表](FirstFlight_05_Frames.csv)

按 **T** 看起跳。三跳沿用 04 版的水平距离、视点高度曲线和落地帧。紧盯前方山口，留意两侧冰壁从视野掠过的速度，以及落地后下一道山脊有多远。

| 动作 | 03 版水平跨度 | 05 版水平跨度 | 视点最高位置 | 落地 |
|---|---:|---:|---:|---|
| 越过冰裂缝 | 75 米 | 200 米 | 54 米 | F1321 · 00:55.10 |
| 穿过山脊缺口 | 118 米 | 360 米 | 100 米 | F1378 · 00:57.47 |
| 跨过蓝冰谷 | 268 米 | 801 米 | 212 米 | F1462 · 01:00.98 |

高度采用场景中相同的雪面基准。脚下山谷会改变离地间距。逐帧表分列视点位置、实际离地高度、单跳距离、视角、角速度和翻身依据。速度和距离均为预演估算，太空段有明显的时间压缩。

![三跳旧版与调整后的跨度对照，05 延续 04 的跳跃轨迹](轨迹图/三跳同帧.jpg)

| 起点 | 动作 | 观察要点 |
|---|---|---|
| 00:00 | 出舱 | 回头看舱壁，再朝着雪原走。三跳所在的冰谷从舱口就能看到。 |
| 01:01 | 升空与失速 | 第三跳落地后继续爬升。F1823 前冲减至约 11 米/秒，再转入俯冲。 |
| 01:21 | [穿山与滑停](轨迹图/穿山与滑停.jpg) | 正片保留原片六帧的穿山时长。白模轨迹台可选慢放补演，期间原片停住，出冰后恢复同步。 |
| 02:14 | [蓄力起飞](轨迹图/蓄力与起飞.jpg) | 蹬出后加速。[穿云](轨迹图/穿过凝结环.jpg)前后的约半秒，模型速度从约 396 增至 1,120 米/秒。 |
| 02:27 | 草原 | 掠过兽群，前方保留远山。 |
| 02:38 | [贴海](轨迹图/贴水.jpg) | 越过海崖下压，贴近浪尖后再加速。F3997 约 247 米/秒。 |
| 02:48 | [峡谷](轨迹图/峡谷.jpg) | 视线提前朝向岩拱出口，降低急转时的自动偏航和俯仰速度。 |
| 03:14 | 云顶与翻身 | 从悬停重启，冲出云层，侧身后继续滚转，最后背向地球。 |

## 选片与核验

在 PICO 4 Ultra 里选 **360° 单目 2D**。头部可以转动，位置跟随预设轨迹。想先感受翻转幅度时可用 [12 秒试看](复制12秒翻身试看到PICO.command)。同一目录内的复制脚本需要连接并授权 USB，写入后检查文件大小和 SHA-256，保留之前的影片。

{hquote}原帧率版 7680 × 3840，每秒 23.976 帧，时长 03:23.578。原片第 70,432 至 75,312 帧对应本片 F0 至 F4880。此次云层修复重新渲染了 1,549 个原片帧位及高帧率版对应的中间帧。其余 3,332 个原片帧位的编码画面与修复前的 05 版逐包一致。4,881 帧全部解码，未检出黑帧或持续 250 毫秒的冻结。英语原声保持 9,544 个 AAC 音频包，15 条简体中文字幕覆盖 887 个原片帧。头显中的字幕位于起始朝向前方。

[四路同步对照](FirstFlight_05_Quad_4K.mp4)的上排为电影原片和白模，下排为模拟头显视角和等距柱状全景。右下格由 8K 母版缩至 1920 × 960。想看原始分辨率和自由环顾效果，请使用 8K 全景文件。

[保留地平线稳定的 04 版](../04_远跃与太空/00_初次飞行_04.html)　[把 05 原帧率完整版复制到 PICO](复制05原帧率版到PICO.command)

以上检查在电脑上完成。画面是基于原片和三维模型的第一人称重建。电影镜头以外的环境、穿山内部和最后的姿态衔接包含推演。
"""
p=d/'05_全程轨迹复核.md'
for name in re.findall(r'\]\(([^)]+)\)',text):
 if '--partial' in sys.argv and name in ('00_初次飞行_05.html','FirstFlight_05_Quad_4K.mp4','FirstFlight_05_Review.html'):continue
 assert (d/name.split('#',1)[0]).exists(),name
tmp=p.with_suffix('.working');tmp.write_text(text);tmp.replace(p)
print('Report',p,p.stat().st_size)
