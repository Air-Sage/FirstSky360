from pathlib import Path as P
import sys,json,base64
shots=[
(975,'张掌','迎光张掌','指尖向外舒展。这里看指缝的弧度、掌纹和拇指根部，尤其是掌心连接腕口的位置。'),
(1018,'合指','拇指最后扣合','四指先向掌心卷入，再由拇指压住食指和中指。切到右手，可以看清指甲朝向和各指的弯曲顺序。'),
(1548,'起飞','双拳向前','原片从正面看见两拳。第一视角把镜头放在双眼之间，手腕略向内转，保留中指较高、小指较低的轮廓。'),
(1582,'云下','云下加速','观察双拳上缘的高低变化和虎口。拖动白线经过山脊上方，还能看到云底原有的横向波纹明显减弱。'),
(2218,'撑冰','把重量压在冰面','右掌撑在冰沿。先看小指与无名指的方向，再看腕部弯折时皮肤如何接入护腕。原片从崖外仰拍，第一视角从上方俯视。'),
(3026,'触雪','拳峰先着地','四指已经卷紧，拇指还悬在外侧。以离雪面 1 毫米为接触范围，这是右拳首次进入接触范围的一帧。'),
(3050,'蓄力','拇指抵住指节','拇指随后弯下，指腹扣住已经卷曲的手指。前臂向外移开，第一视角能看清指甲、指缝和受力的拳峰。'),
(4634,'松拳','云顶悬停时松开手','手腕带动手掌转向，手指逐渐舒展。切换左右手可分别检查指尖和掌背。到 F4686 才开始翻身。')]
def jpg(p):return 'data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode()
qa=P('work/qa')
tag=sys.argv[1] if len(sys.argv)>1 else 'close'
rows=[]
for f,short,title,note in shots:
    keys=['head','right']+(['left']if f not in (3026,3050)else[])
    data={key:[jpg(qa/name/f'{f}_{key}.jpg') for name in ('before',tag)] for key in keys}
    rows.append(dict(frame=f,short=short,title=title,note=note,images=data,source=jpg(qa/'source'/f'{f}.jpg')))
more='<a href="00_初次飞行_06.html">看正片 ↗</a>'if '--guide'in sys.argv else '<a href="FirstFlight_06_Hand.blend">Blender ↗</a>'
note='05 取自云层修复前的成片，06 为同机位的 8K 渲染抽帧。右侧原片只对齐时刻，视角不同。' if tag in ('close','loaded','pivot') else '左图取自云层修复前的 05 版，右图取自 06 版。两图均从原帧率 8K 成片按相同视角取样。电影参考只对齐时刻，视角不同。'
src=P('src/hand06/compare.html').read_text().replace('%%DATA%%',json.dumps(rows,separators=(',',':'),ensure_ascii=False)).replace('%%MORE%%',more).replace('%%NOTE%%',note)
file=P('../../../delivery/06_手部重制/02_同帧对照.html');tmp=file.with_suffix('.part')
tmp.write_text(src);tmp.replace(file)
print(file,file.stat().st_size)
