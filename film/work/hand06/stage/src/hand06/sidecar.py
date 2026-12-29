"""Recreate the comparison lighting and physical macro lens as an optional,
editable Blender shot. Link the original take by relative path, no copies of
the skin, no executable text blocks, no external texture or film references."""
import sys,os,bpy,json,numpy as np,hashlib
from pathlib import Path as P
from mathutils import Matrix
from cue import camera_path
from touch_fit import target,basis,distance
src=P('work/sidecar');src.mkdir(exist_ok=True)
live=P('../../../delivery/06_手部重制').resolve()
asset='FirstFlight_06_Contact.blend'
shot='FirstFlight_06_SideCamera.blend'
qa=P('work/qa/sidecamera.json')
def digest(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def close():
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
def place(obj,cam,pars):
    az,el,roll,scale,x,y=pars
    mat=basis(az,el,roll)
    obj.location=target+distance*mat[:,2]
    obj.rotation_euler=Matrix(mat.tolist()).to_euler()
    cam.lens=scale*distance*36/560.
    cam.shift_x=.5-x/560.;cam.shift_y=(y-268)/560.
    cam.dof.focus_distance=distance+.010
def make():
    import macro as m
    s=m.s;obj=m.obj;cam=m.cam;r=m.r
    staged=src/asset
    if not staged.exists():staged.symlink_to(live/asset)
    assert staged.samefile(live/asset) and digest(staged)==digest(m.rigpath)
    # Link only the actor, contact surface and compact colour controller.
    # The rear slope, close stones, all lighting and cameras remain local.
    original=[v for v in s.objects if v.type in ('MESH','CURVE','EMPTY','CURVES') and not v.name.startswith(('近景后方积雪','冰渣与碎石','远处积雪'))]
    dest={o.name:o.users_collection[0]for o in original}
    assert all(any(n.startswith(key)for n in dest)for key in ('右手','护腕','冰雪表面'))
    with bpy.data.libraries.load(str(live/asset),link=True,relative=False)as (available,linked):
        assert set(dest)<=set(available.objects)
        linked.objects=list(dest)
    for o in original:bpy.data.objects.remove(o,do_unlink=True)
    for o in linked.objects:
        assert o and o.library and not o.is_missing,o
        dest[o.name].objects.link(o)
    for o in list(s.objects):
        if not o.library and o.name.startswith('远处积雪'):bpy.data.objects.remove(o,do_unlink=True)
    close()
    assert len(bpy.data.libraries)==1
    bpy.data.libraries[0].filepath='//'+asset
    obj.name='05   侧面跟拍   •   触雪慢放';cam.name='05   微距镜头'
    s.name='初次飞行 06   /   触雪跟拍'
    for idx,pars in enumerate(m.cams):
        f=2982+idx*.5
        place(obj,cam,pars)
        for o,props in [(obj,['location','rotation_euler']),(cam,['lens','shift_x','shift_y'])]:
            for prop in props:o.keyframe_insert(data_path=prop,frame=f)
    for o in [obj,cam]:
        for lay in o.animation_data.action.layers:
            for st in lay.strips:
                for bag in st.channelbags:
                    for fc in bag.fcurves:
                        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    s.camera=obj;s.frame_set(3026);bpy.context.view_layer.update()
    for v in s.objects:v.select_set(False)
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    r.resolution_x=980;r.resolution_y=938;r.resolution_percentage=100;r.filepath='//SideCamera_';r.threads_mode='AUTO'
    s.cycles.samples=22
    for scr in bpy.data.screens:
        for a in scr.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active;u=v.region_3d;v.clip_start=.001;v.clip_end=15.
                u.view_perspective='CAMERA';u.view_rotation=obj.rotation_euler.to_quaternion()
                u.view_location=(-.031,.006,.065);u.view_distance=.334;u.view_camera_zoom=10
                v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True
    for t in list(bpy.data.texts):
        if not t.library:bpy.data.texts.remove(t)
    note=bpy.data.texts.new('00   侧面跟拍说明')
    note.write("""初次飞行 06    /    触雪跟拍

从第 2982 帧到第 3077.5 帧，机位 05 记录半速对照右侧的 192 次曝光。工程时间线以原速播放。
第 3013 帧收指，第 3026 帧触雪，第 3043 帧拇指扣合。按 F12 渲染当前画面。
手、护腕和接触面链接到同一目录下的 FirstFlight_06_Contact.blend。复制工程时请将这两个文件放在一起。
在本工程里可以编辑跟拍曲线、焦距、光线和远处的积雪。要调整手部形态，请在触雪工程中修改对应形态键。
半速视频在合成时另外加入了冷色调、颗粒、电影左画面和时间条。
""")
    bpy.ops.wm.save_as_mainfile(filepath=str((src/shot).absolute()),relative_remap=False,compress=True)
def verify(folder,preview=False):
    path=folder/shot
    bpy.ops.wm.open_mainfile(filepath=str(path.absolute()),load_ui=False,use_scripts=False)
    s=bpy.context.scene;obj=s.camera
    assert len(bpy.data.libraries)==1 and bpy.data.libraries[0].filepath=='//'+asset
    assert not any(v.is_missing for v in s.objects)
    assert next(v for v in s.objects if v.name.startswith('右手')).library
    assert obj.name.startswith('05') and s.frame_start==2982 and s.frame_end==3077
    thumb=next(v for v in s.objects if v.name.startswith('右手')).data.shape_keys
    anim=camera_path()
    err=[]
    for idx,pars in enumerate(anim):
        az,el,roll,scale,x,y=pars
        s.frame_set(2982+idx//2,subframe=.5*(idx%2))
        mat=basis(az,el,roll);cam=obj.data
        loc=np.array(obj.location)-target-distance*mat[:,2]
        rot=np.array(obj.rotation_euler.to_matrix())-mat
        err.append([abs(loc).max(),abs(rot).max(),abs(cam.lens-scale*distance*36/560.),abs(cam.shift_x-(.5-x/560.)),abs(cam.shift_y-(y-268)/560.),abs(thumb.eval_time-10*idx)])
    e=np.amax(err,axis=0)
    print('Camera and actor timeline max drift',e)
    assert (e<[1e-6,1e-6,.00004,.000001,.000001,.003]).all()
    if preview:
        s.frame_set(3026);s.render.threads_mode='FIXED';s.render.threads=3
        s.render.filepath=str((src/'projection.png').absolute());s.cycles.samples=12
        bpy.ops.render.render(write_still=True)
    return dict(frames=len(anim),sha256=digest(path),scene=digest(folder/asset),errors=e.tolist(),links=[lib.filepath for lib in bpy.data.libraries])
if __name__=='__main__':
    if sys.argv[1]=='make':make()
    if sys.argv[1] in ('make','test'):
        qa.write_text(json.dumps(verify(src,True),indent=2))
    if sys.argv[1]=='publish':
        report=json.loads(qa.read_text())
        assert report==verify(src)
        if not (live/shot).exists():os.link(src/shot,live/shot)
        assert report==verify(live)
        print('PASS. 192 exposures, one relative link',live/shot)
