import bpy,json,mathutils,math
from pathlib import Path
s=bpy.context.scene
out=[]
for o in s.objects:
 if o.type not in ('MESH','CURVE','FONT','LIGHT'):continue
 bb=[o.matrix_world@mathutils.Vector(pt) for pt in o.bound_box]
 out.append([o.users_collection[0].name,o.name,tuple(round(j,2) for j in (*map(min,zip(*bb)),*map(max,zip(*bb)))),','.join(m.material.name for m in o.material_slots if m.material)])
Path('qa/实际场景.json').write_text(json.dumps(out,ensure_ascii=False),'utf8')
with open('qa/世界.log','w',encoding='utf8') as f:
 print(s.render.engine,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma, file=f)
 for n in s.world.node_tree.nodes:print('world',n.name,n.type,[(a.name,a.default_value) for a in n.inputs if a.type=='VALUE'],file=f)
 for o in s.objects:
  if o.type=='LIGHT':print(o.name,o.data.type,o.data.energy,tuple(o.data.color),list(o.rotation_euler),file=f)
 for mat in bpy.data.materials:
  if not mat.users:continue
  print(mat.name,mat.users, ' '.join(n.type for n in mat.node_tree.nodes)[:118] if mat.use_nodes else '-',file=f)
print('inspect',len(out),len(bpy.data.materials))
