"""Extract the licensed hand alone and its authored pose regions, in original indexing."""
import bpy,numpy as np,sys
from pathlib import Path as P
bpy.ops.wm.read_factory_settings(use_empty=True)
world=bpy.context.scene
folder=P('work/model')
with bpy.data.libraries.load(str(folder/'human_base_meshes_bundle.blend'),link=False) as (a,b):
 b.objects=['Hand  - Realistic'];b.texts=["README"]
o=b.objects[0]
world.collection.objects.link(o)
print('asset',o.name,o.asset_data.author,o.asset_data.license,'loc',o.location[:],o.rotation_euler[:])
assert o.asset_data.license=='CC0'
(folder/'Bundle.txt').write_text(b.texts[0].as_string())
for level in (1,):
 o.modifiers[0].levels=level
 bpy.context.view_layer.update()
 de=bpy.context.evaluated_depsgraph_get()
 tmp=o.evaluated_get(de); mesh=tmp.data
 pos=np.array([v.co[:]for v in mesh.vertices])*1000
 assert all(len(f.vertices)==4 for f in mesh.polygons)
 quads=np.array([f.vertices[:]for f in mesh.polygons])
 labels=np.array([d.value for d in mesh.attributes['.sculpt_face_set'].data])
 print(level,len(pos),len(quads),np.round(pos.min(0),2),pos.max(0).round(2))
 np.savez(folder/f'hand{level}.npz',pos=pos,q=quads,labels=labels,uv=np.array([v.uv[:]for v in mesh.uv_layers.active.data]).reshape(-1,4,2))
 if level==1:
  for label in sorted(set(labels)):
   t=pos[np.unique(quads[labels==label])]
   print(label,len(t),t.mean(0).round(1),t.min(0).round(0),t.max(0).round(0))
