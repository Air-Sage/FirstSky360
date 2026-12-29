from pathlib import Path as P
import bpy,sys,os,math,numpy as np
args=sys.argv[1:]
studio=P('work/studio')
bpy.ops.wm.open_mainfile(filepath=str((studio/'FirstFlight_06_Hand.blend').resolve()),load_ui=False)
s=bpy.context.scene
assert s.render.engine=='CYCLES'
s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=int(os.getenv('NTHREAD','6'))
s.cycles.samples=int(os.getenv('SAMPLES','8'));s.render.resolution_percentage=int(os.getenv('PERCENT','45'))
s.cycles.use_denoising=True
if 'METAL_STUDIO' in os.environ:
 pp=bpy.context.preferences.addons['cycles'].preferences
 pp.compute_device_type='METAL';pp.refresh_devices()
 for d in pp.devices:d.use=d.type=='METAL'
 s.cycles.device='GPU'
for arg in args:
    num,frame=map(int,arg.split('.'))
    s.camera=next(c for c in s.objects if c.type=='CAMERA' and c.name.startswith('%02d'%num))
    s.frame_set(frame)
    bpy.context.view_layer.update()
    hand=next(c for c in s.objects if c.name.startswith('右手'))
    weights=np.array([a.value for a in hand.data.shape_keys.key_blocks])
    print(s.camera.name,s.frame_current,weights[1:].argmax()+1,weights[1:].max(),flush=True)
    s.render.filepath=str((studio/(os.getenv('TAG','try')+'_'+arg+'.png')).resolve())
    bpy.ops.render.render(write_still=True)
