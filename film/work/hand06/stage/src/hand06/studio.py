"""First Flight 06 – pack the posed hand and three film-shader maps into a portable Blender scene.
Call with isolated bpy from film/work/hand06/stage. 1 BU is 1 m. No linked libraries at runtime.
"""
import bpy,math,sys,os,struct,numpy as np
from pathlib import Path as P
from mathutils import Vector,Quaternion
from rig import Hand,sm
from check_bank import cache
SRC=P('work/hand')/sys.argv[1]
OUT=P('work/studio')
NAME='FirstFlight_06_Hand'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='初次飞行 06 · 手部动作'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.
scene.unit_settings.length_unit='MILLIMETERS'
scene.frame_start=1;scene.frame_end=144
scene.render.fps=24;scene.render.fps_base=1.
def collection(name):
    out=bpy.data.collections.new(name);scene.collection.children.link(out);return out
def add(name,data,collection):
    ob=bpy.data.objects.new(name,data);collection.objects.link(ob);return ob
controls=collection('00   动作控制')
surface=collection('01   手部与护腕   R')
mirrored=collection('02   左手镜像   L  · 同步控制')
lights=collection('03   影棚')
cameras=collection('04   视角')
ctrl=add('00   握拳与张指   •   Controls',None,controls)
ctrl.empty_display_size=.023
ctrl.empty_display_type='CIRCLE'
ctrl.show_in_front=False
ctrl.location=(.188,0,.034)
ctrl.hide_render=True
for label,value,description in [('Grip',.13,'握拳程度。关闭 Playback 后拖动 0–1。'),('Splay',.54,'张指宽度。握紧时指缝会自然合拢。'),('Cue',.065,'演示动作曲线。可在曲线编辑器修改节奏。')]:
    ctrl[label]=value;ctrl.id_properties_ui(label).update(min=0.,max=1.,description=description)
ctrl['Playback']=True;ctrl.id_properties_ui('Playback').update(description='开启动画演示。关掉后用 Grip 调整姿势。')
for frame,val in [(1,.06),(13,.018),(27,.24),(41,.57),(55,.911),(65,1.),(86,1.),(97,.835),(113,.46),(132,.05),(144,.06)]:
    ctrl['Cue']=val;ctrl.keyframe_insert(data_path='["Cue"]',frame=frame,group='握拳演示')
for f,title in [(1,'观察手背'),(13,'张掌'),(39,'半握'),(65,'握紧'),(86,'松手'),(132,'复位')]:scene.timeline_markers.new(title,frame=f)
def drive(socket,prop,expr,splay=False):
    curve=socket.driver_add(prop);d=curve.driver;d.type='SCRIPTED'
    for short,label in [('g','Grip'),('a','Cue'),('p','Playback')]+([('s','Splay')] if splay else []):
        var=d.variables.new();var.name=short;var.type='SINGLE_PROP'
        var.targets[0].id=ctrl;var.targets[0].data_path='["'+label+'"]'
    d.expression=expr
factor='(g+(a-g)*p)'
def make_mesh(name,v,faces,uv,material):
    data=bpy.data.meshes.new(name)
    faces=faces[:,::-1]
    data.from_pydata(v.tolist(),[],faces.tolist())
    data.update()
    if data.validate(verbose=False):raise ValueError(name+' invalid mesh')
    for f in data.polygons:f.use_smooth=True
    layer=data.uv_layers.new(name='HandUV' if len(faces[0])==4 else 'CuffUV')
    layer.data.foreach_set('uv',np.ascontiguousarray(uv[:,::-1].reshape(-1),'f'))
    ob=add(name,data,surface)
    ob.data.materials.append(material)
    return ob
def shader(name):
    m=bpy.data.materials.new(name);m.use_nodes=True
    tree=m.node_tree;tree.nodes.clear()
    def node(kind,x,y,label=''):
        n=tree.nodes.new('ShaderNode'+kind);n.location=x,y;n.label=label;return n
    def route(a,i,b,j):tree.links.new(a.outputs[i],b.inputs[j])
    out=node('OutputMaterial',680,200);principled=node('BsdfPrincipled',315,200)
    route(principled,0,out,0)
    return m,node,route,principled
