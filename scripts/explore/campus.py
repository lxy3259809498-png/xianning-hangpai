"""校园篇镜头。直接引用开放世界版模型，以绝对米制坐标运镜，原工程只读。"""
from pathlib import Path
from math import radians,sin,cos,pi,tan,atan
import sys,time,json
import bpy
from mathutils import Vector,Quaternion,Matrix

here=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
engine=args[0]
tall=engine in ('testv','portrait','checkv')
mode='proof' if engine in ('eevee','testv','testw') else args[0]
s=bpy.context.scene
fps=24
root=here/(('qa/'+engine) if mode=='proof' else 'shots/campusV' if tall else 'shots/campus')
root.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(here))
from 分镜 import shots,portrait,anchors
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
cam=bpy.data.objects.new('FILM · 咸宁',bpy.data.cameras.new('FILM'))
s.collection.objects.link(cam)
cam.data.clip_start=.06;cam.data.clip_end=8000.
s.camera=cam
s.render.fps=fps
s.render.resolution_x=3840;s.render.resolution_y=2160
s.render.resolution_percentage=14 if mode=='proof' else 100
if tall:
 s.render.resolution_x=1080;s.render.resolution_y=1920
 s.render.resolution_percentage=30 if mode=='proof' else 100
 cam.data.sensor_fit='VERTICAL'
 cam.data.sensor_height=20.25
s.render.image_settings.file_format='JPEG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.quality=97
s.render.film_transparent=False
s.render.use_persistent_data=True
s.render.threads_mode='FIXED';s.render.threads=6
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.get_devices_for_type('OPTIX')
for d in p.devices:d.use=(d.type=='OPTIX')
s.cycles.device='GPU';s.cycles.denoiser='OPTIX';s.cycles.use_denoising=True
s.cycles.samples=4 if mode=='proof' else 12 if tall else 9
s.render.compositor_device='GPU'
s.cycles.use_adaptive_sampling=False
s.cycles.use_auto_tile=False
s.cycles.use_animated_seed=False
s.cycles.max_bounces=3;s.cycles.transparent_max_bounces=7
s.cycles.diffuse_bounces=1
s.cycles.glossy_bounces=2
s.cycles.sample_clamp_indirect=3
s.cycles.adaptive_threshold=.08
s.render.use_motion_blur=False
if engine=='eevee':
 s.render.engine='BLENDER_EEVEE_NEXT'
 s.eevee.taa_render_samples=4
 s.render.resolution_percentage=25
