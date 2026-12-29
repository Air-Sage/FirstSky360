"""Publish same-frame comparisons from active-area film frames and separately rendered VR viewports."""
import sys,os,json,subprocess as sp
from pathlib import Path
root=Path(__file__).resolve().parents[2]
os.chdir(root);sys.path.insert(0,'src')
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np
from see import samples,view
from shotcheck import movie
from functools import lru_cache
@lru_cache(None)
def font(size,lang=0):
 return ImageFont.truetype('/System/Library/Fonts/'+('Menlo' if lang else 'STHeiti Medium')+'.ttc',size,index=0 if lang else 1)
width=660
height=round(width*804/1920)
res=Image.Resampling.LANCZOS
frames=[(1937,0,0,96,'逼近山脊'),(1955,0,0,108,'山体遮挡'),(1961,180,29,103,'回看破口'),(2107,17,-13,82,'右手撑冰'),(2740,0,0,92,'雪峰逆光'),(3060,10,-11,83,'拳头压雪')]
def pair():
 a={k:(y,b,h,s) for k,y,b,h,s in frames}
 folder=Path('work/revision/plates');folder.mkdir(exist_ok=True)
 for k,m in movie(list(a),True):
  Image.fromarray(m[:,:,::-1]).resize((width,height),res).save(folder/f'film{k}.jpg',quality=95)
 for k,arr in zip(a,samples(list(a),5016,3)):
  y,b,h,_=a[k]
  img=view(arr,width,height,y,b,h)
  Image.fromarray(img[:,:,::-1]).save(folder/f'new{k}.jpg',quality=96)
 for k in a:
  y,b,h,_=a[k]
  raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-ss',f'{k*1001/24000-.003:.9f}','-hwaccel','videotoolbox','-threads','2','-i','delivery/FirstFlight_8K_360.mp4','-vf','scale=5016:2508:in_color_matrix=bt709:flags=area,format=bgr24','-frames:v','1','-f','rawvideo','pipe:1'])
  arr=np.frombuffer(raw,'uint8').reshape(2508,5016,3)
  Image.fromarray(view(arr,width,height,y,b,h)[:,:,::-1]).save(folder/f'prev{k}.jpg',quality=96)
 W=width*3+4*22; H=160+len(a)*(height+69)+42
 page=Image.new('RGB',(W,H),'#10171e')
 pen=ImageDraw.Draw(page)
 def text(x,y,m,c,size,n=0):pen.text((x,y),m,c,font=font(size,n),anchor='lm')
 text(23,55,'初次飞行   /   穿山与着陆','#eff4f7',39)
 text(W-416,58,'TAKE 20–30     23.976 FPS','#91a6b9',24,1)
 for i,txt in enumerate(['原片外景与特写','上一版第一人称','新版第一人称试渲染']):
  x=22+(width+22)*i;text(x,122,txt,'#6de2cf' if i==2 else '#bccbd4',26)
 for i,(k,(az,el,h,name)) in enumerate(a.items()):
  y=153+i*(height+69)
  for j,mode in enumerate(['film','prev','new']):
   x=22+(width+22)*j
   page.paste(Image.open(folder/f'{mode}{k}.jpg'),(x,y))
  text(22,y+height+29,f'F{k:04d}','#73dbca',23,1)
  text(144,y+height+30,name,'#e9f1f7',23)
  text(22+(width+22),y+height+30,'同一帧与观察方向','#9fb6c8',21)
  text(22+2*(width+22),y+height+30,'转向 %+d°    仰角 %+d°    水平视场 %d°'%(az,el,h),'#c3d1dc',21)
 text(22,H-30,'帧号从出舱片段开始计。F1952–1957 人物被遮挡，山体内部的形状和视线按出入方向推算。','#96abbc',21)
 page.save('work/revision/同帧试渲染对照.jpg',quality=95)
if __name__=='__main__':pair()

