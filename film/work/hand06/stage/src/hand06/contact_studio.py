"""An inspectable, self-contained Blender take of the actual 06 contact solve.
All points come from the same world-space renderer as the headset master.
"""
from pathlib import Path as P
import sys,os,bpy,math,numpy as np
from mathutils import Vector,Quaternion
from scipy.ndimage import gaussian_filter1d
from rig import Hand
from fibres import filaments
from scipy.spatial import ConvexHull
root=P('work/studio');cache=root/'load'
file=root/'FirstFlight_06_Contact.blend'
bpy.ops.wm.open_mainfile(filepath=str((root/'FirstFlight_06_Hand.blend').resolve()),load_ui=False)
s=bpy.context.scene
n=13194;m=145*77
frames=np.arange(2982.,3078.,.5)
clip=np.memmap(cache/'motion.f32','<f4',mode='r',shape=(192,n+m+2,3))
keys=np.loadtxt(cache/'keys.tsv');assert np.array_equal(keys[:,0],frames)
ctrl=next(o for o in s.objects if 'Grip'in o)
hand=next(o for o in s.objects if o.name.startswith('右手'))
hair=next(o for o in s.objects if o.name.startswith('手背短绒'))
sleeve=next(o for o in s.objects if o.name.startswith('护腕'))
cuffmat=sleeve.data.materials[0]
for c in list(s.collection.children):
    if c.name.startswith(('03','04','02')):
        for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(c)
    elif c.name.startswith('01'):surface=c
bpy.data.objects.remove(sleeve,do_unlink=True)
for text in list(bpy.data.texts):bpy.data.texts.remove(text)
s.timeline_markers.clear()
s.name='初次飞行 06   /   右拳落雪'
s.frame_start=2982;s.frame_end=3077;s.render.fps=24;s.render.fps_base=1.001
ctrl.animation_data_clear();ctrl.hide_viewport=True
ctrl['Playback']=True;ctrl.name='00   屈曲色泽   •   Film'
for f,g in keys:
    ctrl['Cue']=float(g);ctrl.keyframe_insert(data_path='["Cue"]',frame=f,group='皮肤压力')
def addgroup(name):
    o=bpy.data.collections.new(name);s.collection.children.link(o);return o
lights=addgroup('03   冰面光照');cameras=addgroup('04   观察机位');ground=addgroup('02   接触表面')
def add(name,mesh,group):
    o=bpy.data.objects.new(name,mesh);group.objects.link(o);return o
def mesh(name,v,f,m,g,smooth=True):
    b=bpy.data.meshes.new(name);b.from_pydata(v.tolist(),[],f.tolist());b.update()
    if b.validate(verbose=False):raise ValueError(name)
    if smooth:b.polygons.foreach_set('use_smooth',np.ones(len(f),np.bool_))
    o=add(name,b,g);o.data.materials.append(m)
    return o
def performance(o,poses):
    assert poses.shape[1:]==(len(o.data.vertices),3)
    if o.data.shape_keys:o.shape_key_clear()
    o.data.vertices.foreach_set('co',np.ascontiguousarray(poses[0].ravel(),'f'));o.data.update()
    base=o.shape_key_add(name='F2982',from_mix=False)
    keys=o.data.shape_keys;keys.use_relative=False
    base.interpolation='KEY_LINEAR'
    for i,(f,pose)in enumerate(zip(frames[1:],poses[1:]),1):
        k=o.shape_key_add(name='F'+('%g'%f),from_mix=False)
        k.interpolation='KEY_LINEAR'
        k.data.foreach_set('co',np.ascontiguousarray(pose.ravel(),'f'))
        assert abs(k.frame-i*10)<.01,k.frame
    keys.eval_time=0;keys.keyframe_insert(data_path='eval_time',frame=2982)
    keys.eval_time=1910;keys.keyframe_insert(data_path='eval_time',frame=3077.5)
    for layer in keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for k in curve.keyframe_points:k.interpolation='LINEAR'
    o['Clip']='F2982–3077.5 / 48000÷1001 Hz / 1 BU = 1 m';o['Samples']=192
    print(o.name,len(poses),'poses',poses.shape[1],flush=True)
performance(hand,clip[:,:n])
for sub in hand.modifiers:
    if sub.type=='SUBSURF':
        sub.show_viewport=False;sub.show_render=True;sub.render_levels=1
