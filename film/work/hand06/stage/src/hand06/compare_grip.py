from pinch import *
import bpy; from pathlib import Path as P
root=P('work/studio')
bpy.ops.wm.open_mainfile(filepath=str((root/'FirstFlight_06_Contact.blend').resolve()),load_ui=False)
s=bpy.context.scene
hand=next(o for o in s.objects if o.name.startswith('右手'))
s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=3
s.render.use_persistent_data=True;s.cycles.use_denoising=True;s.cycles.max_bounces=4
s.cycles.samples=9;s.render.resolution_percentage=32
hair=next(o for o in s.objects if o.name.startswith('手背短绒'))
hair.hide_render=True
for tag in sys.argv[1:]:
    f=3050;i=136
    delta=np.load(d/(tag+'.npy'))
    mesh=world[i]+delta@a[i,:3][:,[0,2,1]]*.001
    s.frame_set(3049)
    hand.data.shape_keys.key_blocks[i].data.foreach_set('co',np.ascontiguousarray(mesh.ravel(),'f'))
    hand.data.update()
    s.frame_set(3050);bpy.context.view_layer.update()
    s.render.filepath=str((d/(tag+'.png')).resolve())
    bpy.ops.render.render(write_still=True)
