"""Diagnostic contact sheet of temporary model renders."""
from pathlib import Path as P
from PIL import Image,ImageDraw,ImageFont
import numpy as np
imgs=sorted(P().glob('model????.jpg'))
for page in range(0,len(imgs),50):
 screen=Image.new('RGB',(5*212,10*137),(17,20,24))
 draw=ImageDraw.Draw(screen)
 for j,p in enumerate(imgs[page:page+50]):
    image=Image.open(p);image.thumbnail((211,119))
    x,y=j%5*212,j//5*137
    screen.paste(image,(x,y))
    t=np.array(image).astype('f')
    draw.text((x+8,y+118),p.stem[5:]+' '+str(int(t.std())),fill=(255,223,169))
 screen.save('sheet%d.jpg'%(page//50),quality=88)
