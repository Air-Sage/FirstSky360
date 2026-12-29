from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,os
root=Path(__file__).resolve().parents[2]
os.chdir(root)
folder=Path('work/v2')
def page(start,end,step,col,w,out):
 frames=list(range(start,end,step))
 h=round(w*804/1920)
 result=Image.new('RGB',(w*col,(h+19)*((len(frames)+col-1)//col)),(10,17,23))
 pen=ImageDraw.Draw(result)
 font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',13)
 for j,f in enumerate(frames):
  v=Image.open(folder/'recheck'/f'{f}.jpg')
  x=(j%col)*w;y=(j//col)*(h+19)
  result.paste(v.resize((w,h),Image.Resampling.LANCZOS),(x,y))
  pen.text((x+6,y+h+1),str(f)+'   '+str(f+70432)+'   %.3f'%((f+70432)*1001/24000),font=font,fill='#dfedf5')
 result.save(folder/(out+'.jpg'),quality=94)
if __name__=='__main__':
 page(1792,2192,8,5,280,'overview')
 for f in range(1880,2120,24):page(f,f+24,1,4,345,'part%d'%f)
