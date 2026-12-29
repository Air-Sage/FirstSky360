"""Blender-only route atlas and elevation profile, entirely in the auxiliary
layer. Measured from the active native path. All positions are in metres.
The plan looks down world Z with world Y horizontally to the right."""
import math
import numpy as np
import bpy
from functools import lru_cache

@lru_cache(maxsize=1)
def common():
    # Populated with static meshes shared by the two scene clocks.
    return {},{}

def atlas(h,group,prefix,q,cam):
    design=h.gorge()
    origin=design.center.copy()
    # Local drawing coordinates run right along the valley, up toward -X.
    # The upper panel shows the actual horizontal plan. The lower graph has
    # a shared 1:1 horizontal-to-vertical scale measured against ground arc.
    rows=np.flatnonzero(q[::2,7]==3)
    path=q[2*rows][:,[0,2,1]].astype(float)
    frames=q[2*rows,3].astype(int)
    mileage=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
    assert np.isclose(mileage[-1],design.horizontal)
    centre=origin[1]
    span=max(1.,np.ptp(path[:,1]))
    chart_x0=centre-.5*mileage[-1]
    height=origin[0]+1110.
    z0=origin[2]+710.
    panel=origin[0]-400.
    bank,colors=common()
    def pigment(key,rgb):
        if key not in colors:colors[key]=h.material('里程 · '+key,rgb)
        return colors[key]
    ink=pigment('石墨',(.022,.035,.057))
    ocean=pigment('谷蓝',(.012,.324,.527))
    bright=pigment('火橙',(.946,.157,.021))
    white=pigment('雪白',(.97,.989,.998))
    faint=pigment('浅格',(.525,.608,.673))
    smoke=pigment('图纸',(.86,.903,.924))
    def put(label,make,mat=None):
        data=bank.get(label)
        if data is None:
            data=make()
            if mat:
                data.materials.clear()
                data.materials.append(mat)
            bank[label]=data
        o=h.link(group,prefix+'里程 · '+label,data,True)
        o.show_in_front=False
        return o
    def line(label,points,weight,col,loop=False):
        return put(label,lambda:h.track_curve('里程 · '+label,points,weight,22,loop),col)
    def xy(x,y,z):
        return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
    def text(label,caption,x,y,size,color=ink,align='CENTER'):
        def make():
            data=bpy.data.curves.new('里程 · '+label,'FONT')
            data.body=caption
            data.size=size
            data.align_x=align
            data.align_y='CENTER'
            data.space_character=1.03
            data.resolution_u=4
            return data
        o=put(label,make,color)
        o.location=(x,y,z0+120)
        o.rotation_euler.z=math.pi/2
        return o
    def box(label,x0,x1,y0,y1,z,color):
        corners=[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]
        return put(label,lambda:h.geometry('里程 · '+label,corners,[(0,1,2),(2,3,0)],0),color)
    def ring(label,x,y,z,r,weight,color):
        theta=np.arange(48)*math.tau/48
        p=xy(np.sin(theta)*r,np.cos(theta)*r,0.)
        o=line(label,p,weight,color,True)
        o.location=(x,y,z)
        return o
    # Build a small gridded hypsometric relief from the two actual block
    # banks. It is an index, not a second collision surface. The original
    # rock tower and arch meshes remain available unmodified in 02.
    def make_relief():
        with np.load(h.WORK/'block3.npz') as data:
            points=data['v'][np.unique(data['tri'][data['mat']==30])]
        zs=np.unique(points[:,2])
        rows=points.reshape(2,len(zs),-1,3)
        assert np.all(rows[:,:,:,2]==zs[None,:,None])
        dx=np.linspace(origin[0]-548.,origin[0]+548.,128)
        dz=np.linspace(centre-.54*span,centre+.54*span,460)
        a,b=np.searchsorted(zs,[dz[0],dz[-1]])
        cells=rows[:,a-1:b+1].transpose(1,0,2,3).reshape(b-a+2,-1,3)
        values=np.array([np.interp(dx,row[idx,0],row[idx,1])
                         for row in cells for idx in [np.argsort(row[:,0])]])
        y=np.array([np.interp(dz,zs[a-1:b+1],col) for col in values.T]).T
        grid=xy(dx[None,:]-400.,dz[:,None],y)
        ids=np.arange(y.size).reshape(y.shape)
        tri=h.surface_triangles(ids)
        levels=np.searchsorted([11,28,44,72,93,119,150,185,225],y.ravel()[tri].mean(1))
        m=h.geometry('里程 · 河谷高程',grid.reshape(-1,3),tri,0,True)
        m.materials.clear()
        for i,k in enumerate(np.linspace(0.,1.,10)):
            shade=(1.-k)*np.array([.114,.206,.255])+k*np.array([.879,.858,.748])
            m.materials.append(pigment('地貌 %02d'%i,tuple(shade)))
        m.polygons.foreach_set('material_index',levels.astype('i'))
        return m
    put('河谷高程',make_relief)
    xmin,xmax=origin[0]-1190.,origin[0]+1380.
    ymin,ymax=centre-.588*span,centre+.588*span
    box('图底',xmin,xmax,ymin,ymax,-850.,smoke)
    box('图框',xmin-22,xmax+22,ymin-22,ymax+22,-880.,ink)
    xleft=origin[0]-1073.
    text('时间范围','F%d  /  F%d'%(frames[0],frames[-1]),xleft,ymin+211,123,align='LEFT')
    text('投影里程','%.2f km'%(mileage[-1]/1000.),xleft,ymax-224,122,align='RIGHT')
    # Drawn width is graphic in 06 only. In 02 the route keeps its exact XYZ.
    plan=xy(path[:,0]-400.,path[:,1],z0)
    graph=xy(height-path[:,2],chart_x0+mileage,z0)
    base=height
    for level in (0,250,500):
        line('水平线 %d'%level,xy(base-level,[chart_x0,chart_x0+mileage[-1]],z0-55),3.7,faint)
        text('刻度 %d'%level,'%d'%level,base-level,chart_x0-98.,75.,align='RIGHT')
    for tick in range(0,int(mileage[-1]),1000):
        y=chart_x0+tick
        line('公里线 %d'%tick,xy([base-520.,base+25.],y,z0-65),3.1,faint)
        text('公里值 %d'%tick,('%d km'%(tick//1000)) if tick else '0',base+115.,y,83.)
    text('高程单位','m',base-685.,chart_x0-97.,79.,align='RIGHT')
    text('末端高度','%.0f m'%path[-1,2],base-path[-1,2],chart_x0+mileage[-1]-135.,105.,align='RIGHT')
    line('投影轮廓',plan-[0.,0.,42.],29.,white)
    for k,stage in enumerate(m for m in h.STAGES if m['scene']==3):
        a,b=np.searchsorted(frames,[stage['f'],stage['e']])
        color=(ocean,bright)[k%2]
        for label,trace,width in [('投影',plan,16.),('高度',graph,12.)]:
            o=line('%s %02d'%(label,k+1),trace[a:b+1],width,color)
            o['起点 F']=int(frames[a]);o['末点 F']=int(frames[b-1])
    for f in (4130,4334,design.clock):
        i=int(np.searchsorted(frames,f))
        x,y,_=plan[i]
        # Label the actual horizontal coordinates on the plan. The
        # lower plot uses cumulative distance instead of world Y.
        offset=.0 if f!=design.clock else -125.
        line('注记 F%d'%f,xy([x+58.,panel+539.],y,z0+15),4.,white)
        ring('节点 F%d'%f,x,y,z0+24.,42.,12.,white)
        text('节点值 F%d'%f,'F%d'%f,panel+637.,y+offset,91.)
    for label,trace,r in [('平面定位',plan,81.),('高程定位',graph,57.)]:
        spot=ring(label,0.,0.,0.,r,16.,ink)
        keys=np.vstack((trace[0],trace,trace[-1]))
        h.key(spot,'location',np.r_[1,rows+1,len(q)//2],keys+[0.,0.,84.])
        spot['移动标记']=True
        spot['始帧 F']=int(frames[0])
        spot['末帧 F']=int(frames[-1])

