"""Import the optical bench and camera animation into Blender 4.5. Run from project root."""
import bpy,math,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=root/'work'; dest=root/'deliver'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name="360 calibration • 22 s"
sc.render.engine="CYCLES"
sc.render.resolution_x=5760
sc.render.resolution_y=2880
sc.render.resolution_percentage=100
sc.render.fps=60
sc.frame_start=1;sc.frame_end=1320
sc.cycles.samples=16;sc.cycles.use_denoising=True
sc.view_settings.view_transform="AgX"
sc.render.image_settings.file_format='PNG'
sc.render.filepath='//preview/frame_'
sc.world=bpy.data.worlds.new(' daylight ')
sc.world.use_nodes=True
W=sc.world.node_tree
env=W.nodes.new('ShaderNodeTexSky')
env.sky_type='NISHITA'
env.sun_elevation=.68
env.sun_rotation=1.13
W.links.new(env.outputs[0],W.nodes.get('Background').inputs[0])
W.nodes.get('Background').inputs['Strength'].default_value=.29
image=bpy.data.images.load(str(source/'signs.png'))
image.pack()
cache={}
def surface(name,base,kind=0):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nt=mat.node_tree;b=nt.nodes.get('Principled BSDF')
    color=(*[min(float(x)**2,1.) for x in base],1.)
    mat.diffuse_color=color
    b.inputs['Base Color'].default_value=color
    b.inputs['Roughness'].default_value=.38 if kind!=1 else .25
    if kind==2:
        b.inputs['Emission Color'].default_value=color
        b.inputs['Emission Strength'].default_value=2.5
    if kind==3:
        tex=nt.nodes.new('ShaderNodeTexImage');tex.image=image
        mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.005,.018,.028,1)
        mix.inputs[2].default_value=(.84,.96,1.,1.)
        nt.links.new(tex.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
        nt.links.new(mix.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.65
    return mat
tri=np.fromfile(source/'geo.bin','<f4').reshape((-1,3,9))
centers=tri[:,:,2].mean(axis=1)
lims=[-1e5,14,35,70,133,180,212,1e5]
for i,(lo,hi) in enumerate(zip(lims,lims[1:])):
    m=tri[(centers>=lo)&(centers<hi)]
    if not len(m):continue
    name=['01   Entry / compass','02   Piers 1–2','03   Piers 3–4','04   Piers 5–6','05   Pier 7','06   Pier 8','07   Forward target'][i]
    mesh=bpy.data.meshes.new(name)
    coord=m.reshape(-1,9)[:,[0,2,1]]
    unique,idx=np.unique(coord,axis=0,return_inverse=True)
    mesh.from_pydata(unique.tolist(),[],idx.reshape(-1,3).tolist())
    mesh.update()
    obj=bpy.data.objects.new(name,mesh);sc.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name='Plate UV')
    flat=m.reshape((-1,9))
    uv.data.foreach_set('uv',np.column_stack([flat[:,7],1.-flat[:,8]]).astype('f').ravel())
    slots={}
    for j,q in enumerate(m[:,0,3:7]):
        key=tuple(q)
        if key not in cache:
            k=int(q[3]);cache[key]=surface(['Chassis','Polished','Light','Numbers'][k]+' %02d'%len(cache),q[:3],k)
        if key not in slots:
            slots[key]=len(mesh.materials);mesh.materials.append(cache[key])
        mesh.polygons[j].material_index=slots[key]
    mesh.update()
bpy.ops.mesh.primitive_plane_add(size=1400,location=(0,110,-2.12))
water=bpy.context.object;water.name='Water plane'
mat=surface('Turquoise water',(.13,.48,.53))
b=mat.node_tree.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=.14
noise=mat.node_tree.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=2150.
bump=mat.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12
bump.inputs['Distance'].default_value=.11
mat.node_tree.links.new(noise.outputs[0],bump.inputs['Height'])
mat.node_tree.links.new(bump.outputs[0],b.inputs['Normal'])
water.data.materials.append(mat)
camera=bpy.data.cameras.new('360 mono / +Y')
camera.type='PANO';camera.panorama_type='EQUIRECTANGULAR';camera.clip_end=3000;camera.clip_start=.01
cam=bpy.data.objects.new('POV  /  60 fps',camera);sc.collection.objects.link(cam)
cam.rotation_euler=(math.pi/2,0,0);sc.camera=cam
path=np.fromfile(source/'path.bin','<f4').reshape((-1,3))[:,[0,2,1]]
for k,q in enumerate(path,1):
    cam.location=q;cam.keyframe_insert(data_path="location",frame=k)
for fc in cam.animation_data.action.fcurves:
    for p in fc.keyframe_points:p.interpolation='LINEAR'
for fr,txt in [(1,'Orientation'),(169,'Forward'),(478,'Portal'),(564,'Open water'),(650,'Height check'),(895,'Pier 6'),(1208,'Pier 8'),(1297,'Rest')]:
    sc.timeline_markers.new(txt,frame=fr)
sc.frame_set(1)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.overlay.show_overlays=False
        a.spaces.active.shading.color_type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=cam;cam.select_set(True)
sc['Notes']='Neutral 3DoF video calibration bench. One Blender frame per 60p video frame. Materials approximate the offline Metal renderer. Not film content.'
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'PICO_360_Calibration.blend'),compress=True)
