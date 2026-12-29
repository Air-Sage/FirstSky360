"""Round-trip the packed asset in Blender, compare the editable shapes to the film pose cache."""
from pathlib import Path as P
import bpy,numpy as np,os,sys,json,hashlib,math
from rig import sm
from check_bank import cache
src=P('work/hand')/sys.argv[1]
path=P(sys.argv[2] if len(sys.argv)>2 else 'work/studio/FirstFlight_06_Hand.blend').resolve()
n,m,k,t,rest,banks,thumb=cache(src)
z=banks[:,:,:,2]
join=sm(.029,-.003,z);under=sm(-.006,-.031,z)
banks[:,:,:,:2]*=(1.-(.083*join+.154*under)*join)[...,None]
pos=banks[:,:,:,:3]*[1.,-1.,1.]
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
s=bpy.context.scene
hand=next(o for o in s.objects if o.name.startswith('右手'))
ctrl=next(o for o in s.objects if 'Grip' in o)
hair=next(o for o in s.objects if o.name.startswith('手背短绒'))
textures=[i for i in bpy.data.images if i.packed_file]
assert len(textures)==3 and all(tuple(i.size)==(4096,4096) for i in textures)
assert not bpy.data.libraries
for image in textures:
    label=image.name.split()[-1]
    assert bytes(image.packed_file.data)==(src/(label+'.png')).read_bytes()
assert len(hand.data.vertices)==n and len(hand.data.polygons)*2==m and all(len(x.vertices)==4 for x in hand.data.polygons)
assert len(hand.data.shape_keys.key_blocks)==(k+1)*2
dg=bpy.context.evaluated_depsgraph_get()
hand.modifiers[0].show_viewport=False
def pose(grip,spread):
    u=grip*k;i=min(int(u),k-1);w=u-i
    pp=pos[:,i]*(1-w)+w*pos[:,i+1]
    return pp[0]*(1-spread)+pp[1]*spread
def measured():
    bpy.context.view_layer.update();dg.update()
    data=hand.evaluated_get(dg).data
    assert len(data.vertices)==n
    a=np.empty(n*3,'f');data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)
errs=[];frames={}
for f in [1,9,13,27,39,45,52,65,71,85,97,113,132,144]:
    s.frame_set(f)
    a=measured()
    frames[f]=float(ctrl['Cue'])
    delta=np.linalg.norm(a-pose(ctrl['Cue'],ctrl['Splay']),axis=1)
    errs.append(delta.max()*1000)
ctrl['Playback']=False
for g in np.linspace(0,1,13):
    for w in [0,.37,.9,1]:
        ctrl['Grip']=float(g);ctrl['Splay']=float(w)
        ctrl.update_tag(refresh={'OBJECT'});s.frame_set(8)
        a=measured()
        errs.append(np.linalg.norm(a-pose(g,w),axis=1).max()*1000)
for dependency in [hand.data.shape_keys,hair.data.shape_keys,hand.data.materials[0].node_tree]:
    for driver in dependency.animation_data.drivers:
        assert driver.driver.is_valid and driver.driver.is_simple_expression,driver.data_path
stats=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),blender=bpy.app.version_string,mesh_vertices=n,quads=m//2,cameras=sum(o.type=='CAMERA'for o in s.objects),frames=frames,maps=[i.name for i in textures],test_poses=len(errs),max_error_mm=float(max(errs)))
print('checked',len(errs),'poses, max vertex delta (mm)',stats['max_error_mm'],flush=True)
assert stats['max_error_mm']<.001
P('work/qa/blender.json').write_text(json.dumps(stats,indent=2))
