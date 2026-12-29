"""Build the dual-clock, self-contained Blender white model.

From film/ with Blender 4.5 LTS:
  Blender -b --factory-startup -t 1 --python-exit-code 5 -P src/blender.py
Writes work/blender/edition/FirstFlight_Camera.blend. Append -- --publish to
replace delivery/FirstFlight_Camera.blend after generation. Rebuilding requires
local Clang++, assets/wardrobe, work/path.bin, work/block*.npz,
work/track_speed.json and work/score.json. Uses work/set0.vtx and
work/set0.idx when present. If just the index cache is missing, regenerate
the ridge suffix. If both have been reclaimed, verify the in-memory stream
against work/revision/rim/continuity/cache-proof.json. Both regeneration
paths use system Python 3, NumPy and SciPy instead of Blender's Python.
The Web material constants are
read as data from src/v2/perform.py and src/spatial/performer.js.

No external services, handlers, drivers, auto-run scripts, textures, audio or
cache references are required when the saved file is opened. Camera poses are
sampled from the same binary tables consumed by the Metal renderer. Coordinates
(x,y,z) become (x,z,y). Blender starts at 1; project frame numbers start at 0.
"""
from pathlib import Path
from functools import lru_cache
import hashlib
import bpy, json, math, os, sys, subprocess
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
import types
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'src'))
import blender_rig, blender_atlas
WORK = ROOT / "work" 
TEMP = WORK / "blender/edition"
TEMP.mkdir(parents=True,exist_ok=True)
DEST = ROOT / "delivery/FirstFlight_Camera.blend"
FPS = 24000 / 1001
SETS = ["北极冰原与侦察舰","东非草原","海岸与浅海","峡谷与岩拱","云顶","近地轨道"]
CUTS = json.loads((WORK/"score.json").read_text())["groups"]
STAGES = json.loads((WORK/"track_speed.json").read_text())["stages"]
CAM, PATH, SLICE = "01 视点 · 纯白模", "02 航迹 · 人物", "03 穿山 · 剖面"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.edit.use_global_undo = False
# Save the file as a normal interactive project, regardless of build CPU limits.
def say(*args):
    print(*args, flush=True)


def ease(t, a, b):
    x = np.clip((t-a)/(b-a), 0, 1)
    return x*x*(3-2*x)


def key(data, field, times, values, index=None, jumps=(), constant=False):
    """Insert F-curves in bulk. Never interpolate across a geographic cut."""
    t = np.asarray(times, dtype='f')
    v = np.asarray(values)
    assert len(v) == len(t) and np.all(np.diff(t)>0) and np.isfinite(v).all()
    if v.ndim == 1:
        v = v[:,None]
    indices = [index] if index is not None else ([-1] if v.shape[1] == 1 else range(v.shape[1]))
    interp = np.full(len(t), int(not constant), dtype='i')
    for j in jumps:
        k = np.searchsorted(t, j)
        if 0 < k < len(t):
            interp[k-1] = 0
    for col, idx in enumerate(indices):
        data.keyframe_insert(data_path=field,index=idx,frame=float(t[0]))
        action = data.animation_data.action
        action.name = data.name + " · 时序"
        slot = data.animation_data.action_slot
        channels = action.layers[0].strips[0].channelbag(slot).fcurves
        fc = next(c for c in channels if c.data_path==field and c.array_index==max(0,idx))
        pts = fc.keyframe_points
        assert len(pts)==1
        pts.add(len(t)-1)
        pts.foreach_set("co",np.column_stack((t,v[:,col])).astype('f').ravel())
        pts.foreach_set("interpolation",interp)
        fc.update()


def visible(o, start, end, helper=False):
    # Half-open Blender-frame intervals. The outliner eye remains available.
    for field in (['hide_viewport'] if helper else ['hide_viewport','hide_render']):
        key(o,field,(0,start,end),(1,0,1),constant=True)
    if helper:
        o.hide_render = True


def collection(parent,name,color='NONE',helper=False):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    c.color_tag = color
    c.hide_render = helper
    return c


def link(parent,name,data,helper=False):
    obj = bpy.data.objects.new(name,data)
    parent.objects.link(obj)
    if helper:
        obj.hide_render = True
        obj.show_in_front = True
    return obj


def material(name, rgb, glow=0.):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb,1.)
    m.roughness = .76
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value = m.diffuse_color
    p['Roughness'].default_value = .76
    if glow:
        p['Emission Color'].default_value = m.diffuse_color
        p['Emission Strength'].default_value = glow
    return m


M = [material(*a) for a in [
    ('雪原',(.82,.87,.92)),('舱壁',(.29,.34,.38)),('深槽',(.11,.14,.17)),
    ('金属肋骨',(.54,.58,.61)),('灯条',(.87,.95,1),1.4),('岩石',(.51,.54,.57)),
    ('向阳雪面',(.74,.8,.85)),('压实冰',(.44,.60,.67),.066),
    ('冰棱',(.71,.85,.89),.14),('深冰',(.29,.46,.57),.10),
    ('草地',(.6,.64,.61)),('树冠',(.34,.41,.39)),('树干',(.25,.26,.26)),
    ('海面',(.33,.43,.51)),('云层',(.93,.95,.99)),('地球',(.49,.57,.63)),
    ('角色 · 釉蓝',(.034,.15,.29)),('角色 · 暗红披风',(.72,.049,.03)),
    ('角色 · 象牙',(.93,.84,.68)),('航线 · 冰蓝',(.008,.55,.96)),
    ('航线 · 朱砂',(.99,.22,.018)),('航线 · 翠绿',(.012,.71,.47)),
    ('破口 · 暖金',(.99,.56,.044)),('岩脊 · 深面',(.23,.32,.37)),
    ('剖面 · 冻雪',(.74,.84,.87)),('剖面 · 青冰',(.47,.63,.7)),
    ('剖面 · 谷底基岩',(.30,.39,.46)),('剖面 · 边缘',(.68,.78,.84)),
    ('剖面 · 沉积纹',(.395,.57,.63)),('剖面 · 冬雪纹',(.65,.76,.79))]]
MATERIAL = np.full(50,5,dtype='i')
for kind,slot in {1:0,2:5,3:6,4:7,5:6,6:8,7:9,8:7,10:1,11:2,12:3,13:2,14:4,15:1,
                  20:10,21:11,22:12,24:6,25:5,26:13,30:5,31:6,32:1,40:14,41:15}.items():
    MATERIAL[kind]=slot


def geometry(name,xyz,tri,slots,smooth=False):
    """Vertices are in Blender coordinates. One mesh per physical part."""
    xyz = np.asarray(xyz,'f')
    tri = np.asarray(tri,'i').reshape(-1,3)
    assert np.isfinite(xyz).all() and len(tri)>0 and tri.min()>=0 and tri.max()<len(xyz)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(xyz))
    me.vertices.foreach_set('co',xyz.ravel())
    me.loops.add(tri.size)
    me.loops.foreach_set('vertex_index',tri.ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set('loop_start',3*np.arange(len(tri),dtype='i'))
    me.update(calc_edges=True)
    if np.ndim(slots) == 0:
        me.materials.append(M[int(slots)])
    else:
        # Keep the material list short on the selected part.
        used = np.unique(slots)
        lut = np.zeros(len(M),dtype='i')
        for k, i in enumerate(used):
            me.materials.append(M[i])
            lut[i] = k
        me.polygons.foreach_set('material_index',lut[slots])
    if smooth:
        me.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool))
    return me


def portion(name,vertices,tri,ids,mask,smooth=False):
    tri = tri[mask]
    points, inv = np.unique(tri.ravel(),return_inverse=True)
    return geometry(name,vertices[points][:,[0,2,1]],inv,ids[mask],smooth)


def local_origin(me):
    # Give Frame Selected a local pivot even on the 2.4 km ridge.
    p = np.empty(len(me.vertices)*3,dtype='f')
    me.vertices.foreach_get('co',p)
    v = p.reshape(-1,3)
    org = (v.max(0)+v.min(0))*.5
    me.transform(Matrix.Translation(-Vector(org)))
    return tuple(org)


# The centreline follows crossing.A/B. Its first long chord ends on the
# snowfield at F1976.5. Local Earth coordinates are not film measurements.
A=np.array([-21.,371.,2316.])
B=A+np.array([44.*14./122.,-22.,44.])
TRIGGERS=(1952.08,1957.40)
LAND=np.array([-.264,280.65,2496.7])
FIRST,LAST,FACTOR=1929,2047,4  # half-open source span for the external shot
EXTRA=(LAST-FIRST)*(FACTOR-1)
FOCUS=1955+1+(1955-FIRST)*(FACTOR-1)
SPEED=json.loads((WORK/'track_speed.json').read_text())
ACTOR='04 姿态 · 服装'


def slow_frame(f):
    # Source F -> one-based Blender B. The opening and end frames of the
    # exterior shot are continuous joins, never a pause or a repeated pose.
    return int(1+f+min(max(f-FIRST,0),LAST-FIRST)*(FACTOR-1))


def trajectory(slow):
    q=np.fromfile(WORK/'path.bin',dtype='<f4').reshape(-1,24)
    assert len(q)==4881*2 and np.array_equal(q[:,3],np.arange(9762)*.5)
    if not slow:return q
    # Piecewise linear in each original half-frame interval. No angle wraps,
    # geographic cuts or variable scene IDs occur inside this single shot.
    assert np.max(np.abs(np.diff(q[FIRST*2:LAST*2+1,4:7],axis=0)))<.5
    i,t=np.divmod(np.arange((LAST-FIRST)*2*FACTOR),FACTOR)
    t=t[:,None]/FACTOR
    a=q[i+FIRST*2]
    b=q[i+FIRST*2+1]
    ramp=((1.-t)*a+t*b).astype('f')
    return np.vstack((q[:FIRST*2],ramp,q[LAST*2:]))


def centre(z):
    return A[0]+(z-A[2])*(B[0]-A[0])/(B[2]-A[2])


def polar_python():
    # Geometry must come from the same NumPy/SciPy used for the film.
    # Blender embeds a distinct Python runtime.
    env=os.environ.copy()
    for key in ('PYTHONHOME','PYTHONPATH'):
        env.pop(key,None)
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS',
                'BLIS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'):
        env[key]='1'
    return dict(cwd=ROOT,env=env)


