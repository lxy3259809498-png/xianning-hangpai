"""在已核验的光影版副本里换装航拍相机，不移动校园建筑。"""
import ast,bpy,json,math,random
from bpy_extras.anim_utils import action_get_channelbag_for_slot
import numpy as np
from math import radians,sin,cos,pi
from mathutils import Vector,Quaternion,Matrix
from pathlib import Path
work=Path(__file__).resolve().parent
here=work.parent
sc=bpy.context.scene
assert Path(bpy.data.filepath).resolve()==(here/'qa/set-p9.blend').resolve()
assert len(sc.timeline_markers)==16 and len([o for o in sc.objects if o.name.startswith('宿舍区 ') and o.type=='CAMERA'])==24
W,FR,TR=40,9,47
for src,names in [(here.parents[1]/'白模.py',('cam','group','finish','face','quad','box','prism','bar','border','smooth')),(here/'model.py',('key','K','light','timesock','pool','surface','smoothstep')),(here.parent/'walk/update.py',('plant','plant_mesh','hedge_line','done'))]:
 funcs=[n for n in ast.parse(src.read_text('utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert len(funcs)==len(names)
 exec(compile(ast.Module(funcs,[]),str(src),'exec'))
col=sc.camera.users_collection[0]
assert col.name.startswith('36')
for m in list(sc.timeline_markers):
 c=m.camera
 assert c.name.startswith('旅程 ')
 sc.timeline_markers.remove(m)
 bpy.data.objects.remove(c,do_unlink=True)
for d in list(bpy.data.cameras):
 if d.users==0 and d.name.startswith('旅程 '):bpy.data.cameras.remove(d)
sc.name='湖北商贸学院 · 咸宁校区 | 航拍'
sc['航拍']=True
col.name='36 · 无人机视角 | 33 镜 · 24 fps'
src=json.loads((work/'横屏轨迹.json').read_text('utf8'))
assert [sh['i'] for sh in src]==list(range(108,1440))
cams={}
for sh in src:
 i,name=sh['i'],sh['name']
 eye,goal=Vector(sh['eye']),Vector(sh['focus'])
 if sh['t']==0:
  c=cam(f'旅程 {len(cams)+1:02} · {name}',eye,goal,sh['lens'])
  cams[name]=c
  c.rotation_mode='QUATERNION';c.data.clip_start=.067;c.data.clip_end=12500;c.data.sensor_width=36.
  c.data.dof.use_dof=name in ('gate','through','motto','lake','bull','books','shops','street','seven','run')
  c.data.dof.aperture_fstop={'motto':3.9,'lake':3.7,'bull':3.15,'run':4.2}.get(name,5.8)
  c.data.dof.aperture_blades=9
  sc.timeline_markers.new(c.name,frame=i+1).camera=c
  last=None
 assert cams[name] is c
 q=(goal-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(sh['roll']))
 if last is not None:
  q.make_compatible(last)
  assert last.rotation_difference(q).angle<radians(3.25),(i,name,last.rotation_difference(q).angle)
 last=q.copy()
 key(c,'location',i,eye);key(c,'rotation_quaternion',i,q);key(c.data,'lens',i,sh['lens'])
 if c.data.dof.use_dof:key(c.data.dof,'focus_distance',i,(goal-eye).length)
assert len(cams)==33
def curves(d):
 anim=d.animation_data
 return action_get_channelbag_for_slot(anim.action,anim.action_slot).fcurves
for c in cams.values():
 for ob in (c,c.data):
  for fc in curves(ob):
   for k in fc.keyframe_points:k.interpolation='LINEAR'
# 过校门、教学中轴、跑道中的人需在切入前到场，避免旧剪辑的显隐点落在镜头内。
for ob in sc.objects:
 if not ob.name.startswith(('课间行人 ','操场跑者 ')):continue
 idx=int(ob.name.split()[-1])
 offset=33 if idx<=3 else -50 if idx<=10 else -28 if idx>=15 else -8
 for d in (ob,ob.data.shape_keys):
  for fc in curves(d):
   for p in fc.keyframe_points:
    p.co.x+=offset
    p.interpolation='CONSTANT' if 'hide' in fc.data_path else 'LINEAR'
   fc.update()
# 原来为校门道路限高的水平带延伸到了视野尽头。仅在远处接回两侧原山脊。
terrain=bpy.data.objects['环境 · 轮廓外缓坡'].data
v=np.empty((len(terrain.vertices),3),'f')
terrain.vertices.foreach_get('co',v.ravel())
grid=v.reshape(-1,len(np.unique(v[:,0])),3)
xs=grid[0,:,0];ys=grid[:,0,1]
a,b=np.searchsorted(ys,[-446,-78])
for row in grid[a:b]:
 x,y,z=row.T
 k=(y-ys[a])/(ys[b]-ys[a])
 ridge=grid[a,:,2]*(1-k)+grid[b,:,2]*k+np.sin(k*pi)*(12+6*np.sin(.009*x)+4*np.cos(y*.03+.011*x))
 z+=smoothstep((-xs-1108)/365)*(ridge-z)
terrain.vertices.foreach_set('co',v.ravel());terrain.update()
for ob in bpy.data.objects:
 if '远景树' in ob.name and ob.type=='MESH':ob.data.polygons.foreach_set('use_smooth',np.ones(len(ob.data.polygons),bool))
# 圆顶楼和校门背后的林带在中景里可辨，换回已打包的枝叶原型。
outer=bpy.data.objects['环境 · 校外林缘示意'].data
for v in outer.vertices:
 x,y,z=v.co
 if -552<x<-362 and -510<y<-65 and z>-10:
  outer.attributes['树种'].data[v.index].value=(0,2,0,1,2,0,3,4)[v.index%8]
outer.update()
col=bpy.data.collections.new('40 · 航拍配景 | 院落补植与路灯')
sc.collection.children.link(col)
col['说明']='仅补足虚拟航拍的尺度与层次，种植及光源位置为示意。'
new_plants=[]
for side in (-1,1):
 for j in range(4):
  x=-180+side*(37.9+10.4*j);y=-148.79
  z=surface(x,y,'教学楼 · '+('西' if side<0 else '东')+'内院｜连廊与楼梯塔','卧龙山 · 校园台地')
  plant(x,y,z-.16,(0,3,4,2)[j],5.4+.37*j)
  hedge_line((x-2.5,y,z),(x+2.5,y,z),1.04,.79)
for x in (39.,56.):
 for j in range(3):
  y=-361+10*j
  plant(x,y,8.61,(0,1,3)[j],6.73-j*.33)
  hedge_line((x,y-2.3,8.78),(x,y+2.3,8.78),1.43,.84)
plant_mesh()
col.objects[-1].name='内院 · 乔木与地被'
# 材质显影收在第一个重拍，保留临水细波、灯光时序、行人和白鹅的动作。
reveal=bpy.data.node_groups['地形显影 · 现场坐标']
reveal.animation_data_clear()
sweep=next(n for n in reveal.nodes if n.label=='剖面推进 · 米').outputs[0]
timesock(sweep,[(108,-20000),(126,-1020),(140,-608),(162,182),(173,697),(179,20000),(1439,20000)])
# 林荫道保留常绿树，阔叶林按原有逐株随机值点入乌桕红、银杏黄和黄栌色。
for name in ('常绿','春叶','嫩绿','叶荫','深绿'):
 T=bpy.data.materials['植被 · '+name].node_tree
 mix=next(n for n in T.nodes if n.type=='MIX_RGB')
 old=mix.inputs[0].links[0].from_socket
 ramp=T.nodes.new('ShaderNodeValToRGB');ramp.label='秋日树冠 · 逐株'
 ramp.location=(mix.location.x,mix.location.y-253)
 first,last=(tuple(c.default_value) for c in mix.inputs[1:3])
 ratio={'常绿':.79,'春叶':.49,'嫩绿':.48,'叶荫':.78,'深绿':.92}[name]
 ramp.color_ramp.elements[0].color=tuple(c*d for c,d in zip(first,(.76,.87,1.4,1)))
 ramp.color_ramp.elements.new(ratio).color=tuple(c*d for c,d in zip(last,(.9,.9,1.13,1)))
 ramp.color_ramp.elements.new(ratio+.04).color=(.59,.276,.02,1)
 ramp.color_ramp.elements[-1].color=(.37,.059,.011,1)
 for link in list(mix.outputs[0].links):T.links.new(ramp.outputs[0],link.to_socket)
 T.links.new(old,ramp.inputs[0])
sun=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
back=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
fog=next(n for n in sc.node_tree.nodes if n.type=='MIX_RGB')
fac=next(n for n in sc.node_tree.nodes if n.type=='MATH')
skycolor=back.inputs[0].links[0].from_node
assert skycolor.type=='MIX_RGB'
for obj in (sc,sun,sun.data,sc.node_tree,sc.world.node_tree):obj.animation_data_clear()
for f in (108,132):light(f,(.55,.55,-1.),2.03,(.81,.902,1.),.072,.46,(.48,.74,.954),.01,.054,(.033,.134,.146))
for f in (172,179):light(f,(.47,.74,-.63),4.52,(1.,.738,.471),.042,1.18,(1.,.966,.972),.112,.143,(.63,.648,.61))
# 日间与金色时段只在切点换光，侧光保持立面体积，夕照至夜灯在最后一镜连续完成。
for name in list(cams)[1:-1]:
 inds=[sh['i'] for sh in src if sh['name']==name]
 ray={'dome':(-.63,.5,-.71),'lake':(.91,.22,-.61),'pavilion':(.45,.93,-.76),'lecture':(.371,.902,-.79),'axis':(.438,.895,-.74),'bull':(.66,.8,-.49),'gate':(.85,.3,-.72),'shops':(.61,-.86,-.73),'street':(.92,-.69,-.83),'lane':(1.07,-.415,-1.06),'field':(.88,-.325,-.342)}.get(name,(.752,.52,-.814))
 if name=='through':ray=(.85,.3,-.72)
 ev={'motto':-.07,'lake':.073,'bull':-.162,'axis':.071,'lecture':.102,'books':.128,'street':.12,'shops':.12,'run':.15}.get(name,.028)
 for i in (inds[0],inds[-1]):
  if i<1005:light(i,ray,4.45,(1.,.875,.72),.061,1.408,(.91,.967,1.),ev-.03,.231)
  elif i<1080:light(i,(.66,.81,-.832),4.92,(1.,.793,.549),.047,1.29,(1.,.961,.946),ev,.218,(.767,.682,.58))
  elif i<1125:light(i,(.83,.61,-.561),5.49,(1.,.721,.401),.041,1.114,(1.,.91,.825),ev+.06,.218,(.773,.622,.48))
  else:light(i,(.9,.43,-.36),5.98,(1.,.581,.261),.036,.886,(1.,.808,.701),.155,.203,(.936,.61,.352))
for f in (1185,1247):light(f,(.79,.61,-.435),5.87,(1.,.64,.296),.043,1.04,(1.,.835,.738),.15,.19,(.887,.576,.313))
light(1308,(.873,.47,-.435),5.61,(1.,.719,.486),.046,1.07,(.996,.901,.96),.112,.095,(.75,.605,.483))
light(1341,(.913,.444,-.369),5.36,(1.,.646,.364),.043,.946,(1.,.845,.88),.15,.094,(.834,.564,.32))
light(1360,(.91,.45,-.179),3.82,(1.,.412,.176),.053,.731,(.967,.721,.746),.135,.099,(.814,.384,.283))
light(1380,(.91,.44,-.068),.55,(1.,.339,.18),.099,.49,(.623,.651,1.),.138,.105,(.41,.366,.534))
# 入夜沿夕照的方位压低亮度，让平静湖面避开镜面反射角。
for f in (1399,1439):light(f,(.91,.44,-1.39),.26,(.36,.54,1.),.129,.314,(.339,.489,1.),.073,.092,(.072,.116,.248))
# 将现有环路的路面网格作为布灯依据，包括实际变形后的高程和路口。
rng=random.Random(123)
lamps=[ob for ob in sc.objects if ob.name.startswith('暮色 · 地面光池')]
placed=[(o.location.x,o.location.y) for o in lamps]
for obj in ('路网 · 环路与登山步道','贺胜路 · 外部道路与入口接驳'):
 ob=bpy.data.objects[obj];me=ob.data
 idx=me.materials.find('路面 · 沥青')
 assert idx>=0
 for poly in me.polygons:
  if poly.material_index!=idx or poly.normal.z<.72:continue
  x,y,z=ob.matrix_world@poly.center
  if min((x-u)**2+(y-v)**2 for u,v in placed)<25**2:continue
  pool(x,y,z+8.56,3.8,rng.uniform(1150,2080),rng.choice(((1,.58,.224),(1,.729,.39),(1,.755,.478))))
  placed.append((x,y))
for x,y,z,w,p in [(-232,-401,7.7,3.22,820),(-333,-215,34,9,10650),(-317,-340,14,6,3184),(-181,-406,17,3,2370),(-166,-141,43,10,6720),(-194,-141,43,10,6720),(-13,-321,22,7,1920),(89,-120,32,8,4400),(97,-51,24,7,2370),(-85,29,25,10,1720)]:
 pool(x,y,z,w,p,(1.,.685,.323))
edges=work/'edges.py'
exec(compile(edges.read_text('utf8'),str(edges),'exec'))
for lamp in [o for o in sc.objects if o.name.startswith('暮色 · 地面光池')]:
 for fc in curves(lamp.data):
  for p in fc.keyframe_points:
   if 1100<p.co.x<1410:p.co.x=1340+(p.co.x-1268)*.73
  fc.update()
for mat in bpy.data.materials:
 if mat.name.startswith(('幕墙 · 青蓝','窗 · 蓝灰','片场 · 灯珠','片场 · 球场灯芯')):
  for fc in curves(mat.node_tree):
   for pt in fc.keyframe_points:
    if 1160<pt.co.x<1420:pt.co.x=1333+(pt.co.x-1259)*.62
   fc.update()
sc['环路新增光源']=len(placed)-len(lamps)
sc.camera=cams['roof'];sc.frame_set(207)
sc.render.motion_blur_shutter=.46
sc.render.filepath='//校园航拍预览/'
sc['影片版本']='咸宁校区 · 无人机视角。33 组虚拟摄影，保留 24 台宿舍静帧相机。UTSZ-3D 路径求值，终镜单独解算云台及拉升。'
sc['时间线']='摄影第 109–1440 帧。108 帧原片头、地名与片尾通过合成加入，沿用校园版混音。'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
dest=work/'set-flight.blend'
assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
print('SAVED',dest,len(cams),len(sc.objects),flush=True)
