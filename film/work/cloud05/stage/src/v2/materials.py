"""Measured in metres, two repeatable material tiles and one atlas per casting."""
import numpy as np,cv2,os
from pathlib import Path
root=Path(__file__).resolve().parents[2];os.chdir(root)
out=Path('assets/wardrobe');rng=np.random.default_rng(487)
def gate(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3.-2*t)
def bell(t,w): return np.exp(-(t/w)**2)
def save(name,rgb,h):
 # Store color in display space and an independent tangent-space height map.
 cv2.imwrite(str(out/(name+'.jpg')),np.uint8(np.clip(rgb[:,:,::-1],0,255)),[cv2.IMWRITE_JPEG_QUALITY,96])
 cv2.imwrite(str(out/(name+'_depth.png')),np.uint8(np.clip(h,0,1)*255))
def tile():
 y,x=(np.indices((512,512))+.5)/512.
 p=16*x+.5*np.floor(16*y);q=16*y
 u=p%1.-.5;v=q%1.-.5
 r=np.hypot(u*(.981+.285*v),1.08*v-.056+.39*u*u)
 link=bell(r-.331,.069);ridge=bell(r-.356,.036)*(.86-v*.74)
 thread=.066*np.cos(2*np.pi*(179.*x+31*y))+.045*np.cos(2*np.pi*(37*x-224*y))+.077*rng.standard_normal(r.shape)
 detail=.33+.49*link+.104*ridge-.18*bell(r,.15)+.24*thread
 col=(.673+link*.39+ridge*.29+.29*thread-.21*bell(r,.191))
 save('scale',col[:,:,None]*[29.,61.,82.],detail)
 n=.49+.18*np.sin(643.399*x)*np.sin(703.717*y)+.08*rng.standard_normal(r.shape)+.097*np.cos(1447*x+1447*y)
 cloth=(.71+.44*n)[:,:,None]*[132.,22.,28.]
 save('pile',cloth,n)
def cast():
 with open(out/'crest.bin','rb') as src:
    n,m=np.fromfile(src,'<u4',2)
    c=np.fromfile(src,'<f4').reshape(n+1,m+1,4)
 y,x=(np.indices((676,1040))+.5)/1.3
 half=np.maximum(.001,np.minimum(250+y*150/135,400*(520-y)/385))
 a=(((x-400)/half+1)*m*.5).astype('f');b=np.interp(y,520*c[:,0,1],np.arange(n+1)).astype('f')
 z=cv2.remap(c[:,:,2:],a,b,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);rel=z[:,:,0];dist=z[:,:,1]
 edge=np.minimum(y,np.minimum((250+y*(150/135)-np.abs(x-400))*.669,(400*(520-y)/385-np.abs(x-400))*.694))
 gold=gate(-1.61,2.08,dist);brim=bell(edge-11.2,3.2);bevel=bell(dist+5.6,3.7)
 groove=bell(edge-19.1,2.87)+bell(dist-2.81,2.99)
 ring=bell(np.hypot((x*.141875+.5*np.floor(y*.1596))%1-.5,(y*.1596)%1-.5)-.31,.067)
 stains=cv2.GaussianBlur(rng.standard_normal(x.shape),(0,0),6)*1.34
 scuff=rng.standard_normal(x.shape)*.031+stains
 brass=np.array([185.,139.,68.])*(.81+.19*ring+.28*scuff)[:,:,None]
 copper=np.array([132.,22.,26.])*(.88+.042*ring+.81*scuff)[:,:,None]
 pigment=brass*gold[:,:,None]+copper*(1-gold[:,:,None])
 pigment+=(.63*brim+.37*bevel)[:,:,None]*[55.,36.,18.]
 pigment*=np.clip(1.-.364*groove,.52,1.)[:,:,None]
 save('shield',pigment,.16+.087*rel+.133*ring*(.29+.71*gold)+.23*scuff+.08*brim-.079*groove)
if __name__=='__main__':tile();cast()
