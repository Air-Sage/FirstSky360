"""A matching-lens side study from the actual press rig, silent, in 3D.
Uses a different inspection camera and backlight. The actor and support mesh
stay unmodified. One frame is rendered per 06 half-frame."""
import bpy,numpy as np,os,sys,math,hashlib,json,time,subprocess as sp
from pathlib import Path as P
from mathutils import Matrix,Vector
from cue import camera_path
from touch_fit import target,basis,distance
rigpath=P('../pivot/work/studio/FirstFlight_06_Contact.blend').resolve()
report=json.loads(P('../pivot/work/qa/contact_blend.json').read_text())
assert hashlib.sha256(rigpath.read_bytes()).hexdigest()==report['sha256']
bpy.ops.wm.open_mainfile(filepath=str(rigpath),load_ui=False)
s=bpy.context.scene;r=s.render
cams=camera_path()
out=P('work/contact')
cam=bpy.data.cameras.new('对照片段   •   侧视')
obj=bpy.data.objects.new(cam.name,cam)
s.collection.objects.link(obj);s.camera=obj
cam.clip_start=.48;cam.clip_end=15.
cam.dof.use_dof=True;cam.dof.aperture_fstop=20.;cam.dof.aperture_blades=9
cam.sensor_fit='HORIZONTAL';cam.sensor_width=36.
r.threads_mode='FIXED';r.threads=int(os.getenv('NTHREAD','2'))
s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.seed=372;s.cycles.use_animated_seed=False
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transmission_bounces=2
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.030;s.cycles.adaptive_min_samples=9
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.compression=10
r.use_persistent_data=True
r.resolution_x=1120;r.resolution_y=1072;r.resolution_percentage=100
s.cycles.samples=int(os.getenv('SAMPLES','24'))
def light():
    for lamp in [v for v in s.objects if v.type=='LIGHT']:
        if lamp.name.startswith('日光'):
            lamp.location=(-.27,.992,.498);lamp.data.energy=18.4;lamp.data.size=.148;lamp.data.color=(.985,.985,.825)
            lamp.rotation_euler=(Vector((-.023,.005,.07))-lamp.location).to_track_quat('-Z','Y').to_euler()
        elif lamp.name.startswith('天光'):lamp.data.energy=1.52;lamp.data.color=(.498,.75,.94)
        elif lamp.name.startswith('反光'):lamp.data.energy=.583;lamp.data.color=(.623,.83,.847)
        else:lamp.data.energy=.274
    s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.177
    s.view_settings.exposure=-.52
    s.view_settings.look='AgX - Medium High Contrast'
def frame(idx,tag):
    f=2982+idx/2
    s.frame_set(int(f),subframe=f%1)
    az,el,roll,scale,x,y=cams[idx]
    mat=basis(az,el,roll)
    obj.location=target+distance*mat[:,2];obj.rotation_euler=Matrix(mat.tolist()).to_euler()
    cam.lens=scale*distance*36/560.
    cam.shift_x=.5-x/560.
    cam.shift_y=(y-268)/560.
    cam.dof.focus_distance=distance+.010
    bpy.context.view_layer.update()
    p=out/(tag+'.png');r.filepath=str(p.resolve())
    bpy.ops.render.render(write_still=True)
    return p
light()
from backbank import surround
surround(s)
if sys.argv[1]=='test':
    s.cycles.samples=int(os.getenv('SAMPLES','6'))
    s.cycles.adaptive_min_samples=3;r.resolution_percentage=int(os.getenv('PERCENT','40'))
    for f in map(int,sys.argv[2:]):frame((f-2982)*2,os.getenv('TAG','camA')+str(f))
if sys.argv[1]=='probe':
    for idx in (20,62,88,136):
        az,el,roll,scale,x,y=cams[idx]
        mat=basis(az,el,roll)
        loc=target+distance*mat[:,2]
        s.frame_set(2982+idx//2)
        dg=bpy.context.evaluated_depsgraph_get()
        print(idx,'eye',loc.round(3))
        for u,v in [(28,287),(63,203),(70,136),(80,22),(421,465),(552,432),(545,523)]:
            d=mat@np.array([(u-x)/scale,(y-v)/scale,-1])
            d/=np.linalg.norm(d)
            ans=s.ray_cast(dg,Vector(loc),Vector(d))
            print(u,v,ans[4].name if ans[0] else None,np.round(ans[1],3))
if sys.argv[1]=='movie':
    import macrocut
    r.resolution_x=980;r.resolution_y=938
    macrocut.build(frame,*[int(q)for q in sys.argv[2:]])