clay=bpy.data.materials.new('石膏')
clay.use_nodes=True
pr=clay.node_tree.nodes.get('Principled BSDF')
pr.inputs['Base Color'].default_value=(.76,.79,.83,1)
pr.inputs['Roughness'].default_value=.87
sun=next((o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN'),None)
if sun:print("Original Sun",sun.name,sun.data.energy,tuple(sun.rotation_euler),tuple(sun.data.color))
else:
 sun=bpy.data.objects.new('24 fps · sun',bpy.data.lights.new('film light','SUN'))
 s.collection.objects.link(sun);sun.data.energy=0.
orig=(sun.rotation_euler.copy(),sun.data.energy,sun.data.color[:],sun.data.angle)
print('LIGHT SETTINGS',orig,s.cycles.transparent_max_bounces,s.use_nodes)
if s.use_nodes:print('COMPOSITOR',[(n.name,n.type) for n in s.node_tree.nodes])
back=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
energy=back.inputs['Strength'].default_value
# 总图以真实楼群为单位落位，工作场景只在内存中分层。
layers=[]
def build_plan():
 def surface(name,color,shine=0.):
  m=bpy.data.materials.new(name);m.use_nodes=True
  bs=m.node_tree.nodes.get('Principled BSDF')
  bs.inputs['Base Color'].default_value=(*color,1)
  bs.inputs['Emission Color'].default_value=(*color,1)
  bs.inputs['Emission Strength'].default_value=shine
  bs.inputs['Roughness'].default_value=.84
  return m
 floor=surface('夜青坐标',(.007,.021,.039))
 land=surface('台地',(.028,.097,.113))
 route=surface('路径',(.94,.51,.181),.53)
 water=surface('水体',(.061,.49,.64),.27)
 stone=surface('沙盘',(.68,.8,.82),.25)
 glass=surface('裁切',(.148,.33,.38))
 gold=surface('主席台',(.89,.48,.23))
 nt=floor.node_tree
 def connect(n,ind,source):
  if isinstance(source,(float,int,tuple)):n.inputs[ind].default_value=source
  else:nt.links.new(source,n.inputs[ind])
 def calc(op,x,y):
  n=nt.nodes.new('ShaderNodeMath');n.operation=op;connect(n,0,x);connect(n,1,y)
  return n.outputs[0]
 sep=nt.nodes.new('ShaderNodeSeparateXYZ')
 connect(sep,0,nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
 line=calc('LESS_THAN',calc('MINIMUM',*[calc('FLOORED_MODULO',sep.outputs[j],40.) for j in (0,1)]),.58)
 mix=nt.nodes.new('ShaderNodeMixRGB');connect(mix,0,line);connect(mix,1,(.007,.017,.034,1));connect(mix,2,(.066,.148,.175,1))
 connect(nt.nodes.get('Principled BSDF'),'Base Color',mix.outputs[0])
 bpy.ops.mesh.primitive_plane_add(size=14500,location=(0,0,-8.5));base=bpy.context.object;base.data.materials.append(floor)
 for ob in list(s.objects):
  if ob==base or ob.type!='MESH':continue
  kind=ob.users_collection[0].name[:2]
  if kind in ('14','15','17') or ob.name=='展台背景':
   # 只在最后一组总图的内存场景里去除校外布景，原文件不另存。
   bpy.data.objects.remove(ob,do_unlink=True);continue
  for slot in ob.material_slots:
   name=slot.material.name if slot.material else ''
   slot.link='OBJECT'
   if kind=='01':slot.material=water if '水面' in name else land
   elif kind=='02':slot.material=route
   elif kind=='12':slot.material=gold if '红色塑胶' in name else glass
   else:slot.material=glass if any(k in name for k in ('窗','幕墙','型材','门店')) else stone
  if kind not in ('01','02','12') and not ob.parent:
   mw=ob.matrix_world.copy()
   bottom=min((mw@Vector(c)).z for c in ob.bound_box)
   offset={'04':0,'27':0,'03':5,'05':10,'06':14,'07':19,'19':19,'08':27,'09':32,'21':27,'22':27,'23':27,'24':27}.get(kind,9)
   if kind=='28' and '图书馆' in ob.name:offset=14
   layers.append((ob,mw,bottom,113+offset))
 print('总图分层',len(layers),flush=True)
def pose(sh,i):
 a,b,name,start,end,u,v,f,arc,bank,vertical=sh
 if tall and name in portrait:start,end,u,v=portrait[name]
 x=(i-a)/(b-a-1)
 x=.73*x+.27*(3*x*x-2*x**3)
 d=Vector(end)-Vector(start)
 eye=Vector(start)+x*d+Vector((d.y,-d.x,0)).normalized()*arc*sin(pi*x)
 at=Vector(u).lerp(Vector(v),x)
 if name=='gate':
  eye.y+=3.6*sin(pi*x)**2
  # 视线过门前先移往下一落点，避免朝后回看。
  k=max(0.,min(1.,(x-.28)/.45));at=Vector(u).lerp(Vector(v),k*k*(3-2*k))
 if tall and name=='lake' and i>434:
  # 收尾顺着水面略向右跟移，渐退焦距，留全靠右的白鹅和左边亭檐。
  k=(i-434)/33;k=k*k*(3.-2.*k)
  vertical*=1.-.1*k;at.y-=.51*k
 if name=='alley':bank*=1-x
 q=(at-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(bank)*sin(pi*x))
 return eye,at,q,vertical if tall else f
# 片尾黄昏向蓝调过渡，直接给三维窗格按位置分区亮灯。
windows=[]
def dusk(k):
 if not windows:
  for m in ('窗 · 蓝灰镀膜','幕墙 · 青蓝镀膜'):
   nt=bpy.data.materials[m].node_tree
   nodes=nt.nodes;links=nt.links;pr=nodes.get('Principled BSDF')
   pos=nodes.new('ShaderNodeNewGeometry')
   scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(.175,.175,.251)
   links.new(pos.outputs['Position'],scale.inputs[0])
   cell=nodes.new('ShaderNodeVectorMath');cell.operation='FLOOR';links.new(scale.outputs[0],cell.inputs[0])
   noise=nodes.new('ShaderNodeTexWhiteNoise');links.new(cell.outputs[0],noise.inputs[0])
   ramp=nodes.new('ShaderNodeMapRange');ramp.inputs['To Min'].default_value=1.42;ramp.inputs['To Max'].default_value=0.
   links.new(noise.outputs['Value'],ramp.inputs[0])
   pr.inputs['Emission Color'].default_value=(1.,.61,.299,1.)
   links.new(ramp.outputs[0],pr.inputs['Emission Strength']);windows.append(ramp)
 for node in windows:
  node.inputs['From Min'].default_value=-.16+k*.68;node.inputs['From Max'].default_value=-.001+k*.68
 sun.data.energy=5.28*(1.-k)+.275*k
 sun.data.color=(1.-.51*k,.57+.02*k,.255+.745*k)
 back.inputs['Strength'].default_value=energy*(.49-.346*k)
 s.world.node_tree.nodes['Hue/Saturation/Value'].inputs['Saturation'].default_value=1.04+.31*k
 s.view_settings.exposure=.02-.23*k
def view(sh,i,white):
 name=sh[2];eye,at,q,f=pose(sh,i)
 cam.location=eye;cam.rotation_euler=q.to_euler();cam.data.lens=f
 cam.data.dof.use_dof=name in ('bull','motto','lake','books','sign','letters','counter')
 if cam.data.dof.use_dof:
  cam.data.dof.focus_distance=(at-eye).length
  cam.data.dof.aperture_fstop={'bull':2.9,'motto':3.2,'lake':3.2,'books':3.8,'sign':4.5,'letters':4.8,'counter':4.1}[name]
 s.view_settings.exposure={'axis':.04,'bull':-.24,'sign':.14,'counter':.16,'letters':.1,'motto':-.18,'books':.24,'library':.13,'alley':.3,'lecture':.12,'dorm':.07}.get(name,-.085)
 sun.rotation_euler,sun.data.energy,sun.data.color,sun.data.angle=orig
 back.inputs['Strength'].default_value=energy
 if name in ('return','field','plan'):
  late=name=='return'
  sun.rotation_euler=(Vector((0,0,-1)).rotation_difference(Vector((.6,.8,-.32 if late else -.59)).normalized())).to_euler()
  sun.data.color=(1,.57,.255) if late else (1,.778,.52)
  sun.data.energy=5.28 if late else 4.26
  sun.data.angle=.03
  back.inputs['Strength'].default_value=energy*(.49 if late else .77)
  s.view_settings.exposure=.02
 if name=='return':
  k=max(0.,min(1.,(i-1314)/58));dusk(k*k*(3.-2.*k))
 if white!=(s.view_layers[0].material_override==clay):s.view_layers[0].material_override=clay if white else None
 if white:
  s.view_settings.exposure=-.42;back.inputs['Strength'].default_value=energy*.41
 if name=='plan':
  if not layers:build_plan()
  sun.data.energy=3.1;sun.data.color=(.86,.97,1);back.inputs['Strength'].default_value=energy*.28
  for ob,m,z,first in layers:
   k=max(0.,min(1.,(i-first)/34));k=k*k*(3-2*k)
   visible=k>.003;ob.hide_render=not visible
   if visible:ob.matrix_world=Matrix.Translation((0,0,z*(1.-k)))@Matrix.Diagonal((1.,1.,max(.005,k),1.))@m
def render(sh,i,white,fp):
 if fp.exists():
  assert fp.stat().st_size>1800;return
 view(sh,i,white)
 s.render.filepath=str(fp.with_suffix('.tmp.jpg'))
 bpy.ops.render.render(write_still=True)
 fp.with_suffix('.tmp.jpg').replace(fp)
 assert fp.stat().st_size>1800
 print('SAVED',fp.name,i,flush=True)
# 透视投影后的落点供片中引线跟随，用相机坐标消除横竖焦段差异。
marks={}
for sh in shots:
 a,b,name=sh[:3]
 start,end=portrait[name][:2] if tall and name in portrait else sh[3:5]
 assert (pose(sh,a)[0]-Vector(start)).length<.001 and (pose(sh,b-1)[0]-Vector(end)).length<.001
 if name not in anchors:continue
 for i in range(a,b):
  eye,at,q,f=pose(sh,i);x,y,z=q.inverted()@(Vector(anchors[name])-eye)
  assert z<0
  marks[i]=[name,round(.5-x*f/z/(11.390625 if tall else 36),6),round(.5+y*f/z/20.25,6)]
(here/('跟踪竖.json' if tall else '跟踪横.json')).write_text(json.dumps(marks),'utf8')
if mode.startswith('check'):
 deps=bpy.context.evaluated_depsgraph_get()
 # 每一帧检查机身相邻路段及画面中心和四角，汇总最近表面与遮挡物。
 report=[]
 for sh in shots:
  a,b,name=sh[:3]
  if name=='plan':continue
  previous=None
  for i in range(a,b):
   eye,at,q,f=pose(sh,i)
   if previous is not None:
    d=eye-previous
    if d.length>1e-5:
     hit,loc,_,_,ob,_=s.ray_cast(deps,previous,d.normalized(),distance=d.length)
     if hit:report.append([i,name,'路径',ob.name,(loc-previous).length])
   previous=eye
   for u,v in [(0,0),(-.42,.42),(.42,.42),(-.42,-.42),(.42,-.42)]:
    d=q@Vector((u*(11.390625 if tall else 36),v*20.25,-f)).normalized()
    hit,loc,_,_,ob,_=s.ray_cast(deps,eye,d,distance=75 if not u else 2.5)
    if hit:report.append([i,name,'中心' if not u else '边缘',ob.name,round((loc-eye).length,3)])
 (here/'qa'/('净空竖.json' if tall else '净空横.json')).write_text(json.dumps(report,ensure_ascii=False),'utf8')
 issues=[r for r in report if r[2]=='路径' or r[-1]<.20]
 print('机位净空核对',len(report),'疑点',len(issues),issues[:5],flush=True)
 assert not issues,issues[:5]
for sh in sorted(shots,key=lambda sh:sh[2]=='plan'):
 if mode.startswith('check'):continue
 a,b,name=sh[:3]
 if len(args)>1 and name not in args[1:]:continue
 if mode=='proof':
  for j in ([0,.18,.4,.6,.75,.83,.91,1] if name in ('plan','gate') else [0,.24,.5,1] if name=='return' else [0,.5,1]):
   i=round(a+(b-a-1)*j);render(sh,i,False,root/f'{i:04}-{name}.jpg')
  if name=='gate':render(sh,219,True,root/'0219-白模.jpg')
 elif mode=='benchmark':
  for i in range((a+b)//2,(a+b)//2+3):render(sh,i,False,here/'qa'/f'{name}-bench-{i}.jpg')
 else:
  for i in range(a,b):
   if name=='gate' and i<249:render(sh,i,True,root/f'w{i:04}.jpg')
   if name!='gate' or i>=221:render(sh,i,False,root/f'{i:04}.jpg')
print('CAMPUS CAMERA PASS',mode,flush=True)
