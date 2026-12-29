"""Typography for a split-screen video. Bottom scale shows the viewing direction, not flight distance."""
import csv, math, sys, os
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageFont, ImageDraw
ROOT=Path(__file__).resolve().parent
rows=list(csv.reader(open(ROOT/'frames.csv',encoding='utf-8-sig')))[1:]
view=[(int(f),float(x),float(y)) for f,x,y in csv.reader(open(ROOT/'view.tsv'),delimiter='\t')]
assert len(rows)==len(view)==4881 and all(int(r[0])==i==view[i][0] and int(r[4])==2002*i for i,r in enumerate(rows))
W=3840
MINT='#77f5dc'
WHITE='#f6fafc'
GRAY='#bdcad4'
INK='#081119'
ORANGE='#ffb07a'
DARK=(7,19,29,183)
@lru_cache(maxsize=40)
def font(key,size):
    f,i={'zh':('STHeiti Medium',1),'li':('STHeiti Light',1),'m':('Menlo',0),'b':('Menlo',1),'e':('HelveticaNeue',1)}[key]
    return ImageFont.truetype('/System/Library/Fonts/'+f+'.ttc',size,index=i)
def text(d,at,t,size=30,c=WHITE,style='zh',anchor='lm'):
    d.text(at,t,font=font(style,size),anchor=anchor,fill=c)
def colon(d,x,y):
    d.line((x,y-13,x,y+13),width=2,fill='#798690')
def cam(d,x,y):
    d.rounded_rectangle((x-20,y-13,x+8,y+13),radius=5,outline=MINT,width=3)
    d.line([(x+9,y-4),(x+20,y-11),(x+20,y+11),(x+9,y+5)],width=3,fill=MINT,joint='curve')
def cube(d,x,y):
    p=[(x-17,y-10),(x,y-20),(x+17,y-10),(x+17,y+10),(x,y+20),(x-17,y+10),(x-17,y-10)]
    d.line(p,width=3,fill=MINT,joint='curve')
    d.line([p[0],(x,y),p[2]],width=3,fill=MINT)
    d.line([(x,y),p[4]],width=3,fill=MINT)
def globe(d,x,y):
    d.ellipse((x-18,y-18,x+18,y+18),outline=MINT,width=3)
    d.ellipse((x-8,y-18,x+8,y+18),outline=MINT,width=2)
    d.line((x-18,y,x+18,y),fill=MINT,width=2)
def badge(d,l,r,y=66):
    d.rounded_rectangle((l,y-31,r,y+31),radius=16,fill=DARK,outline=(230,240,255,65),width=1)
@lru_cache(maxsize=7)
def template(shot,title,stage):
    a=Image.new('RGBA',(W,176))
    d=ImageDraw.Draw(a)
    cam(d,65,67);text(d,(108,67),'电影原片',34)
    colon(d,272,67);text(d,(305,67),f'{int(shot):02d}',33,MINT,'b')
    text(d,(359,67),'/ 46',26,GRAY,'m');text(d,(462,67),title,32)
    colon(d,1730,67)
    x=1920+43;end=x+int(252+font('zh',28).getlength(stage))
    badge(d,x,end);cube(d,x+40,66)
    text(d,(x+76,66),'白模预演',29)
    colon(d,x+212,66);text(d,(x+232,66),stage,28,WHITE,'li')
    offset=415 if int(shot)==46 else 0
    badge(d,3481-offset,3797-offset)
    text(d,(3506-offset,66),'估速',26,GRAY)
    d.rectangle((0,116,3839,175),fill=INK)
    globe(d,64,146)
    text(d,(103,146),'8K',31,WHITE,'e')
    text(d,(157,146),'全景源片',30)
    colon(d,307,146)
    text(d,(336,146),'360° 展开',28,WHITE)
    text(d,(1878,146),'7680 × 3840  →  1920 × 960',25,GRAY,'m','rm')
    text(d,(958,146),'◆  PICO 水平朝向',24,MINT,'zh','mm')
    return a
def gfx(i):
    r=rows[i]
    sheet=template(r[6],r[7],r[5]).copy()
    d=ImageDraw.Draw(sheet)
    text(d,(1692,67),r[3][3:],31,WHITE,'m','rm')
    text(d,(1878,67),f'F{i:04d}',32,MINT,'b','rm')
    offset=415 if int(r[6])==46 else 0
    vel=float(r[17])
    unit='m/s';reading=f'{vel:.1f}'
    if vel>=1000:reading=f'{vel/1000:.2f}';unit='km/s'
    text(d,(3678-offset,66),reading,29,WHITE,'b','rm')
    text(d,(3774-offset,66),unit,26,GRAY,'m','rm')
    # FOV bracket on its own strip, without covering the equirectangular image.
    yaw=view[i][1]; x=(round(960+yaw*1920/360))%1920
    for delta in (-1920,0,1920):
        start=max(0,x+delta-272);end=min(1919,x+delta+272)
        if end>=start:
            d.rectangle((1920+start,116,1920+end,123),fill='#398a89')
    for deg in range(-165,180,15):
        xp=2880+round(deg*1920/360)
        if deg%90: d.line((xp,120,xp,128 if deg%45 else 133),fill='#617989',width=2)
    for dx,label,alignment in [(40,'后方','lm'),(480,'左侧','mm'),(960,'正前','mm'),(1440,'右侧','mm'),(1880,'后方','rm')]:
        text(d,(1920+dx,149),label,25,WHITE if dx==960 else GRAY,'zh',alignment)
    for s in (-1920,0,1920):
        xx=1920+x+s
        if 1930<=xx<3830:
            d.polygon([(xx-10,116),(xx+10,116),(xx,131)],fill=MINT)
    return sheet
if __name__=='__main__':
    start,n=map(int,sys.argv[1:3])
    for i in range(start,start+n):sys.stdout.buffer.write(gfx(i).tobytes())