def skin_shader():
    m,node,link,p=shader('皮肤   |   Pigment · nail bed · folds')
    m.diffuse_color=(.493,.237,.161,1.)
    def texture(stem,y,label,scalar=False):
        n=node('TexImage',-1040,y,label);n.width=240
        img=bpy.data.images.load(str((SRC/(stem+'.png')).resolve()))
        img.name='06   '+stem
        if scalar:img.colorspace_settings.name='Non-Color'
        img.pack();img.filepath='//'+stem+'.png'
        n.image=img;n.interpolation='Linear';n.extension='EXTEND'
        return n
    open0=texture('Pigment',470,'自然肤色   ·   4096')
    closed=texture('Flexion',125,'屈指受力   ·   4096')
    spec=texture('Surface',-224,'R 粗糙度   G 微浮雕   B 指甲',True)
    use=node('MixRGB',-560,362,'按握拳程度混合')
    drive(use.inputs[0],'default_value',factor)
    link(open0,0,use,1);link(closed,0,use,2);link(use,0,p,'Base Color')
    split=node('SeparateColor',-570,-118,'皮肤通道');link(spec,0,split,0)
    link(split,0,p,'Roughness')
    height=node('Bump',-125,-140,'角质与掌纹')
    height.inputs['Strength'].default_value=.71;height.inputs['Distance'].default_value=.000151
    link(split,1,height,'Height')
    link(height,0,p,'Normal')
    scatter=node('MapRange',-90,149,'指甲减少漫射')
    scatter.inputs[3].default_value=.359;scatter.inputs[4].default_value=.156
    link(split,2,scatter,0);link(scatter,0,p,'Subsurface Weight')
    p.inputs['IOR'].default_value=1.42
    p.inputs['Specular IOR Level'].default_value=.407
    p.inputs['Subsurface Radius'].default_value=(1.,.44,.225)
    p.inputs['Subsurface Scale'].default_value=.00179
    if 'Subsurface IOR' in p.inputs:p.inputs['Subsurface IOR'].default_value=1.39
    p.inputs['Sheen Weight'].default_value=.032
    p.inputs['Sheen Roughness'].default_value=.56
    nail=node('Math',-280,-394,'甲面反光');nail.operation='MULTIPLY';nail.inputs[1].default_value=.215
    link(split,2,nail,0);link(nail,0,p,'Coat Weight')
    p.inputs['Coat Roughness'].default_value=.271
    return m
def fabric_shader():
    m,node,link,p=shader('护腕   |   Ribbed navy weave')
    m.diffuse_color=(.015,.032,.053,1)
    p.inputs['Base Color'].default_value=(.0052,.0147,.0235,1.)
    p.inputs['Metallic'].default_value=.29
    p.inputs['Roughness'].default_value=.328
    p.inputs['Coat Weight'].default_value=.229
    p.inputs['Coat Roughness'].default_value=.308
    tex=node('TexCoord',-1100,32)
    scale=node('VectorMath',-882,32);scale.operation='MULTIPLY';scale.inputs[1].default_value=(183,240,1);link(tex,'UV',scale,0)
    ring=node('TexVoronoi',-627,32);ring.inputs['Scale'].default_value=1.;ring.inputs['Randomness'].default_value=.03
    link(scale,0,ring,'Vector')
    exp=node('Math',-368,115);exp.operation='MULTIPLY';exp.inputs[1].default_value=8.3;link(ring,0,exp,0)
    weave=node('Math',-165,56);weave.operation='SINE';link(exp,0,weave,0)
    bump=node('Bump',51,36)
    link(weave,0,bump,'Height');link(bump,0,p,'Normal')
    bump.inputs['Strength'].default_value=.235;bump.inputs['Distance'].default_value=.000096
    return m