hand.name='右手   •   Contact.R'
raw=clip[:,n:-2];assert np.max(np.abs(raw[:,::77]-raw[:,76::77]))<1.e-5
uv=np.fromfile(cache/'cuff.tex','<f4').reshape(-1,2)
grid=np.arange(m).reshape(-1,77)
ids=np.stack([grid[:-1,:-1],grid[1:,:-1],grid[1:,1:],grid[:-1,1:]],axis=-1).reshape(-1,4)
faces=(ids//77)*76+ids%77%76
poses=raw[:,np.arange(m)%77!=76]
cuff=mesh('护腕与前臂   •   Cuff',poses[0],faces,cuffmat,surface)
tex=cuff.data.uv_layers.new(name='CuffUV')
tex.data.foreach_set('uv',np.ascontiguousarray(uv[ids].ravel(),'f'))
performance(cuff,poses)
strands,faces=filaments(Hand(),clip[None,:,:n])
assert len(faces)==len(hair.data.polygons)
performance(hair,strands[0])
hair.hide_set(True)
def snowmat():
    b=bpy.data.materials.new('冰雪   •   Ice crust');b.use_nodes=True
    b.diffuse_color=(.50,.65,.72,1.)
    t=b.node_tree
    BS=t.nodes.get('Principled BSDF');BS.location=(480,120)
    t.nodes.get('Material Output').location=(800,120)
    def node(kind,x,y):
        a=t.nodes.new('ShaderNode'+kind);a.location=(x,y);return a
    link=lambda l,i,r,j:t.links.new(l.outputs[i],r.inputs[j])
    co=node('TexCoord',-1400,200)
    def noise(size,y,detail):
        a=node('TexNoise',-1110,y)
        a.inputs['Scale'].default_value=size;a.inputs['Detail'].default_value=detail
        a.inputs['Roughness'].default_value=.68;link(co,'Object',a,'Vector')
        return a
    plain=noise(27.,460,5.);grain=noise(285.,48,4.);crystal=noise(1381.,-360,1.5)
    mix=node('MixRGB',-850,300);mix.inputs[0].default_value=.32
    link(plain,'Fac',mix,1);link(grain,'Fac',mix,2)
    ramp=node('ValToRGB',-573,310)
    r=ramp.color_ramp;r.elements[0].position=.285;r.elements[0].color=(.034,.066,.087,1.)
    r.elements[1].position=.634;r.elements[1].color=(.78,.862,.868,1.)
    r.elements.new(.425).color=(.324,.441,.487,1.)
    r.elements.new(.507).color=(.579,.712,.767,1.)
    link(mix,0,ramp,0);link(ramp,0,BS,'Base Color')
    previous=None
    for j,(a,strength,dist)in enumerate([(plain,.43,.0019),(grain,.51,.00104),(crystal,.45,.000228)]):
        bump=node('Bump',-523+j*262,-216)
        bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=dist;link(a,'Fac',bump,'Height')
        if previous:link(previous,'Normal',bump,'Normal')
        previous=bump
    link(previous,'Normal',BS,'Normal')
    link(crystal,'Fac',BS,'Roughness');BS.inputs['Subsurface Weight'].default_value=.115
    BS.inputs['Subsurface Radius'].default_value=(.55,.84,1.)
    BS.inputs['Subsurface Scale'].default_value=.0031
    return b
def surface_ice():
    v=np.memmap('work/orig0.vtx','<f4',mode='r').reshape(-1,10)
    p=v[(v[:,8]==1)&(abs(v[:,0]-.23)<1.2)&(v[:,2]>2528.37)&(v[:,2]<2530.56),:3].copy()
    p-=np.array([.23,280,2529.074],'f')
    p=p[:,[0,2,1]]
    X,Y=np.unique(p[:,0]),np.unique(p[:,1]);n=len(X)
    assert np.array_equal(p[:,0],np.tile(X,len(Y))) and np.array_equal(p[:,1],np.repeat(Y,n))
    g=np.arange(len(p)).reshape(-1,n)[:-1,:-1].ravel()
    tri=np.vstack([np.column_stack([g,g+1,g+n]),np.column_stack([g+1,g+n+1,g+n])])
    obj=mesh('冰雪表面   •   Film terrain',p,tri,snowmat(),ground)
    obj['Model']='Source triangles around the right-knuckle contact. Central elevations are unmodified.'
    obj['Origin']=(.23,280,2529.074)
    obj['Contact']='F3026 • 0.087 mm'
    return p
ice=surface_ice()
from ice_set import dressing
dressing(ice,ground,mesh)
def aim(c,point):
    c.rotation_euler=(Vector(point)-c.location).to_track_quat('-Z','Y').to_euler()
def area(name,eye,watts,size,tint,sy=0):
    data=bpy.data.lights.new(name,'AREA');o=add(name,data,lights)
    o.location=eye;aim(o,(-.026,.01,.095))
    data.shape='RECTANGLE' if sy else 'DISK';data.size=size
    if sy:data.size_y=sy
    data.energy=watts;data.color=tint
    return o
world=bpy.data.worlds.new('低空天光');s.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.642,.758,.879,1.)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.228
area('日光   •   Through cloud',(-.69,.48,.442),11.4,.33,(1.,.985,.921))
area('天光   •   Overcast',(.358,-.221,.725),2.35,.582,(.582,.765,1.))
area('反光   •   Cuff edge',(.469,.319,.24),.646,.08,(.475,.757,1.),.58)
area('近冰漫反射',(-.27,-.44,.171),.54,.435,(.405,.702,1.))
def camera(name):
    data=bpy.data.cameras.new(name);c=add(name,data,cameras)
    data.clip_start=.005;data.clip_end=12.;data.lens=83.
    data.dof.use_dof=True;data.dof.aperture_fstop=19.
    data.dof.aperture_blades=9
    return c
