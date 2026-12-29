"""PICO line-of-sight and motion calibration room. Units metres, +Y up, +Z front."""
from pathlib import Path
import math,numpy as np
from PIL import Image,ImageFont,ImageDraw
from math import pi,sin,cos
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"work"
WORK.mkdir(exist_ok=True)
atlas=Image.new("L",(2048,2048))
d=ImageDraw.Draw(atlas)
def font(size,idx=2):return ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc",size,index=idx)
def paint(x,y,t,size,m=2,c=255,anchor='mm'):d.text((x,y),t,font=font(size,m),fill=c,anchor=anchor)
for i,(label,deg) in enumerate([("F O R W A R D","000°"),("R I G H T","090°"),("R E A R","180°"),("L E F T","270°")]):
    x=(i%2)*1024+512;y=(i//2)*512+256
    paint(x+16,y-49,deg,272,2)
    paint(x,y+126,label,48,5)
    for sign in (-1,1):
        for j in range(5):
            u=x+sign*(332+j*22)
            d.line((u,y+110,u,y+140-(j%2)*12),fill=225,width=5)
for i in range(8):
    x=(i%4)*512+256;y=1024+(i//4)*512+256
    paint(x,y-26,'%02d'%(i+1),292,2)
    paint(x,y+145,'S E C T O R',39,2)
atlas.save(WORK/'signs.png')
(WORK/'signs.bin').write_bytes(atlas.tobytes())
verts=[]
paper=(.88,.91,.91); stone=(.63,.71,.73); pearl=(.97,.965,.94)
iron=(.12,.20,.25);glass=(.028,.091,.124);metal=(.32,.43,.49);orange=(1.,.36,.085);blue=(.04,.53,.65)
tube=(.57,1.25,1.62);gold=(2.2,1.15,.48)
def tri(a,b,c,col,kind=0,uv=((0,0),(0,0),(0,0))):
    for P,U in zip((a,b,c),uv): verts.append([*P,*col,kind,*U])
def quad(a,b,c,e,col,kind=0,uv=(0,0,1,1)):
    u,v,s,t=uv
    tri(a,b,c,col,kind,((u,v),(s,v),(s,t)))
    tri(a,c,e,col,kind,((u,v),(s,t),(u,t)))
def cub(p,size,col=paper,k=0,R=None):
    o=np.asarray(p)
    h=np.array(size)*.5
    v=np.array([[-1,1,-1],[1,1,-1],[1,-1,-1],[-1,-1,-1],[-1,1,1],[1,1,1],[1,-1,1],[-1,-1,1]])*h
    if R is not None:v=v@R.T
    v=v+o
    for face in [(0,1,2,3),(5,4,7,6),(4,0,3,7),(1,5,6,2),(4,5,1,0),(3,2,6,7)]:
        quad(*(v[i] for i in face),col,k)
def Rz(a):return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def board(origin,width,height,direction,index,col=paper):
    x,y,z=origin;dx,dz=direction
    a=np.array([x,y,z]);h=np.array([0.,height*.5,0]);w=np.array([dx,0,dz])*width*.5
    if index<4:u=(index%2)*.5;v=(index//2)*.25;sw=.5
    else:u=((index-4)%4)*.25;v=.5+((index-4)//4)*.25;sw=.25
    quad(a-w+h,a+w+h,a+w-h,a-w-h,col,3,(u,v,u+sw,v+.25))
def ring(x,y,z,r0,r1,col,k=0,vertical=False,lo=0,hi=2*pi,n=120):
    def pt(t,r):return (x+r*cos(t),y+r*sin(t),z) if vertical else (x+r*cos(t),y,z+r*sin(t))
    for t,l in zip(np.linspace(lo,hi,n+1)[:-1],np.linspace(lo,hi,n+1)[1:]):quad(pt(t,r0),pt(t,r1),pt(l,r1),pt(l,r0),col,k)
# Entry bay. The floor, ceiling and lateral signs stay in place as the viewer moves.
cub((0,-.45,3),(10,.9,19),glass)
for i in range(-4,4):
    for j in range(-5,10):
        cub(((i+.5)*1.25,.008,(j+.5)*1.25),(1.238,.026,1.238),stone if abs(i+.5)>2 else paper,1)
for s in (-1,1):
    for x,w,c,k in [(4.8,.25,iron,0),(3.25,.085,blue,0),(2.9,.026,metal,0),(4.6,.08,tube,2)]:
        cub((x*s,.029,3),(w,.018,18),c,k)
    for z in np.arange(-5,12,.5):
        cub((s*3.5,.024,z),(.2 if int(z)==z else .1,.007,.04),iron)
    for z in [-5,-1.6,1.6,5.4,9.4,12.2]:
        cub((4.75*s,2.9,z),(.45,5.8,.39),pearl)
        cub((4.51*s,2.8,z),(.06,4.3,.09),tube,2)
        cub((4.75*s,.43,z),(.48,.8,.42),iron)
        cub((4.75*s,.85,z),(.48,.05,.42),orange)
        cub((4.0*s,5.48,z),(2.25,.55,.39),paper,0,Rz(s*-.7))
    for z in [-3.25,0,3.5,7.36,10.8]:
        cub((4.99*s,.59,z),(.2,1.18,4.1),paper)
        cub((4.85*s,1.18,z),(.3,.08,4.1),iron)
        cub((4.97*s,4.55,z),(.35,1.28,4.1),stone)
    cub((4.962*s,2.72,0),(.212,3.26,3.25),iron)
    cub((4.83*s,2.42,0),(.08,1.56,3.),glass)
    board((4.78*s,2.42,0),2.56,1.28,(0,-s),1 if s>0 else 3)
    cub((4.77*s,1.57,0),(.09,.045,2.98),orange if s==1 else blue)
    for k in range(9):
        cub((3.83*s,5.82,-5+k*2.06),(2.5,.31,2.03),pearl)
        cub((2.56*s,5.65,-5+k*2.06),(.07,.1,2.04),tube,2)
    for x in [1.5,2.21,2.34]:
        cub((x*s,5.9,3),(.065,.19,18.8),iron)
for z in np.arange(-6.1,12.5,1.6):
    cub((0,6.16,z),(10,.33,.21),paper)
cub((0,2.9,-6.36),(10,6,.34),paper)
cub((0,2.52,-6.1),(7.5,4.4,.29),iron)
cub((0,2.58,-5.92),(4.6,2.36,.16),glass)
board((0,2.58,-5.815),4.2,2.1,(-1,0),2)
cub((0,1.25,-5.885),(4.4,.052,.13),orange)
for x in (-3.2,-2.88,2.88,3.2):
    cub((x,2.52,-5.88),(.11,3.9,.17),tube,2)
for y,r0,r1,c in [(.034,1.16,1.20,iron),(.034,1.58,1.64,blue),(.034,2.12,2.136,iron),(.035,.23,.25,blue)]:
    ring(0,y,0,r0,r1,c)
for i in range(72):
    t=i*pi/36; ring(0,.037,0,1.68,2.08 if i%9==0 else 1.93 if i%3==0 else 1.82,orange if i==18 else iron,lo=t-.009,hi=t+.009,n=1)
for z in [0,3.8,6.4,9,11.6]:
    for s in [-1,1]:
        quad((0,.04,z+.48),(s*.49,.04,z-.04),(s*.49,.04,z-.24),(0,.04,z+.24),orange if z==0 else blue)
cub((0,4.62,8.5),(7.64,1.77,.44),glass)
cub((0,5.66,8.5),(8,.44,.78),pearl)
board((0,4.62,8.265),3.28,1.64,(1,0),0)
for s in [-1,1]:
    cub((s*2.74,4.55,8.25),(1.52,.082,.042),gold,2)
    cub((s*3.87,2.71,8.5),(.45,5.42,.92),iron)
    cub((s*3.59,1.93,8.5),(.08,3.7,.81),orange)
    cub((s*3.505,1.73,8.5),(.038,3.4,.63),tube,2)
# Series of independent exterior datum piers, coloured height marks and overhead arcs.
for i,z in enumerate([17,26,39,57,81,112,149,193]):
    sep=5.4+i*.78
    top=6.8+i*1.85
    for s in (-1,1):
        x=sep*s
        cub((x,(top-3)/2,z),(1.68,top+3,2.1),pearl)
        cub((x,(top-3)/2,z+1.1),(1.73,top+3,.28),iron)
        cub((x-.855*s,(top-3)/2,z),(.057,top+3,.54),metal)
        cub((x-.9*s,(top-3)/2,z-.52),(.05,top+3,.12),tube,2)
        cub((x,top-1.1,z),(1.76,2.14,2.22),glass)
        board((x,top-1.1,z-1.12),1.61,1.61,(1,0),i+4)
        board((x,top-1.1,z+1.29),1.61,1.61,(-1,0),i+4)
        cub((x,top+.03,z),(1.83,.16,2.32),orange if s>0 else blue)
        for y in np.arange(-.2,top-2.58,.6):
            cub((x-.65*s,y,z-1.065),(.32,.075,.048),metal)
        cub((x,-1.36,z),(3.8,3.4,4.4),stone)
        cub((x,.35,z),(3.92,.08,4.62),iron)
        cub((x,.45,z),(3.94,.09,4.64),orange if s>0 else blue)
    if i in [1,4,7]:
        for j in range(24):
            theta=(j+.5)*pi/24
            center=(sep*cos(theta),top+sep*sin(theta)*.59,z)
            arc=np.array([sep*(cos(j*pi/24)-cos((j+1)*pi/24)),sep*.59*(sin(j*pi/24)-sin((j+1)*pi/24))])
            R=Rz(math.atan2(arc[1],arc[0]))
            cub(center,(np.linalg.norm(arc)+.055,.55,1.6),stone if j%4==0 else pearl,0,R)
            cub((center[0],center[1],z-.85),(np.linalg.norm(arc)*.86,.075,.12),gold if j in [11,12] else tube,2,R)
# Parallax in side views and a scale reference behind the station.
# Datum at the far end. Concentric in the forward view at rest.
for r,w,c in [(12,.25,iron),(11.45,.115,blue),(11.15,.05,metal)]:
    for side in (1,-1):
        ring(0,14.28,235+.01*side,r-w,r,c,0,True,n=200)
for i in range(60):
    t=i*pi/30
    ring(0,14.28,235,9.65 if i%5==0 else 10.45,10.99,orange if i%15==0 else iron,0,True,lo=t-.009,hi=t+.009,n=2)
for s in (-1,1):
    cub((s*12,6,235.3),(.56,18,.69),stone)
    cub((s*12,14.28,235.3),(.59,1.33,.74),orange)
    cub((s*8.32,14.28,235.2),(7.7,.16,.2),iron)
cub((0,14.28,235.2),(10.,4.8,.51),glass)
board((0,14.28,234.91),8.8,4.4,(1,0),0)
rng=np.random.default_rng(81)
for s in (-1,1):
    for j in range(56):
        x=s*rng.uniform(32,190);z=rng.uniform(-126,372)
        w=rng.uniform(3.6,12);h=rng.uniform(2,18)+abs(x)*.08
        cub((x,h*.5-3,z),(w,h,w),paper if j%4 else stone)
        cub((x,h-3,z),(w+.05,.21,w+.05),metal)
        if j%4==0: cub((x,h-4,z),(w+.09,.37,w+.09),orange if s>0 else blue)
    for j in range(-8,32):
        x=s*(18+.015*j*j);z=j*8
        cub((x,-.5,z),(.44,4.5,.44),iron)
        cub((x,1.8,z),(.48,.28,.48),orange if s>0 else blue)
        cub((x,2.12,z),(.41,.36,.41),tube,2)
# User-facing camera track for procedural renderer and optional Blender inspection
def ease(x): x=np.clip(x,0.,1.);return x*x*x*(x*(x*6-15)+10)
def trajectory(t):
    # Integral of a smooth velocity envelope, then slow to a halt.
    q=np.clip((t-2.8)/2,0,1)
    z=2.05*(2*(q**3-.5*q**4)+np.maximum(0,t-4.8))
    stop=np.clip((t-20.0)/1.6,0,1)
    z-=2.05*(1.6*(stop**3-.5*stop**4)+np.maximum(0,t-21.6))
    z+=160*ease((t-8)/13)
    return np.array([.65*np.sin((t-10)*.65)*ease((t-10)/4)*(1-ease((t-16)/5)),1.68+12.6*ease((t-8.9)/10.5),z])
if __name__=='__main__':
    np.array(verts,dtype='<f4').tofile(WORK/'geo.bin')
    pos=np.stack([trajectory(i/60) for i in range(22*60)],axis=0)
    pos.astype('<f4').tofile(WORK/'path.bin')
    np.savetxt(WORK/'path.csv',pos,fmt='%.6f',delimiter=',',header='x_m,y_m,z_m')
    print(len(verts)//3,'triangles',pos.min(axis=0),pos.max(axis=0))
    for z in [8.5,12.5,17,26,39,57,81,112,149,193]:
        j=np.argmin(abs(pos[:,2]-z));print(round(j/60,2),pos[j])