def right_hand():
    h=Hand()
    n,m,k,t,rest,banks,thumb=cache(SRC)
    assert np.allclose(rest,h.rest) and (t==h.t2).all()
    quads=h.q2
    uv=np.load(SRC/'uv.npy')
    assert tuple(uv.shape)==(len(quads),4,2)
    z=banks[:,:,:,2]
    join=sm(.029,-.003,z);under=sm(-.006,-.031,z)
    scale=1.-(.083*join+.154*under)*join
    banks[:,:,:,:2]*=scale[...,None]
    pos=banks[:,:,:,:3]*np.array([1.,-1.,1.],dtype='f')
    hand=make_mesh('右手   •   Hand.R',pos[0,0],quads,uv,skin_shader())
    hand['Attribution']='Blender Studio • Human Base Meshes 1.4.1 • Hand - Realistic • Dan Ulrich • CC0'
    hand['Topology']='13,194 vertices / 13,192 quads • 1 BU = 1 m'
    hand['Model']='FirstFlight 06 • original pose deformation and material • not an actor scan'
    for name,data in [('Nail',h.nail),('Warmth',h.warm),('Crease',h.fold),('Thumb',h.thumb)]:
        layer=hand.data.attributes.new(name,'FLOAT','POINT');layer.data.foreach_set('value',np.asarray(data,'f'))
    for j,name in enumerate(('Index','Middle','Ring','Little','Thumb')):
        group=hand.vertex_groups.new(name=name)
        group.add(np.flatnonzero(h.digit2==j).tolist(),1.,'REPLACE')
    group=hand.vertex_groups.new(name='Wrist');group.add(np.flatnonzero(rest[:,2]<9.).tolist(),1.,'REPLACE')
    from fibres import filaments
    strands,indices=filaments(h,pos)
    velvet,_,_,fuzz=shader('细绒毛   |   Vellus')
    velvet.diffuse_color=(.12,.058,.029,1.)
    fuzz.inputs['Base Color'].default_value=(.105,.05,.029,1.)
    fuzz.inputs['Roughness'].default_value=.542
    fuzz.inputs['Sheen Weight'].default_value=.186
    hair=make_mesh('手背短绒   •   optional',strands[0,0],indices,np.zeros((*indices.shape,2)),velvet)
    hair.shape_key_add(name='Basis',from_mix=False)
    hand.shape_key_add(name='Basis',from_mix=False)
    for spread in range(2):
        for i in range(k+1):
            if not (i or spread):continue
            key=hand.shape_key_add(name=('Fan' if spread else 'Curl')+f' · {i:02d}',from_mix=False)
            key.data.foreach_set('co',np.ascontiguousarray(pos[spread,i].ravel(),'f'))
            weight='s' if spread else '(1-s)'
            equation=f'max(0,1-abs({factor}*{k}-{i}))*{weight}'
            drive(key,'value',equation,True)
            strandkey=hair.shape_key_add(name=key.name,from_mix=False)
            strandkey.data.foreach_set('co',np.ascontiguousarray(strands[spread,i].ravel(),'f'))
            drive(strandkey,'value',equation,True)
    sub=hand.modifiers.new('特写平滑   •   关闭后检查原始四边面','SUBSURF')
    sub.levels=1;sub.render_levels=1;sub.uv_smooth='PRESERVE_BOUNDARIES'
    sub.show_only_control_edges=True
    return hand
def forearm():
    cachefile=OUT/'sleeve.bin'
    n,m=map(int,np.fromfile(cachefile,'<u4',2))
    tri=np.fromfile(cachefile,'<u4',3*m,offset=8).reshape(-1,3)
    data=np.fromfile(cachefile,'<f4',10*n,offset=8+12*m).reshape(-1,10)
    uv=data[:,6:8]*[1.,1./.306]
    # The renderer duplicates the UV seam. Sew the two positions in the studio mesh.
    assert n%77==0
    keep=np.arange(n)%77!=76
    order=np.arange(n);remap=order//77*76+order%77%76
    assert np.max(np.abs(data[::77,:3]-data[76::77,:3]))<1.e-5
    positions=data[keep,:3]*[1.,-1.,1.]
    # On the inspection model seat the rolled lip against a neutral wrist.
    positions[:,:2]*=(1.-.112*sm(-.034,-.001,positions[:,2]))[:,None]
    arm=make_mesh('护腕   •   Sleeve.R',positions,remap[tri],uv[tri],fabric_shader())
    return arm
def look(eye,aim,roll=0.):
    q=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y')
    return (q@Quaternion((0,0,1),math.radians(roll))).to_euler()
def camera(name,eye,aim,roll,lens):
    data=bpy.data.cameras.new(name);ob=add(name,data,cameras)
    ob.location=eye;ob.rotation_euler=look(eye,aim,roll)
    data.lens=lens;data.clip_start=.01;data.clip_end=10.
    data.dof.use_dof=False
    data.dof.focus_distance=(Vector(aim)-Vector(eye)).length
    data.dof.aperture_fstop=7.1
    return ob
def light(name,pos,watts,size,color,sy=0.):
    source=bpy.data.lights.new(name,'AREA')
    o=add(name,source,lights)
    o.location=pos;o.rotation_euler=look(pos,(0.,0.,.056))
    source.shape='RECTANGLE' if sy else 'DISK';source.size=size
    if sy:source.size_y=sy
    source.energy=watts;source.color=color
    return o