def position(c,u,v,frame):
    c.location=u;aim(c,v)
    c.data.dof.focus_distance=(Vector(v)-c.location).length
    if frame is not None:
        for prop in ('location','rotation_euler'):c.keyframe_insert(data_path=prop,frame=frame)
        c.data.keyframe_insert(data_path='dof.focus_distance',frame=frame)
def cameras_for_take():
    lo,hi=clip[:,:n].min(1),clip[:,:n].max(1)
    center=gaussian_filter1d((hi+lo)*.5,5,axis=0,mode='nearest')
    side=camera('01   侧视   •   拳峰与拇指')
    look=camera('02   眼位   •   局部观察')
    low=camera('03   低机位   •   贴雪位置')
    high=camera('04   俯视   •   手腕轴线')
    side.data.lens=88.;low.data.lens=73.;look.data.lens=76.;high.data.lens=46.
    look.data.dof.use_dof=False;high.data.dof.use_dof=False
    side.data.dof.aperture_fstop=12.7;low.data.dof.aperture_fstop=21.
    for i in list(range(0,191,2))+[191]:
        f=frames[i];target=center[i].copy();target[2]-=.007
        target[0]=target[0]*.64-.011;target[1]=target[1]*.31
        u=min(1.,max(0.,(3026-f)/23))
        u=u*u*(3-2*u)
        dolly=1.+u*.281
        position(side,target+np.array([.431,-.507,.131])*dolly,target,f)
        position(look,clip[i,-2],center[i],f)
        position(high,center[i]+[-.192,.299,.467],center[i],f)
        position(low,center[i]+np.array([-.276,-.457,.012])*dolly,center[i],f)
    s.camera=side
cameras_for_take()
s.render.resolution_x=1920;s.render.resolution_y=1280;s.render.resolution_percentage=100
s.view_settings.exposure=-.37
s.render.filepath='//FirstFlight_Contact_';s.cycles.samples=72
s.cycles.max_bounces=5;s.cycles.use_denoising=True;s.render.use_persistent_data=True
for f,name in [(2982,'准备'),(3013,'收指'),(3026,'拳峰触雪'),(3036,'拇指内收'),(3043,'扣合'),(3050,'承重')]:s.timeline_markers.new(name,frame=f)
s.frame_set(3026);bpy.context.view_layer.update()
for o in list(s.objects):o.select_set(False)
hand.select_set(True);bpy.context.view_layer.objects.active=hand
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;u=v.region_3d;v.clip_start=.001;v.clip_end=15.
            u.view_perspective='CAMERA';u.view_rotation=s.camera.rotation_euler.to_quaternion()
            u.view_location=(-.031,.006,.065);u.view_distance=.334;u.view_camera_zoom=8
            v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True
note=bpy.data.texts.new('00   触雪动作说明')
note.write("""初次飞行 06    /    右拳落雪

此场景截取 8K 影片第 2982 至 3077 帧的右手与护腕。按空格播放，拖动时间线或跳至标记点。
镜头 01 侧视，02 从第一视角观察手背，03 低角度观察拳峰，04 俯看轴线。
第 3026 帧右拳触雪，第 3043 帧完成拇指扣合。轨迹已经烘焙到绝对形态键，可逐帧编辑。
场景按 24000/1001 播放。每半帧保留一次高帧率采样，包含腕部转动和地面接触，1 BU 等于 1 米。
视口显示影片控制网格。Cycles 渲染额外细分一级并加入短绒毛。雪面为影片中接触点附近的一小片三角网格。
灯光、雪粒与观察相机专为检查动作而设。未包含身体、披风及电影音轨。
如需调节握拳和张指幅度，请使用独立的 FirstFlight_06_Hand.blend。
基础网格来自 Blender Studio 的 Human Base Meshes，Hand - Realistic 由 Dan Ulrich 制作，CC0。
""")
bpy.context.preferences.filepaths.save_version=0
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(file.resolve()),compress=True)
print('Saved',file,file.stat().st_size,flush=True)
