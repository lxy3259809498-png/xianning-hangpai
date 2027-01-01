"""重开工程，逐帧核对运镜和纵横比，同时复核模型是否遗漏外部素材。"""
from pathlib import Path
import bpy,json
from math import radians
from mathutils import Vector,Quaternion
s=bpy.context.scene
root=Path(__file__).resolve().parent
drone=bool(s.get('航拍'))
work=root/('drone' if drone else 'qa')
count=33 if drone else 16
assert s.frame_start==109 and s.frame_end==1440
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps,s.render.fps_base)==(3840,2160,100,24,1)
missing=[str(p) for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).is_file()]
assert not missing,missing
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
assert not bpy.data.libraries
assert len(s.timeline_markers)==count and s['车辆数']==61 and s['人物数']==22
assert len([o for o in s.objects if o.type=='CAMERA' and o.name.startswith('旅程 ')])==count
doors,=[o for o in s.objects if o.name.startswith('图书馆 · 四组双开门五金')]
assert len(doors.data.vertices)==4*(8+2*(24+40+8))+64,(doors.name,len(doors.data.vertices))
plaza=tuple(s['金牛圆场中心'])
assert abs(plaza[1]+406)<.001
assert abs(s.objects['金牛 · 铜铸主体'].location.y+406)<1.25
assert (root/'qa'/('airline' if drone else 'path9')/'check.json').read_text('utf8')=='[]'
src=json.loads((work/'横屏轨迹.json').read_text('utf8'))
assert len(src)==1332
poserr=0;angerr=0
for frame,sh in enumerate(src,109):
 assert sh['i']+1==frame
 s.frame_set(frame)
 c=s.camera
 assert c and c.name.endswith(sh['name']),(frame,c.name)
 if drone:
  ranges={'gate':(1,3),'through':(1,3),'axis':(4,10),'lecture':(4,10),'lane':(11,14),'street':(11,14),'seven':(11,14),'run':(15,22),'track':(15,22),'field':(15,22)}
  if sh['name'] in ranges:
   a,b=ranges[sh['name']]
   for j in range(a,b+1):
    runner=s.objects[('操场跑者 ' if j>=15 else '课间行人 ')+str(j)]
    assert not (runner.hide_render or runner.hide_viewport),(runner.name,frame)
 aim=Vector(sh['focus'])-Vector(sh['eye'])
 v=aim.to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(sh['roll']))
 poserr=max(poserr,(Vector(sh['eye'])-c.matrix_world.translation).length)
 angerr=max(angerr,1-abs(v.dot(c.matrix_world.to_quaternion())))
 assert abs(sh['lens']-c.data.lens)<.0001
 if frame%200==0:print('checked',frame,flush=True)
assert poserr<.002 and angerr<.00001,(poserr,angerr)
m={'resolution':[3840,2160],'fps':24,'frames':len(src),'shots':len(s.timeline_markers),'first':s.frame_start,'last':s.frame_end,'position_error_m':poserr,'max_1_minus_abs_quaternion_dot':angerr,'missing':missing,'vehicles':s['车辆数'],'actors':s['人物数'],'materials':len(bpy.data.materials),'meshes':sum(o.type=='MESH' for o in s.objects),'units':s.unit_settings.system,'images_packed':sum(bool(x.packed_file) for x in bpy.data.images),'statue_plaza':plaza}
print('verified',m)
(work/'模型复核.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')