def studio():
    main=camera('01   手背',(-.268,-.619,.285),(0.,0.,.054),-38.,73.)
    camera('02   掌心',(.139,.679,.225),(-.005,.012,.066),30.,66.)
    camera('03   拳峰',(.222,-.483,.42),(0.,.008,.041),-48.,89.)
    camera('04   虎口',(-.627,-.22,.18),(-.006,.02,.072),-25.,62.)
    camera('05   正面',(-.043,-.088,.719),(-.006,.015,.08),-4.,125.)
    scene.camera=main
    w=bpy.data.worlds.new('阴天漫射');scene.world=w;w.use_nodes=True
    w.node_tree.nodes['Background'].inputs['Color'].default_value=(.622,.765,1.,1.)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value=.131
    light('天光   •   Soft key',(-.382,-.136,.298),2.974,.226,(1.,.917,.842),.361)
    light('冰面   •   Bounce',(.343,-.248,-.018),.739,.365,(.59,.783,1.))
    light('侧逆光   •   Ice rim',(.249,.281,.336),3.346,.153,(.768,.873,1.),.345)
    light('窄反光   •   Edge',(-.299,.272,.087),.914,.153,(1.,.805,.654),.32)
    # An unlit studio sweep, identical across camera cuts. Only camera rays
    # see the gradient, illumination and reflections sample the world above.
    tree=w.node_tree
    n=tree.nodes
    def new(kind,x,y):
        a=n.new('ShaderNode'+kind);a.location=x,y;return a
    def link(a,x,b,y):tree.links.new(a.outputs[x],b.inputs[y])
    camera_ray=new('LightPath',220,130);mix=new('MixShader',570,-7)
    bg=n['Background'];bg.location=(197,-240)
    other=new('Background',210,-404);other.inputs['Strength'].default_value=.84
    tex=new('TexCoord',-668,-438)
    dst=new('VectorMath',-424,-442);dst.operation='DISTANCE';dst.inputs[1].default_value=(.41,.62,0.)
    ramp=new('ValToRGB',-129,-453);ramp.color_ramp.elements[0].color=(.075,.114,.153,1.)
    ramp.color_ramp.elements[1].color=(.006,.011,.021,1.);ramp.color_ramp.elements[1].position=.857
    link(tex,'Window',dst,0);link(dst,'Value',ramp,0);link(ramp,0,other,0)
    link(camera_ray,'Is Camera Ray',mix,0);link(bg,0,mix,1);link(other,0,mix,2)
    out=n['World Output'];out.location=(820,-24);link(mix,0,out,0)
def mark():
    text=bpy.data.texts.new('先读这里  ·  Readme')
    text.write("""初次飞行 06    /    手部模型

快速预览
时间轴 1–144 帧是独立的开合演示。第 13 帧张掌，第 39 帧半握，第 65 帧握紧。
在 00 动作控制 中选中 Controls。物体属性中取消 Playback，再拖动 Grip 握拳，Splay 控制张指。
01 是右手与单独的护腕。02 是同步镜像，默认关闭。摄像机 01–05 可检查手背、掌心、拳峰、虎口与正面。
按小键盘 0 进入相机。F12 可查看包含皮肤透射、甲床和护腕材质的完整渲染。

资产说明
1 Blender 单位对应 1 米。右手为闭合四边面，13,194 顶点，13,192 个面。
由 2 组各 25 个同拓扑姿态与内置驱动器插值，全部贴图已嵌入，不需要外部扩展或 Python 脚本。
膝蹲时的拇指延迟、压雪接触、两臂的旋转由影片的场景求解器计算。这个文件专注于独立手模的握拳和张指。
参考了用户提供的影片动作和比例。属于三维重建与造型推断，未经演员扫描，无片方生产资产。

基础拓扑来源
Blender Studio, Human Base Meshes v1.4.1, Hand - Realistic by Dan Ulrich (CC0)
https://download.blender.org/demo/asset-bundles/human-base-meshes/
本项目重新制作了手型、曲线、姿势修正、皮肤材质和护腕。
""")
hand=right_hand()
arm=forearm()
inst=add('左手   •   镜像实例',None,mirrored)
inst.instance_type='COLLECTION';inst.instance_collection=surface
inst.location=(-.221,0,0);inst.scale=(-1.,1.,1.)
mirrored.hide_render=True;mirrored.hide_viewport=True
studio();mark()
scene.render.engine='CYCLES';scene.cycles.samples=112;scene.cycles.use_denoising=True;scene.cycles.max_bounces=6
scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=3
scene.render.resolution_x=1920;scene.render.resolution_y=1280;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.filepath='//FirstFlight_Hand_'
scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
try:scene.view_settings.look='AgX - Medium High Contrast'
except Exception:pass
scene.frame_set(1)
bpy.context.view_layer.objects.active=ctrl
ctrl.select_set(True)
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            a=area.spaces.active
            a.region_3d.view_perspective='CAMERA'
            a.region_3d.view_camera_zoom=9.
            a.region_3d.view_location=(0,0,.048)
            a.region_3d.view_distance=.342
            a.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            a.overlay.show_overlays=False
            a.shading.type='SOLID'
            a.shading.color_type='MATERIAL';a.shading.show_cavity=True;a.shading.cavity_type='WORLD'
            a.clip_start=.002;a.clip_end=10.
        if area.type=='PROPERTIES':
            try:area.spaces.active.context='OBJECT'
            except Exception:pass
bpy.context.view_layer.update()
file=(OUT/(NAME+'.blend')).resolve()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
print('SAVED',file,file.stat().st_size,'packed',sum(bool(i.packed_file)for i in bpy.data.images))
