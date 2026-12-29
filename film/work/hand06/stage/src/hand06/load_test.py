from pathlib import Path as P
import bpy,sys,os,math,json,hashlib,numpy as np
from mathutils import Vector,Quaternion
root=P('work/studio');cache=root/'load'
file=root/'FirstFlight_06_Contact.blend'
bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False)
s=bpy.context.scene
hand=next(o for o in s.objects if o.name.startswith('右手'))
cuff=next(o for o in s.objects if o.name.startswith('护腕'))
camera=sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda x:x.name)
def check():
    n=13194;m=145*77
    clip=np.memmap(cache/'motion.f32','<f4',mode='r',shape=(192,n+m+2,3))
    assert len(camera)==4 and s.frame_start==2982 and s.frame_end==3077 and abs(s.render.fps/s.render.fps_base-24000/1001)<1.e-5
    assert len([i for i in bpy.data.images if i.packed_file])>=3
    errors=[];coverage={k.name:[]for k in camera}
    for i in range(192):
        s.frame_set(2982+i//2,subframe=.5*(i%2));dg=bpy.context.evaluated_depsgraph_get()
        for o,ref in [(hand,clip[i,:n]),(cuff,clip[i,n:-2][np.arange(m)%77!=76])]:
            a=o.evaluated_get(dg)
            v=np.empty((len(a.data.vertices),3),np.float32)
            a.data.vertices.foreach_get('co',v.ravel())
            assert v.shape==ref.shape
            errors.append(1000*float(np.linalg.norm(v-ref,axis=-1).max()))
        for cam in camera:
            p=(clip[i,:n]-np.array(cam.location))@np.array(cam.rotation_euler.to_matrix())
            ref=p[:,:2]/(-p[:,2:])*cam.data.lens/18.*[1.,1.5]
            coverage[cam.name].append([float(t) for t in (*ref.min(0),*ref.max(0))])
    bounds={}
    for k,a in coverage.items():
        x=np.array(a)
        bounds[k]=np.round(np.r_[x.min(0)[:2],x.max(0)[2:]],3).tolist()
    d=dict(name=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),samples=192,meshes=2,frame_start=2982,frame_end=3077.5,max_mesh_error_mm=max(errors),bounds=bounds)
    print('Check',d,flush=True)
    assert max(errors)<.001
    P('work/qa/contact_blend.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
def render(views):
    s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=int(os.getenv('NTHREAD','3'))
    s.render.use_persistent_data=True;s.cycles.use_denoising=True;s.cycles.max_bounces=4
    s.cycles.samples=int(os.getenv('SAMPLES','8'));s.render.resolution_percentage=int(os.getenv('PERCENT','32'))
    for label in views:
        num,frame=map(int,label.split('.'));s.camera=camera[num-1];s.frame_set(frame)
        s.render.filepath=str((cache/(os.getenv('TAG','load')+'_'+label+'.png')).resolve())
        bpy.ops.render.render(write_still=True)
if 'check'in sys.argv:check()
render([v for v in sys.argv[1:]if '.'in v])