def polar_stream():
    """Replay the frozen polar set directly into read-only RAM buffers."""
    import struct
    proof=json.loads((WORK/'revision/rim/continuity/cache-proof.json').read_text())
    args=['python3','-B','src/v2/cache.py','--pipe','0']
    with subprocess.Popen(args,stdout=subprocess.PIPE,**polar_python()) as source:
        stream=source.stdout
        sizes=struct.unpack('<QQ',stream.read(16))
        arrays=[]
        for key,n,dtype,width in zip(('work/set0.vtx','work/set0.idx'),sizes,('<f4','<i4'),(10,3)):
            if not n or n%(width*4):
                raise ValueError('Malformed polar stream '+key)
            a=np.empty((n//(width*4),width),dtype=dtype)
            if stream.readinto(memoryview(a).cast('B'))!=n:
                raise EOFError('Truncated polar stream '+key)
            digest=hashlib.sha256(a).hexdigest()
            if digest!=proof[key]:
                raise ValueError('Unexpected polar stream SHA-256 '+key+' '+digest)
            a.setflags(write=False)
            arrays.append(a)
            say('POLAR IN MEMORY',key,n,digest)
        if stream.read(1) or source.wait():
            raise ValueError('Unexpected polar stream trailer or status')
    return tuple(arrays)


@lru_cache(maxsize=1)
def polar_data():
    path=WORK/'set0.vtx'
    if path.is_file():
        return np.memmap(path,dtype='<f4',mode='r').reshape(-1,10),None
    return polar_stream()


def source_grid():
    src=polar_data()[0]
    w=int(np.flatnonzero(src[:8192,2]!=src[0,2])[0])
    h=int(np.flatnonzero(src[::w,8]!=1)[0])
    p=src[:w*h,:3].reshape(h,w,3)
    assert (np.diff(p[0,:,0])>0).all() and (np.diff(p[:,0,2])>0).all()
    return p


def surface_triangles(index,keep=None):
    a,b,c,d=index[:-1,:-1],index[:-1,1:],index[1:,:-1],index[1:,1:]
    if keep is not None:a,b,c,d=[f[keep] for f in (a,b,c,d)]
    return np.vstack((np.stack((a,b,c),-1),np.stack((c,b,d),-1))).reshape(-1,3)


def ice_field():
    """Adaptive surface with a full-resolution inset from the impact through
    the climb and the kneel. Triangular transitions avoid visible cracks."""
    p=source_grid()
    x,z=p[0,:,0],p[:,0,2]
    def thin(coords,spacings):
        indices=[0]
        for i,step in enumerate(spacings):
            if coords[i]-coords[indices[-1]]>=step*2.02:indices.append(i)
        return np.unique(indices+[len(coords)-1])
    cols=thin(x,np.interp(abs(x),[0,.8,4,10,30,75,170,600,1800,10000],
                           [.029,.046,.18,.46,1.1,2.8,5.,15.,42.,113.]))
    rows=thin(z,np.interp(z,[-8500,-1000,-150,-10,42,200,900,2030,2260,2440,2490,2524,2528,2532,2546,2660,3370,10500],
                           [143,51,11,.44,.43,3.5,18,12,3,1,.47,.24,.21,.26,1,6,21,89]))
    # Keep original snow nodes under the three shoe contacts, including
    # their triangular diagonals. Longitudinal ridges between the contacts
    # are the same adaptive samples as set0 whenever density permits.
    rows=np.unique(np.r_[rows,np.flatnonzero((z>78.)&(z<560.))])
    cols=np.unique(np.r_[cols,np.flatnonzero((abs(x+1.6)<.61)|
                                             (abs(x-5.)<1.16)|(abs(x+7.)<1.24))])
    x0,x1=np.searchsorted(x[cols],[-3.8,3.8])+(-1,0)
    z0,z1=np.searchsorted(z[rows],[2491.,2539.])+(-1,0)
    coarse=p[rows[:,None],cols,:]
    valid=np.ones(coarse.shape[:2],bool)
    valid[z0+1:z1,x0+1:x1]=False
    edge=(np.cumsum(valid)-1).reshape(valid.shape)
    cells=np.ones((len(rows)-1,len(cols)-1),bool)
    cells[z0:z1,x0:x1]=False
    outer=coarse[valid]
    inset=p[rows[z0]+1:rows[z1],cols[x0]+1:cols[x1]]
    n,m=inset.shape[:2]
    rect=len(outer)+np.arange(n*m).reshape(n,m)
    pts=np.vstack([outer,inset.reshape(-1,3)])[:,[0,2,1]]
    def strip(lo,hi,axis):
        a,b=pts[lo,axis],pts[hi,axis]
        i=j=0
        out=[]
        while i+1<len(lo) or j+1<len(hi):
            if j+1==len(hi) or (i+1<len(lo) and a[i]+a[i+1]<b[j]+b[j+1]):
                out.append([lo[i],lo[i+1],hi[j]])
                i+=1
            else:
                out.append([lo[i],hi[j+1],hi[j]])
                j+=1
        return np.asarray(out)
    tri=np.vstack([surface_triangles(edge,cells),surface_triangles(rect),
                   strip(edge[z0,x0:x1+1],rect[0],0),
                   strip(rect[-1],edge[z1,x0:x1+1],0),
                   strip(rect[:,0],edge[z0:z1+1,x0],1),
                   strip(edge[z0:z1+1,x1],rect[:,-1],1)])
    dx=pts[tri[:,1],:2]-pts[tri[:,0],:2]
    dy=pts[tri[:,2],:2]-pts[tri[:,0],:2]
    assert np.all(dx[:,0]*dy[:,1]>dx[:,1]*dy[:,0])
    say('POLAR',len(pts),len(tri),'exact core',n,m)
    me=geometry('冰原与落点',pts,tri,0,True)
    me['接触区网格']=[int(len(outer)),int(n),int(m),int(rows[z0]+1),int(cols[x0]+1)]
    return me


CLIMB=[(2016,'贴沿滑停'),(2047,'原地缓气'),(2060,'右手上探'),(2084,'指尖初露'),
       (2107,'右掌压稳'),(2169,'右臂支撑'),(2232,'左掌承重'),(2245,'腰部出坑'),
       (2305,'左膝承重'),(2355,'站稳')]
CONTACTS={2047:'Chest',2060:'Middle3.R',2084:'Middle3.R',2107:'Palm.R',
          2232:'Palm.L',2245:'Hip',2305:'Knee.L'}


@lru_cache(maxsize=1)
def pit():
    """Read the active cut and camera calibration, in Blender coordinates."""
    source=source_grid()
    q=trajectory(False)
    impact,stop,hand,rise=q[[3953,4032,4214,4710]][:,[0,2,1]].astype(float)
    def floor(pos):
        x,z=source[0,:,0],source[:,0,2]
        i=np.searchsorted(x,pos[0])-1
        j=np.searchsorted(z,pos[1])-1
        a=(pos[0]-x[i])/(x[i+1]-x[i])
        b=(pos[1]-z[j])/(z[j+1]-z[j])
        h=source[:,:,1]
        if a+b<=1:
            return float((1-a-b)*h[j,i]+a*h[j,i+1]+b*h[j+1,i])
        return float((a+b-1)*h[j+1,i+1]+(1-a)*h[j+1,i]+(1-b)*h[j,i+1])
    # The deepest part of the groove is passed during the slide. It is not
    # where the actor comes to rest. Inspect both heights in the same grid.
    base,lip=floor(stop),floor(rise)
    x,z=source[0,:,0],source[:,0,2]
    k=np.searchsorted(x,0.)
    centre=source[:,k-1,1]+(-x[k-1])/(x[k]-x[k-1])*(source[:,k,1]-source[:,k-1,1])
    floor_ids=np.flatnonzero((z>impact[1])&(z<=stop[1]))
    low=floor_ids[np.argmin(centre[floor_ids])]
    trough=np.asarray([0.,z[low],centre[low]],float)
    crest=int(np.flatnonzero((z>stop[1])&(centre>=lip-.025))[0])
    rim=np.asarray([0.,z[crest],centre[crest]],float)
    depth=lip-trough[2]
    climb=lip-base
    reach=rim[1]-stop[1]
    assert .20<climb<depth and .10<reach<.65 and .18<stop[2]-base<1.05
    overview=(0.,.5*(trough[1]+rise[1])+.10,.5*(trough[2]+rise[2])+.03)
    distance=max(5.2,1.09*(rise[2]-trough[2]),1.11*(rise[1]-trough[1]))
    detail=(0.,.5*(hand[1]+rim[1])+.055,lip+.02)
    landing=(0.,.5*(impact[1]+stop[1]),.5*(trough[2]+impact[2]))
    say('PIT',depth,'m','rest to ledge',climb,'m','forward',reach,'m','slide',stop.tolist())
    return types.SimpleNamespace(impact=impact,stop=stop,rise=rise,base=base,lip=lip,depth=depth,
        trough=trough,rim=rim,climb=climb,reach=reach,overview=overview,distance=distance,
        detail=detail,landing=landing,landing_distance=1.22*(stop[1]-impact[1]))


def basin_cut():
    """Midline cut of the real snow grid. The top retains the surface
    samples at the lip. The darker local depth bands are diagrammatic."""
    p=source_grid()
    x,z=p[0,:,0],p[:,0,2]
    xsel=np.flatnonzero((x>=-8.)&(x<=0))
    zsel=np.flatnonzero((z>2505.)&(z<2539.))
    # Downsample only the part of the top far behind the cut.
    xsel=np.unique(np.r_[xsel[x[xsel]<-1.35][::2],xsel[(x[xsel]>=-1.35)][::3],xsel[-1]])
    top=p[zsel[:,None],xsel][:,:,[0,2,1]]
    k=int(np.searchsorted(x,0.))
    mid=p[zsel,k-1]+(-x[k-1])/(x[k]-x[k-1])*(p[zsel,k]-p[zsel,k-1])
    if abs(top[0,-1,0])>.0001:top=np.concatenate((top,mid[:,None,[0,2,1]]),1)
    else:top[:,-1]=mid[:,[0,2,1]]
    n,m=top.shape[:2]
    first=top.reshape(-1,3)
    contour=top[:,-1]
    verts=[first]
    idx=np.arange(len(first)).reshape(n,m)
    faces=[surface_triangles(idx)]
    mats=[np.full(len(faces[0]),6)]
    ref=idx[:,-1]
    t=contour[:,1].astype(float)-2527.
    offsets=(.038,.074,.154,.165,.238,.337,.35,.58,.638,1.31,1.36,1.6,2.13,2.165,2.7,4.3,4.35,6.9,7.,11.,15.)
    slots=(0,6,24,28,24,26,29,25,24,25,28,25,25,26,25,25,28,26,28,26,23)
    count=len(first)
    for j,(h,slot) in enumerate(zip(offsets,slots)):
        curve=contour.copy()
        # Parallel bands follow wind-packed snow near the surface and
        # gradually converge on a horizontal datum at depth. Monotone order.
        scale=.95+.117*np.sin(.84*t)+.051*np.sin(2.81*t+.5)+.026*np.sin(6.24*t)
        curve[:,2]=contour[:,2]-h*scale-.014*np.sin(t*4.1)*min(h,.58)
        verts.append(curve)
        row=np.arange(n)+count
        a=np.vstack((row,ref))
        side=surface_triangles(a)
        faces.append(side)
        mats.append(np.full(len(side),slot))
        count+=n;ref=row
    sec=geometry('起身 · 冰坑中剖面',np.concatenate(verts),np.concatenate(faces),np.concatenate(mats))
    sec['剖面 X']=0.
    sec['滑停点雪面高程 m']=pit().base
    sec['站立点雪面高程 m']=pit().lip
    sec['实测高差 m']=pit().climb
    sec['槽底雪面高程 m']=float(pit().trough[2])
    sec['槽底至站立处高差 m']=pit().depth
    sec['滑停至沿口水平距离 m']=pit().reach
    sec['沿口定位']='从滑停眼点向前，剖面雪面首次达到站立处以下 25 毫米。'
    sec['表面采样列数']=n
    sec['横向采样数']=m
    sec['雪层']='顶面来自实际地形，下方纹理表示层理示意。'
    return sec,local_origin(sec)


def climb_joints(rig_data):
    """Re-use the production joint samples for both clocks. World coordinates
    are shared with the camera and the editable character in scene C."""
    q=rig_data['q'][1:]
    times=np.arange(CLIMB[0][0],CLIMB[-1][0]+1)
    ix=np.searchsorted(q[:,3],times)
    assert np.array_equal(q[ix,3],times)
    return {name:(q[ix,:3]+rig_data['joints'][name][ix+1])[:,[0,2,1]]
            for name in set(CONTACTS.values())}


def basin_guides(group,controls,prefix,q,cam,cut):
    data,org,joints=cut
    piece=link(group,prefix+data.name,data,True)
    piece.location=org
    piece.show_in_front=False
    f=q[:,3]
    def at(u):
        return np.stack([np.interp(u,f,p) for p in q[:,[0,2,1]].T],-1)
    for (start,label),(end,_) in zip(CLIMB[:-1],CLIMB[1:]):
        pt=at(f[(f>=start)&(f<=end)])
        keep=np.r_[True,np.linalg.norm(np.diff(pt,axis=0),axis=1)>.00002]
        if keep.sum()<2:continue
        guide=track_curve(label,pt[keep],.008 if start<2107 else .013,19)
        line=link(group,prefix+'起身航迹 · '+label,guide,True)
        line['动作原帧 F']=float(start)
    # An eye path alone barely moves while the right hand reaches. Show an
    # independent trace of the distal pad, advancing on the movie clock.
    times=np.arange(2058,2108)
    pad=joints['Middle3.R'][times-CLIMB[0][0]]
    trace=track_curve('伸手探沿 · 右手中指',pad,.006,20)
    # Each poly point represents one source frame. The segment lengths
    # vary with the hand speed. Advancing by arclength would lead the hand.
    trace.bevel_factor_mapping_end='RESOLUTION'
    clock=np.interp(times,f,np.arange(len(q))*.5+1)
    key(trace,'bevel_factor_end',clock,np.linspace(0.,1.,len(times)))
    reach=link(group,prefix+'探沿 · 右手中指',trace,True)
    reach['参考关节']='Middle3.R'
    reach['起止原帧']=[int(times[0]),int(times[-1])]
    visible(reach,int(clock[0]),int(np.interp(2169,f,np.arange(len(q))*.5+1)),True)
    for keyframe,caption in CLIMB:
        eye=at(keyframe)
        ref=CONTACTS.get(keyframe)
        xyz=joints[ref][keyframe-CLIMB[0][0]] if ref else eye
        a=np.arange(36)*math.tau/36
        radius=.036 if keyframe in (2060,2084,2107,2232) else .061 if ref else .089
        ring=xyz+radius*np.column_stack((np.zeros_like(a),np.cos(a),np.sin(a)))
        marker=link(group,prefix+'F%d · '%keyframe+caption,track_curve(caption,ring,.083*radius,22,True),True)
        marker['原片帧 F']=keyframe
        marker['机位高程 m']=float(eye[2])
        marker['参考关节']=ref or 'Eye'
        marker['标记高程 m']=float(xyz[2])
        marker['A 工程帧']=keyframe+1
        marker['B 工程帧']=slow_frame(keyframe)
    cursor(group,prefix,cam,.108,'起身 · 眼点')
    # High, diffuse snow bounce for the enclosed approach. Only the
    # white-model PANO camera sees this temporary extra light source.
    light=bpy.data.lights.new(prefix+'坑沿柔光','AREA')
    light.shape='RECTANGLE'
    light.size=5.4
    light.size_y=8.2
    light.color=(.79,.90,1.)
    ob=link(controls,prefix+'雪面补光 · 起身',light)
    foot=at(2016)
    rim=at(2305)
    ob.location=(1.65,(foot[1]+rim[1])*.5,pit().lip+3.64)
    u=np.array([0.,1973.,1982.,2016.,2084.,2169.,2245.,2305.,2355.,4880.])
    key(light,'energy',np.interp(u,f,.5*np.arange(len(f))+1.),np.array([0.,0.,78.,302.,204.,94.,24.,9.,0.,0.])*np.clip((pit().climb+3.64)/8.,.51,1.2)**2)



def chips():
    # src/v2/scree.py adds 13-point, two-ring shards to the high landscape
    # after the polar grid. Keep a size-weighted sample on the actual surface.
    src=polar_data()[0]
    nx=int(np.flatnonzero(src[:8192,2]!=src[0,2])[0])
    a=nx*int(np.flatnonzero(src[::nx,8]!=1)[0])
    if src[a,8]!=9:return None
    end=a+int(np.flatnonzero(~np.isin(src[a:a+1000000,8],[9,3]))[0])
    parts=src[a:end].reshape(-1,13,10)
    span=np.max(np.ptp(parts[:,:6,:3],axis=1)[:,[0,2]],axis=1)
    touch=(abs(parts[:,0,0])<.81)&(parts[:,0,2]>=2527.35)&(parts[:,0,2]<2529.68)
    take=(span>.023)|((span>.0066)&touch&(np.arange(len(parts))%2==0))
    pieces=parts[take]
    tri=[]
    for i in range(6):
        j=(i+1)%6
        tri.extend([(i,i+6,j),(i+6,j+6,j),(i+6,12,j+6)])
    tri=np.asarray(tri)[None,:,:]+13*np.arange(len(pieces))[:,None,None]
    mat=np.repeat(np.where(pieces[:,0,8]==3,7,6),18)
    say('SCREE',len(pieces),'of',len(parts))
    return geometry('雪砾 · 抓地与滑行',pieces[:,:,[0,2,1]].reshape(-1,3),tri,mat)


def section_ground():
    raw=polar_data()[0]
    nx=int(np.flatnonzero(raw[:8192,2]!=raw[0,2])[0])
    stop=int(np.flatnonzero(raw[::nx,8]!=1)[0])
    p=raw[:nx*stop,:3].reshape(stop,nx,3)
    subset=p[(p[:,0,2]>=2000)&(p[:,0,2]<=2630)]
    z=subset[:,0,2]
    # Continue over the actual sliding line instead of following a fictitious
    # extension of the steep dive once the camera reaches the floor.
    line=np.clip(centre(z),-64,.12)
    height=np.array([np.interp(x,row[:,0],row[:,1]) for x,row in zip(line,subset)])
    v=np.stack((line+.03,z,height),1)
    ground=np.vstack([v,v+(0,0,-130.)])
    a=np.arange(len(z)-1)
    m=len(z)
    f=np.vstack((np.stack((a,a+1,a+m),1),np.stack((a+1,a+m+1,a+m),1)))
    return geometry('剖面 · 谷地真实接触面',ground,f,26)


def cutaway(v,tri,tags,ids):
    """Cut through actual triangles in the flight plane. Trace their intersection
    loops, close each section, then add a few thin illustrative firn horizons.
    No cut or strata are applied to the PANO render geometry.
    """
    from collections import defaultdict
    from mathutils.geometry import tessellate_polygon
    pts=v[:,:3].astype('d')
    distance=pts[:,0]-centre(pts[:,2])
    side=distance[tri]<0
    take=(side.all(axis=1)&(distance[tri[:,0]]>-24.)&(pts[tri[:,0],1]>235.))
    front=portion('剖面 · 背侧冰壁',pts,tri,ids,take)
    # Clipped triangles fill the last millimetres of the wall and share their
    # plane coordinates with the exposed rock and firn cross-section.
    border=np.flatnonzero(side.any(1)&~side.all(1))
    nodes,links={},defaultdict(set)
    points,indices,colors=[],[],[]
    def vertex(p):
        k=tuple(np.rint(p*100000).astype(int))
        if k not in nodes:
            nodes[k]=len(points)
            points.append(p)
        return nodes[k]
    for f in border:
        polygon=[]
        seam=[]
        i=tri[f,2]
        for j in tri[f]:
            if (distance[i]<0)!=(distance[j]<0):
                w=distance[i]/(distance[i]-distance[j])
                a=vertex(pts[i]+w*(pts[j]-pts[i]))
                polygon.append(a)
                seam.append(a)
            if distance[j]<0:polygon.append(vertex(pts[j]))
            i=j
        for j in range(1,len(polygon)-1):
            face=(polygon[0],polygon[j],polygon[j+1])
            if len(set(face))==3:
                indices.append(face)
                colors.append(ids[f])
        if len(set(seam))==2 and tags[f]!=8:
            a,b=seam
            links[a].add(b);links[b].add(a)
    panels=[]
    while links:
        start=next((i for i in links if len(links[i])==1),next(iter(links)))
        chain=[start]
        while chain[-1] in links:
            i=chain[-1]
            j=links[i].pop()
            if not links[i]:del links[i]
            links[j].remove(i)
            if not links[j]:del links[j]
            chain.append(j)
        if chain[0]==chain[-1]:chain.pop()
        if len(chain)<3:continue
        p=np.array([points[i] for i in chain])
        # Flatten in the (forward, height) plane, centring for precision.
        planar=[Vector((pt[2]-2338,pt[1]-350,0.)) for pt in p]
        faces=tessellate_polygon([planar])
        slot=24 if len(chain)>150 and p[:,1].min()>310 else 25 if len(chain)>150 else 27
        for a,b,c in faces:
            indices.append((chain[a],chain[b],chain[c]))
            colors.append(slot)
        if len(chain)>150:panels.append(p)
    assert len(panels)>=2
    mesh=geometry('剖面 · 断口与切面',np.asarray(points)[:,[0,2,1]],indices,colors)
    # Thin layers follow a gently folded horizon and stop at each exposed face.
    points,indices,colors=[],[],[]
    def heave(z):
        t=z-2338.
        return .109*t+.48*np.sin(.142*t)+.094*np.sin(.432*t)
    for panel in panels:
        y,z=panel[:,1],panel[:,2]
        level=y+heave(z)
        for i,h in enumerate(np.arange(262.,396.,2.47)):
            a=np.flatnonzero((level>h)!=(np.roll(level,1)>h))
            if not len(a):continue
            intercept=np.sort(z[a-1]+(z[a]-z[a-1])*(h-level[a-1])/(level[a]-level[a-1]))
            for left,right in intercept.reshape(-1,2):
                if right-left<.19:continue
                t=np.linspace(left,right,2+int((right-left)/.91))
                r=(.030+.031*(i%3))*(1.+.36*np.sin(t*.24+i))
                m=len(t)
                start=len(points)
                for sign in [-1,1]:
                    points.extend(np.stack((centre(t)+.019,t,h-heave(t)+sign*r),1))
                a=np.arange(m-1)+start
                indices.extend(np.vstack((np.stack((a,a+1,a+m),1),np.stack((a+1,a+m+1,a+m),1))))
                colors.extend([28 if i%4 else 29]*(2*(m-1)))
    bands=geometry('剖面 · 示意层理',points,indices,colors)
    say('SLICE profiles',list(map(len,panels)),'seam faces',len(mesh.polygons))
    return [(a,local_origin(a)) for a in (front,mesh,bands,section_ground())]



@lru_cache(maxsize=1)
def gorge():
    """Survey the current route and the connected stone span above it.
    Keep the raw camera animation untouched. Even a revised speed integral
    or a longer canyon should not force an edit to any view coordinates."""
    native=trajectory(False)[::2]
    q=native[native[:,7]==3]
    path=q[:,[0,2,1]].astype(float)
    frames=q[:,3].astype(int)
    # BRIDGE is the design beat shared with score.py. Only use its clock,
    # never its distance in metres or the old rock mesh vertex numbers.
    arch=next(f for f,title in blender_rig.LIBRARY if title=='穿越石拱')
    k=int(np.flatnonzero(frames==arch)[0])
    focus=path[k]
    with np.load(WORK/'block3.npz') as data:
        v=data['v'][:,[0,2,1]].astype(float)
        faces=data['tri']
        indices=np.flatnonzero(data['mat']==31)
    cells=faces[indices]
    # The pillars and arch share one shader ID. Start from the first surface
    # directly overhead, then extract that connected component by adjacency.
    a,b,c=v[cells].transpose(1,0,2)
    u,w,d=b-a,c-a,focus-a
    cross=lambda p,q:p[:,0]*q[:,1]-p[:,1]*q[:,0]
    det=cross(u,w)
    with np.errstate(divide='ignore',invalid='ignore'):
        j,h=cross(d,w)/det,cross(u,d)/det
        delta=u[:,2]*j+w[:,2]*h-d[:,2]
        above=np.where((j>=0)&(h>=0)&(j+h<=1)&(delta>0),delta,np.inf)
    seed=int(np.argmin(above))
    assert np.isfinite(above[seed]),'No rock over the timed bridge crossing'
    # Propagate component labels by pointer jumping on the mesh edges.
    labels=np.arange(len(v),dtype='i')
    for _ in range(32):
        before=labels.copy()
        nodes=labels[cells]
        np.minimum.at(labels,nodes.ravel(),np.repeat(nodes.min(1),3))
        labels=labels[labels]
        if np.array_equal(before,labels):break
    else:raise RuntimeError('Rock component search failed')
    take=labels[cells[:,0]]==labels[cells[seed,0]]
    span=v[np.unique(cells[take])]
    size=np.ptp(span,axis=0)
    assert size[0]>25 and size[1]>5 and size[2]>20
    # The second inspection view approaches from the actual wash. The
    # eye is elevated over the lane, looking through the aperture.
    approach=path[:k][np.argmin(abs(np.linalg.norm(path[:k]-focus,axis=1)-size[0]*.91))].copy()
    approach[2]+=size[2]*.25
    look=focus-approach
    dx=np.diff(path,axis=0)
    horizontal=np.linalg.norm(dx[:,:2],axis=1).sum()
    length=np.linalg.norm(dx,axis=1).sum()
    center=(path.min(0)+path.max(0))*.5
    scale=max(1.,np.ptp(path,axis=0).max())*.87
    say('RAVINE',frames[[0,-1]].tolist(),'plan',horizontal,'arc',length,
        'overhead',above[seed],'focus',focus.tolist(),'span',size.tolist(),'base',approach.tolist())
    return types.SimpleNamespace(first=int(frames[0]),last=int(frames[-1]),clock=int(arch),
        center=center,distance=scale,focus=focus,look=look,span_size=size,span_faces=indices[take],
        overhead=float(above[seed]),horizontal=float(horizontal),length=float(length))


def landscape():
    bank = [[] for _ in range(6)]
    names = [
        [('冰原与落点',[1]),('浮冰与碎屑',[2,3,4]),('冰原 · 远侧山脊',[5]),('侦察舰 · 舰壳',[10]),
         ('侦察舰 · 内舱与甲板',[11,12,13,14,15]),('侦察舰 · 覆冰',[16])],
        [('草原地形',[20]),('树冠与树干',[21,22])],
        [('海崖与岩礁',[24,25]),('海平面',[26])],
        [('峡谷地面',[30]),('山壁与岩塔',[31,32]),('穿越石拱',[33])],
        [('积云层',[40])],[('地球曲面',[41])]]
    for i in range(6):
        with np.load(WORK/('block%d.npz'%i)) as src:
            v, tri, ids = src['v'],src['tri'],src['mat']
        if i==3:
            ids[gorge().span_faces]=33
            MATERIAL[33]=MATERIAL[31]
        if i==5:
            # Close the tiny polar exclusions at the ends of Set.blob. The
            # north cap is visible from orbit when the viewer looks downward.
            top = np.flatnonzero(v[:,1]==np.max(v[:,1]))
            bot = np.flatnonzero(v[:,1]==np.min(v[:,1]))
            # The sampled sphere uses inward winding. Reverse it and merge
            # the duplicate longitude seam before fitting the two outward caps.
            tri=tri[:,::-1].copy()
            tri[tri%len(top)==len(top)-1]-=len(top)-1
            for ring,center in ((top,(0,0,0)),(bot[::-1],(0,-12742000,0))):
                assert len(ring)>10
                cap = np.stack((ring[:-1],ring[1:],np.full(len(ring)-1,len(v))),1)
                cap[cap%len(top)==len(top)-1]-=len(top)-1
                tri = np.vstack((tri,cap))
                ids = np.r_[ids,np.full(len(cap),41)]
                v = np.vstack((v,np.array(center,'f')))
        if i==0:
            # hull snow is material 10 after the cabin. The new contact
            # strip's fine ice rubble is appended separately as material 3.
            tail=np.flatnonzero((ids>10)&(ids<=15))[-1]+1
            assert ids[tail]==10 and not np.isin(ids,[6,7,8]).any()
            ids[tail:][ids[tail:]==10] = 16
            MATERIAL[16] = 6
            me=chips()
            if me is not None:bank[i].append((me,local_origin(me)))
        assert np.isin(ids,[n for label,kinds in names[i] for n in kinds]).all()
        for label,kinds in names[i]:
            if i==0 and kinds==[1]:
                me=ice_field()
                bank[0].append((me,local_origin(me)))
                continue
            select = np.isin(ids,kinds)
            if select.any():
                me = portion(label,v,tri,MATERIAL[ids],select,kinds[0] in (1,10,11,16,20,24,30,40,41))
                if i==3 and kinds==[33]:
                    me['穿越帧 F']=gorge().clock
                    me['眼点上方净高 m']=gorge().overhead
                    me['跨度 · 纵深 · 总高 m']=gorge().span_size.tolist()
                bank[i].append((me,local_origin(me)))
        say('BLOCK',i,len(v),len(tri))
        del v,tri,ids
    return bank


def ridge_indices(vertices,first,faces=None):
    """Return the local impact triangles, regenerating only the suffix if
    the disposable full-resolution index cache has been reclaimed."""
    path=WORK/'set0.idx'
    if faces is not None or path.is_file():
        if faces is None:
            faces=np.memmap(path,dtype='<i4',mode='r').reshape(-1,3)
        # The mesh parts on either side never share an indexed vertex.
        lo,hi=0,len(faces)
        while lo<hi:
            mid=(lo+hi)//2
            if faces[mid,0]>=first:hi=mid
            else:lo=mid+1
        return faces[lo:]-first
    # Use the normal mesh writer, with the same area filter and random
    # generators as the full cache. SciPy lives in the project interpreter.
    script="""
import sys
stream=sys.stdout.buffer
sys.stdout=sys.stderr
sys.path.insert(0,'src')
from sets import Set
from impact import add_impact
from ledge import lip
pieces=Set(0)
add_impact(pieces)
lip(pieces)
pieces.save(stream=stream)
"""
    import struct
    raw=subprocess.check_output(['python3','-B','-c',script],**polar_python())
    nv,nt=struct.unpack_from('<QQ',raw)
    tail=vertices[first:]
    if len(raw)!=16+nv+nt or nt%12 or not nt or nv!=tail.nbytes:
        raise ValueError('Inconsistent impact cache layout')
    if memoryview(raw)[16:16+nv]!=memoryview(tail).cast('B'):
        raise ValueError('The regenerated ice ridge differs from work/set0.vtx')
    tri=np.frombuffer(raw,dtype='<i4',offset=16+nv).reshape(-1,3)
    if tri.min()!=0 or tri.max()>=len(tail):
        raise ValueError('Impact geometry out of range')
    say('RIDGE IN MEMORY',len(tail),len(tri),hashlib.sha256(tri).hexdigest())
    return tri


def ridge(bank):
    """Read only the impact.add_impact/ledge.lip suffix, preserving all chips."""
    v = polar_data()[0]
    # The distant ridges use mantle material 5 too. The first 7 belongs
    # to the cut bore and excludes those distant ridges from this section.
    first=int(np.argmax(v[:,8]==7))
    assert first>0 and v[first,8]==7
    tri = ridge_indices(v,first,polar_data()[1])
    v = v[first:]
    tags = v[tri[:,0],8].astype('i')
    assert set(np.unique(tags))=={5,6,7,8} and tri.min()==0
    ids = MATERIAL[tags]
    parts = [('冰山 · 冰壁与双侧洞缘',np.isin(tags,[5,6])),
             ('冰山 · 贯通的破裂隧道',tags==7),('冰山 · 内壁冰锥',tags==8)]
    for name,take in parts:
        me = portion(name,v[:,:3],tri,ids,take)
        bank[0].append((me,local_origin(me)))
    assert abs(v[0,2]-A[2])<2.,'Expected new ice ridge in work/set0'
    say("RIDGE",len(v),len(tri))
    return cutaway(v,tri,tags,ids)


def hatch(sign):
    r = np.linspace(.001,3.387,34)[:,None]
    t = np.linspace(-np.pi/2,np.pi/2,57)[None,:]
    v = np.stack(np.broadcast_arrays(sign*r*np.cos(t),.02-.103*r*r/11,1.72+r*np.sin(t)),-1)
    a = np.arange(34*57,dtype='i').reshape(34,57)[:-1,:-1].ravel()
    tri = np.vstack([np.stack((a,a+1,a+57),1),np.stack((a+1,a+58,a+57),1)])
    return geometry('舱门 · '+('左' if sign<0 else '右'),v.reshape(-1,3),tri,2,True)


def ice_parts(k):
    """Voronoi plugs keyed at the production iceShatter triggers. Dust omitted."""
    rng = np.random.RandomState(57041 + 137*k)
    def r():
        return rng.randint(0,2**32,dtype=np.uint32)/4294967296.
    sites = [(18*r()-9,18*r()-9) for _ in range(320)]
    for _ in range(102):
        a = 2*math.pi*r()
        radius = 3.04*math.sqrt(r())
        sites.append((radius*math.cos(a), radius*math.sin(a)))
    sites = np.array(sites)
    def relief(x,y):
        return (.285*math.sin(.751*x+1.515*y+2.4*k)+.174*math.sin(2.83*x-.87*y)
               +.093*math.cos(6.3*x+2.1*y)+.043*math.sin(21*y+7.7*x))
    verts,tri,cell,centers,spin,seeds = [],[],[],[],[],[]
    for j,site in enumerate(sites):
        a,b = site
        poly = [(-9.,-9.),(9.,-9.),(9.,9.),(-9.,9.)]
        dif = sites-site
        dd = (dif*dif).sum(axis=1)
        for m in np.argsort(dd)[1:]:
            if dd[m] > 4*max((x-a)**2+(y-b)**2 for x,y in poly)+1e-7:
                break
            nx,ny = dif[m]
            c = nx*a+ny*b+dd[m]*.5
            px,py = poly[-1]
            prev = nx*px+ny*py-c
            out = []
            for x,y in poly:
                cur = nx*x+ny*y-c
                if (prev>0)!=(cur>0):
                    t = prev/(prev-cur)
                    out.append((px+(x-px)*t,py+(y-py)*t))
                if cur<=0:out.append((x,y))
                px,py,prev=x,y,cur
            poly=out
        assert len(poly)>=3
        x0,y0 = np.mean(poly,0)
        z0 = relief(x0,y0)
        centers.append((x0,y0,z0))
        spin.append((r()-.5,r()-.5,r()-.5))
        seed,v,phase = r(),r(),r()
        seeds.append((seed,v,phase))
        thick = .245+.56*seed
        base = len(verts)
        verts.extend([(0,0,-.051-.113*v),(0,0,thick)])
        for i,(x,y) in enumerate(poly):
            dx,dy,dz = x-x0,y-y0,relief(x,y)-z0
            verts.extend([(dx,dy,dz),(.83*dx,.83*dy,thick+.83*dz)])
            m = base+2+2*i
            n = base+2+2*((i+1)%len(poly))
            tri.extend([(base,n,m),(base+1,m+1,n+1),(m,n,m+1),(m+1,n,n+1)])
        cell.extend([j]*(len(verts)-base))
    cell = np.asarray(cell)
    centers,axis,p = map(np.array,(centers,spin,verts))
    axis /= np.linalg.norm(axis,axis=1)[:,None]
    seed,v,phase = np.asarray(seeds).T
    direction = np.array([14.,-61.,122.])
    direction /= np.linalg.norm(direction)
    radial = centers.copy()
    radial[:,2] = 0.
    radius = np.linalg.norm(radial,axis=1)
    radial /= radius[:,None]
    z = 2358.28 if k else 2317.62
    org = np.array([centre(z),A[1]-.5*(z-A[2]),z])
    ax = axis[cell]
    perp = np.cross(ax,p)
    along = ax*(p*ax).sum(axis=1)[:,None]
    def shape(age):
        t = np.maximum(0.,age-.033*radius-.052*phase)
        fast = t/(1+t*(.68 if k else 1.48))
        size = (1-.65*ease(t,1.14,4.1))*(1-ease(t,19,31) if k else 1-ease(t,5.7,8.6))
        spread = fast*(5.41+5.28*v+1.58*phase)/(1+.11*radius)
        push = fast*((8.3 if k else 7.64)+4.8*seed)-spread*.38
        ctr = centers + radial*spread[:,None] + direction*push[:,None]
        ctr[:,1] -= .008524*t*t
        ang = (fast*(2.65+4.31*v)+t*.137)[cell,None]
        rot = along+(p-along)*np.cos(ang)+perp*np.sin(ang)
        xyz = ctr[cell]+size[cell,None]*rot
        return np.ascontiguousarray(xyz[:,[0,2,1]],dtype='f')
    ages = [0.,.08,.15,.22,.32,.47,.67,.94,1.35,2.,3.2,4.5,6.,8.,9.25]
    if k: ages += [12.,16.,20.,24.,28.,31.65]
    return (tuple(org[[0,2,1]]),np.asarray(tri),np.asarray(ages),[shape(t) for t in ages])


def plug(col,prefix,k,ice,q):
    pos,tri,ages,states = ice
    title = prefix+('出口冰封' if k else '入口冰封')
    me = geometry(title,states[0],tri,7 if k else 8)
    ob = link(col,title,me)
    ob.location=pos
    values = []
    for a,points in zip(ages,states):
        keyframe = ob.shape_key_add(name="撞击后 %.2f 帧"%a,from_mix=False)
        keyframe.data.foreach_set('co',points.ravel())
        keyframe.interpolation='KEY_LINEAR'
        values.append(keyframe.frame)
    keys = me.shape_keys
    keys.name = title
    keys.use_relative = False
    trigger = TRIGGERS[k]
    t = np.interp(trigger+ages,q[:,3],1+.5*np.arange(len(q)))
    # Both the sealing surfaces and their chips move on the physical clock.
    knots = [FIRST,LAST]
    age = np.unique(np.r_[ages,[n-trigger for n in knots if trigger<n<trigger+ages[-1]]])
    f = np.interp(trigger+age,q[:,3],1+.5*np.arange(len(q)))
    key(keys,"eval_time",f,np.interp(age,ages,values))
    visible(ob,1,t[-1])
    ob['撞击起点 · 轨迹帧'] = trigger
    ob['撞击起点 · Blender 帧'] = float(t[0])
    say(title,'trigger %.4f '%t[0],len(tri),'triangles')


def ball(dest,center,radius,mat,rows=7,n=12):
    vs,fs,col = dest
    off = len(vs)
    for i,t in enumerate(np.linspace(.009,math.pi-.009,rows)):
        for j in range(n):
            a = 2*math.pi*j/n
            p = (math.cos(a)*math.sin(t),math.sin(a)*math.sin(t),math.cos(t))
            vs.append(tuple(np.asarray(center)+np.asarray(radius)*p))
            if i==0:continue
            aa = off+n*(i-1)+j
            b = off+n*(i-1)+(j+1)%n
            fs.extend([(aa,aa+n,b),(b,aa+n,b+n)])
            col.extend([mat,mat])


def animal_markers():
    """Neutral standing silhouettes at the fly-by centres from prairie.hpp.
    The review mesh is static; individual gait, running and dust belong to the
    final body pass. No random jitter changes with the viewer or timeline.
    """
    sites=[(748,15,1),(768,10,1),(782,17,1),(793,8.5,1),(813,-18,1),
           (916,15,10),(938,-13,27),(953,15,26),(972,-18,9),
           (1168,13,24),(1182,-16,15),(1221,-12,22),(1237,17,13)]
    rng=np.random.RandomState(47138)
    def rand():
        return rng.randint(0,2**32,dtype=np.uint32)/4294967296.
    def lane(z):
        return 19*math.sin(.0057*z)+.032*z
    def ground(x,z):
        return (1.3*math.sin(.018*z+.014*x)+2.8*math.sin(.011*z-.023*x)
              + .5*math.cos(.036*z+.037*x)+.3*math.sin(.053*z-.007*x))
    centres=[]
    pts,idx,mat=[],[],[]
    def tube(a,b,r,s):
        u=np.asarray(b)-a
        u/=np.linalg.norm(u)
        v=np.cross(u,(0,1,0))
        v/=np.linalg.norm(v)
        w=np.cross(u,v)
        j=len(pts)
        for t in np.arange(6)*math.pi/3:
            d=v*math.cos(t)+w*math.sin(t)
            p=j+2*int(round(t*3/math.pi))
            n=j+(p-j+2)%12
            pts.extend([a+r*d,b+s*d])
            idx.extend([[p,n,p+1],[p+1,n,n+1]])
            mat.extend([12,12])
    dst=pts,idx,mat
    for z,side,count in sites:
        tall=count==1
        for _ in range(count):
            x0,z0=lane(z)+side,z
            if not tall:
                for attempt in range(80):
                    theta=rand()*2*math.pi
                    radius=math.sqrt(rand())
                    z0=z+radius*math.sin(theta)*(8.7+.174*count)
                    x0=lane(z0)+side+radius*math.cos(theta)*7.05
                    if all(((x0-x)/2.91)**2+((z0-y)/1.68)**2>=1 for x,y in centres):break
            centres.append((x0,z0))
            zebra=not tall and rand()<(.41 if z<1000 else .25)
            var,mood,rest,jitter=rand(),rand(),rand(),rand()
            scale=.83+.19*var if tall else .825+.255*var
            angle=(.44-jitter)*.37+.23*math.sin(z0*.049)+(.48*(mood-.51) if tall else 0)
            if side<0:angle=math.pi-angle
            c,s=math.cos(angle),math.sin(angle)
            anchor=len(pts)
            h=2.26 if tall else (1.114 if zebra else 1.064)
            length=1.2 if tall else .86
            xh=1.456 if tall else (1.119 if zebra else 1.244)
            zh=h+(2.16 if tall else (.62 if zebra else .27))
            ball(dst,(0,0,h),(length,.36 if tall else .3,.42),11,5,8)
            tube((length*.51,0,h),(xh,0,zh),.26,.11)
            ball(dst,(xh+.12,0,zh-.04),(.264,.141,.155),12,4,7)
            for sign in (-1,1):
                tube((xh,sign*.08,zh),(xh-.09,sign*.155,zh+.23),.061,.012)
                for side2 in (-1,1):
                    x=side2*length*.61
                    tube((x,sign*.16,h),(x+.063*sign,sign*.208,-.111),.108,.039)
            xyz=np.asarray(pts[anchor:])@np.array([[c,s,0],[-s,c,0],[0,0,1]])
            pts[anchor:]=list(scale*xyz+(x0,z0,ground(x0,z0)))
    return geometry('兽群 · 飞越时静态占位',pts,idx,mat,True)


# The preview garment is sampled from the same CPU construction as the final
# renderer. Only selected rows are copied. No reference images or audio are
# included, and the executable is unnecessary once the .blend is saved.
SAMPLE_CPP = r"""
#include "body.hpp"
#include <cstdio>
int main(){
    Actor a;
    U count=0; if(!fread(&count,sizeof(U),1,stdin))return 11;
    std::vector<U> keep(count);
    if (fread(keep.data(),sizeof(U),count,stdin)!=count)return 12;
    Frame q;
    std::vector<P> sample;
    sample.reserve(count);
    while(fread(&q,sizeof(Frame),1,stdin)){
        a.v.clear();a.tri.clear();a.q=q;a.eye={q.x,q.y,q.z};a.f=q.f;a.t=q.t;
        a.ground=q.y-q.ground;a.arm=q.arm;
        a.uniform();
        if (!count){
            for (const V& p:a.v){
                float tag[3]={p.m,p.u,p.v};
                if(fwrite(tag,sizeof(float),3,stdout)!=3)return 15;
            }
            return 0;
        }
        if(a.v.size()<keep.back()+1||a.v[keep.back()].m!=53)return 13;
        sample.clear();
        for(U i:keep){auto p=a.v[i].p;sample.push_back({p.x,p.z,p.y});}
        if(fwrite(sample.data(),sizeof(P),count,stdout)!=count)return 14;
    }
}
"""


def sampled_rows(tags):
    """Retain the suit's actual seams, rolled shoulders and real hand topology."""
    keep,tri,mat=[],[],[]
    ids=tags[:,0].astype('i')
    edges=np.r_[0,np.flatnonzero(np.diff(ids))+1,len(ids)]
    def runs(i):
        return [(int(a),int(b)) for a,b in zip(edges[:-1],edges[1:]) if ids[a]==i]
    legs=[a for a,b in runs(50) if b-a==41*37 and ids[b]==52]
    arms=[(a,b) for a,b in runs(50) if ids[b]==55]
    assert len(legs)==len(arms)==2 and runs(53)[0][1]-runs(53)[0][0]==129*153
    say('WARDROBE',len(tags),'arm indices',arms,'legs',legs,'cape',runs(53))
    def sweep(offset,n,m,u,v,slot,loop=True):
        a=np.rint(np.linspace(0,n-1,u)).astype('i') if np.ndim(u)==0 else np.asarray(u)
        b=np.rint(np.linspace(0,m-1,v+int(loop))).astype('i')[:v]
        sel=offset+a[:,None]*m+b
        first=len(keep)
        keep.extend(sel.ravel())
        ring=np.arange(sel.size).reshape(sel.shape)+first
        if loop:ring=np.column_stack((ring,ring[:,0]))
        i=ring[:-1,:-1].ravel()
        j=ring[:-1,1:].ravel()
        surfaces=np.vstack((np.stack((i,i+v,j),1),np.stack((j,i+v,j+v),1)))
        tri.extend(surfaces)
        if np.ndim(slot)==0:
            mat.extend([slot]*len(surfaces))
        else:
            mat.extend(np.asarray(slot).ravel()[(np.asarray(keep)[surfaces[:,0]]-offset)])
        return sel.size

    # Collar, chest and upper pelvis retain the original resting proportions.
    sweep(0,83,121,25,26,16)
    cap=len(keep)
    keep.append(83*121)
    for i in range(26):
        tri.append((cap,(i+1)%26,i))
        mat.append(16)
    with open(ROOT/'assets/wardrobe/crest.bin','rb') as f:
        n,m=np.fromfile(f,'u4',2).astype(int)
        badge=np.fromfile(f,'f4').reshape(n+1,m+1,4)
    # The embossed escutcheon is modelled, not a flat rectangle.
    streak=np.where(badge[:,:,3]>0,22,17)
    start,end=runs(59)[0]
    assert end-start>=(n+1)*(m+1)
    sweep(start,n+1,m+1,27,42,streak,False)
    for start in legs:
        leg=np.repeat(np.where(np.arange(70)<41,16,17),37)
        sweep(start,70,37,[0,2,4,6,9,13,17,21,25,27,29,31,33,35,38,41,43,46,49,53,58,62,65,67,69],15,leg)
        sweep(start+70*37,16,37,12,12,17)
    with open(ROOT/'assets/wardrobe/hands.bin','rb') as f:
        n,h,_,version=np.fromfile(f,'u4',4).astype(int)
        assert version==1 and n==15490
        hand=np.fromfile(f,'u4',h*3).reshape(-1,3)
        rest=np.fromfile(f,'f4',n*3).reshape(-1,3)
    bins=np.rint(rest/10.)
    _,labels=np.unique(bins,axis=0,return_inverse=True)
    labels=labels.ravel()
    # Voxel medoids in undeformed coordinates keep the same finger connectivity
    # even when the fist closes or presses against the ice.
    order=np.argsort(np.square(rest/10.-bins).sum(1))
    select=order[np.unique(labels[order],return_index=True)[1]]
    small=labels[hand]
    small=small[np.all(np.diff(np.sort(small,axis=1),axis=1)>0,axis=1)]
    small=small[np.unique(np.sort(small,axis=1),axis=0,return_index=True)[1]]
    for start,end in arms:
        m=int(np.flatnonzero(tags[start:end,2]!=tags[start,2])[0])
        count=(end-start)//m
        assert count*m==end-start and 80<=count<=225 and m>=17
        coords=tags[start:end:m,2]
        # Keep cuff lip and both ends of the elbow arc at all resolutions.
        knots=np.r_[coords[0],coords[1],coords[3],np.arange(.004,.156,.017),np.arange(.153,.384,.016),
                    np.arange(.389,.714,.032),coords[-2],coords[-1]]
        use=np.unique(np.argmin(abs(knots[:,None]-coords[None,:]),axis=1))
        sweep(start,count,m,use,14,16)
        # Both mitts use the same local topology. Mirroring the left palm
        # cancels the later Y/Z coordinate reflection for that side only.
        palm=small if start==arms[0][0] else small[:,::-1]
        tri.extend(palm+len(keep))
        mat.extend([18]*len(small))
        keep.extend(end+select)
    body=(len(keep),np.array(tri),np.array(mat))
    tri.clear()
    mat.clear()
    sweep(runs(53)[0][0],129,153,[0,3,7,12,17,22,26,29,31,34,37,40,43,46,50,54,58,62,
                          66,70,74,78,82,86,90,94,98,102,106,110,114,118,122,125,128],43,17,False)
    return np.asarray(keep,'u4'),body,(np.array(tri)-body[0],np.array(mat))


def head(points,tri,mat,q,joints):
    """An anonymous sculpting head and an articulated neck at the eye point."""
    n=len(q)
    yaw,pitch,roll=q[:,4:7].T
    sy,cy=np.sin(yaw),np.cos(yaw)
    sp,cp=np.sin(pitch),np.cos(pitch)
    sr,cr=np.sin(roll),np.cos(roll)
    rt=np.stack((cy*cr-sy*sp*sr,-sy*cr-cy*sp*sr,cp*sr),1)
    up=np.stack((-cy*sr-sy*sp*cr,sy*sr-cy*sp*cr,cp*cr),1)
    fw=np.stack((sy*cp,cy*cp,sp),1)
    # C and the web rig share the same eye-relative socket. During a hard
    # downward glance the shoulder line can pass above the chin. Using the
    # head's up-vector to orient the rings would then turn them inside out.
    # Instead, frame every ring along the actual collar-to-jaw axis.
    unit=blender_rig.unit
    def anchor(key):
        return joints[key][1:,[0,2,1]]
    origin,along,rake,rest_span,gain,bound=blender_rig.head_calibration()
    upper,front,across=anchor('Up'),anchor('Front'),anchor('Right')
    socket=anchor('Neck')+along*upper+rake*front
    jaw=origin[2]*up+origin[1]*fw
    delta=jaw-socket
    offset=unit(delta)*np.clip((np.linalg.norm(delta,axis=1,keepdims=True)-rest_span)*gain,0.,bound)
    jaw-=offset
    start=socket-.069*upper
    axis=unit(jaw-start)
    depth=unit(np.cross(axis,.75*across+.25*rt))
    width=unit(np.cross(depth,axis))
    bow=front-axis*np.sum(front*axis,axis=1,keepdims=True)
    neck=[]
    rows=14
    angle=np.arange(rows)*math.tau/rows
    for t in (0.,.11,.22,.33,.46,.59,.72,.86,1.):
        centre=start*(1.-t)+t*jaw-.036*t*(1.-t)*bow
        ease=t*t*(3.-2.*t)
        tendon=np.exp(-((np.sin(angle)-(.88-.79*t))/.24)**2)
        r=.061+.026*(1.-t)**3-.0065*ease+.0053*tendon+.0021*np.sin(2*angle+.58*t)
        lateral=r+.034*(1.-t)**4*(1.12-.49*np.sin(angle))
        throat=.0046*math.exp(-((t-.57)/.149)**2)*np.maximum(0.,np.sin(angle))**9
        fore=.967*r+.0034*(1.-t)+throat
        neck.append(centre[:,None,:]+(lateral*np.cos(angle))[None,:,None]*width[:,None,:]
                    +(fore*np.sin(angle))[None,:,None]*depth[:,None,:])
    profile=np.asarray([[-.133,.018,-.041,.032],[-.122,.043,-.045,.055],
        [-.107,.061,-.052,.066],[-.088,.068,-.062,.078],[-.066,.075,-.066,.086],
        [-.047,.078,-.072,.096],[-.027,.083,-.074,.102],[-.006,.084,-.078,.103],
        [.014,.086,-.076,.105],[.041,.087,-.074,.101],[.064,.083,-.075,.096],
        [.085,.073,-.078,.081],[.106,.054,-.08,.061],[.12,.011,-.082,.018]])
    a=np.arange(32)*math.tau/32
    h,w,mid,dep=profile.T[:,:,None]
    face=np.cos(a)
    height=np.broadcast_to(h,(len(h),len(a)))
    y=mid+dep*face
    y+=.017*np.exp(-((h+.043)/.025)**2)*np.maximum(0.,face)**63
    y-=.006*np.exp(-((h+.004)/.012)**2)*np.maximum(0.,face)**12
    x=w*np.sin(a)
    # Neutral study head. Facial planes preserve the viewing direction
    # without modelling an actor's likeness or projecting photo textures.
    y+=.005*np.exp(-((h-.018)/.015)**2-((abs(x)-.03)/.031)**2)*np.maximum(0.,face)
    y-=.005*np.exp(-((h+.006)/.015)**2-((abs(x)-.032)/.019)**2)*np.maximum(0.,face)
    y+=.004*np.exp(-((h+.075)/.009)**2-(x/.026)**2)*np.maximum(0.,face)
    hairline=.055-.071*(1-face)+.006*np.sin(a*4+.6)-.029*np.exp(-((face-.18)/.21)**2)
    hair=(height>hairline)&(height>-.084)
    local=np.stack((x,y,height),-1).reshape(-1,3)
    extra=([],[],[])
    for sign in [-1,1]:
        ball(extra,(sign*.081,-.075,-.035),(.012,.018,.029),18,5,8)
    local=np.vstack((local,extra[0])).astype('f')
    # The eye is offset from the centre of the head. Preserve the roll at the
    # actual head and separately use the suit solver's clavicle as neck root.
    # Keep the skull as a single rigid transform. Allowing body PCA to
    # approximate the portrait can change the jaw-to-crown height at impact.
    transform=np.stack((rt,fw,up,-offset),axis=2).astype('f')
    base=points.shape[1]
    fs=[tri]
    ms=[mat]
    collar=np.full((len(neck),rows),18)
    collar[:3,:]=16
    for nr,nc,slots in [(len(neck),rows,collar),(len(h),len(a),np.where(hair,2,18))]:
        idx=np.arange(nr*nc).reshape(nr,nc)
        u=idx[:-1].ravel()
        v=np.roll(idx,-1,axis=1)[:-1].ravel()
        surface=np.vstack((np.stack((u,v,u+nc),1),np.stack((u+nc,v,v+nc),1)))
        fs.append(base+(surface[:,::-1] if nc==len(a) else surface))
        ms.append(np.tile(slots.ravel()[u],2))
        if nc==len(a):
            # Close the tapered crown and underside of the jaw.
            j=np.arange(1,nc-1)
            lid=np.stack((np.zeros_like(j),j,j+1),1)
            fs.extend([base+lid,base+(nr-1)*nc+lid[:,::-1]])
            ms.extend([np.full(len(lid),18),np.full(len(lid),2)])
        base+=nr*nc
    fs.append(base+np.asarray(extra[1]))
    ms.append(np.asarray(extra[2]))
    return np.concatenate([points,*neck],axis=1,dtype='f'),np.vstack(fs),np.concatenate(ms),local,transform


def solve_basis(label,points,tri,material,frames,rank,priorities=None):
    """Linear blend shapes fitted only to the local production meshes.
    Storing modes instead of a full mesh per frame keeps the .blend portable.
    """
    n=len(frames)
    sample=points.reshape(n,-1)
    avg=sample.mean(0)
    sample-=avg
    if priorities is not None:
        # Allocate representation to small, fast-moving parts and to beats
        # where hand contact is visible. Undo the metric before keying.
        pose_gain,point_gain=priorities
        pose_gain=pose_gain[:,None]
        point_gain=np.repeat(point_gain,3)[None,:]
        sample*=point_gain
        sample*=pose_gain
    gram=sample@sample.T
    values,vectors=np.linalg.eigh(gram)
    v=np.ascontiguousarray(vectors[:,-rank:][:,::-1])
    modes=v.T@sample
    if priorities is not None:
        v/=pose_gain
        modes/=point_gain
        sample/=point_gain
        sample/=pose_gain
    scale=np.maximum(np.max(np.abs(v),axis=0),1e-9)
    modes*=scale[:,None]
    coeff=v/scale
    if label=='披风':
        # Subdivision and the finite thickness of the review cloth consume
        # clearance at the right heel. Preserve two local corrections outside
        # the low-rank fit so that quiet contact survives shape compression.
        assert points.shape[1:]==(35*43,3)
        y,x=np.indices((35,43))
        mask=ease(x,20.,26.)*(1.-ease(x,37.,42.))*ease(y,17.,23.)
        def span(a,b,c,d):return ease(frames,a,b)*(1.-ease(frames,c,d))
        reach=.44*span(2119,2127,2132,2140)+span(2138,2146,2150,2158)
        step=span(2308,2316,2324,2333)
        relief=mask.ravel()[:,None]*np.array([0.,-.026,.018])
        hem=mask.ravel()[:,None]*np.array([0.,-.021,.004])
        # The subdivided display cloth has two surfaces. Allow for its
        # thickness where the first fold and then the right pleat pass
        # across the back, retaining the original yoke and hem.
        back=ease(y,12,17)*(1.-ease(y,20,25))
        hit=back*ease(x,9,14)*(1.-ease(x,18,23))
        drag=back*ease(x,16,21)*(1.-ease(x,27,32))
        lift=hit.ravel()[:,None]*np.array([0.,0.,.010])
        shift=drag.ravel()[:,None]*np.array([0.,0.,.015])
        # During the transfer from the left knee to the right foot,
        # leave space for the upper leg beneath the lower left panel.
        pleat=ease(x,2.,7.)*(1.-ease(x,12.,17.))*ease(y,17.,22.)*(1.-ease(y,25.,30.))
        thigh=pleat.ravel()[:,None]*np.array([0.,-.0216,.0144])
        modes=np.vstack((modes,relief.ravel(),hem.ravel(),lift.ravel(),shift.ravel(),thigh.ravel())).astype('f')
        coeff=np.column_stack((coeff,reach,step,
            span(1972,1975.5,1977.5,1981.5),span(1986,1991,1993,1998),
            span(2266.,2273.,2277.,2286.))).astype('f')
        rank+=5
    # Compute RMS over all selected vertices independently of the eigenvalues.
    err=0.
    for i in range(0,n,24):
        diff=sample[i:i+24]-coeff[i:i+24]@modes
        err+=float(np.square(diff).sum())
    rms=1000.*math.sqrt(err/n/points.shape[1])
    say('ACTOR',label,n,'poses',points.shape[1],'points',len(tri),'faces',rank,'targets',round(rms,3),'mm RMS')
    assert rms<17.
    return label,avg.reshape(-1,3),tri,material,frames,coeff,modes.reshape(rank,-1,3),rms


def mannequin():
    # Use the native trajectory for pose timing in both scenes. The second
    # clock samples that trajectory more slowly over the actual crossing.
    q=np.fromfile(WORK/'path.bin',dtype='<f4').reshape(-1,24)
    index=blender_rig.key_indices(q)
    rows=q[index]
    rig_data,points,(body,cape)=blender_rig.capture(q,index,sampled_rows)
    n,tri,mat=body
    hands=np.unique(tri[mat==18])
    # C has a denser joint clock than the two review meshes.
    clock=rig_data['q'][1:,3]
    common=np.searchsorted(clock,rows[:,3])
    assert np.array_equal(clock[common],rows[:,3])
    neck={k:rig_data['joints'][k][np.r_[0,common+1]] for k in ('Up','Front','Right','Neck')}
    states,tri,mat,local,transform=head(points[:,:n],tri,mat,rows,neck)
    frames=rows[:,3]
    point_gain=np.ones(states.shape[1],'f')
    point_gain[hands]=3.
    point_gain[n:]=3.
    pose_gain=np.ones(len(frames),'f')
    for a,b,gain in ((2080,2300,1.6),(2966,3050,3.),(3215,3250,2.)):
        pose_gain[(frames>=a)&(frames<=b)]=gain
    # Twelve sparse channels are sufficient to place every facial point
    # at its analytic position. The neck remains part of the torso fit.
    # Keep native surface samples before solve_basis centres its input.
    take=np.flatnonzero((frames>=1973.5)&(frames<=1993.))
    assert np.array_equal(frames[take],np.arange(3947,3987)*.5)
    detail=np.r_[3383:4005,4565:5187,2823:3005,4005:4187]
    sampled=states[take[:,None],detail]
    left=np.r_[3383:4005,2823:3005]
    transfer=np.flatnonzero((frames>1998.5)&(frames<2003.))
    assert np.array_equal(frames[transfer],np.arange(3998,4006)*.5)
    glide=states[transfer[:,None],left]
    fit=solve_basis('身体与头部',states,tri,mat,frames,69,(pose_gain,point_gain))
    label,rest,tri,mat,frames,weights,modes,rms=fit
    # Recover the actual palm and fingertip samples at impact. Fit only the
    # small residual and blend it into the first thirteen rings of each cuff.
    # The full-body basis, the arm motion after the slide and both boot
    # contact targets remain unchanged.
    pred=weights[take]@modes[:,detail].reshape(len(modes),-1)
    error=(sampled-rest[detail]).reshape(len(take),-1)-pred
    fade=ease(frames[take],1973.5,1976.)*(1.-ease(frames[take],1987.,1993.))
    edge=np.r_[np.ones(1244),np.tile(np.repeat(1.-ease(np.arange(13),4.,12.),14),2)]
    error*=fade[:,None]*np.repeat(edge,3)[None,:]
    u,sigma,vt=np.linalg.svd(error,full_matrices=False)
    # Reserve enough independent directions to keep the compressed
    # impact points within 0.18 mm of the sampled glove-free hand.
    for count in range(5,len(u)+1):
        missing=(u[:,count:]*sigma[count:])@vt[count:]
        if np.max(abs(missing))<.00010:break
    amp=np.maximum(abs(u[:,:count]).max(0),1.e-8)
    channels=np.zeros((len(frames),count),'f')
    channels[take]=u[:,:count]/amp
    shapes=np.zeros((count,len(rest),3),'f')
    shapes[:,detail]=(vt[:count]*(amp*sigma[:count])[:,None]).reshape(count,-1,3)
    modes=np.concatenate((modes,shapes))
    weights=np.column_stack((weights,channels))
    say('IMPACT',len(take),'samples',count,'shapes',float(abs(missing).max()*1000.),'mm maximum per coordinate')
    # The left heel of the palm changes support as the other hand halves
    # its load. Retain the native medoids and ease the residual up the cuff.
    # No vertical bias or independent fingertip projection is introduced.
    fade=ease(frames[transfer],1998.5,2000.)*(1.-ease(frames[transfer],2001.5,2003.))
    fringe=np.r_[np.ones(622),np.repeat(1.-ease(np.arange(13),4.,12.),14)]
    pred=weights[transfer]@modes[:,left].reshape(len(modes),-1)
    residual=glide-rest[left]-pred.reshape(glide.shape)
    manual=np.zeros((len(transfer),len(rest),3),'f')
    manual[:,left]=residual*fringe[None,:,None]
    pulses=np.zeros((len(frames),len(transfer)),'f')
    pulses[transfer,np.arange(len(transfer))]=fade
    modes=np.concatenate((modes,manual))
    weights=np.column_stack((weights,pulses))
    count=len(rest)
    hom=np.column_stack((local,np.ones(len(local),'f')))
    rest=np.vstack((rest,hom@transform[0].T))
    delta=(transform-transform[:1]).reshape(len(frames),12)
    span=np.maximum(np.max(abs(delta),axis=0),1.e-9)
    weights=np.column_stack((weights,delta/span))
    basis=np.zeros((len(modes)+12,len(rest),3),'f')
    basis[:-12,:count]=modes
    for i in range(12):
        basis[i-12,count:,i//4]=hom[:,i%4]*span[i]
    body=label,rest,tri,mat,frames,weights,basis,rms*math.sqrt(count/len(rest))
    del states
    cloth=solve_basis('披风',points[:,n:].copy(),*cape,rows[:,3],51)
    return (body,cloth),rig_data


def pin_soles(ob,rest,frames,weights,modes,q):
    """Recover the two loaded soles after pose compression. The first
    25x15 points of each boot section belong to the shin, then 12x12
    to the shoe. Blend into the ankle, preserving every horizontal
    coordinate and the original trajectories outside the loaded spans."""
    assert len(rest)==5841
    clock=np.arange(4031,4466)*.5
    t=np.interp(clock,q[:,3],np.arange(len(q))*.5+1.)
    coeff=np.column_stack([np.interp(clock,frames,x) for x in weights.T]).astype('f')
    eye=np.column_stack([np.interp(clock,q[:,3],q[:,i]) for i in (0,2,1)])
    p=source_grid()
    u,v,h=p[0,:,0],p[:,0,2],p[:,:,1]
    for name,start,loaded in [
        ('左靴',1785,((clock>=2016)&(clock<2124))|((clock>=2163.5)&(clock<=2232))),
        ('右靴',2304,(clock>=2016)&(clock<2169)),
    ]:
        shoe=slice(start+375,start+519)
        delta=coeff@modes[:,shoe,:].reshape(len(modes),-1)
        pts=rest[shoe]+delta.reshape(len(clock),-1,3)+eye[:,None,:]
        i=np.searchsorted(u,pts[...,0])-1
        j=np.searchsorted(v,pts[...,1])-1
        assert 0<=i.min()<=i.max()<len(u)-1 and 0<=j.min()<=j.max()<len(v)-1
        a=(pts[...,0]-u[i])/(u[i+1]-u[i])
        b=(pts[...,1]-v[j])/(v[j+1]-v[j])
        # Same two triangular facets retained by ice_field().
        ground=np.where(a+b<1.,(1-a-b)*h[j,i]+a*h[j,i+1]+b*h[j+1,i],
                    (a+b-1)*h[j+1,i+1]+(1-a)*h[j+1,i]+(1-b)*h[j,i+1])
        gap=(pts[...,2]-ground).min(1)
        dz=np.where(loaded,.00092-gap,0.)
        amp=.020
        assert np.max(abs(dz))<amp
        shape=rest.copy()
        shape[start:start+375,2]+=amp*np.repeat(ease(np.arange(25),16,21),15)
        shape[shoe,2]+=amp
        channel=ob.shape_key_add(name=name+' · 承重补偿',from_mix=False)
        channel.slider_min=-1.01
        channel.slider_max=1.01
        channel.data.foreach_set('co',shape.ravel())
        key(ob.data.shape_keys,channel.path_from_id('value'),t,dz/amp)


def rising_contacts(ob,rest,frames,weights,modes,q):
    """Recover the ground supports in the small review mesh only.
    Planted soles retain an identical footprint in world space. The knee
    folds and fist keep their own horizontal motion. The rig and native
    trajectory remain independent of these sub-centimetre adjustments.
    """
    assert len(rest)==5841
    F=np.arange(4502,6466)*.5
    t=np.interp(F,q[:,3],np.arange(len(q))*.5+1.)
    coeff=np.column_stack([np.interp(F,frames,x) for x in weights.T]).astype('f')
    eye=np.column_stack([np.interp(F,q[:,3],q[:,i]) for i in (0,2,1)])
    p=source_grid()
    u,v,h=p[0,:,0],p[:,0,2],p[:,:,1]
    def points(indices):
        pred=coeff@modes[:,indices].reshape(len(modes),-1)
        return rest[indices]+pred.reshape(len(F),-1,3)+eye[:,None,:]
    def clearance(pts):
        i=np.searchsorted(u,pts[...,0])-1
        j=np.searchsorted(v,pts[...,1])-1
        assert 0<=i.min()<=i.max()<len(u)-1 and 0<=j.min()<=j.max()<len(v)-1
        a=(pts[...,0]-u[i])/(u[i+1]-u[i])
        b=(pts[...,1]-v[j])/(v[j+1]-v[j])
        snow=np.where(a+b<1.,(1-a-b)*h[j,i]+a*h[j,i+1]+b*h[j+1,i],
                    (a+b-1)*h[j+1,i+1]+(1-a)*h[j+1,i]+(1-b)*h[j,i+1])
        return (pts[...,2]-snow).min(1)
    def channel(label,delta,vertices,fade,axis=2):
        amp=.016
        assert np.max(np.abs(delta))<amp and delta[0]==delta[-1]==0.,label
        shape=rest.copy()
        shape[vertices,axis]+=amp*fade
        k=ob.shape_key_add(name=label,from_mix=False)
        k.slider_min=-1.01
        k.slider_max=1.01
        k.data.foreach_set('co',shape.ravel())
        active=np.abs(delta)>0.
        keep=active|np.roll(active,1)|np.roll(active,-1)
        keep[0]=keep[-1]=True
        key(ob.data.shape_keys,k.path_from_id('value'),t[keep],delta[keep]/amp)
        say('SUPPORT',label,int(active.sum()),round(float(np.max(abs(delta)))*1000.,4),'mm')
    for label,start,spans in [('右靴',2304,[(2312.,2921.),(2985.5,3226.)]),
                              ('左靴',1785,[(2345.,3231.)])]:
        pad=points(np.arange(start+375,start+519))
        center=pad.mean(1)
        correction=np.zeros((len(F),3))
        active=np.zeros(len(F),bool)
        for a,b in spans:
            mask=(F>=a)&(F<=b)
            active|=mask
            correction[mask,:2]=np.median(center[mask,:2],axis=0)-center[mask,:2]
        pad[:,:,:2]+=correction[:,None,:2]
        correction[active,2]=.00092-clearance(pad[active])
        verts=np.arange(start,start+519)
        fade=np.r_[np.repeat(ease(np.arange(25),16,21),15),np.ones(144)]
        for axis,d in enumerate(('横向','纵向','高度')):
            channel(label+' · 落脚'+d,correction[:,axis],verts,fade,axis)
    # Leave adjacent sleeves, hips and ankles unchanged. Limit the height
    # change rather than flattening a pad against a hidden steep slope.
    for label,start,begin,end in [('左膝',1785,2252.,2312.),('右膝',2304,2974.,3226.)]:
        weight=ease(F,begin-1.,begin)*(1.-ease(F,end,end+1.))
        dz=np.zeros(len(F))
        active=weight>0.
        area=points(np.arange(start+9*15,start+18*15))
        dz[active]=np.clip(.0011-clearance(area[active]),-.008,.004)*weight[active]
        fade=ease(np.arange(25),5.,9.)*(1.-ease(np.arange(25),17.,21.))
        channel(label+' · 抵雪',dz,np.arange(start,start+375),np.repeat(fade,15))
    palm=points(np.arange(4565,5187))
    weight=ease(F,3028.,3029.)*(1.-ease(F,3226.,3226.5))
    dz=np.zeros(len(F))
    active=weight>0.
    dz[active]=np.clip(.00092-clearance(palm[active]),-.005,.005)*weight[active]
    fade=np.r_[np.repeat(1.-ease(np.arange(13),4.,12.),14),np.ones(622)]
    channel('右拳 · 抵雪',dz,np.r_[4005:4187,4565:5187],fade)


def pose(col,studio,prefix,cam,parts,q,cuts,floor):
    for label,rest,tri,slots,frames,weights,modes,rms in parts:
        me=geometry(prefix+label,rest,tri,slots,True)
        ob=link(col,prefix+label,me,True)
        obj=link(studio,prefix+'姿态 · '+label,me,True)
        obj.show_in_front=False
        copy=ob.constraints.new('COPY_LOCATION')
        copy.target=cam
        copy.name='眼点跟随'
        ob['采样姿态']=len(frames)
        ob['采样点重建均方根误差 mm']=float(rms)
        ob.shape_key_add(name='基形',from_mix=False)
        keys=me.shape_keys
        keys.name=prefix+label
        t=np.interp(frames,q[:,3],np.arange(len(q))*.5+1)
        for j,shape in enumerate(modes):
            channel=ob.shape_key_add(name='姿态 %02d'%(j+1),from_mix=False)
            channel.slider_min=-1.01
            channel.slider_max=1.01
            channel.data.foreach_set('co',(rest+shape).ravel())
            # Short corrections such as one palm on the lip have long,
            # exactly neutral intervals. Preserve both ends of every
            # interval, every nonzero sample, and the two sides of a cut.
            value=weights[:,j]
            active=value!=0.
            keep=active|np.roll(active,1)|np.roll(active,-1)
            keep[[0,-1]]=True
            split=np.searchsorted(t,cuts)
            keep[np.clip(split-1,0,len(t)-1)]=True
            keep[np.clip(split,0,len(t)-1)]=True
            if not keep.all():
                assert np.array_equal(np.interp(t,t[keep],value[keep]),value)
            key(keys,channel.path_from_id("value"),t[keep],value[keep],jumps=cuts)
        if label=='身体与头部':
            pin_soles(ob,rest,frames,weights,modes,q)
            rising_contacts(ob,rest,frames,weights,modes,q)
        if label=='披风':
            for layer in (ob,obj):
                skull=bpy.data.objects[layer.name.replace('披风','身体与头部')]
                blender_rig.neckline(layer,skull)
                mod=layer.modifiers.new('细褶','SUBSURF')
                mod.levels=1
                mod.render_levels=1
                mod=layer.modifiers.new('双面布边','SOLIDIFY')
                mod.thickness=.0029
                mod.offset=0.
        # The PCA pose and subdivided cloth are approximations of the film
        # geometry. In world space only, push any submerged vertices straight
        # up to the snow. Feet and fingers already clear of ground are untouched.
        mod=ob.modifiers.new('雪面接触','SHRINKWRAP')
        mod.target=floor
        mod.wrap_method='PROJECT'
        mod.wrap_mode='ABOVE_SURFACE'
        mod.use_project_z=True
        mod.use_positive_direction=True
        mod.use_negative_direction=False
        mod.project_limit=.40
        mod.offset=.003
        times=np.interp([0.,1472.,1975.,3241.],q[:,3],np.arange(len(q))*.5+1.)
        key(ob,mod.path_from_id('show_viewport'),times,[1,0,1,0],constant=True)



def track_curve(label,xyz,width,slot,closed=False):
    data = bpy.data.curves.new(label,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=1
    data.bevel_resolution=0
    data.resolution_u=1
    data.use_fill_caps=True
    sp = data.splines.new('POLY')
    sp.points.add(len(xyz)-1)
    sp.points.foreach_set("co",np.column_stack((xyz,np.ones(len(xyz)))).astype('f').ravel())
    sp.points.foreach_set("radius",np.broadcast_to(width,(len(xyz),)).astype('f'))
    sp.use_cyclic_u=closed
    data.materials.append(M[slot])
    return data


def routes(parent,prefix,q,bounds):
    # Evaluate native metrics at the physical clock. A slow-motion view must
    # not imply a slower crossing. Rehearsal playback velocity is independent.
    xyz = q[::2][:,[0,2,1]].astype('d')
    f = q[::2,3]
    native=np.arange(len(SPEED['speed']))
    speed=np.interp(f,native,SPEED['speed'])
    mileage=np.interp(f,native,SPEED['distance'])
    playback=np.zeros(len(xyz))
    for start,end in zip(bounds[:-1],bounds[1:]):
        a,b = start-1,end-1
        playback[a:b] = np.linalg.norm(np.gradient(xyz[a:b],axis=0),axis=1)*FPS
    cols = [collection(parent,prefix+'航迹 · '+label) for label in SETS]
    for j,stage in enumerate(STAGES):
        i = stage['scene']
        a,b = [int(np.searchsorted(f,stage[k])) for k in ('f','e')]
        assert a>=bounds[i]-1 and b<=bounds[i+1]-1 and a<b
        end = b+int(b<bounds[i+1]-1)
        points = xyz[a:end]
        # Tiny, essentially coincident eye samples are harmless in animation
        # but create zero-length sections on a bevelled polyline.
        keep = np.r_[True,np.linalg.norm(np.diff(points,axis=0),axis=1)>.000002]
        width = np.clip(.018+.0038*speed[a:end],.018,3.9)
        if i==0:
            width = np.maximum(width,np.clip((np.abs(points[:,2]-280)-180)*.008,0.,9.2))
            if stage['f'] in (1849,1952,1958,1977,2016):
                border = np.maximum(0.,np.abs(points[:,1]-2338)-47)
                width = .091+(width-.091)*ease(border,0.,100.)
                near=np.clip(np.abs(points[:,1]-2527.5)-32,0,80)
                width = .025+(width-.025)*ease(near,0.,80.)
            width[points[:,1]<40] = .021
        if i==5: width[:] = 2420.
        slot = 20 if stage['f'] in (1952,1977,3225,3542,3908,4432,4692) else 19 if j%2 else 21
        title = '%s%02d %s · %d–%d'%(prefix,j+1,stage['label'],a+1,b)
        data = track_curve(title,points[keep],width[keep],slot)
        obj = link(cols[i],title,data,True)
        visible(obj,bounds[i],bounds[i+1],True)
        obj["起始帧"] = a+1
        obj["结束帧"] = b
        for prop,field in [('平均速度 m/s','mean'),('峰值速度 m/s','peak'),('段长 m','length'),
                           ('起始高度 m','h0'),('结束高度 m','h1')]:
            obj[prop] = round(float(stage[field]),3)
        obj['原片动作帧 F'] = '%d–%d'%(stage['f'],stage['e']-1)
    return speed,mileage,playback


def setup(sc,slow):
    sc.name = ('B · 慢动作轨迹 | 5235 帧' if slow else 'A · 原片同步 | 4881 帧')
    sc.frame_start,sc.frame_end = 1,(5235 if slow else 4881)
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='METERS'
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=6
    sc.cycles.use_denoising=True
    sc.cycles.denoising_use_gpu=False
    sc.cycles.max_bounces=3
    sc.render.use_multiview=False
    sc.render.use_motion_blur=False
    sc.render.resolution_x,sc.render.resolution_y = 7680,3840
    sc.render.resolution_percentage=100
    sc.render.fps,sc.render.fps_base = 24,1.001
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath='//白模预演/'+('B_穿山/' if slow else 'A_原长/')
    sc.sync_mode='NONE'
    sc["说明"] = '打开工作区「说明」查阅时间线和剖面操作。'
    sc["本场景时长 · 秒"] = round(sc.frame_end/FPS,6)
    sc["VR"] = '单目 360° × 180° 等距柱状投影'
    world=bpy.data.worlds.new(sc.name[0]+' · 冷白天光与夜空')
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.57,.66,.78,1.)
    sc.world=world
    sc['材质'] = '中性灰白，舱内与冰洞保留预演补光。'
    key(world.node_tree,'nodes["Background"].inputs[1].default_value',
        [1,4720+EXTRA*slow],[.46,.012],constant=True)


def camera(sc,col,prefix,q,cuts):
    d = bpy.data.cameras.new(prefix+'单目 · 等距柱状')
    d.type='PANO'
    d.panorama_type='EQUIRECTANGULAR'
    d.stereo.use_spherical_stereo=False
    d.clip_end=21000000.
    d.clip_start=.023
    d.display_size=.22
    d.passepartout_alpha=.9
    d.lens=18
    # Near orbital distances, preserve the 24-bit depth precision of the
    # solid viewport. Cycles remains a single monoscopic 360 camera.

    obj=link(col,prefix+'第一人称 · 360° 视点',d)
    sc.camera=obj
    obj.rotation_mode='QUATERNION'
    obj['镜头方向'] = '相机局部 −Z 为视线，+Y 为头顶。世界 +Y 为正前，+Z 为海拔。'
    t = np.arange(len(q)-1,dtype='d')*.5+1
    xyz = q[:-1][:,[0,2,1]]
    # Matrix conversion from the Y-up renderer's Yaw * Pitch * Roll.
    # Ensure the quaternions lie in a common hemisphere at every interpolation.
    quat = np.empty((len(t),4),'f')
    prev = None
    for i,(yaw,pitch,roll) in enumerate(q[:-1,4:7]):
        z = Matrix.Rotation(-float(yaw),3,'Z')
        x = Matrix.Rotation(math.pi/2+float(pitch),3,'X')
        r = (z @ x @ Matrix.Rotation(float(roll),3,'Z')).to_quaternion()
        if prev is not None and prev.dot(r)<0:
            r.negate()
        quat[i]=tuple(r)
        prev=r
    key(obj,'location',t,xyz,jumps=cuts)
    key(obj,'rotation_quaternion',t,quat,jumps=cuts)
    key(d,'clip_start',[1,cuts[-1]],[.023,22.],constant=True)
    key(d,'clip_end',[1,cuts[-1]],[32000.,21000000.],constant=True)
    # Expose the clocks on the selected camera, for frame-accurate inspection.
    clocks = [('轨迹时钟 F',q[:-1,3]),('视频帧 F',t-1)]
    if len(q)>9762:
        clocks.append(('参考片帧 F',q[:-1,3]))
    for name,value in clocks:
        obj[name]=0.
        key(obj,'["'+name+'"]',t,value)
    ld = bpy.data.lights.new(prefix+'太阳','SUN')
    ld.energy=3.8
    ld.angle=math.radians(2.4)
    light=link(col,prefix+'低角度太阳',ld)
    # Blender Sun emits along local −Z. Keep its +Z aligned to the sun vector.
    a = q[:-1,16]
    e = q[:-1,17]
    for k,v in [(0,e-math.pi/2),(2,-a)]:
        ids = np.unique(np.r_[0,len(v)-1,np.flatnonzero(np.diff(v)!=0),np.flatnonzero(np.diff(v)!=0)+1])
        key(light,'rotation_euler',t[ids],v[ids],index=k,jumps=cuts)
    # A dim, broad white-model bounce source makes the interior facets legible
    # when the aft panel and the ice plugs occlude the sun. No light in orbit.
    bounce = bpy.data.lights.new(prefix+'白模补光','POINT')
    bounce.shadow_soft_size=.39
    fill = link(col,prefix+'舱内与冰洞补光',bounce)
    fill.parent=obj
    fill.location=(.185,.169,-.36)
    moments=[0,110,218,1939,1951,1959,1974,4880]
    key(bounce,'energy',np.interp(moments,q[:,3],1+.5*np.arange(len(q))),
        [172.,122.,0.,0.,312.,312.,0.,0.])
    return obj


def cursor(group,prefix,cam,radius,caption):
    a=2*np.pi*np.arange(72)/72
    ring=np.column_stack((np.zeros_like(a),np.cos(a),np.sin(a)))
    marker=link(group,prefix+caption,track_curve(caption,ring,.080,22,True),True)
    marker.scale=(radius,)*3
    c=marker.constraints.new('COPY_LOCATION')
    c.target=cam
    c.name='当前机位'
    return marker


def section_path(group,prefix,q,cam):
    # A section should not be crossed by the later takeoff. Use the actual
    # half-frame eye samples and include each contact at its fractional time.
    samples=q[:,3]
    for label,start,end,slot in [('斜向入射',1929.,1952.15,21),('贯通',1952.15,1957.75,20),
                                 ('出山下冲',1957.75,1976.5,19),('滑行',1976.5,2016.,20)]:
        t=np.r_[start,samples[(samples>start)&(samples<end)].astype(float),end]
        pts=np.column_stack([np.interp(t,samples,c) for c in q[:,[0,2,1]].T])
        widths=.129-.068*ease(t,1970.,1976.5)
        o=link(group,prefix+'剖面航迹 · '+label,track_curve(label,pts,widths,slot),True)
        o['开始 · 轨迹帧']=start
        o['结束 · 轨迹帧']=end
    here=cursor(group,prefix,cam,1.78,'穿山 · 当前位置')
    radii=np.array([1.78,1.78,.83,.83])
    times=np.interp([1929.,1970.,1976.5,2016.],samples,np.arange(len(samples))*.5+1)
    key(here,'scale',times,np.repeat(radii[:,None],3,1))


def setup_layers(sc,cam,base,helpers,section,overview,studio,curves,basin,guide):
    sc.view_layers[0].name=CAM
    full = sc.view_layers.new(PATH)
    part = sc.view_layers.new(SLICE)
    figure = sc.view_layers.new(ACTOR)
    climb = sc.view_layers.new('05 雪坑 · 起身')
    route=sc.view_layers.new('06 峡谷 · 里程')
    full.use=part.use=figure.use=climb.use=route.use=False
    for layer,exclude in [(sc.view_layers[0],[helpers,section,overview,studio,basin,guide]),(full,[section,studio,basin,guide]),
                          (part,[base,overview,studio,basin,guide]),(figure,[base,helpers,section,overview,basin,guide]),
                          (climb,[base,studio,section,overview,guide]),
                          (route,[base,helpers,studio,section,overview,basin])]:
        for group in exclude:
            layer.layer_collection.children[group.name].exclude=True
        layer.objects.active=cam
        cam.select_set(True,view_layer=layer)
    for l in (part,climb):
        l.layer_collection.children[helpers.name].children[curves.name].exclude=True


def build(sc,slow,bank,section,doors,ice,body,basin_data):
    setup(sc,slow)
    q = trajectory(slow)
    assert len(q)==sc.frame_end*2 and np.all(np.diff(q[:,3])>0)
    bounds = np.r_[1,np.flatnonzero(np.diff(q[::2,7])!=0)+2,sc.frame_end+1]
    cuts = bounds[1:-1]
    assert len(bounds)==7
    prefix = sc.name[0]+' · '
    base = collection(sc.collection,prefix+'场景白模','COLOR_05')
    controls = collection(sc.collection,prefix+'机位与日光','COLOR_03')
    helpers = collection(sc.collection,prefix+'辅助 · 航迹与人物','COLOR_04',True)
    section_group = collection(sc.collection,prefix+'辅助 · 剖视','COLOR_02',True)
    studio=collection(sc.collection,prefix+'辅助 · 姿态检查','COLOR_01',True)
    cam = camera(sc,controls,prefix,q,cuts)
    for i,label in enumerate(SETS):
        folder = collection(base,prefix+'%02d · '%(i+1)+label)
        for data,org in bank[i]:
            o = link(folder,prefix+data.name,data)
            o.location=org
            o["地景编号"]=i
            visible(o,bounds[i],bounds[i+1])
        if i:continue
        for sign,door in zip([-1,1],doors):
            ob = link(folder,prefix+door.name,door)
            f = np.arange(0.,137.,.5)
            key(ob,'location',f+1,sign*(3.46*ease(f,4.,136.)+.003),index=0)
            visible(ob,1,931)
        for k in (0,1):
            plug(folder,prefix,k,ice[k],q)
    for sec,org in section:
        o = link(section_group,prefix+sec.name,sec,True)
        o.show_in_front=False
        o.location=org
    for label,x,y,z in [('入口',*A),('出口',*B)]:
        a = np.arange(64)*math.pi/32
        ring = np.column_stack([x+5.65*np.cos(a),np.full_like(a,z),y+6.3*np.sin(a)])
        o = link(section_group,prefix+label+' · 标识环',track_curve(label,ring,.116,22,True),True)
        o['高程 m']=y
    for label,clock,radius in [('触雪',1976.5,1.9),('滑停',2016.,1.4)]:
        pt=np.array([np.interp(clock,q[:,3],col) for col in q[:,[0,2,1]].T])
        a=np.arange(64)*math.pi/32.
        ring=pt+radius*np.column_stack((np.zeros_like(a),np.cos(a),np.sin(a)))
        o=link(section_group,prefix+label+' · 标识环',track_curve(label,ring,.105,22,True),True)
        o['动作帧 F']=clock
        o['高程 m']=float(pt[2])
    overview=collection(sc.collection,prefix+'辅助 · 总览定位环','COLOR_03',True)
    locator=cursor(overview,prefix,cam,1.,'航迹 · 当前位置')
    key(locator,'scale',bounds[:-1],np.repeat(np.array([98.,25.,29.,12.,41.,9440.])[:,None],3,1),constant=True)
    # The arch inspection workspace faces along the wash. Turn its locator
    # towards this observer instead of leaving a nearly edge-on marker.
    facing=math.atan2(gorge().look[1],gorge().look[0])
    key(locator,'rotation_euler',bounds[:-1],[0.,0.,0.,facing,0.,0.],index=2,constant=True)
    section_path(section_group,prefix,q,cam)
    pit=collection(sc.collection,prefix+'辅助 · 坑口起身','COLOR_07',True)
    basin_guides(pit,controls,prefix,q,cam,basin_data)
    curves = collection(helpers,prefix+'01 航迹 · %d 段'%len(STAGES),'COLOR_05',True)
    roles = collection(helpers,prefix+'02 人物尺度与披风','COLOR_01',True)
    speed,mileage,playback = routes(curves,prefix,q,bounds)
    metrics=[('动画估算速度 m/s',speed),('累计距离 m',mileage)]
    if slow:metrics.append(('慢动作播放速度 m/s',playback))
    for label,values in metrics:
        cam[label]=0.
        key(cam,'["'+label+'"]',np.arange(1,len(values)+1),values,jumps=cuts)
    pose(roles,studio,prefix,cam,body,q,cuts,sc.objects[prefix+'冰原与落点'])
    for entry in CUTS:
        start = slow_frame(entry['f']) if slow else entry['f']+1
        sc.timeline_markers.new('%02d %s'%(entry['i'],entry['title']),frame=start)
    markers = [(5,'开门'),(137,'门全开')]
    if slow:markers += [(slow_frame(FIRST),'外景 ¼ 速'),(slow_frame(LAST),'恢复原速')]
    for j,(apex,pad) in enumerate(((1296,1321),(1349,1378),(1424,1462))):
        rise=q[apex*2,1]-q[apex*2,15]
        markers.extend([(apex+1,'第%d跃 · 约 %.0f m'%(j+1,rise)),
                        (pad+1,'第%d落点'%(j+1))])
    for clock,label in [(1976.5,'触雪'),*CLIMB,(4334,'峡谷急转'),(4526,'贴崖掀尘'),
                        (gorge().clock,'穿越石拱'),(4576,'冲向云上')]:
        frame=np.interp(clock,q[:,3],np.arange(len(q))*.5+1)
        markers.append((math.ceil(frame),label))
    for t,label in markers:
        sc.timeline_markers.new('◆ '+label,frame=t)
    for k,trigger in enumerate(TRIGGERS):
        at = np.interp(trigger,q[:,3],np.arange(len(q))*.5+1)
        sc.timeline_markers.new('◆ '+('破出口' if k else '破入口'),frame=math.ceil(at))
    guide=collection(sc.collection,prefix+'辅助 · 峡谷里程','COLOR_04',True)
    blender_atlas.atlas(types.SimpleNamespace(**globals()),guide,prefix,q,cam)
    setup_layers(sc,cam,base,helpers,section_group,overview,studio,curves,pit,guide)
    sc.frame_set(FOCUS if slow else 56)
    say('SCENE',sc.name,'ranges',bounds.tolist(),'objects',len(sc.objects))


def readme():
    doc = bpy.data.texts.new("00 首飞 | 使用说明")
    doc.use_fake_user=True
    doc.from_string(f"""首飞   /   第一人称全景白模   /   峡谷 N · 起身与起飞
────────────────────────────────────────────────
右上角选择「场景」切换版本，旁边的「视图层」切换辅助显示。
工作区和视图层需分别选择。看完辅助视图，切回 01 视点和视图层 01。
在文本编辑器顶栏选择「01 逐段索引」「02 穿山」「03 速度与里程」。
两条时间线使用同一套场景网格。修改网格顶点会同时影响 A、B。

A   原片同步   1–4881    203.578375 秒
B   慢动作轨迹   1–5235    218.343125 秒
帧率 24000/1001。工程第 1 帧对应片段 F0、原文件 F70432。
B 仅放慢外景 F1929–2046。工程第 1930–2401 帧按 ¼ 速推进，
第 2402 帧起恢复原速。镜头在 A 的相邻半帧之间插值，时钟连续。
B 约第 2023 帧入洞、2045 帧出洞、2120 帧触雪、2278 帧滑停。
B 只用于分解动作。F 为片段帧，场景 A 的工程帧为 F + 1。
原速触冰 F1952.15、穿出 F1957.75、触雪 F1976.5、滑停 F2016。
两侧封层分别自 F1952.08、F1957.40 开始破碎。

01   视点工作区  +  视图层 01   /   机位检查
空格播放，方向键左右逐帧，小键盘 0 进出相机。
实体视图展示镜头中央方向，F12 输出完整等距柱状投影。
全景为 7680 × 3840 单目，水平 360°、垂直 180°。
选中相机，在物体属性最下方的自定义属性查看两套帧号、
动画速度与里程。速度来自此版的运动轨迹，并非实拍测量。
相机按半帧采样。换景处设为硬切，累计里程剔除跨场位移。
B 中「动画估算速度」沿用原速，另有「慢动作播放速度」。

02   全程工作区  +  视图层 02   /   航迹和角色
初始为极地段侧视全貌，金环标示眼点，按时间自动隐藏其他地景。
若要检查其它场景，请切到目标帧，选中对应航迹后用
小键盘句号聚焦。中键拖动旋转，Shift + 中键平移。
辅助集合内可用眼睛图标分别隐藏航迹、总览定位环和人物。
每段航迹的物体自定义属性含起止帧与速度。
第 1297、1350、1425 帧为三次跃升顶点，第 1322、1379、1463 帧落地。
三跳高度是按画面投影与动作节奏推演的模型数值。
服装姿态随片中运动变形。草原兽群按掠过时位置静置。

03   剖面工作区  +  视图层 03   /   推荐场景 B 第 2034 帧
剖面沿飞行面切过实际山体。横向层理为示意，坡形来自地形网格。
洞口金环标示中心通道。「05 落点」工作区使用同一视图层，
左侧观察山体和谷地，右侧放大最后一段滑行。B 第 2120 帧进入滑行。
剖面仅显示本次下坠至滑停的路径。金环分别标出洞口、触雪和滑停。
剖面用于观察入射角和净空，已移除前景和破碎封层。
要看封层破碎，请切回 01。场景 B 第 2023 帧、2044 帧可见两次裂散。
04   姿态工作区  +  视图层 04   /   角色形态
与 02、03 共用同一动画网格，视图固定在眼点，可绕角色观察。
服装、手部和披风依照成片角色模型抽样简化。头部为无肖像占位。
A、B 用形态键对照原始采样。需要编辑骨骼时请选择场景 C。
视图层 02、03 在雪面接触时另有向上的顶点投射修正。
视图层 04 单独展示未投射的服装和身体姿态。
06   起身工作区  +  视图层 05   /   贴沿滑停与伸手
左侧剖面显示滑行越过槽底后，身体停在坑壁上部。右侧近看伸手与承重。
从滑停眼点向前约 {pit().reach:.2f} 米就是沿口。滑停处和站立处的雪面相差
{pit().climb:.2f} 米。整条雪槽最深约 {pit().depth:.2f} 米。表面取自地形，雪层分界为示意。
蓝线是眼点，橙线跟随右手中指从 F2058 上探至 F2107。小金环标出
缓气时的胸口、探出的指尖、承重的手掌、越沿的髋部与左膝。
领口按后枕位置让开，保留披风的外肩固定点。
滑停后右脚只蹬一次。右手压稳坑沿后，右脚跟随身体抬起，左膝接过重量。
原片 F     2016 滑停    2047 缓气    2060 伸手    2084 露指    2107 右掌压稳
A 工程帧   2017         2048         2061         2085         2108
B 工程帧   2278         2402         2415         2439         2462
F2047 起，B 工程帧等于 A 工程帧加 354。随后可检查以下 A 工程帧。
2170 右臂支撑    2233 左掌压稳    2246 出腰    2306 左膝承重，抬右膝
2313 右脚落稳    2337 左脚跟进    2346 左脚踏实    2356 站稳
起飞前右膝和右拳支撑，工程帧 3227 后先卸力。左脚支撑到 3232。
所有人物、路线与剖面都在辅助集合中。A/B 的 F12 只渲染主白模。

07   绑定工作区  +  场景 C   /   角色骨骼和动作资产
先切到场景 C，选中「C · 首飞骨架」，Ctrl + Tab 进入姿态模式。
滚轮缩放，选中骨骼按 R 旋转。骨骼数据里可按身体部位切换骨骼集合。
初始为 4881 帧完整动作。在「当前文件」资产库可查看姿态与连续动作缩略图。
单帧姿态以编号开头。分段连续动作用「段」标记，起点均在第 1 帧。
在目标帧双击姿态资产应用，按 I 插帧。建议先复制要修改的动作。
C 的机位参考点为 (0, 0, 1.765)。整段世界位移见 A 的机位动画。
C 采用体表关节采样、骨骼权重和 FK 动作。手指关节由指节网格估计。
披风为五列纵向控制链。C 的骨骼变形与 A、B 的形态键略有差异。
A、B 仅作核对，修改 C 的动作不会自动改写其余场景或成片。
C 的 F12 输出独立角色检查画面。文本「04 角色绑定」列出姿态资产。

08   造型工作区  +  场景 C   /   角色外观与灯光
在材质预览中检查肩颈、脸部投影、披风和胸徽，按 Z 可返回实体模式。
角色以双眼角膜中点为基准，发型、颅后与耳廓按原片可见轮廓补建。
C 的头部大角度转动时会向衣领回收，与浏览器中的角色动作一致。
「C · 正面细节」和「C · 服装细节」为可选机位。选中镜头后
按 Ctrl + 小键盘 0 设置活动相机。「C · 动作检查」随全程平稳构图。
切换独立姿态与分段动作时，可改用「C · 固定全身」避免沿用原片构图。
7 张贴图已打包，包含脸部、鳞纹织物、披风、胸徽和三张高度图。
脸部为静态纹理投影，无表情或口型驱动。颈部和领口有独立权重。

09   峡谷工作区  +  视图层 06   /   河床俯视与高程曲线
A 第 {gorge().first+1}–{gorge().last+1} 帧，B 第 {slow_frame(gorge().first)}–{slow_frame(gorge().last)} 帧。
向前沿谷底转弯，地面投影约 {gorge().horizontal/1000:.2f} 公里。
含最后一次升空，三维航迹长约 {gorge().length/1000:.2f} 公里。
上图显示地势与路线平面投影，标有三处关键帧。下图以水平累计距离
为横轴、海拔为纵轴，两轴均按米制等比例绘制。蓝、橙两色分隔航段。
黑色圆环标示当前机位，在本段开始前和结束后分别停在起点与终点。
本图取样自白模，线条按阅读需要加宽。实际空间轨迹见视图层 02。

10   穿拱工作区  +  视图层 02   /   沿谷道看拱门
A 第 {gorge().clock+1} 帧、B 第 {slow_frame(gorge().clock)} 帧，眼点位于石拱下方。
此帧垂直向上的净高约 {gorge().overhead:.1f} 米。选择「穿越石拱」可单独编辑。
选择 01 视点工作区和 01 视图层可切回角色眼点。

单位为米。世界 +X 向右，+Y 向前，+Z 向上。
本文件自包含，无外链素材、音频或自动运行脚本。
原片对白、字幕、服装表面、细雪和体积效果见最终视频。
""")
    doc.current_line_index=0
    cues = bpy.data.texts.new('01 逐段索引 | 工程帧号')
    cues.use_fake_user=True
    cues.from_string('序号    A 起始帧    B 起始帧    片段与机位动作\n\n'+'\n'.join(
        "%02d       %4d         %4d       %s    %s"%(m['i'],m['f']+1,slow_frame(m['f']),
                                                  m['title'],m['pov']) for m in CUTS))
    cues.current_line_index=0
    notes=bpy.data.texts.new('02 穿山 | 画面与声音')
    notes.use_fake_user=True
    notes.from_string("""穿山与触雪   /   外景 F1929–2046
────────────────────────────────────────────────
F 是原片片段的相对帧号。A、B 两列均为 Blender 时间线帧号。
原片画面去除黑边后为 1920 × 804，左上角为原点。
影点取自画面差分和逐帧核对。碎冰、运动模糊使中心读数有误差。
外景相机在摇摄，画面中的左右方向与角色的左右方向不同。

   F        A        B      画面与声音线索
"""+'\n'.join('%4d     %4d     %4d     %s'%(f,f+1,slow_frame(f),caption) for f,caption in [
        (1929,'切至外景。人影在右上，约 (1779, 80)，斜向左下飞。'),
        (1940,'人影约 (1557, 172)，继续下冲。'),
        (1951,'遮挡前仍可辨认，约 (1179, 315)。'),
        (1952,'人影被山脊遮住，洞内路径不可见。'),
        (1955,'山脊另一侧出现明显雪尘。'),
        (1957,'原声音轨出现短促的高频增强，与碎裂画面相邻。'),
        (1958,'人影在雪尘外重新可辨，约 (930, 402)。'),
        (1965,'人影约 (723, 496)，仍在空中。'),
        (1975,'人影约 (343, 681)，贴近左下坡面。'),
        (1976,'约 (284, 694) 开始擦雪。低频冲击也在此处增强。'),
        (1983,'滑行扬雪。第二次宽频增强已达高点。'),
        (2016,'雪雾遮挡身体。模型在贴近坑沿处滑停。'),
        (2046,'上一镜末帧。空中雪尘继续扩散。'),
        (2047,'切至雪面近景。模型在沿口下方原地缓气。'),
        (2060,'模型右手向上探，手臂仍被雪面遮挡。'),
        (2084,'指尖从雪脊后露出。'),
        (2107,'右手按稳坑沿。'),
        (2169,'右臂支撑，右脚离开原支点。'),
        (2232,'左手在另一侧压稳。'),
        (2245,'腰部逐渐越过坑口。'),
        (2305,'左膝支撑，右膝抬起。'),
        (2312,'右脚踏实，重心移向右腿。'),
        (2336,'抬左脚跟进，前臂自然回摆。'),
        (2345,'左脚踏实，双脚共同支撑。'),
        (2355,'恢复站立。')])+f"""

三维重建的假设
原片足以约束出现顺序、运动方向和遮挡时段。单个远景不能唯一
确定山体纵深、洞内轮廓、人体姿态或绝对速度，声音也不提供深度。
山脊内按出入方向直线贯通。以下为动画米制坐标，顺序为 Blender X、Y、Z。

入口   F1952.15      −21.00      2316.00      371.00
出口   F1957.75      −15.95      2360.00      349.00
触雪   F1976.50      {pit().impact[0]:6.2f}      {pit().impact[1]:7.2f}      {pit().impact[2]:6.2f}
滑停   F2016.00      {pit().stop[0]:6.2f}      {pit().stop[1]:7.2f}      {pit().stop[2]:6.2f}

滑行先经过雪槽最低点，雪面高程 {pit().trough[2]:.2f} 米。上表的滑停点为
稍后贴近沿口时的眼点。其下雪面高程 {pit().base:.2f} 米，站立点雪面高程
{pit().lip:.2f} 米，两处相差 {pit().climb:.2f} 米。缓气、抬臂和露指前的姿态为推演。

每侧冰封在眼点过界前开始碎裂。场景 B 将整个外景连续放慢，
时间线第 1930–2401 帧每过 4 帧前进 1 个原片帧，前后保持原速。
""")
    notes.current_line_index=0
    data=bpy.data.texts.new('03 速度与里程 | %d 段'%len(STAGES))
    data.use_fake_user=True
    data.from_string("""速度与里程   /   两条时间线共用物理时钟
────────────────────────────────────────────────
速度单位为米每秒，长度单位为米。数据为三维动画轨迹的估算值。
按原速时间统计，换景时排除跨场位移。下表均为工程帧并包含终点。
B 外景的实际播放速度见相机属性。各段数值取原速轨迹进行比较。

    A 起止帧        B 起止帧         均速         峰速          段长        动作
"""+'\n'.join('%4d–%4d    %4d–%4d    %10.2f   %10.2f   %11.2f    %s'%(
        m['f']+1,m['e'],slow_frame(m['f']),slow_frame(m['e'])-1,
        m['mean'],m['peak'],m['length'],m['label']) for m in STAGES))
    data.current_line_index=0
    library=bpy.data.texts.new('04 角色绑定 | 动作资产')
    library.use_fake_user=True
    library.from_string('首飞 · 角色姿态库   /   本地定格姿态与连续动作\n\n'
        '上臂、前臂、掌骨、指节和拇指可独立旋转。每手五条指链。\n'
        '完整动作的关键帧沿用场景 A 原速时间线。下列姿态为独立动作。\n\n'
        '编号      原片 F       A/C 工程帧       姿态\n\n'+'\n'.join(
        '%02d       %6g            %6g          %s'%(i+1,f,f+1,label)
        for i,(f,label) in enumerate(blender_rig.LIBRARY))+
        '\n\n连续动作   /   每段从第 1 帧开始\n\n'
        '切换编辑请在动作编辑器选择名称为「段」开头的动作。回到 00 可恢复全程。\n'
        '编号      原片 F           帧数         场景\n\n'+'\n'.join(
        '%02d       %4d — %4d      %4d         %s'%(i+1,a['f'],a['e']-1,a['e']-a['f'],a['label'])
        for i,a in enumerate(STAGES)))
    library.current_line_index=0
    return doc


def interface(doc):
    names = {'Layout':'01 视点','Modeling':'02 全程','Sculpting':'03 剖面','Animation':'04 姿态',
             'Texture Paint':'05 落点','UV Editing':'06 起身','Geometry Nodes':'07 绑定','Shading':'08 造型',
             'Compositing':'09 峡谷','Rendering':'10 穿拱','Scripting':'说明'}
    for name,new in names.items():
        workspace = bpy.data.workspaces.get(name)
        if not workspace:continue
        workspace.object_mode='OBJECT'
        workspace.name=new
        for screen in workspace.screens:
            viewnum=0
            for area in screen.areas:
                if ((name in ('Texture Paint','UV Editing','Rendering') and area.type=='IMAGE_EDITOR')
                    or (name=='Compositing' and area.type=='NODE_EDITOR')):
                    # Keep all frame bars. Only the main editors become
                    # inspection views. F12 can still open its render window.
                    with bpy.context.temp_override(window=bpy.context.window,screen=screen,area=area):
                        area.type='VIEW_3D'
                if name=='Geometry Nodes' and area.type in ('NODE_EDITOR','SPREADSHEET'):
                    with bpy.context.temp_override(window=bpy.context.window,screen=screen,area=area):
                        if area.type=='NODE_EDITOR':
                            area.type='FILE_BROWSER'
                            area.ui_type='ASSETS'
                            assets=area.spaces.active
                            if assets.params:
                                assets.params.asset_library_reference='LOCAL'
                                assets.params.display_size=96
                        else:
                            area.type='DOPESHEET_EDITOR'
                            area.spaces.active.ui_mode='ACTION'
                if area.type=='TEXT_EDITOR':
                    editor=area.spaces.active
                    editor.text=doc
                    editor.show_line_numbers=False
                    editor.show_word_wrap=True
                    editor.top=0
                    editor.font_size=15
                if area.type!='VIEW_3D':continue
                sp=area.spaces.active
                sp.clip_start=.015
                sp.clip_end=32000
                sp.shading.type='SOLID'
                sp.shading.color_type='MATERIAL'
                sp.shading.light='STUDIO'
                sp.shading.show_cavity=True
                sp.shading.cavity_type='SCREEN'
                sp.shading.curvature_ridge_factor=.76
                sp.shading.curvature_valley_factor=.75
                sp.overlay.show_floor=False
                sp.overlay.show_axis_x=False
                sp.overlay.show_axis_y=False
                sp.overlay.show_cursor=False
                sp.overlay.show_extras=False
                sp.overlay.show_relationship_lines=False
                sp.overlay.show_outline_selected=False
                sp.overlay.show_overlays=False
                sp.show_region_tool_header=False
                sp.show_region_toolbar=False
                sp.use_local_camera=False
                view=sp.region_3d
                if name in ('Modeling','Sculpting','Texture Paint','Animation','UV Editing','Geometry Nodes','Shading','Compositing','Rendering'):
                    if name=='Animation':
                        forward=(-.42,-.98,-.11) if viewnum==0 else (.64,.88,-.27)
                        pt,dist=(0,-.54,-.65),3.06
                        sp.clip_end=150.
                        sp.lens=43.
                    elif name=='Compositing':
                        forward=(-.43,.004,-1.)
                        pt,dist=gorge().center,gorge().distance
                        sp.lens=40.
                        sp.clip_start=.5
                        sp.clip_end=16000.
                    elif name=='Rendering':
                        forward=gorge().look
                        pt,dist=gorge().focus,float(np.linalg.norm(forward))
                        sp.lens=23.
                        sp.clip_start=.15
                        sp.clip_end=1850.
                    elif name=='Shading':
                        forward=(-.395,-1.,-.119)
                        pt,dist=(.0,-.055,1.52),1.145
                        sp.lens=55.
                        sp.clip_start=.001
                        sp.clip_end=52.
                        sp.shading.type='MATERIAL'
                        sp.shading.use_scene_lights=True
                        sp.shading.use_scene_world=True
                    elif name=='Geometry Nodes':
                        forward=(.67,-.89,-.18)
                        pt,dist=(0.,-.41,1.11),3.30
                        sp.shading.color_type='TEXTURE'
                        sp.lens=43.
                        sp.clip_start=.001
                        sp.clip_end=40.
                        sp.overlay.show_overlays=True
                        sp.show_region_toolbar=True
                    elif name=='UV Editing':
                        forward=(-1.,.012,-.022) if not viewnum else (-1.,-.18,-.21)
                        pt,dist=(pit().overview,pit().distance) if not viewnum else (pit().detail,2.73)
                        sp.clip_end=96.
                        sp.lens=45.
                    elif name=='Texture Paint':
                        forward=(-1.,.026,-.015)
                        pt,dist=((-9,2415,335),221.) if not viewnum else (pit().landing,pit().landing_distance)
                    elif name=='Sculpting':
                        forward=(-1.,.107,-.036)
                        pt,dist=(-18.5,2338.,364.),74.
                    else:
                        forward=(-1.,.15,-.25)
                        pt,dist=(0,3470,2470),8020.
                    view.view_perspective='PERSP' if name=='Rendering' else 'ORTHO'
                    view.view_location=pt
                    view.view_distance=dist
                    view.view_rotation=(Matrix.Rotation(math.pi/2,3,'Z').to_quaternion()
                        if name=='Compositing' else Vector(forward).to_track_quat('-Z','Y'))
                    viewnum+=1
                else:
                    view.view_location=(0,-4,1.6)
                    view.view_distance=4.
                    view.view_perspective='CAMERA'
                    view.view_camera_zoom=11
    say('WORKSPACES',list(bpy.data.workspaces.keys()))


def main():
    bank=landscape()
    animals=animal_markers()
    bank[1].append((animals,local_origin(animals)))
    sec=ridge(bank)
    doors = (hatch(-1),hatch(1))
    basin=basin_cut()
    body,rig_data = mannequin()
    basin=(*basin,climb_joints(rig_data))
    ice = (ice_parts(0),ice_parts(1))
    sc = bpy.context.scene
    build(sc,False,bank,sec,doors,ice,body,basin)
    extended=bpy.data.scenes.new('B')
    build(extended,True,bank,sec,doors,ice,body,basin)
    host=types.SimpleNamespace(**globals())
    rig_scene,rig,bones=blender_rig.build(host,rig_data)
    del rig_data,bones,body
    polar_data.cache_clear()
    # Blender does not evaluate an inactive scene when saving headlessly.
    # Explicitly cache each scene and each layer at its intended opening frame.
    for target_scene in (extended,sc):
        bpy.context.window.scene=target_scene
        for layer in reversed(tuple(target_scene.view_layers)):
            bpy.context.window.view_layer=layer
            target_scene.frame_set(target_scene.frame_current)
            bpy.context.view_layer.update()
        assert target_scene.camera.location.length > 1
    # Record the exact motion and geometry inputs for offline inspection.
    motion_id=hashlib.sha256(b''.join((ROOT/n).read_bytes() for n in
        ('src/body.hpp','src/v2/hero.hpp','src/v2/climb.hpp','work/path.bin'))).hexdigest()[:16]
    block_id=hashlib.sha256((WORK/'block3.npz').read_bytes()).hexdigest()
    for scene in (sc,extended,rig_scene):
        scene['工程版本']='P'
        scene['动作修订']='坑沿换步与起飞支撑'
        scene['角色动作版本']=motion_id
        if scene!=rig_scene:
            scene['峡谷版本']='N'
            scene['峡谷地形 SHA-256']=block_id
    interface(readme())
    say('TOTAL',len(bpy.data.meshes),'meshes',sum(len(m.polygons) for m in bpy.data.meshes),'unique triangles')
    target = TEMP/DEST.name
    # Never duplicate the large staging file when rebuilding. The installed
    # delivery stays untouched until an explicit --publish.
    if target.exists():
        assert target.parent==TEMP and not target.is_symlink()
        target.unlink()
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    assert target.stat().st_size<145000000
    say('PREPARED',target,target.stat().st_size,'bytes')
    # The default staging mode permits a separate script-disabled validation
    # pass via blender_check.py before atomically installing the result.
    if '--' in sys.argv and '--publish' in sys.argv[sys.argv.index('--')+1:]:
        os.replace(target,DEST)
        say('SAVED',DEST)


if __name__ == '__main__':
    main()

